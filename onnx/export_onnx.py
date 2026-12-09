"""Export the DreaMS encoder plus its masked-peak head to ONNX, quantize to 8 bit and below, verify.

The exported graph takes a batch of preprocessed spectra in which some peaks per row have their m/z replaced by the
mask value, plus the positions of those peaks, and returns log-probabilities over the 20,000 m/z bins for each:

    spec      float32 [batch, 61, 2]         row 0 = precursor (m/z, 1.1), rows 1..60 = peaks (m/z, rel. intensity)
    mask_pos  int64   [batch, masks]         indices of the masked rows (pad with 0 and ignore those outputs)
    log_probs float32 [batch, masks, 20000]

Models v1 (onnx-models-v1) took one masked peak per row (mask_pos [batch], log_probs [batch, 20000]). Since v2 a row
may hide several peaks: with 3 groups per window (mode i3, run 6) scoring is about 8 times faster at the same
quality. masks = 1 gives exactly the v1 behaviour.

Only quantized variants are kept (to save space): INT8 and FP8 E4M3 (weight-only, one scale per output column)
and INT4 (weight-only, MatMulNBits, block size 32). Activations stay float32. The float32 export and a dynamic INT8
variant (activations quantized too, far too inaccurate) exist only temporarily for the comparison.

Verification: bits per peak from every variant are compared with PyTorch on real MassBank spectra, including
noise detection (added noise peaks vs. original peaks). Test vectors for the .NET port are written as JSON.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pp_data as pp  # noqa: E402
from score_spectra import Scorer, load_model  # noqa: E402

TOL_BINS = 2
LOW_MASS = 50.0


# --------------------------------------------------------------------------- export wrapper

class MaskedPeakModel(torch.nn.Module):
    def __init__(self, dreams):
        super().__init__()
        self.dreams = dreams

    def forward(self, spec: torch.Tensor, mask_pos: torch.Tensor) -> torch.Tensor:
        emb = self.dreams(spec)  # [B, L, D]
        idx = mask_pos.unsqueeze(-1).expand(-1, -1, emb.shape[-1])  # [B, M, D]
        h = torch.gather(emb, 1, idx)  # [B, M, D]
        return torch.log_softmax(self.dreams.ff_out(h), dim=-1)  # [B, M, C]


# --------------------------------------------------------------------------- batches (same as Scorer.score)

GROUP_MODE = "i3"  # several hidden peaks per pass: 3 groups by m/z order (run 6); --passes 3 in .NET


def batches(scorer: Scorer, spec: pp.Spectrum, mode: str = "1"):
    """Yield (window, x [L,2], batch [rows,L,2], pos [rows,M], slot [rows,M]) exactly as score_spectra.Scorer.score;
    slot holds the peak index hidden at each position (-1 = padding, position 0)."""
    for w, (members, to_score) in enumerate(scorer.windows(spec)):
        peaks = np.stack([spec.mz[members], spec.intensity[members]], axis=1).astype(np.float64)
        x = scorer.pre(peaks, prec_mz=spec.precursor_mz, high_form=True)
        rel = x[1:1 + members.size, 1]
        pos_of = {int(m): 1 + j for j, m in enumerate(members)}
        cand = [int(i) for i in to_score if rel[pos_of[int(i)] - 1] < 1.0]
        if not cand:
            continue
        groups = Scorer.mask_groups(cand, spec.mz, mode, f"{spec.sid}/{w}")
        m = max(len(g) for g in groups)
        pos = np.zeros((len(groups), m), dtype=np.int64)
        slot = np.full((len(groups), m), -1, dtype=np.int64)
        batch = np.repeat(x[None], len(groups), axis=0)
        for r, g in enumerate(groups):
            for j, i in enumerate(g):
                pos[r, j], slot[r, j] = pos_of[i], i
                batch[r, pos_of[i], 0] = scorer.mask_val
        yield w, x, batch.astype(np.float32), pos, slot


def slot_bits(lp: np.ndarray, slot: np.ndarray, spec_mz: np.ndarray, n_classes: int, bin_size: float):
    """Bits of the hidden peaks of a batch, in slot order (row by row); lp is [rows, M, C]."""
    valid = slot >= 0
    cand = slot[valid]
    e, t, r = bits_from_logprobs(lp[valid], spec_mz[cand], n_classes, bin_size)
    return cand, e, t, r


def bits_from_logprobs(lp: np.ndarray, mz: np.ndarray, n_classes: int, bin_size: float):
    """Exact and tolerant bits from log-probabilities [k, C]; class = round(m/z / bin), clamped (as DreaMS)."""
    cls = np.clip(np.round(mz.astype(np.float32) / np.float32(bin_size)).astype(np.int64), 0, n_classes - 1)
    lp = lp.astype(np.float64)
    exact = -lp[np.arange(len(cls)), cls] / math.log(2)
    idx = np.clip(np.clip(cls - TOL_BINS, 0, None)[:, None] + np.arange(2 * TOL_BINS + 1)[None, :], None, n_classes - 1)
    g = np.take_along_axis(lp, idx, axis=1)
    m = g.max(axis=1, keepdims=True)
    tol = -(m[:, 0] + np.log(np.exp(g - m).sum(axis=1))) / math.log(2)
    rank = (lp > lp[np.arange(len(cls)), cls][:, None]).sum(axis=1)
    return exact, tol, rank


# --------------------------------------------------------------------------- quantization

def gemm_to_matmul(src: Path, dst: Path) -> int:
    """Rewrite Gemm nodes with a constant weight (e.g. the 1024 x 20,000 output head) as MatMul + Add, so that the
    weight-only quantizers below also cover them."""
    from onnx import helper, numpy_helper
    model = onnx.load(str(src))
    graph = model.graph
    inits = {i.name: i for i in graph.initializer}
    new_nodes, n = [], 0
    for node in graph.node:
        attrs = {a.name: helper.get_attribute_value(a) for a in node.attribute}
        if (node.op_type == "Gemm" and node.input[1] in inits and attrs.get("transA", 0) == 0
                and attrs.get("alpha", 1.0) == 1.0 and attrs.get("beta", 1.0) == 1.0):
            w = numpy_helper.to_array(inits[node.input[1]])
            if attrs.get("transB", 0):
                w = w.T
            wname = node.input[1] + "_kn"
            graph.initializer.append(numpy_helper.from_array(np.ascontiguousarray(w), wname))
            mm_out = node.output[0] + ("_mm" if len(node.input) > 2 else "")
            new_nodes.append(helper.make_node("MatMul", [node.input[0], wname], [mm_out], name=node.name + "_matmul"))
            if len(node.input) > 2:
                new_nodes.append(helper.make_node("Add", [mm_out, node.input[2]], [node.output[0]], name=node.name + "_bias"))
            n += 1
        else:
            new_nodes.append(node)
    del graph.node[:]
    graph.node.extend(new_nodes)
    used = {i for nd in graph.node for i in nd.input}
    for init in list(graph.initializer):
        if init.name not in used:
            graph.initializer.remove(init)
    onnx.save(model, str(dst))
    return n


def quantize_weights(src: Path, dst: Path, kind: str) -> int:
    """Weight-only quantization: every MatMul weight initializer is stored as INT8 or FP8 (E4M3FN) with one scale
    per output column and turned back into float32 by DequantizeLinear. Activations stay float32, which keeps the
    attention and the 20,000-way output layer accurate."""
    import ml_dtypes
    from onnx import helper, numpy_helper, version_converter
    model = onnx.load(str(src))
    if kind == "fp8":
        model = version_converter.convert_version(model, 19)  # float8 needs DequantizeLinear-19
    graph = model.graph
    inits = {i.name: i for i in graph.initializer}
    new_nodes, n_q = [], 0
    for node in graph.node:
        if node.op_type == "MatMul" and node.input[1] in inits:
            w = numpy_helper.to_array(inits[node.input[1]]).astype(np.float32)
            if w.ndim != 2 or w.size < 4096:
                new_nodes.append(node)
                continue
            qmax = 448.0 if kind == "fp8" else 127.0
            scale = (np.abs(w).max(axis=0) / qmax).astype(np.float32)
            scale[scale == 0] = 1.0
            q = np.clip(w / scale[None, :], -qmax, qmax)
            name = node.input[1]
            if kind == "fp8":
                raw = q.astype(np.float32).astype(ml_dtypes.float8_e4m3fn).view(np.uint8).tobytes()
                q_t = helper.make_tensor(name + "_q", onnx.TensorProto.FLOAT8E4M3FN, w.shape, vals=raw, raw=True)
            else:
                q_t = numpy_helper.from_array(np.round(q).astype(np.int8), name + "_q")
            s_t = numpy_helper.from_array(scale, name + "_scale")
            graph.initializer.remove(inits[name])
            graph.initializer.extend([q_t, s_t])
            new_nodes.append(helper.make_node("DequantizeLinear", [name + "_q", name + "_scale"], [name + "_deq"], axis=1,
                                              name=name + "_dequant"))
            node.input[1] = name + "_deq"
            n_q += 1
        new_nodes.append(node)
    del graph.node[:]
    graph.node.extend(new_nodes)
    onnx.save(model, str(dst))
    return n_q


def quantize_int8(src: Path, dst: Path):
    return quantize_weights(src, dst, "int8")


def quantize_fp8_weights(src: Path, dst: Path):
    return quantize_weights(src, dst, "fp8")


def quantize_int8_dynamic(src: Path, dst: Path):
    """Dynamic INT8 (weights and activations). Run 1 of the export showed that this destroys the scores
    (mean deviation 4.3 bits), so it is only kept as a documented negative result and not saved."""
    from onnxruntime.quantization import QuantType, quantize_dynamic
    quantize_dynamic(str(src), str(dst), weight_type=QuantType.QInt8, per_channel=True,
                     op_types_to_quantize=["MatMul", "Gemm"])


def quantize_int4(src: Path, dst: Path, block_size: int = 32):
    try:  # onnxruntime <= 1.19
        from onnxruntime.quantization.matmul_4bits_quantizer import MatMul4BitsQuantizer
        q = MatMul4BitsQuantizer(onnx.load(str(src)), block_size=block_size, is_symmetric=True)
    except ModuleNotFoundError:  # newer onnxruntime
        from onnxruntime.quantization.matmul_nbits_quantizer import MatMulNBitsQuantizer
        q = MatMulNBitsQuantizer(onnx.load(str(src)), block_size=block_size, is_symmetric=True)
    q.process()
    q.model.save_model_to_file(str(dst), use_external_data_format=False)


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, type=Path)
    ap.add_argument("--massbank", type=Path, required=True)
    ap.add_argument("--examples", type=Path, required=True)
    ap.add_argument("--n-spectra", type=int, default=80)
    ap.add_argument("--models-out", type=Path, default=Path("models"))
    ap.add_argument("--report-out", type=Path, default=Path("onnx/results"))
    ap.add_argument("--vectors-out", type=Path, default=Path("dotnet/tests/PeakPerplexity.Tests/testdata/vectors.json"))
    a = ap.parse_args()
    for d in (a.models_out, a.report_out, a.vectors_out.parent):
        d.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)

    dreams = load_model(a.ckpt)
    scorer = Scorer(dreams)
    wrapper = MaskedPeakModel(dreams).eval()
    n_classes, bin_size = scorer.n_classes, scorer.bin

    # ---- data: DreaMS examples + a random MassBank sample, and a noisy copy of each MassBank spectrum
    examples = [s for s in (pp.clean_and_check(x) for x in pp.read_spectra(a.examples, "example")) if s]
    pool = [s for s in (pp.clean_and_check(x) for x in pp.read_spectra(a.massbank, "MassBank")) if s]
    rng = np.random.default_rng(0)
    pool = sorted(pool, key=lambda s: s.sid)
    sample = [pp.cap_peaks(pool[i], 200) for i in rng.permutation(len(pool))[:a.n_spectra]]
    noisy = [pp.add_noise_peaks(s, np.random.default_rng([1, j])) for j, s in enumerate(sample)]
    spectra = examples + sample + noisy
    print(f"[data] {len(examples)} examples, {len(sample)} MassBank, {len(noisy)} noisy copies", flush=True)

    # ---- PyTorch reference: one hidden peak per pass ("1") and three groups per window (GROUP_MODE)
    refs, t_torch = {}, {}
    with torch.inference_mode():
        for mode in ("1", GROUP_MODE):
            refs[mode], t0 = [], time.time()
            for spec in spectra:
                for w, x, batch, pos, slot in batches(scorer, spec, mode):
                    lp = wrapper(torch.from_numpy(batch), torch.from_numpy(pos)).numpy()
                    cand, e, t, r = slot_bits(lp, slot, spec.mz, n_classes, bin_size)
                    refs[mode].append({"sid": spec.sid, "window": w, "x": x, "batch": batch, "pos": pos, "slot": slot,
                                       "cand": cand, "exact": e, "tol": t, "rank": r, "mz": spec.mz[cand],
                                       "spec_mz": spec.mz, "injected": np.isin(spec.mz[cand], spec.injected_mz)})
            t_torch[mode] = (time.time() - t0) / len(spectra)
            print(f"[torch] mode {mode}: {len(refs[mode])} windows, {t_torch[mode]:.2f} s per spectrum", flush=True)
    ref = refs["1"]

    # ---- export float32 (temporary only)
    tmp = Path(tempfile.mkdtemp())
    fp32 = tmp / "dreams_masked_fp32.onnx"
    ex = next(r for r in refs[GROUP_MODE] if r["pos"].shape[0] > 1 and r["pos"].shape[1] > 1)
    torch.onnx.export(wrapper, (torch.from_numpy(ex["batch"]), torch.from_numpy(ex["pos"])), str(fp32),
                      input_names=["spec", "mask_pos"], output_names=["log_probs"],
                      dynamic_axes={"spec": {0: "batch"}, "mask_pos": {0: "batch", 1: "masks"},
                                    "log_probs": {0: "batch", 1: "masks"}},
                      opset_version=17, do_constant_folding=True)
    onnx.checker.check_model(str(fp32))
    print(f"[export] float32 {fp32.stat().st_size / 1e6:.0f} MB (temporary)", flush=True)

    n_gemm = gemm_to_matmul(fp32, fp32)
    print(f"[export] {n_gemm} Gemm nodes rewritten as MatMul + Add", flush=True)
    variants = {"fp32 (not kept)": fp32}
    errors = {}
    for name, fn, fname in [("int8", quantize_int8, "peakperplexity-dreams-int8.onnx"),
                            ("fp8", quantize_fp8_weights, "peakperplexity-dreams-fp8.onnx"),
                            ("int4", quantize_int4, "peakperplexity-dreams-int4.onnx"),
                            ("int8 dynamic (not kept)", quantize_int8_dynamic, "tmp-int8-dynamic.onnx")]:
        dst = (tmp if "not kept" in name else a.models_out) / fname
        try:
            t = time.time()
            fn(fp32, dst)
            print(f"[quant] {name}: {dst.stat().st_size / 1e6:.0f} MB in {time.time() - t:.0f}s", flush=True)
            variants[name] = dst
        except Exception as exc:  # report instead of failing the whole run
            errors[name] = repr(exc)[:500]
            print(f"[quant] {name} FAILED: {exc!r}", flush=True)
            if dst.exists():
                dst.unlink()

    # ---- compare every variant with PyTorch
    so = ort.SessionOptions()
    so.intra_op_num_threads = os.cpu_count() or 2
    results = {}
    def flat(mode, key):
        return np.concatenate([r[key] for r in refs[mode]])

    ref_e = flat("1", "exact")
    ref_t = flat("1", "tol")
    ref_g = flat(GROUP_MODE, "exact")
    sel = {mode: np.concatenate([[r["sid"].endswith("|noise")] * len(r["exact"]) for r in refs[mode]])
           & (flat(mode, "mz") >= LOW_MASS) for mode in refs}
    inj = {mode: flat(mode, "injected") for mode in refs}

    def noise_auc(e, mode="1"):
        s_, i_ = sel[mode], inj[mode]
        return pp.roc_auc(e[s_ & ~i_], e[s_ & i_])

    results["pytorch"] = {"size_mb": None, "seconds_per_spectrum": t_torch["1"], "noise_auc_exact": noise_auc(ref_e),
                          "seconds_per_spectrum_groups": t_torch[GROUP_MODE],
                          "noise_auc_exact_groups": noise_auc(ref_g, GROUP_MODE)}
    vec_bits, vec_bits_g = {}, {}
    for name, path in variants.items():
        try:
            sess = ort.InferenceSession(str(path), so, providers=["CPUExecutionProvider"])
        except Exception as exc:
            errors[name] = f"load: {exc!r}"[:500]
            print(f"[verify] {name} cannot be loaded: {exc!r}", flush=True)
            continue
        outs, dts = {}, {}
        try:
            for mode in ("1", GROUP_MODE):
                out_e, out_t, t0 = [], [], time.time()
                for r in refs[mode]:
                    lp = sess.run(["log_probs"], {"spec": r["batch"], "mask_pos": r["pos"]})[0]
                    _, e, t, _ = slot_bits(lp, r["slot"], r["spec_mz"], n_classes, bin_size)
                    out_e.append(e)
                    out_t.append(t)
                outs[mode] = (out_e, out_t)
                dts[mode] = (time.time() - t0) / len(spectra)
        except Exception as exc:
            errors[name] = f"run: {exc!r}"[:500]
            print(f"[verify] {name} fails at inference: {exc!r}", flush=True)
            continue
        dt = dts["1"]
        out_e, out_t = outs["1"]
        e, t = np.concatenate(out_e), np.concatenate(out_t)
        eg = np.concatenate(outs[GROUP_MODE][0])
        d = np.abs(e - ref_e)
        results[name] = {
            "size_mb": round(path.stat().st_size / 1e6, 1),
            "seconds_per_spectrum": dt,
            "mean_abs_diff_bits": float(d.mean()),
            "p99_abs_diff_bits": float(np.percentile(d, 99)),
            "max_abs_diff_bits": float(d.max()),
            "pearson_r": float(np.corrcoef(e, ref_e)[0, 1]),
            "mean_abs_diff_tolerant_bits": float(np.abs(t - ref_t).mean()),
            "noise_auc_exact": noise_auc(e),
            "seconds_per_spectrum_groups": dts[GROUP_MODE],
            "mean_abs_diff_bits_groups": float(np.abs(eg - ref_g).mean()),
            "noise_auc_exact_groups": noise_auc(eg, GROUP_MODE),
        }
        vec_bits[name] = out_e, out_t
        vec_bits_g[name] = outs[GROUP_MODE]
        print(f"[verify] {name}: {results[name]}", flush=True)
        if "not kept" in name:
            path.unlink()

    # ---- test vectors for .NET: a few spectra, incl. one with more than 60 peaks (several windows)
    vec_ids = [s.sid for s in examples[:3]]
    big = [s for s in sample if s.n_peaks > 60]
    vec_ids += [s.sid for s in big[:1]] + [s.sid for s in sample if s.n_peaks <= 60][:2]
    by_sid = {s.sid: s for s in spectra}
    vectors = {"mask_val": scorer.mask_val, "bin_size": bin_size, "n_classes": n_classes, "tol_bins": TOL_BINS,
               "max_peaks": scorer.max_peaks, "context": scorer.context, "prec_intens": 1.1, "spectra": []}
    for sid in vec_ids:
        spec = by_sid[sid]
        entry = {"sid": sid, "precursor_mz": spec.precursor_mz, "mz": spec.mz.tolist(), "intensity": spec.intensity.tolist(),
                 "windows": []}
        for k, r in enumerate(ref):
            if r["sid"] != sid:
                continue
            w = {"window": r["window"], "x": r["x"].tolist(), "pos": r["pos"][:, 0].tolist(), "peak_index": r["cand"].tolist(),
                 "bits_exact_pytorch": r["exact"].tolist(), "bits_tolerant_pytorch": r["tol"].tolist()}
            for name, (oe, ot) in vec_bits.items():
                if "not kept" in name:
                    continue
                w[f"bits_exact_{name}"] = oe[k].tolist()
                w[f"bits_tolerant_{name}"] = ot[k].tolist()
            g = refs[GROUP_MODE][k]  # same windows in the same order
            assert g["sid"] == sid and g["window"] == r["window"]
            w["groups"] = {"mode": GROUP_MODE, "pos": g["pos"].tolist(), "slot": g["slot"].tolist(),
                           "peak_index": g["cand"].tolist(), "bits_exact_pytorch": g["exact"].tolist()}
            for name, (oe, ot) in vec_bits_g.items():
                if "not kept" in name:
                    continue
                w["groups"][f"bits_exact_{name}"] = oe[k].tolist()
                w["groups"][f"bits_tolerant_{name}"] = ot[k].tolist()
            entry["windows"].append(w)
        vectors["spectra"].append(entry)
    a.vectors_out.write_text(json.dumps(vectors), encoding="utf-8")

    # ---- report
    md = ["# ONNX export of DreaMS + masked-peak head", "",
          f"- Reference: PyTorch, {len(spectra)} spectra ({len(examples)} DreaMS examples, {len(sample)} MassBank, "
          f"{len(noisy)} MassBank copies with added noise peaks), {ref_e.size} scored peaks.",
          "- Only the quantized variants are kept; float32 was exported temporarily for comparison.",
          f"- Models v2: several hidden peaks per row. *One peak per pass* = reference mode; *{GROUP_MODE}* = three groups "
          "per window (every third peak by m/z), compared with PyTorch in the same mode.", "",
          "| Variant | Size | Time per spectrum (CPU) | Mean abs. diff. (bits) | 99th pct. diff. | Max diff. | Pearson r | "
          f"Noise detection AUC | Time per spectrum, {GROUP_MODE} | Mean abs. diff., {GROUP_MODE} | Noise detection AUC, {GROUP_MODE} |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        md.append(f"| {name} | {'–' if r['size_mb'] is None else str(r['size_mb']) + ' MB'} | "
                  f"{r['seconds_per_spectrum']:.2f} s | {r.get('mean_abs_diff_bits', 0):.3f} | {r.get('p99_abs_diff_bits', 0):.3f} | "
                  f"{r.get('max_abs_diff_bits', 0):.3f} | {r.get('pearson_r', 1):.4f} | {r['noise_auc_exact']:.3f} | "
                  f"{r['seconds_per_spectrum_groups']:.2f} s | {r.get('mean_abs_diff_bits_groups', 0):.3f} | "
                  f"{r['noise_auc_exact_groups']:.3f} |")
    if errors:
        md += ["", "**Failed variants**", ""] + [f"- {k}: `{v}`" for k, v in errors.items()]
    md += ["", "*Noise detection AUC: exact bits of added noise peaks vs. original peaks (m/z ≥ 50) in the noisy copies.*", ""]
    (a.report_out / "verification.md").write_text("\n".join(md), encoding="utf-8")
    (a.report_out / "verification.json").write_text(json.dumps({"results": results, "errors": errors}, indent=2),
                                                    encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

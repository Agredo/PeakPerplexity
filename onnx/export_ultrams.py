"""Export the UltraMS encoder plus its masked-peak heads to ONNX, quantize to 8 bit and below, verify (run 11).

Graph (see scripts/ultrams_ref.py for the meaning):
  inputs   peaks [B, L, 2] float32 (m/z, intensity / max; hidden peaks set to 0, 0), attention_mask [B, L] int64,
           precursor_mz [B] float32, query_pos [B, M] int64 (hidden peaks, position in the window),
           leaf [B, M] int64 (true leaf of each hidden peak, 0..19999; only used to condition levels 1 and 2)
  outputs  lp0 [B, M, 200], lp1 [B, M, 3, 10], lp2 [B, M, 3, 10]  (log-probabilities)

Kept variants: FP16 (weight-only, Cast to float32, half the size of float32, the closest to PyTorch), INT8
(weight-only, one scale per output column, DequantizeLinear) and INT4 (weight-only, MatMulNBits, block size 32). The
m/z codebooks stay float32 in INT8 and INT4: they turn the condition (an interval centre) into the vector the finer
levels see, and they are small. The float32 export exists only temporarily for the comparison.

Checks: every variant against PyTorch with several hidden peaks per pass (mode i7, the scoring mode) on the DreaMS
examples, MassBank spectra of both ion modes and noisy copies; one hidden peak per pass ("1") on a subset; a batch with
padding against the same windows without padding; noise detection AUC (added noise peaks vs. original peaks);
prediction quality of the heads (teacher-forced top-1 leaf). Writes models, a report and test vectors for .NET.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import onnx
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pp_data as pp  # noqa: E402
import ultrams_ref as ur  # noqa: E402
from ultrams_jobs import clean_negative  # noqa: E402

LOW_MASS = 50.0
MODE = ur.DEFAULT_MODE


# --------------------------------------------------------------------------- quantization

def gemm_to_matmul(src: Path, dst: Path) -> int:
    """Rewrite Gemm nodes with a constant weight as MatMul + Add, so that the weight-only quantizers cover them."""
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


def is_codebook(name: str) -> bool:
    return "codebook" in name


def codebook_matmuls(path: Path) -> list[str]:
    model = onnx.load(str(path), load_external_data=False)
    inits = {i.name for i in model.graph.initializer}
    return [nd.name for nd in model.graph.node
            if nd.op_type == "MatMul" and len(nd.input) > 1 and nd.input[1] in inits and is_codebook(nd.input[1])]


def quantize_int8(src: Path, dst: Path) -> int:
    """Weight-only INT8: every MatMul weight (except the m/z codebooks) stored as int8 with one scale per output
    column, turned back into float32 by DequantizeLinear. Activations stay float32. A weight used several times (the
    peak projection serves peaks and precursor; the exporter may route it through Identity) is dequantized once."""
    from onnx import helper, numpy_helper
    model = onnx.load(str(src))
    graph = model.graph
    inits = {i.name: i for i in graph.initializer}
    names = []
    for node in graph.node:
        if node.op_type == "MatMul" and len(node.input) > 1 and node.input[1] in inits \
                and not is_codebook(node.input[1]) and node.input[1] not in names:
            dims = inits[node.input[1]].dims
            if len(dims) == 2 and dims[0] * dims[1] >= 4096:
                names.append(node.input[1])
    deq = []
    for name in names:
        w = numpy_helper.to_array(inits[name]).astype(np.float32)
        scale = (np.abs(w).max(axis=0) / 127.0).astype(np.float32)
        scale[scale == 0] = 1.0
        q = np.round(np.clip(w / scale[None, :], -127, 127)).astype(np.int8)
        graph.initializer.remove(inits[name])
        graph.initializer.extend([numpy_helper.from_array(q, name + "_q"), numpy_helper.from_array(scale, name + "_scale")])
        deq.append(helper.make_node("DequantizeLinear", [name + "_q", name + "_scale"], [name + "_deq"], axis=1,
                                    name=name + "_dequant"))
    rename = {n: n + "_deq" for n in names}
    nodes = list(graph.node)
    for node in nodes:
        for k, inp in enumerate(node.input):
            if inp in rename:
                node.input[k] = rename[inp]
    del graph.node[:]
    graph.node.extend(deq + nodes)
    onnx.save(model, str(dst))
    return len(names)


def quantize_fp16(src: Path, dst: Path) -> int:
    """Weight-only FP16 (replaces the float32 model, half the size): every float32 initializer with at least 4,096
    values is stored as float16 and turned back into float32 by a Cast node. ONNX Runtime folds the Casts when the
    session starts, so the computation stays float32; only the weights are rounded (about 5e-4 relative)."""
    from onnx import TensorProto, helper, numpy_helper
    model = onnx.load(str(src))
    graph = model.graph
    casts, n = [], 0
    for init in list(graph.initializer):
        if init.data_type != TensorProto.FLOAT or int(np.prod(init.dims)) < 4096:
            continue
        w = numpy_helper.to_array(init)
        if not np.all(np.abs(w) < 65000):   # outside the float16 range: keep float32
            continue
        name = init.name
        graph.initializer.remove(init)
        graph.initializer.append(numpy_helper.from_array(w.astype(np.float16), name + "_fp16"))
        casts.append(helper.make_node("Cast", [name + "_fp16"], [name], to=TensorProto.FLOAT, name=name + "_cast"))
        n += 1
    nodes = list(graph.node)
    del graph.node[:]
    graph.node.extend(casts + nodes)
    onnx.save(model, str(dst))
    return n


def quantize_int4(src: Path, dst: Path, block_size: int = 32):
    from onnxruntime.quantization.matmul_nbits_quantizer import MatMulNBitsQuantizer
    q = MatMulNBitsQuantizer(onnx.load(str(src)), block_size=block_size, is_symmetric=True,
                             nodes_to_exclude=codebook_matmuls(src))
    q.process()
    q.model.save_model_to_file(str(dst), use_external_data_format=False)


# --------------------------------------------------------------------------- helpers

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def score_all(run, spectra, mode):
    out, t0 = [], time.time()
    for s in spectra:
        out.append(ur.score_spectrum(run, s.mz, s.intensity, s.precursor_mz, mode, s.sid))
    return out, (time.time() - t0) / max(len(spectra), 1)


def flat(results, key, spectra=None, mask=None):
    vals = []
    for i, r in enumerate(results):
        v = r[key]
        ok = np.isfinite(r["bits"]) if mask is None else mask(i, r)
        vals.append(v[ok])
    return np.concatenate(vals) if vals else np.zeros(0)


def noise_auc(results, spectra) -> float:
    """Exact bits of the added peaks vs. the original peaks (m/z >= 50) in the noisy copies."""
    neg, pos = [], []
    for s, r in zip(spectra, results):
        if not s.sid.endswith("|noise"):
            continue
        ok = np.isfinite(r["bits"]) & (s.mz >= LOW_MASS)
        inj = np.isin(s.mz, s.injected_mz)
        neg.append(r["bits"][ok & ~inj])
        pos.append(r["bits"][ok & inj])
    return pp.roc_auc(np.concatenate(neg), np.concatenate(pos))


def padding_check(run, spectra) -> float:
    """Two windows of different length in one padded batch must give the same output as one by one."""
    a = ur.passes(spectra[0].mz, spectra[0].intensity, spectra[0].precursor_mz, MODE)[0]
    b = ur.passes(spectra[1].mz, spectra[1].intensity, spectra[1].precursor_mz, MODE)[0]
    lmax = max(a.peaks.shape[1], b.peaks.shape[1])
    mmax = max(a.query_pos.shape[1], b.query_pos.shape[1])

    def pad(p):
        bb, l_, m_ = p.peaks.shape[0], p.peaks.shape[1], p.query_pos.shape[1]
        pk = np.zeros((bb, lmax, 2), np.float32)
        pk[:, :l_] = p.peaks
        at = np.zeros((bb, lmax), np.int64)
        at[:, :l_] = 1
        qp = np.repeat(p.query_pos[:, :1], mmax, axis=1)
        qp[:, :m_] = p.query_pos
        lf = np.repeat(p.leaf[:, :1], mmax, axis=1)
        lf[:, :m_] = p.leaf
        return pk, at, qp, lf

    pa, pb = pad(a), pad(b)
    joint = ur.Pass(0, np.arange(lmax), np.concatenate([pa[0], pb[0]]), np.concatenate([pa[1], pb[1]]),
                    np.concatenate([a.precursor, b.precursor]), np.concatenate([pa[2], pb[2]]),
                    np.concatenate([pa[3], pb[3]]), np.zeros((1, 1), np.int64))
    j0, _, j2 = run(joint)
    s0, _, s2 = run(a)
    t0, _, t2 = run(b)
    ma, mb = a.query_pos.shape[1], b.query_pos.shape[1]
    na = a.peaks.shape[0]
    return float(max(np.abs(j0[:na, :ma] - s0).max(), np.abs(j0[na:, :mb] - t0).max(),
                     np.abs(j2[:na, :ma] - s2).max(), np.abs(j2[na:, :mb] - t2).max()))


def quality(results, spectra) -> dict:
    """Prediction quality on unmodified spectra (no added peaks), by ion mode."""
    out = {}
    for pol in ("positive", "negative"):
        rs = [(s, r) for s, r in zip(spectra, results) if s.meta.get("_polarity") == pol and "|" not in s.sid]
        if not rs:
            continue
        b = np.concatenate([r["bits"][np.isfinite(r["bits"]) & (s.mz >= LOW_MASS)] for s, r in rs])
        bt = np.concatenate([r["bits_tol"][np.isfinite(r["bits"]) & (s.mz >= LOW_MASS)] for s, r in rs])
        t1 = np.concatenate([r["top1"][np.isfinite(r["bits"]) & (s.mz >= LOW_MASS)] for s, r in rs])
        r0 = np.concatenate([r["rank0"][np.isfinite(r["bits"]) & (s.mz >= LOW_MASS)] for s, r in rs])
        out[pol] = {"spectra": len(rs), "peaks": int(b.size), "mean_bits": float(b.mean()),
                    "median_bits": float(np.median(b)), "mean_bits_tol": float(bt.mean()),
                    "top1_leaf": float(t1.mean()), "top1_10da": float((r0 == 0).mean())}
    return out


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, type=Path, help="UltraMS-Unsupervised model.pt")
    ap.add_argument("--revision", default="", help="Hugging Face revision of the checkpoint (for the report)")
    ap.add_argument("--massbank", type=Path, required=True)
    ap.add_argument("--examples", type=Path, required=True)
    ap.add_argument("--n-spectra", type=int, default=30, help="MassBank spectra per ion mode")
    ap.add_argument("--n-mode1", type=int, default=12, help="spectra also scored with one hidden peak per pass")
    ap.add_argument("--models-out", type=Path, default=Path("models"))
    ap.add_argument("--report-out", type=Path, default=Path("onnx/results_ultrams"))
    ap.add_argument("--vectors-out", type=Path,
                    default=Path("dotnet/tests/PeakPerplexity.Tests/testdata/ultrams_vectors.json"))
    a = ap.parse_args()
    for d in (a.models_out, a.report_out, a.vectors_out.parent):
        d.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)

    t0 = time.time()
    backbone, config = ur.load_torch(a.ckpt)
    backbone.encoder.config._attn_implementation = "eager"   # plain attention for a stable ONNX graph
    module = ur.masked_peak_module(backbone)
    n_params = sum(p.numel() for p in module.parameters())
    print(f"[model] loaded in {time.time() - t0:.0f}s, {n_params / 1e6:.0f}M parameters (with unused rt/pol heads "
          f"dropped), config {config}", flush=True)

    # ---- data
    examples = [s for s in (pp.clean_and_check(x) for x in pp.read_spectra(a.examples, "example")) if s]
    pos_pool, neg_pool = [], []
    for x in pp.read_spectra(a.massbank, "MassBank"):
        if pp._is_positive(x.meta) is False:
            s = clean_negative(x)
            if s is not None:
                s.meta["_polarity"] = "negative"
                neg_pool.append(s)
        else:
            s = pp.clean_and_check(x)
            if s is not None:
                s.meta["_polarity"] = "positive"
                pos_pool.append(s)
    for s in examples:
        s.meta["_polarity"] = "positive"
    rng = np.random.default_rng(0)
    sample = []
    for pool in (pos_pool, neg_pool):
        pool = sorted(pool, key=lambda s: s.sid)
        sample += [pp.cap_peaks(pool[i], 200) for i in rng.permutation(len(pool))[:a.n_spectra]]
    noisy = [pp.add_noise_peaks(s, np.random.default_rng([1, j])) for j, s in enumerate(sample)]
    spectra = examples + sample + noisy
    many = [s for s in sample if s.n_peaks > ur.MAX_PEAKS]
    print(f"[data] {len(examples)} examples, {len(sample)} MassBank ({len(pos_pool)} positive and {len(neg_pool)} "
          f"negative usable), {len(noisy)} noisy copies, {len(many)} with more than {ur.MAX_PEAKS} peaks", flush=True)
    mode1_set = examples[:2] + sample[:a.n_mode1 // 2] + sample[a.n_spectra:a.n_spectra + a.n_mode1 // 2]

    # ---- PyTorch reference
    trun = ur.torch_runner(module)
    ref, t_torch = score_all(trun, spectra, MODE)
    ref1, t_torch1 = score_all(trun, mode1_set, "1")
    pad_torch = padding_check(trun, sample)
    print(f"[torch] {MODE}: {t_torch:.2f} s per spectrum; one peak per pass: {t_torch1:.2f} s; padding check "
          f"{pad_torch:.2e}", flush=True)
    qual = quality(ref, spectra)
    print(f"[torch] prediction quality: {qual}", flush=True)

    # ---- export float32 (temporary only)
    tmp = Path(tempfile.mkdtemp())
    fp32 = tmp / "ultrams_masked_fp32.onnx"
    ex = next(p for s in sample for p in ur.passes(s.mz, s.intensity, s.precursor_mz, MODE)
              if p.peaks.shape[0] > 1 and p.query_pos.shape[1] > 1)
    args = tuple(torch.from_numpy(x) for x in (ex.peaks, ex.attention, ex.precursor, ex.query_pos, ex.leaf))
    torch.onnx.export(module, args, str(fp32), dynamo=False,
                      input_names=["peaks", "attention_mask", "precursor_mz", "query_pos", "leaf"],
                      output_names=["lp0", "lp1", "lp2"],
                      dynamic_axes={"peaks": {0: "batch", 1: "peaks"}, "attention_mask": {0: "batch", 1: "peaks"},
                                    "precursor_mz": {0: "batch"}, "query_pos": {0: "batch", 1: "masks"},
                                    "leaf": {0: "batch", 1: "masks"}, "lp0": {0: "batch", 1: "masks"},
                                    "lp1": {0: "batch", 1: "masks"}, "lp2": {0: "batch", 1: "masks"}},
                      opset_version=17, do_constant_folding=True)
    onnx.checker.check_model(str(fp32))
    print(f"[export] float32 {fp32.stat().st_size / 1e6:.0f} MB (temporary)", flush=True)
    n_gemm = gemm_to_matmul(fp32, fp32)
    print(f"[export] {n_gemm} Gemm nodes rewritten as MatMul + Add; codebook MatMuls kept float32: "
          f"{codebook_matmuls(fp32)}", flush=True)

    variants, errors = {"fp32 (not kept)": fp32}, {}
    for name, fn, fname in [("fp16", quantize_fp16, "peakperplexity-ultrams-fp16.onnx"),
                            ("int8", quantize_int8, "peakperplexity-ultrams-int8.onnx"),
                            ("int4", quantize_int4, "peakperplexity-ultrams-int4.onnx")]:
        dst = a.models_out / fname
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
    ref_e, ref_t = flat(ref, "bits"), flat(ref, "bits_tol")
    ref1_e = flat(ref1, "bits")
    results = {"pytorch": {"size_mb": None, "seconds_per_spectrum": t_torch, "seconds_per_spectrum_mode1": t_torch1,
                           "noise_auc_exact": noise_auc(ref, spectra), "padding_max_abs_diff": pad_torch}}
    outs = {}
    for name, path in variants.items():
        try:
            sess = ur.onnx_session(path, os.cpu_count() or 2)
            orun = ur.onnx_runner(sess)
            res, dt = score_all(orun, spectra, MODE)
            res1, dt1 = score_all(orun, mode1_set, "1") if name != "fp32 (not kept)" else (None, float("nan"))
            pad = padding_check(orun, sample)
        except Exception as exc:
            errors[name] = f"run: {exc!r}"[:500]
            print(f"[verify] {name} fails: {exc!r}", flush=True)
            continue
        e, t = flat(res, "bits"), flat(res, "bits_tol")
        d = np.abs(e - ref_e)
        r = {"size_mb": round(path.stat().st_size / 1e6, 1), "seconds_per_spectrum": dt,
             "mean_abs_diff_bits": float(d.mean()), "p99_abs_diff_bits": float(np.percentile(d, 99)),
             "max_abs_diff_bits": float(d.max()), "pearson_r": float(np.corrcoef(e, ref_e)[0, 1]),
             "mean_abs_diff_tolerant_bits": float(np.abs(t - ref_t).mean()),
             "noise_auc_exact": noise_auc(res, spectra), "padding_max_abs_diff": pad}
        if res1 is not None:
            r["seconds_per_spectrum_mode1"] = dt1
            r["mean_abs_diff_bits_mode1"] = float(np.abs(flat(res1, "bits") - ref1_e).mean())
        if name != "fp32 (not kept)":
            r["sha256"] = sha256(path)
        results[name] = r
        outs[name] = res
        print(f"[verify] {name}: {r}", flush=True)
    fp32.unlink(missing_ok=True)

    # one hidden peak per pass vs. the scoring mode (PyTorch)
    sel = {s.sid for s in mode1_set}
    i7_sub = [r for s, r in zip(spectra, ref) if s.sid in sel]
    e7 = np.concatenate([r["bits"][np.isfinite(r1["bits"])] for r, r1 in zip(i7_sub, ref1)])
    mode_cmp = {"spectra": len(mode1_set), "peaks": int(ref1_e.size),
                "mean_bits_mode1": float(ref1_e.mean()), f"mean_bits_{MODE}": float(e7.mean()),
                "pearson_r": float(np.corrcoef(ref1_e, e7)[0, 1])}

    # ---- test vectors for .NET: examples, one spectrum per ion mode, one with several windows, one noisy copy
    pick = examples[:2] + [s for s in sample if s.meta["_polarity"] == "positive" and s.n_peaks <= ur.MAX_PEAKS][:1] \
        + [s for s in sample if s.meta["_polarity"] == "negative" and s.n_peaks <= ur.MAX_PEAKS][:1] + many[:1] + noisy[:1]
    idx = {s.sid: i for i, s in enumerate(spectra)}
    vectors = {"mode": MODE, "max_peaks": ur.MAX_PEAKS, "context": ur.CONTEXT, "leaves": ur.LEAVES,
               "leaf_cases": [{"mz": v, "leaf": int(ur.leaf_index([v])[0])}
                              for v in (0.0, 49.99, 100.0, 100.05, 100.95, 100.96, 109.999, 123.35, 999.9499,
                                        1999.97, 2000.0, 2500.0)],
               "spectra": []}
    for s in pick:
        k = idx[s.sid]
        entry = {"sid": s.sid, "precursor_mz": s.precursor_mz, "mz": s.mz.tolist(), "intensity": s.intensity.tolist(),
                 "n_windows": ref[k]["n_windows"], "window": ref[k]["window"].tolist(),
                 "bits_exact_pytorch": [None if not math.isfinite(v) else v for v in ref[k]["bits"].tolist()],
                 "bits_tolerant_pytorch": [None if not math.isfinite(v) else v for v in ref[k]["bits_tol"].tolist()]}
        for name, res in outs.items():
            if "not kept" in name:
                continue
            entry[f"bits_exact_{name}"] = [None if not math.isfinite(v) else v for v in res[k]["bits"].tolist()]
            entry[f"bits_tolerant_{name}"] = [None if not math.isfinite(v) else v for v in res[k]["bits_tol"].tolist()]
        vectors["spectra"].append(entry)
    a.vectors_out.write_text(json.dumps(vectors), encoding="utf-8")

    # ---- report
    ckpt_sha = sha256(a.ckpt)
    md = ["# ONNX export of UltraMS + masked-peak heads", "",
          f"- Checkpoint: Hugging Face `dsadd4/UltraMS-Unsupervised` `model.pt`, revision `{a.revision or '?'}`, "
          f"sha256 `{ckpt_sha[:16]}…`, {n_params / 1e6:.0f}M parameters in the exported part.",
          f"- Reference: PyTorch, {len(spectra)} spectra ({len(examples)} DreaMS examples, {len(sample)} MassBank "
          f"({a.n_spectra} positive, {a.n_spectra} negative mode), {len(noisy)} copies with added noise peaks), "
          f"{ref_e.size} scored peaks, mode {MODE} (7 interleaved groups, each pass hides about 14 % of the peaks).",
          "- Kept: FP16, INT8 and INT4 (weights only; the computation runs in float32). float32 was exported "
          "temporarily for comparison. In INT8 and INT4 the m/z codebooks stay float32.", "",
          "| Variant | Size | Time per spectrum (CPU) | Mean abs. diff. (bits) | 99th pct. diff. | Max diff. | Pearson r | "
          "Noise detection AUC | Padding check (max diff.) | Mean abs. diff., one peak per pass |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        md.append(f"| {name} | {'–' if r['size_mb'] is None else str(r['size_mb']) + ' MB'} | "
                  f"{r['seconds_per_spectrum']:.2f} s | {r.get('mean_abs_diff_bits', 0):.3f} | "
                  f"{r.get('p99_abs_diff_bits', 0):.3f} | {r.get('max_abs_diff_bits', 0):.3f} | "
                  f"{r.get('pearson_r', 1):.4f} | {r['noise_auc_exact']:.3f} | {r['padding_max_abs_diff']:.1e} | "
                  f"{r['mean_abs_diff_bits_mode1']:.3f} |" if "mean_abs_diff_bits_mode1" in r else
                  f"| {name} | {'–' if r['size_mb'] is None else str(r['size_mb']) + ' MB'} | "
                  f"{r['seconds_per_spectrum']:.2f} s | {r.get('mean_abs_diff_bits', 0):.3f} | "
                  f"{r.get('p99_abs_diff_bits', 0):.3f} | {r.get('max_abs_diff_bits', 0):.3f} | "
                  f"{r.get('pearson_r', 1):.4f} | {r['noise_auc_exact']:.3f} | {r['padding_max_abs_diff']:.1e} | – |")
    if errors:
        md += ["", "**Failed variants**", ""] + [f"- {k}: `{v}`" for k, v in errors.items()]
    md += ["", "*Noise detection AUC: exact bits of added noise peaks vs. original peaks (m/z ≥ 50) in the noisy copies.*",
           "", "## Prediction quality (PyTorch, unmodified spectra, peaks with m/z ≥ 50)", "",
           "| Ion mode | Spectra | Peaks | Mean bits | Median bits | Mean bits (± 1 leaf) | True leaf is top-1 "
           "(teacher-forced) | True 10-Da interval is top-1 |", "|---|---|---|---|---|---|---|---|"]
    for pol, q in qual.items():
        md.append(f"| {pol} | {q['spectra']} | {q['peaks']} | {q['mean_bits']:.2f} | {q['median_bits']:.2f} | "
                  f"{q['mean_bits_tol']:.2f} | {100 * q['top1_leaf']:.1f} % | {100 * q['top1_10da']:.1f} % |")
    md += ["", f"Blind guessing: {ur.UNIFORM_BITS:.2f} bits (20,000 leaves).", "",
           "## One hidden peak per pass vs. the scoring mode", "",
           f"{mode_cmp['spectra']} spectra, {mode_cmp['peaks']} peaks: mean bits {mode_cmp['mean_bits_mode1']:.2f} "
           f"(one per pass) vs. {mode_cmp[f'mean_bits_{MODE}']:.2f} ({MODE}), Pearson r {mode_cmp['pearson_r']:.3f}.", ""]
    (a.report_out / "verification.md").write_text("\n".join(md), encoding="utf-8")
    (a.report_out / "verification.json").write_text(
        json.dumps({"results": results, "errors": errors, "quality": qual, "mode_comparison": mode_cmp,
                    "checkpoint": {"revision": a.revision, "sha256": ckpt_sha, "config": {k: (list(v) if isinstance(v, tuple) else v) for k, v in config.items()}}},
                   indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

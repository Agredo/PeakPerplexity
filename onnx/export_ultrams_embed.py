"""Export the two UltraMS embedding models (MoNA contrastive, Search) to ONNX, reduce to FP16/INT8/INT4, verify (run 12).

These checkpoints were trained for spectrum similarity (one vector per spectrum), not for scoring peaks. The graph is
the embedding of the ultrams package:
  inputs   peaks [B, L, 2] float32 (m/z, intensity / max, sorted by m/z, the input_max_peaks strongest peaks),
           attention_mask [B, L] int64, precursor_mz [B] float32
  output   embedding [B, D]: projection of the encoder's CLS vector; Search: unit length (D = 512); MoNA: not normalized
           (D = 1024), compare with cosine similarity
The Unsupervised model (run 11) can be exported the same way (--kind unsupervised: the normalized CLS vector).

Checks: every variant against PyTorch (cosine between the embeddings, nearest neighbour among the check spectra),
padding. The checkpoints still contain the masked-peak heads of pre-training; whether they still fit the fine-tuned
encoder is checked with the bits of scripts/ultrams_ref.py (mean bits, noise detection AUC).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import onnx
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE))
import pp_data as pp  # noqa: E402
import ultrams_ref as ur  # noqa: E402
from export_ultrams import (codebook_matmuls, gemm_to_matmul, noise_auc, quality, quantize_fp16,  # noqa: E402
                            quantize_int4, quantize_int8, sha256, score_all)
from ultrams_jobs import clean_negative  # noqa: E402

REPOS = {"mona": "dsadd4/UltraMS-MoNA-Contrastive", "search": "dsadd4/UltraMS-Search",
         "unsupervised": "dsadd4/UltraMS-Unsupervised"}


def load(path: Path):
    """(UltraMS wrapper, backbone, family, input_max_peaks) with weights_only=True (no code from the download runs)."""
    from ultrams._architecture import UltraMSBackbone, UltraMSWithHeads
    from ultrams.inference import UltraMS, _checkpoint_state
    payload = torch.load(path, map_location="cpu", weights_only=True)
    state, config, max_peaks, family, projection = _checkpoint_state(payload)
    unified = any(k.startswith("base.") for k in state)
    model = UltraMSWithHeads(config) if unified else UltraMSBackbone(config)
    model.load_state_dict(state, strict=True)
    wrapper = UltraMS(model, config, max_peaks, family, projection).eval()
    backbone = model.base if unified else model
    backbone.encoder.config._attn_implementation = "eager"
    return wrapper, backbone, family, max_peaks, config


def prepare(spec: pp.Spectrum, max_peaks: int):
    from ultrams.inference import _prepare_spectrum
    return _prepare_spectrum(spec.mz, spec.intensity, max_peaks)


def batch(specs, max_peaks):
    """Padded batch as in ultrams.SpectrumCollator."""
    prepared = [prepare(s, max_peaks) for s in specs]
    length = max(p.shape[0] for p, _ in prepared)
    peaks = np.zeros((len(specs), length, 2), np.float32)
    mask = np.zeros((len(specs), length), np.int64)
    for i, (p, m) in enumerate(prepared):
        peaks[i, :len(p)] = p
        mask[i, :len(m)] = m
    return peaks, mask, np.array([s.precursor_mz for s in specs], np.float32)


def embed(run, specs, max_peaks, size=16):
    out, t0 = [], time.time()
    for k in range(0, len(specs), size):
        out.append(run(*batch(specs[k:k + size], max_peaks)))
    return np.concatenate(out), (time.time() - t0) / max(len(specs), 1)


def cosine_rows(a, b):
    a = a / np.linalg.norm(a, axis=1, keepdims=True)
    b = b / np.linalg.norm(b, axis=1, keepdims=True)
    return (a * b).sum(1)


def neighbours(e):
    e = e / np.linalg.norm(e, axis=1, keepdims=True)
    s = e @ e.T
    np.fill_diagonal(s, -np.inf)
    return s.argmax(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, type=Path)
    ap.add_argument("--kind", required=True, choices=sorted(REPOS))
    ap.add_argument("--revision", default="")
    ap.add_argument("--massbank", type=Path, required=True)
    ap.add_argument("--examples", type=Path, required=True)
    ap.add_argument("--n-spectra", type=int, default=30, help="MassBank spectra per ion mode")
    ap.add_argument("--models-out", type=Path, default=Path("models"))
    ap.add_argument("--report-out", type=Path, default=Path("onnx/results_ultrams_embed"))
    ap.add_argument("--vectors-out", type=Path, default=None)
    a = ap.parse_args()
    a.models_out.mkdir(parents=True, exist_ok=True)
    a.report_out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)

    wrapper, backbone, family, max_peaks, config = load(a.ckpt)
    n_params = sum(p.numel() for p in wrapper.parameters())
    print(f"[model] {a.kind}: family {family}, {n_params / 1e6:.0f}M parameters, input_max_peaks {max_peaks}, "
          f"embedding {wrapper.embedding_dim}", flush=True)

    # ---- data, the same as onnx/export_ultrams.py
    examples = [s for s in (pp.clean_and_check(x) for x in pp.read_spectra(a.examples, "example")) if s]
    pos_pool, neg_pool = [], []
    for x in pp.read_spectra(a.massbank, "MassBank"):
        s = clean_negative(x) if pp._is_positive(x.meta) is False else pp.clean_and_check(x)
        if s is not None:
            s.meta["_polarity"] = "negative" if pp._is_positive(x.meta) is False else "positive"
            (neg_pool if s.meta["_polarity"] == "negative" else pos_pool).append(s)
    for s in examples:
        s.meta["_polarity"] = "positive"
    rng = np.random.default_rng(0)
    sample = []
    for pool in (pos_pool, neg_pool):
        pool = sorted(pool, key=lambda s: s.sid)
        sample += [pp.cap_peaks(pool[i], 200) for i in rng.permutation(len(pool))[:a.n_spectra]]
    noisy = [pp.add_noise_peaks(s, np.random.default_rng([1, j])) for j, s in enumerate(sample)]
    spectra = examples + sample + noisy
    print(f"[data] {len(spectra)} spectra", flush=True)

    # ---- PyTorch reference
    def trun(peaks, mask, prec):
        with torch.inference_mode():
            return wrapper(torch.from_numpy(peaks), torch.from_numpy(mask), torch.from_numpy(prec)).numpy()
    ref, t_torch = embed(trun, spectra, max_peaks)
    single = np.concatenate([trun(*batch([s], max_peaks)) for s in spectra[:8]])
    pad_torch = float(np.abs(single - ref[:8]).max())
    print(f"[torch] {t_torch:.3f} s per spectrum, padding check {pad_torch:.1e}", flush=True)

    # masked-peak heads still usable after the fine-tuning?
    heads = {}
    try:
        res, _ = score_all(ur.torch_runner(ur.masked_peak_module(backbone)), spectra, ur.DEFAULT_MODE)
        heads = {"quality": quality(res, spectra), "noise_auc_exact": noise_auc(res, spectra)}
    except Exception as exc:  # report, do not fail
        heads = {"error": repr(exc)[:300]}
    print(f"[heads] {heads}", flush=True)

    # ---- export
    class Embed(torch.nn.Module):
        def __init__(self, w):
            super().__init__()
            self.w = w

        def forward(self, peaks, attention_mask, precursor_mz):
            return self.w(peaks, attention_mask, precursor_mz)

    tmp = Path(tempfile.mkdtemp())
    fp32 = tmp / "embed_fp32.onnx"
    ex = batch(spectra[:3], max_peaks)
    torch.onnx.export(Embed(wrapper).eval(), tuple(torch.from_numpy(x) for x in ex), str(fp32), dynamo=False,
                      input_names=["peaks", "attention_mask", "precursor_mz"], output_names=["embedding"],
                      dynamic_axes={"peaks": {0: "batch", 1: "peaks"}, "attention_mask": {0: "batch", 1: "peaks"},
                                    "precursor_mz": {0: "batch"}, "embedding": {0: "batch"}},
                      opset_version=17, do_constant_folding=True)
    onnx.checker.check_model(str(fp32))
    gemm_to_matmul(fp32, fp32)
    print(f"[export] float32 {fp32.stat().st_size / 1e6:.0f} MB (temporary); codebook MatMuls kept float32 in INT8/INT4: "
          f"{len(codebook_matmuls(fp32))}", flush=True)
    variants, errors = {"fp32 (not kept)": fp32}, {}
    for name, fn in (("fp16", quantize_fp16), ("int8", quantize_int8), ("int4", quantize_int4)):
        dst = a.models_out / f"peakperplexity-ultrams-{a.kind}-{name}.onnx"
        try:
            fn(fp32, dst)
            variants[name] = dst
            print(f"[quant] {name}: {dst.stat().st_size / 1e6:.0f} MB", flush=True)
        except Exception as exc:
            errors[name] = repr(exc)[:500]
            print(f"[quant] {name} FAILED: {exc!r}", flush=True)

    nn_ref = neighbours(ref)
    results = {"pytorch": {"size_mb": None, "seconds_per_spectrum": t_torch, "padding_max_abs_diff": pad_torch}}
    outs = {}
    for name, path in variants.items():
        try:
            sess = ur.onnx_session(path, os.cpu_count() or 2)

            def orun(peaks, mask, prec, s=sess):
                return s.run(None, {"peaks": peaks, "attention_mask": mask, "precursor_mz": prec})[0]
            e, dt = embed(orun, spectra, max_peaks)
            single_o = np.concatenate([orun(*batch([s], max_peaks)) for s in spectra[:8]])
        except Exception as exc:
            errors[name] = f"run: {exc!r}"[:500]
            print(f"[verify] {name} fails: {exc!r}", flush=True)
            continue
        cos = cosine_rows(e, ref)
        r = {"size_mb": round(path.stat().st_size / 1e6, 1), "seconds_per_spectrum": dt,
             "cosine_to_pytorch_mean": float(cos.mean()), "cosine_to_pytorch_min": float(cos.min()),
             "max_abs_diff": float(np.abs(e - ref).max()),
             "same_nearest_neighbour": float((neighbours(e) == nn_ref).mean()),
             "padding_max_abs_diff": float(np.abs(single_o - e[:8]).max())}
        if "not kept" not in name:
            r["sha256"] = sha256(path)
            outs[name] = e
        results[name] = r
        print(f"[verify] {name}: {r}", flush=True)
    fp32.unlink(missing_ok=True)

    if a.vectors_out is not None:
        a.vectors_out.parent.mkdir(parents=True, exist_ok=True)
        pick = list(range(3)) + [len(examples), len(examples) + a.n_spectra, len(examples) + len(sample)]
        vec = {"kind": a.kind, "max_peaks": max_peaks, "normalized": family != "mona", "spectra": []}
        for i in pick:
            s = spectra[i]
            entry = {"sid": s.sid, "precursor_mz": s.precursor_mz, "mz": s.mz.tolist(), "intensity": s.intensity.tolist(),
                     "embedding_pytorch": ref[i].tolist()}
            for name, e in outs.items():
                entry[f"embedding_{name}"] = e[i].tolist()
            vec["spectra"].append(entry)
        a.vectors_out.write_text(json.dumps(vec), encoding="utf-8")

    md = [f"# ONNX export of UltraMS {a.kind} (embedding model)", "",
          f"- Checkpoint: Hugging Face `{REPOS[a.kind]}` `model.pt`, revision `{a.revision or '?'}`, sha256 "
          f"`{sha256(a.ckpt)[:16]}…`; {n_params / 1e6:.0f}M parameters; embedding {wrapper.embedding_dim} dimensions "
          f"({'unit length' if family != 'mona' else 'not normalized'}); at most {max_peaks} peaks.",
          f"- Reference: PyTorch, {len(spectra)} spectra (DreaMS examples, {a.n_spectra} positive and {a.n_spectra} "
          "negative MassBank spectra, the same with added noise peaks).", "",
          "| Variant | Size | Time per spectrum (CPU) | Cosine to PyTorch (mean / min) | Max abs. diff. | Same nearest neighbour | Padding check |",
          "|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        if name == "pytorch":
            md.append(f"| pytorch | – | {r['seconds_per_spectrum']:.3f} s | 1 | 0 | 100 % | {r['padding_max_abs_diff']:.1e} |")
        else:
            md.append(f"| {name} | {r['size_mb']} MB | {r['seconds_per_spectrum']:.3f} s | {r['cosine_to_pytorch_mean']:.6f} / "
                      f"{r['cosine_to_pytorch_min']:.6f} | {r['max_abs_diff']:.2e} | {100 * r['same_nearest_neighbour']:.1f} % | "
                      f"{r['padding_max_abs_diff']:.1e} |")
    if errors:
        md += ["", "**Failed variants**", ""] + [f"- {k}: `{v}`" for k, v in errors.items()]
    md += ["", "## Masked-peak heads after the fine-tuning (PyTorch, mode i7)", ""]
    if "quality" in heads:
        md += ["| Ion mode | Peaks | Mean bits | Median bits | True leaf is top-1 |", "|---|---|---|---|---|"]
        for pol, q in heads["quality"].items():
            md.append(f"| {pol} | {q['peaks']} | {q['mean_bits']:.2f} | {q['median_bits']:.2f} | {100 * q['top1_leaf']:.1f} % |")
        md += ["", f"Noise detection AUC (added vs. original peaks): {heads['noise_auc_exact']:.3f}. Unsupervised model for "
               "comparison: 2.49 / 3.74 mean bits (positive / negative), AUC 0.944. Blind guessing: 14.29 bits."]
    else:
        md.append(f"Not computable: {heads.get('error')}")
    md.append("")
    (a.report_out / f"verification_{a.kind}.md").write_text("\n".join(md), encoding="utf-8")
    (a.report_out / f"verification_{a.kind}.json").write_text(json.dumps(
        {"results": results, "errors": errors, "heads": heads, "kind": a.kind, "family": family,
         "max_peaks": max_peaks, "embedding_dim": wrapper.embedding_dim,
         "checkpoint": {"revision": a.revision, "sha256": sha256(a.ckpt)}}, indent=2, default=float), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

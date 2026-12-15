"""Run 12: UltraMS embeddings (one vector per spectrum) of the scored library spectra of runs 7 (GNPS) and 8 (MassBank).

Reads the peaks stored by those runs (positive mode, m/z < 1000, the 200 strongest peaks) and their precursor m/z,
prepares them as the ultrams package does (m/z > 0, intensity / max clipped to [0, 1], the input_max_peaks strongest
peaks, sorted by m/z) and runs the ONNX embedding models of onnx/export_ultrams_embed.py. numpy + onnxruntime only.
Writes one .npz per model (spectrum ids, unit-length embeddings as float16) into --out.

    python scripts/embed_library.py --runs results/run8 results/run7 \
        --model search=models/peakperplexity-ultrams-search-int8.onnx --shard 0 --num-shards 20 --out shard/0
"""
from __future__ import annotations

import argparse
import csv
import gzip
import os
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

MAX_PEAKS = {"mona": 100, "search": 150, "unsupervised": 150}


def prepare(mz, intensity, max_peaks: int):
    """Exact copy of ultrams.inference._prepare_spectrum (ultrams 0.3.2), without the error checks."""
    mz_array = np.asarray(mz, dtype=np.float32)
    intensity_array = np.asarray(intensity, dtype=np.float32)
    valid = mz_array > 0
    mz_array, intensity_array = mz_array[valid], intensity_array[valid]
    if len(mz_array) < 3:
        return None
    maximum = intensity_array.max()
    if maximum > 0:
        intensity_array = intensity_array / maximum
    intensity_array = np.clip(intensity_array, 0, 1)
    if len(mz_array) > max_peaks:
        selected = np.sort(np.argsort(intensity_array)[-max_peaks:])
        mz_array, intensity_array = mz_array[selected], intensity_array[selected]
    order = np.argsort(mz_array)
    return np.stack((mz_array[order], intensity_array[order]), axis=-1).astype(np.float32)


def read_library(run: Path):
    prec = {}
    with open(run / "scores.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["condition"] == "library":
                prec[r["sid"]] = float(r["precursor_mz"])
    peaks = defaultdict(lambda: ([], []))
    with gzip.open(run / "peaks.csv.gz", "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["condition"] == "library":
                p = peaks[r["sid"]]
                p[0].append(float(r["mz"]))
                p[1].append(float(r["rel_intensity"]))
    return {sid: (prec[sid], np.array(m), np.array(i)) for sid, (m, i) in peaks.items() if sid in prec}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, nargs="+", default=[Path("results/run8"), Path("results/run7")])
    ap.add_argument("--model", action="append", required=True, help="kind=path.onnx (kind: mona, search, unsupervised)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--out", type=Path, default=Path("shard"))
    a = ap.parse_args()
    import onnxruntime as ort
    a.out.mkdir(parents=True, exist_ok=True)

    spectra = {}
    for run in a.runs:
        spectra.update(read_library(run))
    # balance the shards: sort by peak count, deal out round robin
    sids = sorted(spectra, key=lambda s: (len(spectra[s][1]), s))
    mine = sids[a.shard::a.num_shards]
    print(f"[plan] shard {a.shard}/{a.num_shards}: {len(mine)} of {len(sids)} spectra", flush=True)

    for spec in a.model:
        kind, path = spec.split("=", 1)
        so = ort.SessionOptions()
        so.intra_op_num_threads = os.cpu_count() or 2
        so.add_session_config_entry("session.disable_quant_qdq", "1")
        sess = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
        prepared = [(sid, prepare(spectra[sid][1], spectra[sid][2], MAX_PEAKS[kind])) for sid in mine]
        prepared = [(sid, p) for sid, p in prepared if p is not None]
        prepared.sort(key=lambda t: len(t[1]))   # similar lengths in one batch: little padding
        out_ids, out_emb, t0 = [], [], time.time()
        for k in range(0, len(prepared), a.batch):
            chunk = prepared[k:k + a.batch]
            length = max(len(p) for _, p in chunk)
            peaks = np.zeros((len(chunk), length, 2), np.float32)
            mask = np.zeros((len(chunk), length), np.int64)
            for i, (_, p) in enumerate(chunk):
                peaks[i, :len(p)] = p
                mask[i, :len(p)] = 1
            prec = np.array([spectra[sid][0] for sid, _ in chunk], np.float32)
            e = sess.run(None, {"peaks": peaks, "attention_mask": mask, "precursor_mz": prec})[0]
            e = e / np.linalg.norm(e, axis=1, keepdims=True)
            out_ids += [sid for sid, _ in chunk]
            out_emb.append(e.astype(np.float16))
            if (k // a.batch) % 50 == 0:
                print(f"[{kind}] {k + len(chunk)}/{len(prepared)} ({time.time() - t0:.0f}s)", flush=True)
        dt = time.time() - t0
        np.savez_compressed(a.out / f"{kind}.npz", sid=np.array(out_ids), emb=np.concatenate(out_emb),
                            seconds=np.array([dt]))
        print(f"[{kind}] {len(out_ids)} spectra, {dt:.0f}s ({dt / max(len(out_ids), 1):.3f} s per spectrum)", flush=True)


if __name__ == "__main__":
    main()

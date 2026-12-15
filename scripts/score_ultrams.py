"""Run 11: per-peak UltraMS bits for a job list (ultrams_jobs.py), with the quantized ONNX model.

Uses the INT8 model that PeakPerplexity.Net would use (onnx/export_ultrams.py), mode i7 (each pass hides about 1/7
of the peaks). Output in the format of score_spectra.py, so that summarize.py works on it:
  peaks.csv   one row per peak; bits/bits_tol = UltraMS bits; rank = rank of the true 10-Da interval (0 = top);
              extra columns top1 (true leaf is the teacher-forced top-1) and base_peak
  scores.csv  one row per spectrum; bits_per_peak etc. over the scored peaks with m/z >= 50; top1 = share of peaks
              whose leaf is the top-1, top10 = share whose 10-Da interval is the top-1 (not the same meaning as for
              DreaMS, where top-10 counts bins of 0.05 Da)
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import time
from pathlib import Path

import numpy as np

import pp_data as pp
import ultrams_ref as ur

LOW_MASS = ur.LOW_MASS


def read_jobs(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


def cost(job) -> int:
    n = len(job["mz"])
    return sum(len(m) for m, _ in ur.windows(np.asarray(job["mz"]), np.asarray(job["intensity"]))) if n > ur.MAX_PEAKS else n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, type=Path)
    ap.add_argument("--jobs", required=True, type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--mode", default=ur.DEFAULT_MODE)
    ap.add_argument("--out", type=Path, default=Path("shard"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    jobs = list(read_jobs(a.jobs))
    costs = [cost(j) for j in jobs]
    load = [0] * a.num_shards
    owner = [0] * len(jobs)
    for i in sorted(range(len(jobs)), key=lambda k: (-costs[k], k)):
        s_ = min(range(a.num_shards), key=lambda k: (load[k], k))
        owner[i] = s_
        load[s_] += costs[i]
    mine = [jobs[i] for i in range(len(jobs)) if owner[i] == a.shard]
    print(f"[plan] shard {a.shard}/{a.num_shards}: {len(mine)} jobs, {load[a.shard]} peak slots "
          f"(min {min(load)}, max {max(load)})", flush=True)

    t0 = time.time()
    run = ur.onnx_runner(ur.onnx_session(a.model, os.cpu_count() or 2))
    print(f"[model] {a.model.name} loaded in {time.time() - t0:.1f}s", flush=True)

    srows, n_peaks, t_model = [], 0, 0.0
    t1 = time.time()
    with open(a.out / "peaks.csv", "w", newline="", encoding="utf-8") as pf:
        pw = csv.writer(pf)
        pw.writerow(["dataset", "condition", "sid", "base", "group", "mz", "rel_intensity", "scored", "window", "bits",
                     "bits_tol", "rank", "injected", "low_mass", "label", "top1", "base_peak", "run"])
        for i, job in enumerate(mine, 1):
            mz = np.asarray(job["mz"], dtype=np.float64)
            inten = np.asarray(job["intensity"], dtype=np.float64)
            order = np.argsort(mz, kind="stable")
            if np.any(order != np.arange(mz.size)):
                mz, inten = mz[order], inten[order]
                if job["labels"]:
                    job["labels"] = [job["labels"][k] for k in order]
            try:
                tm = time.time()
                r = ur.score_spectrum(run, mz, inten, float(job["precursor_mz"]), a.mode, job["sid"])
                t_model += time.time() - tm
            except Exception as exc:
                print(f"[error] {job['sid']}: {exc!r}", flush=True)
                continue
            rel = ur.normalise(inten)
            injected = np.zeros(mz.size, dtype=bool)
            if job["injected_mz"]:
                injected = np.min(np.abs(mz[:, None] - np.asarray(job["injected_mz"])[None, :]), axis=1) < 1e-6
            scored = np.isfinite(r["bits_tol"])
            hi = scored & (mz >= LOW_MASS)
            low = scored & (mz < LOW_MASS)
            top = np.sort(r["bits_tol"][hi])[::-1]
            base_idx = int(np.argmax(inten))
            srows.append({
                "dataset": job["dataset"], "condition": job["condition"], "sid": job["sid"], "base": job["base"],
                "group": job["group"], "name": job["name"], "instrument_type": job["instrument_type"],
                "instrument_class": job["instrument_class"], "precursor_mz": round(float(job["precursor_mz"]), 4),
                "n_peaks_model": int(mz.size), "n_windows": r["n_windows"], "n_scored": int(scored.sum()),
                "n_scored_hi": int(hi.sum()),
                "bits_per_peak": float(top.mean()) if top.size else float("nan"),
                "bits_per_peak_exact": float(r["bits"][hi].mean()) if hi.any() else float("nan"),
                "bits_per_peak_all": float(r["bits_tol"][scored].mean()) if scored.any() else float("nan"),
                "max_bits": float(top[0]) if top.size else float("nan"),
                "top3_bits": float(top[:3].mean()) if top.size else float("nan"),
                "low_mass_share": float(low.sum() / max(scored.sum(), 1)),
                "low_mass_bits": float(r["bits_tol"][low].mean()) if low.any() else float("nan"),
                "top1": float(r["top1"][hi].mean()) if hi.any() else float("nan"),
                "top10": float((r["rank0"][hi] == 0).mean()) if hi.any() else float("nan"),
                "above_precursor": int(mz.max() > float(job["precursor_mz"]) + 1.0),
                "spectral_entropy": pp.spectral_entropy(inten),
                "run": job.get("run", ""),
            })
            labels = job["labels"] or [""] * mz.size
            for j in range(mz.size):
                pw.writerow([job["dataset"], job["condition"], job["sid"], job["base"], job["group"],
                             round(float(mz[j]), 5), round(float(rel[j]), 5), int(scored[j]), int(r["window"][j]),
                             round(float(r["bits"][j]), 3) if scored[j] else "",
                             round(float(r["bits_tol"][j]), 3) if scored[j] else "",
                             int(r["rank0"][j]), int(injected[j]), int(mz[j] < LOW_MASS), labels[j],
                             int(r["top1"][j]), int(j == base_idx), job.get("run", "")])
                n_peaks += 1
            if i % 50 == 0 or i == len(mine):
                el = time.time() - t1
                print(f"[score] {i}/{len(mine)} ({el:.0f}s, {el / i:.2f}s/spectrum)", flush=True)

    with open(a.out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(srows[0].keys()))
        w.writeheader()
        w.writerows(srows)
    (a.out / "timing.txt").write_text(f"{t_model / max(len(srows), 1):.3f}\n", encoding="utf-8")
    (a.out / "timing_modes.json").write_text(json.dumps({"spectra": len(srows), "seconds": {a.mode: t_model}}, indent=1),
                                             encoding="utf-8")
    print(f"[done] {len(srows)} spectra, {n_peaks} peaks, {t_model:.0f}s in the model", flush=True)


if __name__ == "__main__":
    main()

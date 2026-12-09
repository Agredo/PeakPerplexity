"""Stage 1, run 2: per-peak surprisal ("bits") of MS/MS spectra with the DreaMS masked-peak head.

For every scorable peak its m/z is hidden (as in DreaMS pre-training), the model predicts a
distribution over the 20,000 m/z bins (0.05 Da), and we record
  bits      = -log2 p(true bin)                 (exact)
  bits_tol  = -log2 sum p(true bin +- 2 bins)   (tolerant, +- 0.1 Da; main score since run 2)

Changes against run 1:
  * every peak is scored: spectra with more than 60 peaks are split into windows
    (the 30 strongest peaks as shared context + 30 further peaks per window),
  * peaks below m/z 50 are flagged and kept out of the main score,
  * new corruption "noise_weak" (added peaks at 0.5-3 % of the base peak),
  * MC-30 and temperature scaling dropped (no relevant effect in run 1),
  * deterministic job list, split into shards so several runners can work in parallel.

Since run 3 the spectra come from a job file built by prepare_jobs.py (synthetic benchmark on MassBank and
GNPS, MassBank replicate groups with per-peak labels). Writes scores.csv (one row per spectrum) and peaks.csv
(one row per peak, scored or not) into --out.

Since run 6, --mask-modes scores every spectrum several times: mode "1" hides one peak per pass (the reference);
the first mode given fills scores.csv and the bits/bits_tol columns; mode "iG" hides several peaks per pass, split into G groups
by m/z order (every G-th peak, so neighbouring peaks such as isotopes are never hidden together); mode "rG" uses
G random groups. G passes per window instead of one per peak: faster, but each prediction sees fewer peaks.
Extra columns bits_<mode>, bits_tol_<mode> in peaks.csv; seconds per mode in timing_modes.json.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
import time
import zlib
from pathlib import Path

import numpy as np
import torch

import dreams.utils.data as du
import dreams.utils.dformats as dformats
import dreams.utils.spectra as su
from dreams.models.dreams.dreams import DreaMS as DreaMSModel

import pp_data as pp

LOW_MASS = 50.0
TOL_BINS = 2  # +- 0.1 Da at 0.05 Da per bin


# --------------------------------------------------------------------------- model

def load_model(ckpt: Path) -> DreaMSModel:
    model = DreaMSModel.load_from_checkpoint(ckpt, map_location="cpu")
    model.eval()
    if getattr(model, "ff_out", None) is None:
        raise RuntimeError("Checkpoint has no masked-peak head (ff_out). Use ssl_model.ckpt.")
    return model


class Scorer:
    def __init__(self, model: DreaMSModel, max_peaks: int = 60, context: int = 30):
        self.model = model
        self.mask_val = float(model.mask_val)
        self.bin = float(model.hot_mz_bin_size)
        self.max_mz = float(model.dformat.max_mz)
        self.n_classes = su.num_hot_classes(max_val=self.max_mz, bin_size=self.bin)
        self.max_peaks = max_peaks
        self.context = context
        self.pre = du.SpectrumPreprocessor(dformat=dformats.DataFormatA(), n_highest_peaks=max_peaks, prec_intens=1.1)

    def windows(self, spec: pp.Spectrum) -> list[tuple[np.ndarray, np.ndarray]]:
        """(peak indices in the window, indices to score in this window); all indices refer to spec.mz."""
        n = spec.n_peaks
        if n <= self.max_peaks:
            idx = np.arange(n)
            return [(idx, idx)]
        order = np.argsort(-spec.intensity, kind="stable")
        ctx, rest = order[: self.context], order[self.context:]
        step = self.max_peaks - self.context
        out = []
        for w, start in enumerate(range(0, rest.size, step)):
            chunk = rest[start:start + step]
            members = np.sort(np.concatenate([ctx, chunk]))
            to_score = np.sort(np.concatenate([ctx, chunk])) if w == 0 else np.sort(chunk)
            out.append((members, to_score))
        return out

    @staticmethod
    def mask_groups(cand: list[int], mz: np.ndarray, mode: str, seed_text: str) -> list[list[int]]:
        """Which candidate peaks are hidden together in one pass."""
        if mode == "1" or len(cand) <= 1:
            return [[i] for i in cand]
        g = int(mode[1:])
        if mode[0] == "i":
            order = sorted(cand, key=lambda i: (mz[i], i))
        elif mode[0] == "r":
            rng = np.random.default_rng(zlib.crc32(seed_text.encode()))
            order = [cand[j] for j in rng.permutation(len(cand))]
        else:
            raise ValueError(f"unknown mask mode {mode!r}")
        return [grp for grp in (order[k::g] for k in range(g)) if grp]

    @torch.inference_mode()
    def score(self, spec: pp.Spectrum, mode: str = "1") -> dict:
        n = spec.n_peaks
        base_int = spec.intensity.max()
        bits = np.full(n, np.nan)
        bits_tol = np.full(n, np.nan)
        rank = np.full(n, -1, dtype=np.int64)
        window_of = np.full(n, -1, dtype=np.int64)
        for w, (members, to_score) in enumerate(self.windows(spec)):
            peaks = np.stack([spec.mz[members], spec.intensity[members]], axis=1).astype(np.float64)
            x = self.pre(peaks, prec_mz=spec.precursor_mz, high_form=True)  # (L, 2); row 0 = precursor, rows 1.. = members
            rel = x[1:1 + members.size, 1]
            pos_of = {int(m): 1 + j for j, m in enumerate(members)}
            # same eligibility as DreaMS pre-training: not the precursor, not the base peak (rel. intensity 1.0)
            cand = [int(i) for i in to_score if rel[pos_of[int(i)] - 1] < 1.0]
            if not cand:
                continue
            groups = self.mask_groups(cand, spec.mz, mode, f"{spec.sid}/{w}")
            cand = [i for grp in groups for i in grp]
            pos = np.array([pos_of[i] for i in cand])
            row = np.repeat(np.arange(len(groups)), [len(grp) for grp in groups])
            batch = np.repeat(x[None], len(groups), axis=0)
            batch[row, pos, 0] = self.mask_val
            emb = self.model(torch.from_numpy(batch).to(dtype=self.model.dtype))
            logits = self.model.ff_out(emb[torch.from_numpy(row), torch.from_numpy(pos)]).to(torch.float64)
            logp = torch.log_softmax(logits, dim=1)
            cls = su.to_classes(torch.from_numpy(x[pos, 0].astype(np.float32)).unsqueeze(-1),
                                max_val=self.max_mz, bin_size=self.bin).squeeze(-1)
            true_lp = logp.gather(1, cls[:, None]).squeeze(1)
            lo = (cls - TOL_BINS).clamp(min=0)
            offsets = torch.arange(2 * TOL_BINS + 1)
            idx = (lo[:, None] + offsets[None, :]).clamp(max=self.n_classes - 1)
            tol_lp = torch.logsumexp(logp.gather(1, idx), dim=1)  # duplicates at the edges are negligible
            r = (logp > true_lp[:, None]).sum(1)
            ci = np.array(cand)
            bits[ci] = (-true_lp / math.log(2)).numpy()
            bits_tol[ci] = (-tol_lp / math.log(2)).numpy()
            rank[ci] = r.numpy()
            window_of[ci] = w
        injected = np.zeros(n, dtype=bool)
        if spec.injected_mz.size:
            injected = np.min(np.abs(spec.mz[:, None] - spec.injected_mz[None, :]), axis=1) < 1e-6
        return {
            "rel": spec.intensity / base_int,
            "bits": bits,
            "bits_tol": bits_tol,
            "rank": rank,
            "window": window_of,
            "injected": injected,
            "n_windows": len(self.windows(spec)),
        }


# --------------------------------------------------------------------------- jobs (built by prepare_jobs.py)

def read_jobs(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            j = json.loads(line)
            spec = pp.Spectrum(sid=j["sid"], name=j["name"], precursor_mz=float(j["precursor_mz"]),
                               mz=np.asarray(j["mz"], dtype=np.float64), intensity=np.asarray(j["intensity"], dtype=np.float64),
                               source=j["dataset"], meta={}, injected_mz=np.asarray(j["injected_mz"], dtype=np.float64))
            yield j, spec


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, type=Path)
    ap.add_argument("--jobs", required=True, type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--out", type=Path, default=Path("shard"))
    ap.add_argument("--mask-modes", default="1",
                    help="comma-separated: 1 (one hidden peak per pass), iG (G interleaved groups), rG (G random "
                         "groups). The first mode fills scores.csv and the bits columns (since run 7 it may be i3).")
    a = ap.parse_args()
    modes = [m.strip() for m in a.mask_modes.split(",") if m.strip()]
    primary, extra = modes[0], modes[1:]
    mode_time = {m: 0.0 for m in modes}
    a.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)

    t0 = time.time()
    model = load_model(a.ckpt)
    scorer = Scorer(model)
    print(f"[model] loaded in {time.time() - t0:.1f}s", flush=True)

    # balance the shards by model windows (longest jobs first, always to the least loaded shard)
    jobs = list(read_jobs(a.jobs))
    cost = [len(scorer.windows(spec)) for _, spec in jobs]
    load = [0] * a.num_shards
    owner = [0] * len(jobs)
    for i in sorted(range(len(jobs)), key=lambda k: (-cost[k], k)):
        s_ = min(range(a.num_shards), key=lambda k: (load[k], k))
        owner[i] = s_
        load[s_] += cost[i]
    mine = [jobs[i] for i in range(len(jobs)) if owner[i] == a.shard]
    print(f"[plan] shard {a.shard}/{a.num_shards} takes {len(mine)} jobs, {load[a.shard]} windows "
          f"(min {min(load)}, max {max(load)})", flush=True)

    srows, prow_count = [], 0
    t1 = time.time()
    with open(a.out / "peaks.csv", "w", newline="", encoding="utf-8") as pf:
        pw = csv.writer(pf)
        pw.writerow(["dataset", "condition", "sid", "base", "group", "mz", "rel_intensity", "scored", "window", "bits",
                     "bits_tol", "rank", "injected", "low_mass", "label"]
                    + [c for m in extra for c in (f"bits_{m}", f"bits_tol_{m}")])
        for i, (job, spec) in enumerate(mine, 1):
            try:
                tm = time.time()
                r = scorer.score(spec, primary)
                mode_time[primary] += time.time() - tm
                rx = {}
                for m in extra:
                    tm = time.time()
                    rx[m] = scorer.score(spec, m)
                    mode_time[m] += time.time() - tm
            except Exception as exc:
                print(f"[error] {spec.sid}: {exc!r}", flush=True)
                continue
            scored = np.isfinite(r["bits_tol"])
            hi = scored & (spec.mz >= LOW_MASS)
            low = scored & (spec.mz < LOW_MASS)
            top = np.sort(r["bits_tol"][hi])[::-1]
            srows.append({
                "dataset": job["dataset"],
                "condition": job["condition"],
                "sid": spec.sid,
                "base": job["base"],
                "group": job["group"],
                "name": spec.name,
                "instrument_type": job["instrument_type"],
                "instrument_class": job["instrument_class"],
                "precursor_mz": round(spec.precursor_mz, 4),
                "n_peaks_model": spec.n_peaks,
                "n_windows": r["n_windows"],
                "n_scored": int(scored.sum()),
                "n_scored_hi": int(hi.sum()),
                "bits_per_peak": float(top.mean()) if top.size else float("nan"),
                "bits_per_peak_exact": float(r["bits"][hi].mean()) if hi.any() else float("nan"),
                "bits_per_peak_all": float(r["bits_tol"][scored].mean()) if scored.any() else float("nan"),
                "max_bits": float(top[0]) if top.size else float("nan"),
                "top3_bits": float(top[:3].mean()) if top.size else float("nan"),
                "low_mass_share": float(low.sum() / max(scored.sum(), 1)),
                "low_mass_bits": float(r["bits_tol"][low].mean()) if low.any() else float("nan"),
                "top1": float((r["rank"][hi] == 0).mean()) if hi.any() else float("nan"),
                "top10": float((r["rank"][hi] < 10).mean()) if hi.any() else float("nan"),
                "above_precursor": int(spec.mz.max() > spec.precursor_mz + 1.0),
                "spectral_entropy": pp.spectral_entropy(spec.intensity),
            })
            labels = job["labels"] or [""] * spec.n_peaks
            for j in range(spec.n_peaks):
                pw.writerow([job["dataset"], job["condition"], spec.sid, job["base"], job["group"],
                             round(float(spec.mz[j]), 5), round(float(r["rel"][j]), 5), int(scored[j]), int(r["window"][j]),
                             round(float(r["bits"][j]), 3) if scored[j] else "",
                             round(float(r["bits_tol"][j]), 3) if scored[j] else "",
                             int(r["rank"][j]), int(r["injected"][j]), int(spec.mz[j] < LOW_MASS), labels[j]]
                            + [v for m in extra for v in ((round(float(rx[m]["bits"][j]), 3), round(float(rx[m]["bits_tol"][j]), 3))
                                                          if scored[j] else ("", ""))])
                prow_count += 1
            if i % 50 == 0 or i == len(mine):
                el = time.time() - t1
                print(f"[score] {i}/{len(mine)} ({el:.0f}s, {el / i:.2f}s/spectrum)", flush=True)

    with open(a.out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(srows[0].keys()))
        w.writeheader()
        w.writerows(srows)
    (a.out / "timing.txt").write_text(f"{mode_time[primary] / max(len(mine), 1):.3f}\n", encoding="utf-8")
    (a.out / "timing_modes.json").write_text(json.dumps({"spectra": len(srows), "seconds": mode_time}, indent=1),
                                             encoding="utf-8")
    print(f"[done] {len(srows)} spectra, {prow_count} peaks", flush=True)


if __name__ == "__main__":
    main()

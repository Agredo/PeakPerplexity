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

Writes scores.csv (one row per spectrum) and peaks.csv (one row per peak, scored or not) into --out.
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import time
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
CORRUPTIONS = ["noise", "noise_weak", "chimeric", "wrong_precursor", "random_mz"]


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

    @torch.inference_mode()
    def score(self, spec: pp.Spectrum) -> dict:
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
            pos = np.array([pos_of[i] for i in cand])
            k = pos.size
            batch = np.repeat(x[None], k, axis=0)
            batch[np.arange(k), pos, 0] = self.mask_val
            emb = self.model(torch.from_numpy(batch).to(dtype=self.model.dtype))
            logits = self.model.ff_out(emb[torch.arange(k), torch.from_numpy(pos)]).to(torch.float64)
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


# --------------------------------------------------------------------------- job plan (identical in every shard)

def build_jobs(library: list[pp.Spectrum], examples: list[pp.Spectrum], n_spectra: int, seed: int):
    library = sorted(library, key=lambda s: s.sid)
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(library))
    chosen = [library[i] for i in order[:n_spectra]]
    others = [library[i] for i in order[n_spectra:]] or chosen
    jobs: list[tuple[str, pp.Spectrum, str]] = [("example", s, s.sid) for s in examples]
    for j, s in enumerate(chosen):
        r = np.random.default_rng([seed, j])
        jobs.append(("clean", s, s.sid))
        jobs.append(("noise", pp.add_noise_peaks(s, r), s.sid))
        jobs.append(("noise_weak", pp.add_weak_noise_peaks(s, r), s.sid))
        jobs.append(("chimeric", pp.make_chimeric(s, others[int(r.integers(len(others)))]), s.sid))
        wp = pp.wrong_precursor(s, others[:2000], r)
        if wp is not None:
            jobs.append(("wrong_precursor", wp, s.sid))
        jobs.append(("random_mz", pp.random_mz(s, r), s.sid))
    return jobs


def load_pool(paths: list[Path]) -> list[pp.Spectrum]:
    pool, seen = [], set()
    for path in paths:
        if not path.exists():
            print(f"[skip] {path} not found", flush=True)
            continue
        total = 0
        for spec in pp.read_spectra(path, path.stem):
            total += 1
            spec = pp.clean_and_check(spec)
            if spec is None or spec.sid in seen:
                continue
            seen.add(spec.sid)
            pool.append(spec)
        print(f"[data] {path.name}: {total} spectra read, {len(pool)} usable so far", flush=True)
    return pool


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, type=Path)
    ap.add_argument("--library", nargs="*", type=Path, default=[])
    ap.add_argument("--examples", nargs="*", type=Path, default=[])
    ap.add_argument("--n-spectra", type=int, default=500)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--out", type=Path, default=Path("shard"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)

    t0 = time.time()
    model = load_model(a.ckpt)
    scorer = Scorer(model)
    print(f"[model] loaded in {time.time() - t0:.1f}s", flush=True)

    library = load_pool(a.library)
    examples = load_pool(a.examples)
    jobs = build_jobs(library, examples, a.n_spectra, a.seed)
    mine = jobs[a.shard::a.num_shards]
    print(f"[plan] {len(jobs)} jobs in total, shard {a.shard}/{a.num_shards} takes {len(mine)}", flush=True)

    srows, prow_count = [], 0
    t1 = time.time()
    with open(a.out / "peaks.csv", "w", newline="", encoding="utf-8") as pf:
        pw = csv.writer(pf)
        pw.writerow(["condition", "sid", "base", "mz", "rel_intensity", "scored", "window", "bits", "bits_tol",
                     "rank", "injected", "low_mass"])
        for i, (cond, spec, base) in enumerate(mine, 1):
            try:
                r = scorer.score(spec)
            except Exception as exc:
                print(f"[error] {spec.sid}: {exc!r}", flush=True)
                continue
            scored = np.isfinite(r["bits_tol"])
            hi = scored & (spec.mz >= LOW_MASS)
            low = scored & (spec.mz < LOW_MASS)
            srows.append({
                "condition": cond,
                "sid": spec.sid,
                "base": base,
                "name": spec.name,
                "instrument_type": spec.meta.get("instrument_type", ""),
                "precursor_mz": round(spec.precursor_mz, 4),
                "n_peaks_model": spec.n_peaks,
                "n_windows": r["n_windows"],
                "n_scored": int(scored.sum()),
                "n_scored_hi": int(hi.sum()),
                "bits_per_peak": float(r["bits_tol"][hi].mean()) if hi.any() else float("nan"),
                "bits_per_peak_exact": float(r["bits"][hi].mean()) if hi.any() else float("nan"),
                "bits_per_peak_all": float(r["bits_tol"][scored].mean()) if scored.any() else float("nan"),
                "max_bits": float(r["bits_tol"][hi].max()) if hi.any() else float("nan"),
                "low_mass_share": float(low.sum() / max(scored.sum(), 1)),
                "low_mass_bits": float(r["bits_tol"][low].mean()) if low.any() else float("nan"),
                "top1": float((r["rank"][hi] == 0).mean()) if hi.any() else float("nan"),
                "top10": float((r["rank"][hi] < 10).mean()) if hi.any() else float("nan"),
                "above_precursor": int(spec.mz.max() > spec.precursor_mz + 1.0),
                "spectral_entropy": pp.spectral_entropy(spec.intensity),
            })
            for j in range(spec.n_peaks):
                pw.writerow([cond, spec.sid, base, round(float(spec.mz[j]), 4), round(float(r["rel"][j]), 5),
                             int(scored[j]), int(r["window"][j]),
                             round(float(r["bits"][j]), 3) if scored[j] else "",
                             round(float(r["bits_tol"][j]), 3) if scored[j] else "",
                             int(r["rank"][j]), int(r["injected"][j]), int(spec.mz[j] < LOW_MASS)])
                prow_count += 1
            if i % 50 == 0 or i == len(mine):
                el = time.time() - t1
                print(f"[score] {i}/{len(mine)} ({el:.0f}s, {el / i:.2f}s/spectrum)", flush=True)

    with open(a.out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(srows[0].keys()))
        w.writeheader()
        w.writerows(srows)
    (a.out / "timing.txt").write_text(f"{(time.time() - t1) / max(len(mine), 1):.3f}\n", encoding="utf-8")
    print(f"[done] {len(srows)} spectra, {prow_count} peaks", flush=True)


if __name__ == "__main__":
    main()

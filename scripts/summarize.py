"""Merge the shard outputs of score_spectra.py, calibrate per instrument class, evaluate, write summary.md.

numpy only, no model. Since run 3:
  * results per data set (MassBank, GNPS),
  * scores calibrated per (data set, instrument class): robust z-score against the clean spectra of that class,
  * a top-3 score (mean of the three most surprising peaks),
  * real ground truth from MassBank replicate groups: are peaks that appear in only one replicate ("singletons")
    more surprising than peaks that appear in most replicates, also at the same intensity?
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

import pp_data as pp

LABELS = {
    "clean": "Clean",
    "example": "DreaMS examples",
    "noise": "+ noise peaks",
    "noise_weak": "+ weak noise peaks (0.5-3 %)",
    "chimeric": "Chimeric (2 molecules)",
    "wrong_precursor": "Wrong precursor m/z",
    "random_mz": "Random m/z (extreme)",
}
CORRUPTIONS = ["noise", "noise_weak", "chimeric", "wrong_precursor", "random_mz"]
SCORES = ["bits_per_peak", "top3_bits", "max_bits"]
AUC_COLS = [
    ("bits_per_peak", "Mean"), ("bits_per_peak_cal", "Mean, calibrated"),
    ("top3_bits", "Top-3"), ("top3_bits_cal", "Top-3, calibrated"),
    ("max_bits", "Max"), ("max_bits_cal", "Max, calibrated"),
    ("spectral_entropy", "Spectral entropy"), ("n_peaks_model", "Number of peaks"),
]
INT_BINS = [(0, 0.001), (0.001, 0.01), (0.01, 0.05), (0.05, 0.2), (0.2, 1.01)]


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def fmt(v, d=2):
    return "–" if v is None or not np.isfinite(v) else f"{v:.{d}f}"


# --------------------------------------------------------------------------- merge + calibration

def merge(shards: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    scores, timings = [], []
    with open(out / "peaks.csv", "w", newline="", encoding="utf-8") as pf:
        header_done = False
        for d in sorted(p for p in shards.iterdir() if p.is_dir()):
            if not (d / "scores.csv").exists():
                print(f"[warn] {d} has no scores.csv")
                continue
            with open(d / "scores.csv", encoding="utf-8") as fh:
                scores += list(csv.DictReader(fh))
            with open(d / "peaks.csv", encoding="utf-8") as fh:
                lines = fh.readlines()
            pf.writelines(lines if not header_done else lines[1:])
            header_done = True
            if (d / "timing.txt").exists():
                timings.append(float((d / "timing.txt").read_text().strip()))
    return scores, timings


def calibrate(scores: list[dict], min_n: int = 20):
    """Robust z-score per (data set, instrument class) against the clean spectra of that class."""
    ref = defaultdict(lambda: defaultdict(list))
    for s in scores:
        if s["condition"] == "clean":
            for k in SCORES:
                v = fnum(s[k])
                if np.isfinite(v):
                    ref[(s["dataset"], s["instrument_class"])][k].append(v)
                    ref[(s["dataset"], "*")][k].append(v)
    stats = {}
    for key, d in ref.items():
        for k, v in d.items():
            v = np.asarray(v)
            mad = 1.4826 * np.median(np.abs(v - np.median(v))) or 1.0
            stats[(key, k)] = (float(np.median(v)), float(mad), v.size)
    for s in scores:
        for k in SCORES:
            key = (s["dataset"], s["instrument_class"])
            st = stats.get((key, k))
            if st is None or st[2] < min_n:
                st = stats.get(((s["dataset"], "*"), k))
            v = fnum(s[k])
            s[f"{k}_cal"] = (v - st[0]) / st[1] if st and np.isfinite(v) else float("nan")
    return stats


# --------------------------------------------------------------------------- small logistic regression (grouped CV)

def logistic_fit(X, y, ridge=1e-3, iters=50):
    Xb = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(Xb.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(Xb @ w, -30, 30)))
        g = Xb.T @ (p - y) + ridge * w
        H = (Xb * (p * (1 - p))[:, None]).T @ Xb + ridge * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def grouped_cv_auc(X, y, groups, k=5, seed=0):
    uniq = np.unique(groups)
    rng = np.random.default_rng(seed)
    fold_of = dict(zip(uniq, rng.permutation(len(uniq)) % k))
    folds = np.array([fold_of[g] for g in groups])
    pred = np.zeros(len(y))
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xs = (X - mu) / sd
    for f in range(k):
        tr, te = folds != f, folds == f
        w = logistic_fit(Xs[tr], y[tr])
        pred[te] = np.column_stack([np.ones(te.sum()), Xs[te]]) @ w
    return pp.roc_auc(pred[y == 0], pred[y == 1])


def peak_level_by_dataset(path: Path) -> dict:
    """Added vs. original peaks (m/z >= 50) per data set and corruption: pooled AUC (exact, tolerant) and the
    median AUC within single spectra (exact)."""
    acc = defaultdict(lambda: defaultdict(list))
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["condition"] not in ("noise", "noise_weak", "chimeric") or r["scored"] != "1" or float(r["mz"]) < 50:
                continue
            acc[(r["dataset"], r["condition"])][r["sid"]].append((float(r["bits"]), float(r["bits_tol"]), r["injected"] == "1"))
    out = defaultdict(dict)
    for (ds, cond), per in acc.items():
        o_e, i_e, o_t, i_t, within = [], [], [], [], []
        for rows in per.values():
            arr = np.array(rows)
            inj = arr[:, 2] == 1
            o_e.append(arr[~inj, 0]); i_e.append(arr[inj, 0]); o_t.append(arr[~inj, 1]); i_t.append(arr[inj, 1])
            if inj.sum() >= 3 and (~inj).sum() >= 5:
                within.append(pp.roc_auc(arr[~inj, 0], arr[inj, 0]))
        o_e, i_e, o_t, i_t = map(np.concatenate, (o_e, i_e, o_t, i_t))
        out[ds][cond] = {"exact": pp.roc_auc(o_e, i_e), "tol": pp.roc_auc(o_t, i_t),
                         "within": float(np.median(within)) if within else float("nan")}
    return out


REPLICATE_TEXT = {
    "MassBank replicates": "same compound, adduct, instrument type, collision energy and contributor; since run 4 the "
                           "replicates must also resemble each other, cosine ≥ 0.7",
    "GNPS replicates": "same compound (InChIKey from InChI/SMILES), adduct, instrument, principal investigator and "
                       "precursor m/z; GNPS records no collision energy, so the replicates must resemble each other "
                       "(cosine ≥ 0.7)",
}


def replicate_report(ds: str, rep: dict, inst: dict) -> tuple[list[str], dict]:
    bt, b, rel, y = (np.asarray(rep[k], dtype=float) for k in ("bits", "bits_exact", "rel", "y"))
    y = y.astype(int)
    groups = np.asarray(rep["group"])
    sids = np.asarray(rep["sid"])
    n_groups = len(set(groups))
    auc_bits = pp.roc_auc(b[y == 0], b[y == 1])
    auc_int = pp.roc_auc(-np.log10(np.maximum(rel[y == 0], 1e-6)), -np.log10(np.maximum(rel[y == 1], 1e-6)))
    X_int = np.log10(np.maximum(rel, 1e-6))[:, None]
    X_both = np.column_stack([X_int[:, 0], b])
    cv_int = grouped_cv_auc(X_int, y, groups)
    cv_both = grouped_cv_auc(X_both, y, groups)
    within = []
    for sid in np.unique(sids):
        m = sids == sid
        if (y[m] == 1).sum() >= 3 and (y[m] == 0).sum() >= 3:
            within.append(pp.roc_auc(b[m & (y == 0)], b[m & (y == 1)]))
    md = [f"## Real ground truth: {ds}", "",
          f"- {n_groups} groups of technical replicates ({REPLICATE_TEXT.get(ds, 'see prepare.log')}), "
          f"{len(set(sids))} spectra; peaks with m/z ≥ 50.",
          f"- **Singleton** = peak found in no other replicate ({(y == 1).sum()} peaks); **real** = found in at "
          f"least half of the other replicates ({(y == 0).sum()} peaks). Peaks in between are left out.",
          "- Tolerance: 0.01 Da + 10 ppm (high resolution), 0.3 Da (low resolution).", "",
          "| Score | ROC-AUC singleton vs. real |", "|---|---|",
          f"| PeakPerplexity bits (exact, primary) | {fmt(auc_bits)} |",
          f"| PeakPerplexity bits (tolerant) | {fmt(pp.roc_auc(bt[y == 0], bt[y == 1]))} |",
          f"| Intensity alone (weaker = more suspicious) | {fmt(auc_int)} |",
          f"| Logistic model: intensity only (5-fold CV by group) | {fmt(cv_int)} |",
          f"| Logistic model: intensity + bits (5-fold CV by group) | {fmt(cv_both)} |",
          f"| Bits within a single spectrum (median over {len(within)} spectra) | "
          f"{fmt(float(np.median(within)) if within else float('nan'))} |",
          "", "**At the same intensity** (is the score more than an intensity detector?) – exact bits", "",
          "| Rel. intensity | Real peaks | Singletons | Bits real | Bits singleton | ROC-AUC (bits) |",
          "|---|---|---|---|---|---|"]
    strata = {}
    for lo, hi in INT_BINS:
        m = (rel >= lo) & (rel < hi)
        a0, a1 = b[m & (y == 0)], b[m & (y == 1)]
        strata[f"{lo}-{hi}"] = {"n_real": int(a0.size), "n_single": int(a1.size),
                                "auc": pp.roc_auc(a0, a1) if a0.size and a1.size else None}
        md.append(f"| {lo:g}–{hi:g} | {a0.size} | {a1.size} | {fmt(a0.mean() if a0.size else float('nan'))} | "
                  f"{fmt(a1.mean() if a1.size else float('nan'))} | {fmt(strata[f'{lo}-{hi}']['auc'] or float('nan'))} |")
    by_inst = {}
    md += ["", "| Instrument class | Real peaks | Singletons | ROC-AUC (bits) |", "|---|---|---|---|"]
    ic = np.array([inst.get(s, "other") for s in sids])
    for c in sorted(set(ic)):
        m = ic == c
        if (y[m] == 1).sum() >= 20 and (y[m] == 0).sum() >= 20:
            by_inst[c] = pp.roc_auc(b[m & (y == 0)], b[m & (y == 1)])
            md.append(f"| {c} | {(y[m] == 0).sum()} | {(y[m] == 1).sum()} | {fmt(by_inst[c])} |")
    md.append("")
    met = {"groups": n_groups, "n_real": int((y == 0).sum()), "n_singleton": int((y == 1).sum()),
           "auc_bits": auc_bits, "auc_intensity": auc_int, "cv_intensity": cv_int,
           "cv_intensity_plus_bits": cv_both, "within_median": float(np.median(within)) if within else None,
           "strata": strata, "by_instrument": by_inst}
    return md, met


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default="PeakPerplexity run")
    a = ap.parse_args()
    scores, timings = merge(a.shards, a.out)
    calibrate(scores)
    with open(a.out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(scores[0].keys()))
        w.writeheader()
        w.writerows(scores)

    peak_level = peak_level_by_dataset(a.out / "peaks.csv")
    metrics: dict = {"datasets": {}, "seconds_per_spectrum": float(np.mean(timings)) if timings else None,
                     "n_scores": len(scores)}
    md = [f"# {a.title}", "",
          f"- Scored spectra: {len(scores)}; CPU time per spectrum: {fmt(np.mean(timings)) if timings else '–'} s",
          f"- Main score: tolerant bits (± 0.1 Da) over peaks with m/z ≥ 50; blind guessing = "
          f"{pp.UNIFORM_BITS - np.log2(5):.2f} bits. *Calibrated* = robust z-score against the clean spectra of the same "
          "data set and instrument class.", ""]

    order = ["MassBank", "GNPS", "GNPS gold", "GNPS curated"]
    present = {s["dataset"] for s in scores if s["condition"] not in ("replicate", "example", "library")}
    datasets = [d for d in order if d in present] + sorted(present - set(order))
    for ds in datasets:
        rows = [s for s in scores if s["dataset"] == ds]

        def col(cond, key):
            return np.array([fnum(s[key]) for s in rows if s["condition"] == cond], dtype=float)

        n_clean = col("clean", "bits_per_peak").size
        md += [f"## {ds}: synthetic benchmark ({n_clean} clean spectra, each also corrupted)", "",
               "| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |",
               "|---|---|---|---|---|---|---|"]
        for cond in ["clean", *CORRUPTIONS]:
            v = col(cond, "bits_per_peak")
            if v.size == 0:
                continue
            md.append(f"| {LABELS[cond]} | {v.size} | {fmt(np.nanmean(v))} | {fmt(np.nanmean(col(cond, 'top3_bits')))} | "
                      f"{fmt(np.nanmedian(col(cond, 'max_bits')))} | {fmt(100 * np.nanmean(col(cond, 'top10')), 0)} % | "
                      f"{fmt(100 * np.nanmean(col(cond, 'low_mass_share')), 0)} % |")
        md += ["", f"**{ds}: separation clean vs. corrupted (ROC-AUC)**", "",
               "| Corruption | " + " | ".join(l for _, l in AUC_COLS) + " |", "|---|" + "---|" * len(AUC_COLS)]
        auc = {}
        clean_rows = [s for s in rows if s["condition"] == "clean"]
        for cond in CORRUPTIONS:
            bad = [s for s in rows if s["condition"] == cond]
            if not bad:
                continue
            auc[cond] = {k: pp.roc_auc([fnum(s[k]) for s in clean_rows], [fnum(s[k]) for s in bad]) for k, _ in AUC_COLS}
            md.append(f"| {LABELS[cond]} | " + " | ".join(fmt(auc[cond][k]) for k, _ in AUC_COLS) + " |")

        pk = peak_level.get(ds, {})
        if pk:
            md += ["", f"**{ds}: peak level, added vs. original peaks (m/z ≥ 50)**", "",
                   "| Corruption | AUC exact bits | AUC tolerant bits | Median AUC within a spectrum (exact) |", "|---|---|---|---|"]
            for cond in ["noise", "noise_weak", "chimeric"]:
                if cond in pk:
                    v = pk[cond]
                    md.append(f"| {LABELS[cond]} | {fmt(v['exact'])} | {fmt(v['tol'])} | {fmt(v['within'])} |")
        n_peaks = col("clean", "n_peaks_model")
        md += ["", f"*Clean {ds} spectra: median {fmt(np.median(n_peaks), 0)} peaks, "
                   f"{fmt(100 * np.mean(col('clean', 'above_precursor')), 0)} % with a peak > 1 Da above the precursor.*"]

        groups = defaultdict(list)
        for s in clean_rows:
            groups[s["instrument_class"]].append(fnum(s["bits_per_peak"]))
        md += ["", f"**{ds}: clean spectra by instrument class**", "",
               "| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |", "|---|---|---|---|"]
        by_cls = {}
        for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            v = np.array(v)
            v = v[np.isfinite(v)]
            if v.size:
                by_cls[k] = {"n": int(v.size), "mean": float(v.mean()), "median": float(np.median(v))}
                md.append(f"| {k} | {v.size} | {fmt(v.mean())} | {fmt(np.median(v))} |")
        top = sorted([s for s in clean_rows if np.isfinite(fnum(s["bits_per_peak_cal"]))],
                     key=lambda s: -fnum(s["bits_per_peak_cal"]))[:10]
        md += ["", f"**{ds}: most surprising clean spectra after calibration**", "",
               "| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |",
               "|---|---|---|---|---|---|---|---|"]
        for s in top:
            md.append(f"| `{s['sid']}` | {s['name'][:45]} | {s['instrument_type'][:25]} | {s['precursor_mz']} | "
                      f"{s['n_peaks_model']} | {fmt(fnum(s['bits_per_peak']))} | {fmt(fnum(s['bits_per_peak_cal']))} | "
                      f"{fmt(fnum(s['max_bits']))} |")
        md.append("")
        metrics["datasets"][ds] = {"n_clean": n_clean, "auc": auc, "by_class": by_cls, "peak_level": pk}

    # ---------------------------------------------------------------- replicates (one section per data set)
    rep_by_ds = defaultdict(lambda: defaultdict(list))
    with open(a.out / "peaks.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["condition"] != "replicate" or r["scored"] != "1" or r["label"] not in ("real", "singleton"):
                continue
            if float(r["mz"]) < 50:
                continue
            rep = rep_by_ds[r["dataset"]]
            rep["bits"].append(float(r["bits_tol"]))
            rep["bits_exact"].append(float(r["bits"]))
            rep["rel"].append(float(r["rel_intensity"]))
            rep["y"].append(1 if r["label"] == "singleton" else 0)
            rep["group"].append(r["group"])
            rep["sid"].append(r["sid"])
    inst = {s["sid"]: s["instrument_class"] for s in scores if s["condition"] == "replicate"}
    rep_order = sorted(rep_by_ds, key=lambda d: (d != "MassBank replicates", d))
    for ds in rep_order:
        lines, met = replicate_report(ds, rep_by_ds[ds], inst)
        md += lines
        metrics.setdefault("replicates_by_dataset", {})[ds] = met
    if rep_order:
        metrics["replicates"] = metrics["replicates_by_dataset"][rep_order[0]]

    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    (a.out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

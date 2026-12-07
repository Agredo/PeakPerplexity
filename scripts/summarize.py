"""Merge the shard outputs of score_spectra.py and write summary.md / metrics.json (numpy only, no model)."""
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
SCORE_COLS = [
    ("bits_per_peak", "Bits/peak (tolerant, m/z ≥ 50)"),
    ("bits_per_peak_exact", "Bits/peak (exact bin)"),
    ("bits_per_peak_all", "Bits/peak (incl. m/z < 50)"),
    ("max_bits", "Max bits"),
    ("spectral_entropy", "Spectral entropy"),
    ("n_peaks_model", "Number of peaks"),
]


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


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
    with open(out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(scores[0].keys()))
        w.writeheader()
        w.writerows(scores)
    return scores, timings


def load_peaks(path: Path):
    by_sid = defaultdict(lambda: defaultdict(list))
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["scored"] != "1":
                continue
            s = by_sid[r["sid"]]
            s["condition"] = r["condition"]
            s["mz"].append(float(r["mz"]))
            s["rel"].append(float(r["rel_intensity"]))
            s["bits"].append(float(r["bits_tol"]))
            s["bits_exact"].append(float(r["bits"]))
            s["rank"].append(int(r["rank"]))
            s["inj"].append(r["injected"] == "1")
    return {k: {kk: (np.asarray(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()} for k, v in by_sid.items()}


def fmt(v, d=2):
    return "–" if v is None or not np.isfinite(v) else f"{v:.{d}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default="PeakPerplexity run")
    a = ap.parse_args()
    scores, timings = merge(a.shards, a.out)
    peaks = load_peaks(a.out / "peaks.csv")

    def col(cond, key):
        return np.array([fnum(s[key]) for s in scores if s["condition"] == cond], dtype=float)

    md = [f"# {a.title}", ""]
    n_clean = len(col("clean", "bits_per_peak"))
    md += [
        f"- Clean MassBank spectra: {n_clean}, each also as corrupted copies; {len(col('example', 'bits_per_peak'))} DreaMS examples",
        f"- Scored spectra in total: {len(scores)}; CPU time per spectrum: {fmt(np.mean(timings)) if timings else '–'} s",
        f"- Main score: mean tolerant bits per peak (± 0.1 Da) over peaks with m/z ≥ 50; uniform reference: "
        f"{pp.UNIFORM_BITS:.2f} bits (exact bin) / {pp.UNIFORM_BITS - np.log2(5):.2f} bits (± 2 bins)",
        "",
        "## Bits per peak by condition",
        "",
        "| Condition | n | Bits/peak (tolerant) | Bits/peak (exact) | Median max bits | Top-1 | Top-10 | Share of peaks < m/z 50 | Bits of peaks < m/z 50 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for cond in ["clean", "example", *CORRUPTIONS]:
        v = col(cond, "bits_per_peak")
        if v.size == 0:
            continue
        md.append(f"| {LABELS[cond]} | {v.size} | {fmt(np.nanmean(v))} | {fmt(np.nanmean(col(cond, 'bits_per_peak_exact')))} | "
                  f"{fmt(np.nanmedian(col(cond, 'max_bits')))} | {fmt(100 * np.nanmean(col(cond, 'top1')), 0)} % | "
                  f"{fmt(100 * np.nanmean(col(cond, 'top10')), 0)} % | {fmt(100 * np.nanmean(col(cond, 'low_mass_share')), 0)} % | "
                  f"{fmt(np.nanmean(col(cond, 'low_mass_bits')))} |")

    md += ["", "## Separation clean vs. corrupted (ROC-AUC)", "",
           "1.0 = perfectly separated, 0.5 = chance. Spectral entropy and peak count are the simple baselines.", "",
           "| Corruption | " + " | ".join(lbl for _, lbl in SCORE_COLS) + " |",
           "|---|" + "---|" * len(SCORE_COLS)]
    auc = {}
    for cond in CORRUPTIONS:
        bad_sids = {s["base"] for s in scores if s["condition"] == cond}
        if not bad_sids:
            continue
        clean_rows = [s for s in scores if s["condition"] == "clean"]
        bad_rows = [s for s in scores if s["condition"] == cond]
        auc[cond] = {}
        for key, _ in SCORE_COLS:
            auc[cond][key] = pp.roc_auc([fnum(s[key]) for s in clean_rows], [fnum(s[key]) for s in bad_rows])
        md.append(f"| {LABELS[cond]} | " + " | ".join(fmt(auc[cond][k]) for k, _ in SCORE_COLS) + " |")

    md += ["", "## Peak level: are added peaks more surprising than original ones? (m/z ≥ 50)", "",
           "| Corruption | Original peaks (bits, mean) | Added peaks (bits, mean) | AUC over all peaks | Median AUC within a spectrum | Spectra with AUC > 0.8 |",
           "|---|---|---|---|---|---|"]
    peak_auc = {}
    for cond in ["noise", "noise_weak", "chimeric"]:
        orig, inj, within = [], [], []
        for s in peaks.values():
            if s["condition"] != cond:
                continue
            ok = s["mz"] >= 50
            o, i = s["bits"][ok & ~s["inj"]], s["bits"][ok & s["inj"]]
            orig.append(o)
            inj.append(i)
            if i.size >= 3 and o.size >= 5:
                within.append(pp.roc_auc(o, i))
        if not inj:
            continue
        orig, inj, within = np.concatenate(orig), np.concatenate(inj), np.array(within)
        peak_auc[cond] = {"pooled": pp.roc_auc(orig, inj), "within_median": float(np.median(within)) if within.size else None,
                          "within_share_gt_0_8": float((within > 0.8).mean()) if within.size else None}
        md.append(f"| {LABELS[cond]} | {fmt(orig.mean())} ({orig.size}) | {fmt(inj.mean())} ({inj.size}) | "
                  f"{fmt(peak_auc[cond]['pooled'])} | {fmt(peak_auc[cond]['within_median'] or float('nan'))} | "
                  f"{fmt(100 * (peak_auc[cond]['within_share_gt_0_8'] or float('nan')), 0)} % |")

    # by m/z range and intensity on clean spectra
    clean_peaks = [s for s in peaks.values() if s["condition"] == "clean"]
    mz = np.concatenate([s["mz"] for s in clean_peaks])
    b = np.concatenate([s["bits"] for s in clean_peaks])
    be = np.concatenate([s["bits_exact"] for s in clean_peaks])
    rk = np.concatenate([s["rank"] for s in clean_peaks])
    rel = np.concatenate([s["rel"] for s in clean_peaks])
    md += ["", "## Clean spectra: where is the model unsure? (all scored peaks)", "",
           "| m/z range | Peaks | Bits (tolerant) | Bits (exact) | Top-1 | Top-10 |", "|---|---|---|---|---|---|"]
    ranges = {}
    for lo, hi in [(0, 50), (50, 100), (100, 200), (200, 400), (400, 1000)]:
        m = (mz >= lo) & (mz < hi)
        if m.sum() == 0:
            continue
        ranges[f"{lo}-{hi}"] = {"n": int(m.sum()), "bits": float(b[m].mean()), "top10": float((rk[m] < 10).mean())}
        md.append(f"| {lo}–{hi} | {m.sum()} | {fmt(b[m].mean())} | {fmt(be[m].mean())} | "
                  f"{fmt(100 * (rk[m] == 0).mean(), 0)} % | {fmt(100 * (rk[m] < 10).mean(), 0)} % |")
    md += ["", "| Rel. intensity | Peaks | Bits (tolerant) |", "|---|---|---|"]
    for lo, hi in [(0, 0.01), (0.01, 0.05), (0.05, 0.2), (0.2, 0.999)]:
        m = (rel >= lo) & (rel < hi) & (mz >= 50)
        if m.sum():
            md.append(f"| {lo:g}–{hi:g} | {m.sum()} | {fmt(b[m].mean())} |")

    # novelty: by instrument type
    groups = defaultdict(list)
    for s in scores:
        if s["condition"] == "clean":
            groups[s.get("instrument_type") or "unknown"].append(fnum(s["bits_per_peak"]))
    md += ["", "## Clean spectra by instrument type (novelty vs. error)", "",
           "| Instrument type | Spectra | Bits/peak (mean) | Bits/peak (median) |", "|---|---|---|---|"]
    by_instr = {}
    for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        v = np.array(v)
        v = v[np.isfinite(v)]
        if v.size < 5:
            continue
        by_instr[k] = {"n": int(v.size), "mean": float(v.mean()), "median": float(np.median(v))}
        md.append(f"| {k} | {v.size} | {fmt(v.mean())} | {fmt(np.median(v))} |")

    clean_rows = sorted([s for s in scores if s["condition"] == "clean" and np.isfinite(fnum(s["bits_per_peak"]))],
                        key=lambda s: -fnum(s["bits_per_peak"]))
    md += ["", "## Most surprising clean library spectra (candidates for a closer look)", "",
           "| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Max bits | Peak above precursor |",
           "|---|---|---|---|---|---|---|---|"]
    for s in clean_rows[:12]:
        md.append(f"| `{s['sid']}` | {s['name'][:50]} | {s.get('instrument_type', '')} | {s['precursor_mz']} | "
                  f"{s['n_peaks_model']} | {fmt(fnum(s['bits_per_peak']))} | {fmt(fnum(s['max_bits']))} | "
                  f"{'yes' if s.get('above_precursor') == '1' else ''} |")

    target = auc.get("noise", {})
    md += ["", "## Success criterion", "",
           f"- Target: spectrum-level AUC > 0.9 for noisy spectra, clearly above spectral entropy.",
           f"- This run: {fmt(target.get('bits_per_peak', float('nan')))} (PeakPerplexity) vs. "
           f"{fmt(target.get('spectral_entropy', float('nan')))} (spectral entropy) for added noise peaks; "
           f"{fmt(auc.get('noise_weak', {}).get('bits_per_peak', float('nan')))} vs. "
           f"{fmt(auc.get('noise_weak', {}).get('spectral_entropy', float('nan')))} for weak noise peaks.", ""]

    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    (a.out / "metrics.json").write_text(json.dumps({
        "auc": auc, "peak_auc": peak_auc, "mz_ranges": ranges, "by_instrument": by_instr,
        "seconds_per_spectrum": float(np.mean(timings)) if timings else None, "n_scores": len(scores),
    }, indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

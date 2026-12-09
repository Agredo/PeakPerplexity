"""What does PeakPerplexity find in a whole spectral library? (since run 7)

Reads a run whose jobs have condition 'library' (prepare_jobs.py --library gnps|massbank) and applies cleaning
rule v1.1 to every scored peak (m/z >= 50; the base peak is never scored):
  * removed: p(noise) > threshold or exact bits > max_bits, for peaks below strong_rel (5 %),
  * review: the same, but at or above 5 % relative intensity (kept, only flagged).
Thresholds 0.5 (default, calibrated on curated MassBank spectra) and 0.9 (recommended for raw libraries, run 5).

Writes <run>/library/summary.md, metrics.json, spectra.csv (one row per spectrum) and figures.
numpy + matplotlib only.

    python scripts/library_report.py --run results/run7
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

LOW_MASS = 50.0
BANDS = [(0, 0.001, "< 0.1 %"), (0.001, 0.01, "0.1–1 %"), (0.01, 0.05, "1–5 %"), (0.05, 1.01, "≥ 5 %")]


def rule_p(rule, rel, bits):
    z = rule["intercept"] + rule["c_log10_rel"] * np.log10(np.maximum(rel, rule["rel_floor"])) + rule["c_bits"] * bits
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def read_peaks(path: Path, keep: set[str] | None = None):
    """Per-spectrum arrays of all peaks of library spectra (or only of the spectra in keep)."""
    opener = gzip.open if path.suffix == ".gz" else open
    out = defaultdict(lambda: defaultdict(list))
    with opener(path, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["condition"] != "library" or (keep is not None and r["sid"] not in keep):
                continue
            d = out[r["sid"]]
            d["mz"].append(float(r["mz"]))
            d["rel"].append(float(r["rel_intensity"]))
            d["scored"].append(r["scored"] == "1")
            d["bits"].append(float(r["bits"]) if r["scored"] == "1" else np.nan)
    return {sid: {k: np.asarray(v) for k, v in d.items()} for sid, d in out.items()}


def decide(rule, d, threshold):
    """'keep', 'remove' or 'review' per peak, and p(noise)."""
    rel, bits = d["rel"], np.nan_to_num(d["bits"], nan=0.0)
    p = rule_p(rule, rel, bits)
    sus = d["scored"] & (d["mz"] >= LOW_MASS) & ((p > threshold) | (bits > rule["max_bits"]))
    strong = rel >= rule.get("strong_rel", 0.05)
    return sus & ~strong, sus & strong, p


def short(sid: str) -> str:
    return sid.split(":", 1)[-1]


def figure_overview(spec_rows, band_stats, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    from make_figures import BLUE, ORANGE, AQUA, TEXT, TEXT2, GRID

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.4), layout="constrained")
    bins = np.linspace(0, 1, 21)
    for cls, color in [("Orbitrap/FT", ORANGE), ("QTOF/TOF", BLUE), ("other", AQUA)]:
        v = [r["removed_09"] / r["n_decided"] for r in spec_rows
             if r["n_decided"] > 0 and (r["instrument_class"] == cls or (cls == "other" and r["instrument_class"]
                                                                       not in ("Orbitrap/FT", "QTOF/TOF")))]
        if len(v) >= 20:
            ax1.hist(v, bins=bins, histtype="step", linewidth=2, color=color, weights=np.full(len(v), 1 / len(v)),
                     label=f"{cls} ({len(v)} spectra)" if cls != "other" else f"other instruments ({len(v)} spectra)")
    ax1.set_xlabel("share of the peaks that clean removes (--max-noise 0.9)")
    ax1.set_ylabel("share of the spectra")
    ax1.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax1.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25 %", "50 %", "75 %", "100 %"])
    ax1.set_title("How much is removed per spectrum?", loc="left")
    ax1.legend(frameon=False, fontsize=8)

    labels = [b["band"] for b in band_stats]
    x = np.arange(len(labels))
    ax2.bar(x - 0.2, [b["removed_05"] for b in band_stats], width=0.38, color=TEXT2, label="removed, default 0.5")
    ax2.bar(x + 0.2, [b["removed_09"] for b in band_stats], width=0.38, color=BLUE, label="removed, 0.9")
    rv = [b["review"] for b in band_stats]
    ax2.bar(x[-1], rv[-1], width=0.38, color=ORANGE, label="flagged for review (kept)", bottom=0)
    for xi, b in zip(x, band_stats):
        ax2.text(xi, -0.07, f"{b['n']:,} peaks", ha="center", va="top", fontsize=7.5, color=TEXT2,
                 transform=ax2.get_xaxis_transform())
    ax2.set_xticks(x, labels)
    ax2.set_xlabel("relative intensity of the peak", labelpad=14)
    ax2.set_ylabel("share of the peaks in this band")
    ax2.set_ylim(0, 1)
    ax2.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", "25 %", "50 %", "75 %", "100 %"])
    ax2.set_title("Which peaks are removed?", loc="left")
    ax2.legend(frameon=False, fontsize=8, loc="upper right")
    for ax in (ax1, ax2):
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def figure_examples(examples, peaks, rule, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from make_figures import BLUE, ORANGE, AQUA, TEXT, TEXT2, GRID, UNSCORED, LOWMASS_BG

    fig, axes = plt.subplots(len(examples), 1, figsize=(11, 3.1 * len(examples)), layout="constrained")
    axes = np.atleast_1d(axes)
    titles = []
    for ax, (title, row) in zip(axes, examples):
        d = peaks[row["sid"]]
        rm, rv, _ = decide(rule, d, 0.9)
        keep = ~rm & ~rv
        lo = min(max(1e-4, 0.5 * d["rel"][d["rel"] > 0].min()), 0.008)
        x0 = max(0.0, math.floor((d["mz"].min() - 15) / 10) * 10)
        ax.axvspan(x0, LOW_MASS, color=LOWMASS_BG, zorder=0)
        for sel, color, lw in [(keep & ~d["scored"], UNSCORED, 1.6), (keep & d["scored"], BLUE, 1.6),
                               (rm, TEXT2, 1.6), (rv, ORANGE, 2.6)]:
            ax.vlines(d["mz"][sel], lo, d["rel"][sel], color=color, linewidth=lw, zorder=2 if color != TEXT2 else 1)
        ax.axvline(row["precursor_mz"], color=TEXT, linestyle=(0, (2, 2)), linewidth=1)
        exp = row.get("expected_mz", float("nan"))
        if exp == exp and abs(exp - row["precursor_mz"]) > 0.05:  # review list: where the precursor should be
            ax.axvline(exp, color=AQUA, linestyle=(0, (5, 2, 1, 2)), linewidth=1.4)
        ax.set_yscale("log")
        ax.set_ylim(lo, 2)
        ax.minorticks_off()
        ticks = [(v, t) for v, t in [(1e-4, "0.01 %"), (1e-3, "0.1 %"), (1e-2, "1 %"), (1e-1, "10 %"), (1, "100 %")]
                 if v >= lo]
        ax.set_yticks([v for v, _ in ticks], [t for _, t in ticks])
        x1 = max(d["mz"].max(), row["precursor_mz"], exp if exp == exp else 0)
        ax.set_xlim(min(x0, exp - 20) if exp == exp and exp < x0 else x0, x1 * 1.03)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        off = exp == exp and abs(exp - row["precursor_mz"]) > 0.05
        left = ax.set_title(f"{title}: {row['name'][:55]}", loc="left", fontsize=10)
        right = ax.set_title(f"{short(row['sid'])} · {row['instrument_class']} · {row['n_peaks']} peaks: "
                             f"{row['removed_09']} removed, {row['review_09']} flagged"
                             + (f" · precursor {row['precursor_mz'] - exp:+.3f} Da off" if off else ""), loc="right",
                             fontsize=8, fontweight="normal", color=TEXT2)
        titles.append((left, right))
    with_exp = any(r.get("expected_mz", float("nan")) == r.get("expected_mz", float("nan"))
                   and abs(r["expected_mz"] - r["precursor_mz"]) > 0.05 for _, r in examples)
    axes[-1].set_xlabel("m/z (dashed: stated precursor" + ("; dash-dot: precursor expected from compound and adduct)"
                                                          if with_exp else ")"))
    handles = [Line2D([0], [0], color=BLUE, linewidth=2, label="kept"),
               Line2D([0], [0], color=TEXT2, linewidth=2, label="removed by clean (--max-noise 0.9)"),
               Line2D([0], [0], color=ORANGE, linewidth=2.6, label="strong but implausible: flagged for review"),
               Line2D([0], [0], color=UNSCORED, linewidth=2, label="base peak (not scored)")]
    fig.legend(handles=handles, loc="outside lower center", frameon=False, fontsize=8.5, ncol=4)
    fig.canvas.draw()  # shorten long names until the two titles of a panel do not overlap
    renderer = fig.canvas.get_renderer()
    for left, right in titles:
        text = left.get_text()
        while (left.get_window_extent(renderer).x1 > right.get_window_extent(renderer).x0 - 12
               and len(text) > 20):
            text = text[:-2]
            left.set_text(text.rstrip() + "…")
    fig.supylabel("relative intensity (log scale)", fontsize=9)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--rule", type=Path, default=Path("results/cleaning_rule/rule.json"))
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()
    rule = json.loads(a.rule.read_text(encoding="utf-8"))
    with open(a.run / "scores.csv", encoding="utf-8") as fh:
        meta = {r["sid"]: r for r in csv.DictReader(fh) if r["condition"] == "library"}
    if not meta:
        print("no library spectra")
        return
    path = a.run / "peaks.csv" if (a.run / "peaks.csv").exists() else a.run / "peaks.csv.gz"
    peaks = read_peaks(path)
    out = a.run / "library"
    library = sorted({m["dataset"] for m in meta.values()})

    rows, band_acc = [], {b[2]: defaultdict(float) for b in BANDS}
    tot = defaultdict(float)
    for sid, d in peaks.items():
        m = meta.get(sid)
        if m is None:
            continue
        decided = d["scored"] & (d["mz"] >= LOW_MASS)
        rm5, rv5, _ = decide(rule, d, 0.5)
        rm9, rv9, p = decide(rule, d, 0.9)
        b = d["bits"]
        row = {"sid": sid, "name": m["name"], "instrument_class": m["instrument_class"],
               "instrument_type": m["instrument_type"], "precursor_mz": float(m["precursor_mz"]),
               "n_peaks": int(d["mz"].size), "n_decided": int(decided.sum()),
               "removed_05": int(rm5.sum()), "removed_09": int(rm9.sum()), "review_09": int(rv9.sum()),
               "review_05": int(rv5.sum()),
               "below_01pct": int((d["rel"] < 0.001).sum()),
               "above_precursor": int(m.get("above_precursor", "0") or 0),
               "max_bits": float(np.nanmax(b[decided])) if decided.any() else float("nan"),
               "median_bits": float(np.nanmedian(b[decided])) if decided.any() else float("nan"),
               "review_max_bits": float(np.nanmax(b[rv9])) if rv9.any() else float("nan")}
        rows.append(row)
        tot["peaks"] += d["mz"].size
        tot["decided"] += decided.sum()
        for k, mask in [("removed_05", rm5), ("removed_09", rm9), ("review_09", rv9)]:
            tot[k] += mask.sum()
        tot["int_all"] += d["rel"][decided].sum()
        tot["int_removed_09"] += d["rel"][rm9].sum()
        tot["int_removed_05"] += d["rel"][rm5].sum()
        for lo, hi, lab in BANDS:
            mm = decided & (d["rel"] >= lo) & (d["rel"] < hi)
            acc = band_acc[lab]
            acc["n"] += mm.sum()
            acc["removed_05"] += (rm5 & mm).sum()
            acc["removed_09"] += (rm9 & mm).sum()
            acc["review"] += (rv9 & mm).sum()
    band_stats = [{"band": lab, "n": int(band_acc[lab]["n"]),
                   **{k: (band_acc[lab][k] / band_acc[lab]["n"]) if band_acc[lab]["n"] else 0.0
                      for k in ("removed_05", "removed_09", "review")}} for _, _, lab in BANDS]
    n = len(rows)
    share9 = np.array([r["removed_09"] / r["n_decided"] for r in rows if r["n_decided"]])
    by_cls = {}
    for cls in sorted({r["instrument_class"] for r in rows}):
        rr = [r for r in rows if r["instrument_class"] == cls and r["n_decided"]]
        if len(rr) >= 20:
            s9 = np.array([r["removed_09"] / r["n_decided"] for r in rr])
            by_cls[cls] = {"spectra": len(rr), "median_peaks": float(np.median([r["n_peaks"] for r in rr])),
                           "median_share_removed_09": float(np.median(s9)),
                           "share_removed_09": float(sum(r["removed_09"] for r in rr) / sum(r["n_decided"] for r in rr)),
                           "share_removed_05": float(sum(r["removed_05"] for r in rr) / sum(r["n_decided"] for r in rr)),
                           "spectra_with_review": int(sum(r["review_09"] > 0 for r in rr))}

    most_noise = sorted([r for r in rows if r["n_decided"] >= 20], key=lambda r: -r["removed_09"] / r["n_decided"])
    most_review = sorted([r for r in rows if r["review_09"]], key=lambda r: (-r["review_09"], -r["review_max_bits"]))
    typical = sorted([r for r in rows if r["n_decided"] >= 15],
                     key=lambda r: abs(r["removed_09"] / r["n_decided"] - float(np.median(share9))))

    metrics = {"library": library, "spectra": n, "peaks": int(tot["peaks"]), "peaks_decided": int(tot["decided"]),
               "share_removed_05": tot["removed_05"] / tot["decided"], "share_removed_09": tot["removed_09"] / tot["decided"],
               "intensity_removed_05": tot["int_removed_05"] / tot["int_all"],
               "intensity_removed_09": tot["int_removed_09"] / tot["int_all"],
               "review_peaks": int(tot["review_09"]), "spectra_with_review": int(sum(r["review_09"] > 0 for r in rows)),
               "median_share_removed_09": float(np.median(share9)),
               "spectra_above_precursor": int(sum(r["above_precursor"] for r in rows)),
               "bands": band_stats, "by_instrument": by_cls}

    pct = lambda x: f"{100 * x:.1f} %"  # noqa: E731
    md = [f"# What PeakPerplexity finds in {', '.join(library)} (`{a.run}`)", "",
          f"- {n:,} spectra, {int(tot['peaks']):,} peaks, of which {int(tot['decided']):,} scored with m/z ≥ 50 "
          "(the base peak is never scored). Scoring: three passes per window (mode i3).",
          f"- Cleaning rule v{rule['version']} as `clean` v1.1: removed if p(noise) > threshold or bits > "
          f"{rule['max_bits']:g}; peaks with ≥ {100 * rule.get('strong_rel', 0.05):g} % intensity only flagged for review.",
          "",
          "| | Default (0.5) | `--max-noise 0.9` |", "|---|---|---|",
          f"| Peaks removed | {pct(metrics['share_removed_05'])} | {pct(metrics['share_removed_09'])} |",
          f"| Their share of the intensity | {pct(metrics['intensity_removed_05'])} | {pct(metrics['intensity_removed_09'])} |",
          f"| Strong peaks flagged for review | {int(sum(r['review_05'] for r in rows)):,} | {metrics['review_peaks']:,} |",
          "", f"- Median share of peaks removed per spectrum (0.9): {pct(metrics['median_share_removed_09'])}.",
          f"- Spectra with at least one strong peak flagged for review: {metrics['spectra_with_review']:,}.",
          f"- Spectra with a peak more than 1 Da above the precursor: {metrics['spectra_above_precursor']:,}.", "",
          "| Relative intensity | Peaks | Removed (0.5) | Removed (0.9) | Flagged for review |", "|---|---|---|---|---|"]
    md += [f"| {b['band']} | {b['n']:,} | {pct(b['removed_05'])} | {pct(b['removed_09'])} | {pct(b['review'])} |"
           for b in band_stats]
    md += ["", "| Instrument class | Spectra | Median peaks | Peaks removed (0.5) | Peaks removed (0.9) | "
               "Median per spectrum (0.9) | Spectra with review peaks |", "|---|---|---|---|---|---|---|"]
    md += [f"| {c} | {v['spectra']:,} | {v['median_peaks']:.0f} | {pct(v['share_removed_05'])} | "
           f"{pct(v['share_removed_09'])} | {pct(v['median_share_removed_09'])} | {v['spectra_with_review']:,} |"
           for c, v in by_cls.items()]

    def table(title, rr, cols):
        lines = ["", f"## {title}", "", "| Spectrum | Name | Instrument | Peaks | " + " | ".join(c[0] for c in cols) + " |",
                 "|---|---|---|---|" + "---|" * len(cols)]
        for r in rr[:a.top]:
            lines.append(f"| `{short(r['sid'])}` | {r['name'][:50].replace('|', '/')} | {r['instrument_type'][:25]} | "
                         f"{r['n_peaks']} | " + " | ".join(c[1](r) for c in cols) + " |")
        return lines
    md += table("Most noise (share of peaks removed, --max-noise 0.9; spectra with ≥ 20 scored peaks)", most_noise,
                [("Removed", lambda r: f"{r['removed_09']} ({pct(r['removed_09'] / r['n_decided'])})"),
                 ("Below 0.1 %", lambda r: str(r["below_01pct"]))])
    md += table("Strong but implausible peaks (flagged for review)", most_review,
                [("Flagged", lambda r: str(r["review_09"])), ("Highest bits among them", lambda r: f"{r['review_max_bits']:.1f}"),
                 ("Peak above precursor", lambda r: "yes" if r["above_precursor"] else "no")])

    examples = [("Typical", typical[0])] if typical else []
    if most_noise:
        examples.append(("Most noise", most_noise[0]))
    if most_review:
        examples.append(("Most peaks flagged", most_review[0]))
    keep = {r["sid"] for _, r in examples}
    figure_overview(rows, band_stats, out / "figures" / "library_overview.png")
    if examples:
        figure_examples(examples, {s: peaks[s] for s in keep}, rule, out / "figures" / "library_examples.png")
    md += ["", "![Overview](figures/library_overview.png)", "", "![Examples](figures/library_examples.png)", ""]
    metrics["examples"] = [{"title": t, "sid": r["sid"]} for t, r in examples]

    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    cols = list(rows[0].keys())
    with open(out / "spectra.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in sorted(rows, key=lambda r: r["sid"]):
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    print("\n".join(md[:30]))


if __name__ == "__main__":
    main()

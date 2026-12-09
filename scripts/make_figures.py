"""Figures for the README: example spectra colored by per-peak surprisal, distributions and ROC curves.

Works on the CSV files written by the scoring step, without the model:
  peaks.csv  - one row per peak (condition, sid, mz, rel_intensity, bits[, bits_tol, scored, injected])
  scores.csv - one row per spectrum (condition, sid, precursor_mz, bits_per_peak, spectral_entropy, ...)

If peaks.csv only holds scored peaks (run 1), --library can fill in the unscored base peak from the MSP file.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import re
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import pp_data as pp  # noqa: E402

TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
UNSCORED = "#b3b3b3"
LOWMASS_BG = "#f2f2f2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
# sequential blue ramp (steps 250 -> 700): darker = more surprising
CMAP = LinearSegmentedColormap.from_list(
    "surprisal", ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"])
BITS_MIN, BITS_MAX = 4.0, 20.0
REF = {"bits": pp.UNIFORM_BITS, "bits_tol": pp.UNIFORM_BITS - math.log2(5)}
ref_bits = pp.UNIFORM_BITS  # set in main() depending on the bits column
LOW_MASS = 50.0

LABELS = {
    "clean_calib": "Clean (calibration)",
    "clean_eval": "Clean (evaluation)",
    "clean": "Clean",
    "example": "DreaMS examples",
    "noise": "+ noise peaks",
    "noise_weak": "+ weak noise peaks",
    "chimeric": "Chimeric (2 molecules)",
    "wrong_precursor": "Wrong precursor m/z",
    "random_mz": "Random m/z (extreme)",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": TEXT2,
    "axes.labelcolor": TEXT,
    "xtick.color": TEXT2,
    "ytick.color": TEXT2,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.titlecolor": TEXT,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})


# --------------------------------------------------------------------------- loading

def load_csv(path: Path) -> list[dict]:
    if not path.exists() and path.with_suffix(path.suffix + ".gz").exists():
        with gzip.open(path.with_suffix(path.suffix + ".gz"), "rt", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fnum(v, default=float("nan")):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def group_peaks(rows: list[dict], bits_col: str) -> dict[str, dict]:
    spectra: dict[str, dict] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        s = spectra[r["sid"]]
        s["condition"] = r["condition"]
        s["mz"].append(fnum(r["mz"]))
        s["int"].append(fnum(r["rel_intensity"]))
        scored = r.get("scored", "1") in ("1", "True", "true")
        s["bits"].append(fnum(r.get(bits_col)) if scored else float("nan"))
        s["injected"].append(r.get("injected", "0") in ("1", "True", "true"))
        s["label"].append(r.get("label", ""))
        s["bits_exact"].append(fnum(r.get("bits")) if scored else float("nan"))
        s["dataset"] = r.get("dataset", "")
        s["group"] = r.get("group", "")
    out = {}
    for sid, s in spectra.items():
        out[sid] = {k: (np.asarray(v) if isinstance(v, list) else v) for k, v in s.items()}
    return out


def add_base_peaks(spectra: dict[str, dict], library: Path):
    """Run-1 files lack the unscored base peak; recover it from the MSP library (NIST format only)."""
    wanted = {sid.split("|")[0].split(":", 1)[1] for sid in spectra if sid.startswith("MassBank_NISTformat:")}
    base = {}
    for spec in pp.read_spectra(library, "MassBank_NISTformat"):
        acc = spec.meta.get("db#")
        if acc not in wanted:
            continue
        spec = pp.clean_and_check(spec)
        if spec is None:
            continue
        order = np.argsort(spec.intensity)[-60:]
        top = order[np.argmax(spec.intensity[order])]
        base[acc] = float(spec.mz[top])
    for sid, s in spectra.items():
        if not sid.startswith("MassBank_NISTformat:"):
            continue
        acc = sid.split("|")[0].split(":", 1)[1]
        if acc in base and "random_mz" not in sid and not np.any(s["int"] >= 0.999):
            s["mz"] = np.append(s["mz"], base[acc])
            s["int"] = np.append(s["int"], 1.0)
            s["bits"] = np.append(s["bits"], np.nan)
            s["injected"] = np.append(s["injected"], False)


# --------------------------------------------------------------------------- spectrum plot

def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def plot_spectrum(ax, spec: dict, precursor: float, title: str, show_xlabel=True):
    mz, inten, bits, inj = spec["mz"], spec["int"], spec["bits"], spec["injected"]
    xmax = max(precursor, float(mz.max())) * 1.06 + 5
    if mz.min() < LOW_MASS + 10:
        ax.axvspan(0, LOW_MASS, color=LOWMASS_BG, zorder=0, linewidth=0)
        ax.text(LOW_MASS - 2, 1.13, "m/z < 50", ha="right", va="top", fontsize=8, color=TEXT2)
    scored = np.isfinite(bits)
    norm = Normalize(BITS_MIN, BITS_MAX)
    segs = [[(m, 0), (m, i)] for m, i in zip(mz, inten)]
    colors = [CMAP(norm(np.clip(b, BITS_MIN, BITS_MAX))) if s else UNSCORED for b, s in zip(bits, scored)]
    ax.add_collection(LineCollection(segs, colors=colors, linewidths=2.0, capstyle="round", zorder=2))
    if inj.any():
        ax.scatter(mz[inj], inten[inj] + 0.045, marker="v", s=28, color=TEXT, zorder=3, linewidths=0)
    ax.axvline(precursor, color=TEXT2, linestyle=(0, (4, 3)), linewidth=1, zorder=1)
    ax.text(precursor, 1.13, " precursor", ha="left", va="top", fontsize=8, color=TEXT2)
    # label the most surprising peaks with their bits
    if scored.any():
        top = np.argsort(np.where(scored, bits, -1))[::-1][:4]
        labelled: list[float] = []
        for j in top:
            if any(abs(mz[j] - m) < 0.025 * xmax for m in labelled):
                continue
            labelled.append(mz[j])
            if scored[j] and bits[j] >= ref_bits - 2:
                ax.text(mz[j], inten[j] + (0.10 if inj[j] else 0.03), f"{bits[j]:.0f}", ha="center", va="bottom",
                        fontsize=7.5, color=TEXT)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, 1.16)
    ax.set_ylabel("rel. intensity")
    if show_xlabel:
        ax.set_xlabel("m/z")
    ax.set_title(title, loc="left")
    style_axes(ax)


def add_colorbar(fig, axes):
    sm = plt.cm.ScalarMappable(norm=Normalize(BITS_MIN, BITS_MAX), cmap=CMAP)
    cb = fig.colorbar(sm, ax=axes, fraction=0.025, pad=0.01)
    cb.set_label("surprisal of a peak (bits)", color=TEXT)
    ticks = sorted({BITS_MIN, 8.0, round(ref_bits, 1), 16.0, BITS_MAX})
    cb.set_ticks(ticks)
    cb.set_ticklabels([f"≤{t:.0f}" if t == BITS_MIN else f"≥{t:.0f}" if t == BITS_MAX
                       else f"{t:.1f} = no knowledge" if abs(t - ref_bits) < 0.06 else f"{t:.0f}" for t in ticks])
    cb.ax.axhline(ref_bits, color=TEXT, linewidth=1)
    cb.outline.set_visible(False)


def legend_handles(include_injected: bool, injected_label: str):
    h = [Line2D([0], [0], color=CMAP(0.2), lw=2, label="peak, little surprise"),
         Line2D([0], [0], color=CMAP(0.95), lw=2, label="peak, very surprising"),
         Line2D([0], [0], color=UNSCORED, lw=2, label="base peak (not scored)")]
    if include_injected:
        h.append(Line2D([0], [0], marker="v", color="w", markerfacecolor=TEXT, markersize=7, label=injected_label))
    return h


# --------------------------------------------------------------------------- selection helpers

def within_auc(spec):
    b, inj = spec["bits"], spec["injected"]
    ok = np.isfinite(b) & (spec["mz"] >= LOW_MASS)
    if (inj & ok).sum() < 3 or (~inj & ok).sum() < 5:
        return float("nan")
    return pp.roc_auc(b[ok & ~inj], b[ok & inj])


def pick_pair(spectra, scores_by_sid, corruption):
    """A clean/corrupted pair whose within-spectrum separation is closest to the median over ALL
    spectra of this corruption (typical, not cherry-picked)."""
    all_aucs = np.array([within_auc(s) for s in spectra.values() if s["condition"] == corruption])
    all_aucs = all_aucs[np.isfinite(all_aucs)]
    if all_aucs.size == 0:
        return None
    median = float(np.median(all_aucs))
    cands = []
    for sid, s in spectra.items():
        if s["condition"] != corruption:
            continue
        base = sid.rsplit("|", 1)[0]
        if base not in spectra or base not in scores_by_sid:
            continue
        n = int(np.isfinite(spectra[base]["bits"]).sum())
        if not 12 <= n <= 45:
            continue
        if np.any(spectra[base]["mz"] < LOW_MASS):
            continue
        if not np.any(~np.isfinite(spectra[base]["bits"])):  # base peak unknown -> skip
            continue
        a = within_auc(s)
        if np.isfinite(a):
            cands.append((abs(a - median), a, base, sid))
    if not cands:
        return None
    _, a, base, sid = min(cands)
    return a, base, sid, median


# --------------------------------------------------------------------------- figures

def verdict_for(auc: float) -> str:
    if auc >= 0.8:
        return "detected"
    if auc >= 0.65:
        return "partly detected"
    return "not detected"


def fig_pair(spectra, prec, pair, corruption, out: Path, injected_label: str):
    auc, base, sid, median = pair
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.0), sharex=True, layout="constrained")
    name = scores_name.get(base, "")
    plot_spectrum(axes[0], spectra[base], prec[base], f"Clean library spectrum: {name}", show_xlabel=False)
    plot_spectrum(axes[1], spectra[sid], prec[sid], f"{LABELS[corruption]}: {verdict_for(median)}")
    axes[1].set_title(f"typical case: AUC {auc:.2f} here, median {median:.2f} over all spectra",
                      loc="right", fontsize=8.5, fontweight="normal", color=TEXT2)
    fig.legend(handles=legend_handles(True, injected_label), loc="outside lower center", frameon=False, fontsize=8.5, ncol=4)
    lo = min(spectra[base]["mz"].min(), spectra[sid]["mz"].min())
    axes[1].set_xlim(max(0, lo - 30), axes[1].get_xlim()[1])
    add_colorbar(fig, axes)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def fig_single(spectra, prec, sid, title, out: Path, note: str | None = None):
    fig, ax = plt.subplots(figsize=(10, 3.6), layout="constrained")
    plot_spectrum(ax, spectra[sid], prec[sid], title)
    fig.legend(handles=legend_handles(False, ""), loc="outside lower center", frameon=False, fontsize=8.5, ncol=3)
    if note:
        ax.set_title(note, loc="right", fontsize=8.5, fontweight="normal", color=TEXT2)
    add_colorbar(fig, [ax])
    fig.savefig(out, dpi=160)
    plt.close(fig)


def fig_distribution(scores, score_col, out: Path):
    conds = [c for c in ["clean", "noise", "noise_weak", "chimeric", "wrong_precursor", "random_mz"]
             if any(s["cond"] == c for s in scores)]
    data = [[fnum(s[score_col]) for s in scores if s["cond"] == c and np.isfinite(fnum(s[score_col]))] for c in conds]
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(conds) + 1.4), constrained_layout=True)
    try:
        orient = dict(orientation="horizontal")
        plt.figure().add_subplot().boxplot([[0, 1]], **orient)
        plt.close()
    except TypeError:  # matplotlib < 3.10
        orient = dict(vert=False)
    ax.boxplot(data, **orient, widths=0.55, patch_artist=True, showfliers=True,
                    medianprops=dict(color=TEXT, linewidth=1.5),
                    boxprops=dict(facecolor="#cce3fd", edgecolor=BLUE, linewidth=1.2),
                    whiskerprops=dict(color=BLUE), capprops=dict(color=BLUE),
                    flierprops=dict(marker="o", markersize=3, markerfacecolor=BLUE, markeredgecolor="none", alpha=0.6))
    ax.set_yticks(range(1, len(conds) + 1))
    ax.set_yticklabels([f"{LABELS[c]}  (n={len(d)})" for c, d in zip(conds, data)])
    ax.invert_yaxis()
    ax.axvline(ref_bits, color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
    ax.text(ref_bits, 0.995, " model without any knowledge", transform=ax.get_xaxis_transform(),
            fontsize=8, color=TEXT2, va="top", ha="left")
    ax.set_xlabel("mean surprisal per spectrum (bits per peak)")
    ax.set_title("How surprised is DreaMS? One value per spectrum", loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def fig_peak_level(spectra, out: Path):
    panels = [c for c in ["noise", "noise_weak", "chimeric"]
              if any(s["condition"] == c and s["injected"].any() for s in spectra.values())]
    fig, axes = plt.subplots(1, len(panels), figsize=(4.6 * len(panels), 3.4), sharey=False, constrained_layout=True)
    axes = np.atleast_1d(axes)
    bins = np.linspace(0, 36, 37)
    for ax, cond in zip(axes, panels):
        real, inj = [], []
        for s in spectra.values():
            if s["condition"] != cond:
                continue
            ok = np.isfinite(s["bits"]) & (s["mz"] >= LOW_MASS)
            real.append(s["bits"][ok & ~s["injected"]])
            inj.append(s["bits"][ok & s["injected"]])
        real, inj = np.concatenate(real), np.concatenate(inj)
        auc = pp.roc_auc(real, inj)
        ax.hist(np.clip(real, 0, 35.9), bins=bins, density=True, histtype="step", linewidth=2, color=BLUE,
                label=f"original peaks (n={real.size})")
        ax.hist(np.clip(inj, 0, 35.9), bins=bins, density=True, histtype="step", linewidth=2, color=ORANGE,
                label=f"added peaks (n={inj.size})")
        ax.axvline(ref_bits, color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
        ax.set_title(f"{LABELS[cond]}: AUC {auc:.2f}", loc="left")
        ax.set_xlabel("surprisal of a single peak (bits)")
        ax.legend(frameon=False, fontsize=8, loc="upper right")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_yticks([])
    axes[0].set_ylabel("share of peaks")
    fig.savefig(out, dpi=160)
    plt.close(fig)


def fig_instrument(scores, score_col, out: Path, min_n: int = 8):
    groups = defaultdict(list)
    for s in scores:
        if s["cond"] == "clean" and np.isfinite(fnum(s[score_col])):
            if s.get("instrument_class"):
                key = f"{s.get('dataset', '')} · {s['instrument_class']}"
            else:
                key = s.get("instrument_type") or "unknown"
            groups[key].append(fnum(s[score_col]))
    items = sorted([(k, v) for k, v in groups.items() if len(v) >= min_n], key=lambda kv: np.median(kv[1]))
    if len(items) < 2:
        return
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(items) + 1.4), layout="constrained")
    try:
        orient = dict(orientation="horizontal")
        plt.figure().add_subplot().boxplot([[0, 1]], **orient)
        plt.close()
    except TypeError:
        orient = dict(vert=False)
    ax.boxplot([v for _, v in items], **orient, widths=0.55, patch_artist=True, showfliers=False,
               medianprops=dict(color=TEXT, linewidth=1.5),
               boxprops=dict(facecolor="#cce3fd", edgecolor=BLUE, linewidth=1.2),
               whiskerprops=dict(color=BLUE), capprops=dict(color=BLUE))
    ax.set_yticks(range(1, len(items) + 1))
    ax.set_yticklabels([f"{k}  (n={len(v)})" for k, v in items])
    ax.axvline(ref_bits, color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
    ax.set_xlabel("mean surprisal per clean spectrum (bits per peak)")
    ax.set_title("Clean spectra by data set and instrument", loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def roc_curve(neg, pos):
    neg, pos = np.asarray(neg, float), np.asarray(pos, float)
    thr = np.unique(np.concatenate([neg, pos]))[::-1]
    tpr = [0.0] + [(pos >= t).mean() for t in thr]
    fpr = [0.0] + [(neg >= t).mean() for t in thr]
    return np.array(fpr), np.array(tpr)


def fig_replicate_example(spectra, prec, out: Path):
    """Three replicates of one compound; peaks seen in no other replicate are marked."""
    by_group = defaultdict(list)
    for sid, s in spectra.items():
        if s["condition"] == "replicate":
            by_group[s["group"]].append(sid)

    def spec_auc(s):
        ok = np.isfinite(s["bits"]) & (s["mz"] >= LOW_MASS)
        real, single = ok & (s["label"] == "real"), ok & (s["label"] == "singleton")
        return pp.roc_auc(s["bits"][real], s["bits"][single]) if real.sum() >= 3 and single.sum() >= 2 else float("nan")

    aucs = [spec_auc(spectra[sid]) for sids in by_group.values() for sid in sids]
    aucs = np.array([x for x in aucs if np.isfinite(x)])
    if aucs.size == 0:
        return None
    median = float(np.median(aucs))
    cands = []
    for g, sids in by_group.items():
        if len(sids) < 3:
            continue
        vals = [spec_auc(spectra[sid]) for sid in sids]
        if not all(np.isfinite(vals)):
            continue
        if any(spectra[sid]["mz"].size > 120 or spectra[sid]["mz"].size < 8 for sid in sids):
            continue
        cands.append((abs(float(np.median(vals)) - median), g, sorted(sids)[:3]))
    if not cands:
        return None
    _, g, sids = min(cands)
    fig, axes = plt.subplots(len(sids), 1, figsize=(10, 2.5 * len(sids) + 0.8), sharex=True, layout="constrained")
    for i, (ax, sid) in enumerate(zip(axes, sids)):
        s = spectra[sid]
        single = s["label"] == "singleton"
        view = dict(s)
        view["injected"] = np.zeros(s["mz"].size, dtype=bool)
        plot_spectrum(ax, view, prec[sid], f"Replicate {i + 1}: {scores_name.get(sid, '')[:40]}",
                      show_xlabel=i == len(sids) - 1)
        ax.scatter(s["mz"][single], s["int"][single] + 0.05, marker="o", s=26, facecolors="none",
                   edgecolors=TEXT, linewidths=1.2, zorder=3)
        ax.set_title(sid.split(":", 1)[-1].replace("#rep", ""), loc="right", fontsize=8.5, fontweight="normal",
                     color=TEXT2)
    handles = legend_handles(False, "") + [Line2D([0], [0], marker="o", color="w", markerfacecolor="none",
                                                  markeredgecolor=TEXT, markersize=7,
                                                  label="peak found in no other replicate")]
    fig.legend(handles=handles, loc="outside lower center", frameon=False, fontsize=8.5, ncol=4)
    add_colorbar(fig, axes)
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return median


def fig_replicate_peaks(spectra, out: Path):
    b, lab, rel = [], [], []
    for s in spectra.values():
        if s["condition"] != "replicate":
            continue
        ok = np.isfinite(s["bits"]) & (s["mz"] >= LOW_MASS) & np.isin(s["label"], ["real", "singleton"])
        b.append(s["bits"][ok])
        lab.append(s["label"][ok])
        rel.append(s["int"][ok])
    if not b:
        return
    b, lab, rel = np.concatenate(b), np.concatenate(lab), np.concatenate(rel)
    real, single = lab == "real", lab == "singleton"
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained", gridspec_kw=dict(width_ratios=[1.3, 1]))
    ax = axes[0]
    bins = np.linspace(0, 30, 31)
    ax.hist(np.clip(b[real], 0, 29.9), bins=bins, density=True, histtype="step", linewidth=2, color=BLUE,
            label=f"reproducible peaks (n={real.sum()})")
    ax.hist(np.clip(b[single], 0, 29.9), bins=bins, density=True, histtype="step", linewidth=2, color=ORANGE,
            label=f"seen in only one replicate (n={single.sum()})")
    ax.axvline(ref_bits, color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
    ax.set_title(f"Real noise? AUC {pp.roc_auc(b[real], b[single]):.2f} over all peaks", loc="left")
    ax.set_xlabel("surprisal of a single peak (bits)")
    ax.set_yticks([])
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax = axes[1]
    strata = [(0, 0.01, "< 1 %"), (0.01, 0.05, "1–5 %"), (0.05, 0.2, "5–20 %"), (0.2, 1.0, "> 20 %")]
    xs, ys, ns = [], [], []
    for i, (lo, hi, name) in enumerate(strata):
        m = (rel >= lo) & (rel < hi)
        if (m & real).sum() >= 20 and (m & single).sum() >= 20:
            xs.append(i)
            ys.append(pp.roc_auc(b[m & real], b[m & single]))
            ns.append((m & single).sum())
    ax.axhline(0.5, color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
    ax.plot(xs, ys, color=BLUE, linewidth=2, marker="o", markersize=8)
    for x, yv, n in zip(xs, ys, ns):
        ax.text(x, yv + 0.025, f"{yv:.2f}", ha="center", fontsize=8.5, color=TEXT)
    ax.set_xticks(range(len(strata)))
    ax.set_xticklabels([s[2] for s in strata])
    ax.set_xlabel("relative intensity of the peak")
    ax.set_ylabel("ROC-AUC of the bits")
    ax.set_ylim(0.4, 1.0)
    ax.set_title("Same intensity, still separated?", loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def fig_roc(scores, score_col, conds, out: Path):
    clean = [s for s in scores if s["cond"] == "clean"]
    conds = [c for c in conds if any(s["cond"] == c for s in scores)]
    if not clean or not conds:
        return
    fig, axes = plt.subplots(1, len(conds), figsize=(4.8 * len(conds), 4.6), layout="constrained")
    axes = np.atleast_1d(axes)
    for ax, cond in zip(axes, conds):
        bad = [s for s in scores if s["cond"] == cond]
        cal = "_cal" if f"{score_col}_cal" in clean[0] else ""
        name = ", calibrated" if cal else ""
        for col, label, color, ls in [(score_col + cal, f"PeakPerplexity, mean{name}", BLUE, "-"),
                                      (("top3_bits" + cal) if "top3_bits" in clean[0] else "",
                                       f"PeakPerplexity, top-3{name}", BLUE, (0, (5, 2))),
                                      ("max_bits" + cal, f"PeakPerplexity, max{name}", BLUE, (0, (1, 1.5))),
                                      ("spectral_entropy", "spectral entropy", ORANGE, "-"),
                                      ("n_peaks_model", "number of peaks", AQUA, "-")]:
            if not col:
                continue
            n = np.array([fnum(s.get(col)) for s in clean])
            p = np.array([fnum(s.get(col)) for s in bad])
            if not np.isfinite(n).any():
                continue
            fpr, tpr = roc_curve(n[np.isfinite(n)], p[np.isfinite(p)])
            ax.plot(fpr, tpr, color=color, linestyle=ls, linewidth=2, label=f"{label}: AUC {pp.roc_auc(n, p):.2f}")
        ax.plot([0, 1], [0, 1], color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
        ax.set_xlabel("clean spectra flagged (false positive rate)")
        ax.set_title(f"Clean vs. {LABELS[cond].lower()}", loc="left")
        ax.legend(frameon=False, fontsize=8, loc="lower right")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.01)
    axes[0].set_ylabel("corrupted spectra flagged (true positive rate)")
    fig.savefig(out, dpi=160)
    plt.close(fig)


scores_name: dict[str, str] = {}


def figures_for(spectra, scores, prec, by_sid, out: Path, score_col: str, suffix: str = ""):
    made = []
    for cond, label in [("noise", "added noise peak"),
                        ("noise_weak", "added weak noise peak"),
                        ("chimeric", "fragment of a 2nd molecule")]:
        pair = pick_pair(spectra, by_sid, cond)
        if pair:
            fig_pair(spectra, prec, pair, cond, out / f"example_{cond}{suffix}.png", label)
            made.append(f"example_{cond}{suffix}.png")
    clean = [s for s in scores if s["cond"] == "clean" and s["sid"] in spectra]
    errs = [s for s in clean if spectra[s["sid"]]["mz"].max() > fnum(s["precursor_mz"]) + 5]
    if errs:
        s = max(errs, key=lambda x: fnum(x[score_col]))
        fig_single(spectra, prec, s["sid"], f"Real problem in the library: {s['name'][:32]}",
                   out / f"example_library_error{suffix}.png",
                   note=f"peaks above the precursor (m/z {fnum(s['precursor_mz']):.1f})")
        made.append(f"example_library_error{suffix}.png")
    low = [s for s in clean if (spectra[s["sid"]]["mz"] < LOW_MASS).sum() >= 3
           and spectra[s["sid"]]["mz"].max() <= fnum(s["precursor_mz"]) + 1]
    if low:
        s = max(low, key=lambda x: (spectra[x["sid"]]["mz"] < LOW_MASS).sum())
        fig_single(spectra, prec, s["sid"], f"Blind spot below m/z 50: {s['name'][:35]}",
                   out / f"example_low_mass{suffix}.png", note="novelty, not error")
        made.append(f"example_low_mass{suffix}.png")
    fig_distribution(scores, score_col, out / f"distribution{suffix}.png")
    fig_peak_level(spectra, out / f"peak_level{suffix}.png")
    fig_roc(scores, score_col, ["noise", "noise_weak"], out / f"roc_noise{suffix}.png")
    made += [f"distribution{suffix}.png", f"peak_level{suffix}.png", f"roc_noise{suffix}.png"]
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--library", type=Path, default=None, help="MSP to recover unscored base peaks (run 1 only)")
    ap.add_argument("--bits-col", default=None)
    ap.add_argument("--score-col", default="bits_per_peak")
    a = ap.parse_args()
    out = a.out or (a.results / "figures")
    out.mkdir(parents=True, exist_ok=True)

    global ref_bits
    peak_rows = load_csv(a.results / "peaks.csv")
    bits_col = a.bits_col or ("bits_tol" if "bits_tol" in peak_rows[0] else "bits")
    ref_bits = REF[bits_col]
    spectra = group_peaks(peak_rows, bits_col)
    scores = load_csv(a.results / "scores.csv")
    for s in scores:
        s["cond"] = "clean" if s["condition"] in ("clean_calib", "clean_eval") else s["condition"]
        scores_name[s["sid"]] = s["name"][:50]
    prec = {s["sid"]: fnum(s["precursor_mz"]) for s in scores}
    by_sid = {s["sid"]: s for s in scores}
    if a.library and a.library.exists():
        add_base_peaks(spectra, a.library)

    made = []
    datasets = sorted({s.get("dataset", "") for s in scores if s["cond"] not in ("replicate", "example", "library")})
    for ds in datasets:
        sub = [s for s in scores if s.get("dataset", "") == ds]
        sids = {s["sid"] for s in sub}
        suffix = "_" + re.sub(r"[^a-z0-9]+", "_", ds.lower()).strip("_") if ds and len(datasets) > 1 else ""
        made += figures_for({k: v for k, v in spectra.items() if k in sids}, sub, prec, by_sid, out, a.score_col, suffix)
    if datasets and any(s.get("instrument_type") for s in scores):
        fig_instrument([s for s in scores if s.get("dataset", "") in datasets], a.score_col, out / "by_instrument.png")
        made.append("by_instrument.png")
    rep_sets = sorted({s.get("dataset", "") for s in scores if s["cond"] == "replicate"},
                      key=lambda d: (d != "MassBank replicates", d))
    for ds in rep_sets:
        # peak-level decisions use exact bits since run 4
        sids = {s["sid"] for s in scores if s["cond"] == "replicate" and s.get("dataset", "") == ds}
        reps = {k: dict(v, bits=v["bits_exact"]) for k, v in spectra.items()
                if k in sids and v["condition"] == "replicate" and "bits_exact" in v}
        if reps:
            ref_bits = REF["bits"]
        else:
            reps = {k: v for k, v in spectra.items() if k in sids and v["condition"] == "replicate"}
        suffix = "" if len(rep_sets) == 1 or ds == "MassBank replicates" else \
            "_" + re.sub(r"[^a-z0-9]+", "_", ds.lower().replace(" replicates", "")).strip("_")
        if fig_replicate_example(reps, prec, out / f"replicate_example{suffix}.png") is not None:
            made.append(f"replicate_example{suffix}.png")
        fig_replicate_peaks(reps, out / f"replicate_peaks{suffix}.png")
        made.append(f"replicate_peaks{suffix}.png")
    print("figures:", ", ".join(made))


if __name__ == "__main__":
    main()

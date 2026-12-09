"""Cleaning rule for single peaks: combine relative intensity and exact bits into a noise probability.

Fitted on the MassBank replicate groups of a scoring run (singleton = found in no other replicate, real = found in at
least half of the other replicates; peaks with m/z >= 50). Evaluated with 5-fold cross-validation by group, per
instrument class, at fixed loss of real peaks, and on the synthetic noise peaks of all data sets.

    p(noise) = 1 / (1 + exp(-(b0 + b1 * log10(max(relative intensity, 0.001)) + b2 * exact bits)))

The clean criterion used by PeakPerplexity.Net combines this with the old bits-only rule: a peak is removed if
p(noise) > 0.5 OR its exact bits exceed blind guessing (14.3 bits). The replicate data contain almost no strong noise
peaks, so the fitted rule never removes strong peaks; the bits-only part covers that case (see the synthetic noise).

Writes rule.json (coefficients + test cases, also copied to the .NET tests), summary.md, metrics.json and a figure.
numpy + matplotlib only; no model needed.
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

import pp_data as pp
from summarize import logistic_fit

REL_FLOOR = 1e-3          # lowest relative intensity in the MassBank training data (MassBank stores 1..999)
LOW_MASS = 50.0
MAX_BITS = round(pp.UNIFORM_BITS, 1)   # 14.3 bits = blind guessing (exact); same default as the .NET clean command
STRONG_REL = 0.05         # since v1.1 (run 5): peaks at or above 5 % relative intensity are only flagged, never removed
FPR_POINTS = (0.01, 0.02, 0.05, 0.10)
THRESHOLDS = (0.3, 0.4, 0.5, 0.6, 0.7, 0.8)


# --------------------------------------------------------------------------- data

def read_peaks(path: Path):
    """Replicate peaks with labels, and synthetic peaks (noise conditions + clean spectra) of all data sets."""
    rep, syn = defaultdict(list), defaultdict(list)
    opener = gzip.open if path.suffix == ".gz" else open
    rows = []
    with opener(path, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["scored"] != "1" or float(r["mz"]) < LOW_MASS:
                continue
            if r["condition"] == "replicate" and r["label"] in ("real", "singleton"):
                rows.append(("rep", r))
            elif r["condition"] in ("clean", "noise", "noise_weak") and r["dataset"] != "MassBank replicates":
                rows.append(("syn", r))
    for kind, r in rows:
        d = rep if kind == "rep" else syn
        d["mz"].append(float(r["mz"]))
        d["rel_raw"].append(float(r["rel_intensity"]))
        d["bits"].append(float(r["bits"]))
        d["bits_tol"].append(float(r["bits_tol"]))
        d["sid"].append(r["sid"])
        d["group"].append(r["group"])
        d["dataset"].append(r["dataset"])
        d["condition"].append(r["condition"])
        d["y"].append(1 if (r["label"] == "singleton" if kind == "rep" else r["injected"] == "1") else 0)
    out = []
    keys = ("mz", "rel_raw", "bits", "bits_tol", "sid", "group", "dataset", "condition", "y")
    for d in (rep, syn):
        d = {k: np.asarray(d.get(k, [])) for k in keys}
        d["rel"] = np.maximum(d["rel_raw"], REL_FLOOR)
        out.append(d)
    return out


def instrument_of(scores_path: Path) -> dict:
    with open(scores_path, encoding="utf-8") as fh:
        return {r["sid"]: r["instrument_class"] for r in csv.DictReader(fh)}


# --------------------------------------------------------------------------- model helpers

def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def features(d, names):
    cols = {"log_int": np.log10(d["rel"]), "bits": d["bits"].astype(float), "bits_tol": d["bits_tol"].astype(float)}
    cols["log_int_x_bits"] = cols["log_int"] * cols["bits"]
    cols["log_int_sq"] = cols["log_int"] ** 2
    return np.column_stack([cols[n] for n in names])


def fit_raw(X, y):
    """Fit on standardized features, return weights on the raw scale (intercept first)."""
    mu, sd = X.mean(0), X.std(0) + 1e-12
    w = logistic_fit((X - mu) / sd, y)
    coef = w[1:] / sd
    return np.concatenate([[w[0] - (coef * mu).sum()], coef])


def predict(w, X):
    return sigmoid(w[0] + X @ w[1:])


def oof_predictions(X, y, groups, k=5, seed=0):
    uniq = np.unique(groups)
    rng = np.random.default_rng(seed)
    fold_of = dict(zip(uniq, rng.permutation(len(uniq)) % k))
    folds = np.array([fold_of[g] for g in groups])
    pred = np.zeros(len(y))
    for f in range(k):
        tr, te = folds != f, folds == f
        pred[te] = predict(fit_raw(X[tr], y[tr]), X[te])
    return pred


def log_loss(p, y):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def recall_at_fpr(score, y, fpr):
    """Share of positives caught when a fraction `fpr` of negatives is flagged (higher score = more suspicious)."""
    thr = np.quantile(score[y == 0], 1 - fpr)
    return float((score[y == 1] > thr).mean())


def curve(score, y):
    order = np.argsort(-score, kind="stable")
    ys = y[order]
    tpr = np.concatenate([[0], np.cumsum(ys) / ys.sum()])
    fpr = np.concatenate([[0], np.cumsum(1 - ys) / (1 - ys).sum()])
    return fpr, tpr


def removal(flag, y):
    """Shares removed among positives / negatives and the share of positives among removed peaks."""
    return {"pos_removed": float(flag[y == 1].mean()), "neg_removed": float(flag[y == 0].mean()),
            "precision": float(y[flag].mean()) if flag.any() else float("nan")}


# --------------------------------------------------------------------------- figure

def make_figure(rep, oof, w, threshold, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT, TEXT2, GRID  # also applies the shared style

    y = rep["y"]
    log_int, bits = np.log10(rep["rel"]), rep["bits"].astype(float)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")

    for score, label, color in [(oof, "intensity + bits", BLUE), (-log_int, "intensity alone", ORANGE),
                                (bits, "bits alone", AQUA)]:
        fpr, tpr = curve(score, y)
        ax1.plot(fpr, tpr, color=color, linewidth=2,
                 label=f"{label}: AUC {pp.roc_auc(score[y == 0], score[y == 1]):.2f}")
    for flag, label, marker, xytext in [(bits > MAX_BITS, f"old clean: bits > {MAX_BITS:g}", "s", (0.04, 0.12)),
                                        ((oof > threshold) | (bits > MAX_BITS),
                                         f"new clean: p(noise) > {threshold:g}\nor bits > {MAX_BITS:g}", "o", (0.11, 0.30))]:
        r = removal(flag, y)
        ax1.plot(r["neg_removed"], r["pos_removed"], marker=marker, markersize=8, color=TEXT,
                 markeredgecolor="white", markeredgewidth=2, linestyle="none", zorder=5)
        ax1.annotate(label, (r["neg_removed"], r["pos_removed"]), xytext=xytext, textcoords="data",
                     fontsize=8, color=TEXT, va="top",
                     arrowprops={"arrowstyle": "-", "color": TEXT2, "linewidth": 0.8, "shrinkB": 5})
    ax1.set_xlim(0, 0.3)
    ax1.set_ylim(0, 1.01)
    ax1.set_xticks([0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3], ["0", "5 %", "10 %", "15 %", "20 %", "25 %", "30 %"])
    ax1.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], ["0", "20 %", "40 %", "60 %", "80 %", "100 %"])
    ax1.set_xlabel("reproducible peaks removed")
    ax1.set_ylabel("singleton peaks removed")
    ax1.set_title("Real noise: what would be removed?", loc="left")
    ax1.legend(frameon=False, fontsize=8, loc="lower right")

    xb = np.linspace(-3.2, 0.2, 35)
    yb = np.linspace(-2, 26, 57)
    xc, yc = (xb[:-1] + xb[1:]) / 2, (yb[:-1] + yb[1:]) / 2
    gx = np.linspace(-3, 0, 300)
    z = math.log(threshold / (1 - threshold))
    gy = np.minimum((z - w[0] - w[1] * gx) / w[2], MAX_BITS)
    from matplotlib.patches import Patch
    ax2.fill_between(gx, gy, 24, color="#e3ebf5", zorder=0)
    kern = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2)
    kern /= kern.sum()
    for cls, color, label in [(0, ORANGE, "reproducible peaks"), (1, BLUE, "singleton peaks")]:
        h, _, _ = np.histogram2d(log_int[y == cls], bits[y == cls], bins=[xb, yb])
        h = np.apply_along_axis(lambda v: np.convolve(v, kern, mode="same"), 0, h)
        h = np.apply_along_axis(lambda v: np.convolve(v, kern, mode="same"), 1, h)
        h = h / h.max()
        ax2.contour(xc, yc, h.T, levels=[0.15, 0.4, 0.75], colors=color, linewidths=[1, 1.6, 2.2])
        ax2.plot([], [], color=color, linewidth=2, label=f"{label} (density)")
    ax2.plot(gx, gy, color=TEXT, linewidth=1.5)
    ax2.text(-1.55, MAX_BITS + 0.5, f"bits > {MAX_BITS:g}: worse than blind guessing", fontsize=8, color=TEXT)
    ax2.text(-2.95, 9.2, f"p(noise) = {threshold:g}", fontsize=8, color=TEXT, rotation=33)
    handles, labels = ax2.get_legend_handles_labels()
    handles.insert(0, Patch(facecolor="#e3ebf5", edgecolor=TEXT2, linewidth=0.5))
    labels.insert(0, "removed by the new clean")
    ax2.set_xlim(-3, 0)
    ax2.set_ylim(0, 24)
    ax2.set_xticks([-3, -2, -1, 0], ["0.1 %", "1 %", "10 %", "100 %"])
    ax2.set_xlabel("relative intensity (log scale)")
    ax2.set_ylabel("surprisal of the peak (exact bits)")
    ax2.set_title("The rule: weak and surprising peaks go", loc="left")
    ax2.legend(handles, labels, frameon=False, fontsize=8, loc="upper right")
    for ax in (ax1, ax2):
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    ax1.grid(color=GRID, linewidth=0.8)
    ax1.set_axisbelow(True)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def make_example(peaks_path: Path, rep, oof, w, threshold, names: dict, out: Path):
    """One replicate spectrum before cleaning: which peaks the new clean removes, and which were singletons.
    The spectrum is the typical case: its share of removed singletons and of removed reproducible peaks (out-of-fold)
    is closest to the overall shares."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from make_figures import BLUE, ORANGE, TEXT, TEXT2, GRID, UNSCORED, LOWMASS_BG

    y, bits = rep["y"], rep["bits"].astype(float)
    flag = (oof > threshold) | (bits > MAX_BITS)
    total_caught, total_lost = flag[y == 1].mean(), flag[y == 0].mean()
    best, best_d = None, 1e9
    for sid in np.unique(rep["sid"]):
        m = rep["sid"] == sid
        ns, nr = int((y[m] == 1).sum()), int((y[m] == 0).sum())
        if ns < 4 or nr < 6 or m.sum() > 45:
            continue
        caught, lost = flag[m & (y == 1)].mean(), flag[m & (y == 0)].mean()
        d = abs(caught - total_caught) + abs(lost - total_lost)
        if d < best_d - 1e-12:
            best, best_d = sid, d
    if best is None:
        return None
    opener = gzip.open if peaks_path.suffix == ".gz" else open
    rows = []
    with opener(peaks_path, "rt", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["sid"] == best]
    mz = np.array([float(r["mz"]) for r in rows])
    rel = np.array([float(r["rel_intensity"]) for r in rows])
    scored = np.array([r["scored"] == "1" for r in rows])
    bt = np.array([float(r["bits"]) if r["scored"] == "1" else np.nan for r in rows])
    label = np.array([r["label"] for r in rows])
    p = sigmoid(w[0] + w[1] * np.log10(np.maximum(rel, REL_FLOOR)) + w[2] * np.nan_to_num(bt))
    removed = scored & (mz >= LOW_MASS) & ((p > threshold) | (bt > MAX_BITS))

    fig, ax = plt.subplots(figsize=(11, 4.2), layout="constrained")
    lo = max(5e-4, 0.6 * rel[rel > 0].min()) if (rel > 0).any() else 5e-4
    x0 = max(0.0, np.floor((mz.min() - 15) / 10) * 10)
    ax.axvspan(x0, LOW_MASS, color=LOWMASS_BG, zorder=0)
    for sel, color, lw in [(~scored, UNSCORED, 2), (scored & ~removed, BLUE, 2), (removed, ORANGE, 2.6)]:
        ax.vlines(mz[sel], lo, rel[sel], color=color, linewidth=lw, zorder=2)
    single = label == "singleton"
    ax.scatter(mz[single], rel[single] * 1.6, marker="o", s=30, facecolors="none", edgecolors=TEXT, linewidths=1.2,
               zorder=3)
    ax.set_yscale("log")
    ax.set_ylim(lo, 2.5)
    ticks = [(v, t) for v, t in [(1e-3, "0.1 %"), (2e-3, "0.2 %"), (5e-3, "0.5 %"), (1e-2, "1 %"), (1e-1, "10 %"),
                                 (1, "100 %")] if v >= lo]
    ax.set_yticks([v for v, _ in ticks], [t for _, t in ticks])
    ax.minorticks_off()
    ax.set_xlim(x0, mz.max() + 0.05 * (mz.max() - x0))
    ax.set_xlabel("m/z")
    ax.set_ylabel("relative intensity (log scale)")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    n_rem = int(removed.sum())
    n_rs, n_rr = int((removed & single).sum()), int((removed & (label == "real")).sum())
    ax.set_title(f"Cleaning a replicate spectrum: {names.get(best, '')[:45]}", loc="left")
    ax.set_title(best.split(":", 1)[-1].replace("#rep", ""), loc="right", fontsize=8.5, fontweight="normal", color=TEXT2)
    handles = [Line2D([0], [0], color=BLUE, linewidth=2, label="kept"),
               Line2D([0], [0], color=ORANGE, linewidth=2.6, label=f"removed by the new clean ({n_rem})"),
               Line2D([0], [0], color=UNSCORED, linewidth=2, label="base peak (not scored)"),
               Line2D([0], [0], marker="o", color="w", markerfacecolor="none", markeredgecolor=TEXT, markersize=7,
                      label=f"found in no other replicate ({int(single.sum())})")]
    fig.legend(handles=handles, loc="outside lower center", frameon=False, fontsize=8.5, ncol=4)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)
    info = {"sid": best, "name": names.get(best, ""), "removed": n_rem, "removed_singletons": n_rs,
            "removed_reproducible": n_rr, "singletons": int(single.sum()), "reproducible": int((label == "real").sum()),
            "peaks": int(len(mz))}
    print("example:", info)
    return info


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=Path("results/run4"))
    ap.add_argument("--out", type=Path, default=Path("results/cleaning_rule"))
    ap.add_argument("--dotnet-testdata", type=Path,
                    default=Path("dotnet/tests/PeakPerplexity.Tests/testdata/noise_rule.json"))
    ap.add_argument("--threshold", type=float, default=0.5)
    a = ap.parse_args()
    t = a.threshold

    peaks_path = a.run / "peaks.csv.gz" if (a.run / "peaks.csv.gz").exists() else a.run / "peaks.csv"
    rep, syn = read_peaks(peaks_path)
    inst = instrument_of(a.run / "scores.csv")
    y, groups = rep["y"], rep["group"]
    rep_inst = np.array([inst.get(s, "other") for s in rep["sid"]])
    print(f"replicate peaks: {len(y)} ({y.sum()} singletons, {len(set(groups))} groups); synthetic peaks: {len(syn['y'])}")

    # ---- model variants (grouped CV)
    variants = {
        "intensity": ["log_int"],
        "bits": ["bits"],
        "intensity + bits": ["log_int", "bits"],
        "intensity + bits + interaction": ["log_int", "bits", "log_int_x_bits"],
        "intensity + bits + intensity²": ["log_int", "bits", "log_int_sq"],
        "intensity + exact + tolerant bits": ["log_int", "bits", "bits_tol"],
    }
    cv, oofs = {}, {}
    for name, cols in variants.items():
        p = oof_predictions(features(rep, cols), y, groups)
        oofs[name] = p
        cv[name] = {"auc": pp.roc_auc(p[y == 0], p[y == 1]), "log_loss": log_loss(p, y),
                    **{f"recall_at_{f:g}": recall_at_fpr(p, y, f) for f in FPR_POINTS}}
        print(f"{name:36s} AUC {cv[name]['auc']:.4f}  logloss {cv[name]['log_loss']:.4f}  "
              + "  ".join(f"R@{f:g} {cv[name][f'recall_at_{f:g}']:.3f}" for f in FPR_POINTS))

    chosen = ["log_int", "bits"]
    w = fit_raw(features(rep, chosen), y)
    oof = oofs["intensity + bits"]
    bits = rep["bits"].astype(float)
    print("rule:", w)

    # ---- clean criteria on the replicates (out-of-fold for the fitted part)
    criteria = [
        (f"bits > {MAX_BITS:g} (old clean default)", bits > MAX_BITS),
        ("relative intensity < 1 %", rep["rel_raw"] < 0.01),
        ("relative intensity < 0.5 %", rep["rel_raw"] < 0.005),
        ("p(noise) > 0.5", oof > 0.5),
        ("p(noise) > 0.7", oof > 0.7),
        (f"p(noise) > {t:g} or bits > {MAX_BITS:g} (new clean default)", (oof > t) | (bits > MAX_BITS)),
        (f"p(noise) > 0.7 or bits > {MAX_BITS:g}", (oof > 0.7) | (bits > MAX_BITS)),
        (f"v1.1: p(noise) > {t:g} or bits > {MAX_BITS:g}, peaks ≥ {100 * STRONG_REL:g} % only flagged",
         ((oof > t) | (bits > MAX_BITS)) & (rep["rel_raw"] < STRONG_REL)),
    ]
    crit_rows = [{"criterion": c, **removal(f, y)} for c, f in criteria]
    thr_rows = [{"threshold": th, **removal(oof > th, y)} for th in THRESHOLDS]

    calib = []
    edges = np.linspace(0, 1, 11)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (oof >= lo) & ((oof < hi) if hi < 1 else (oof <= hi))
        if m.sum() >= 20:
            calib.append({"bin": f"{lo:.1f}–{hi:.1f}", "n": int(m.sum()), "predicted": float(oof[m].mean()),
                          "observed": float(y[m].mean())})

    by_inst = []
    for ic in ["QTOF/TOF", "Orbitrap/FT", "Triple quad", "Ion trap", "other"]:
        m = rep_inst == ic
        if (y[m] == 1).sum() < 10 or (y[m] == 0).sum() < 10:
            continue
        row = {"instrument": ic, "groups": len(set(groups[m])), "n_real": int((y[m] == 0).sum()),
               "n_singleton": int((y[m] == 1).sum())}
        for name in ("intensity", "bits", "intensity + bits"):
            p = oofs[name][m]
            row[name] = pp.roc_auc(p[y[m] == 0], p[y[m] == 1])
        row["new"] = removal(((oof > t) | (bits > MAX_BITS))[m], y[m])
        row["new_07"] = removal(((oof > 0.7) | (bits > MAX_BITS))[m], y[m])
        by_inst.append(row)

    # ---- synthetic noise in all data sets (rule fitted on the replicates only)
    syn_rows = []
    sb = syn["bits"].astype(float)
    p_syn = predict(w, features(syn, chosen))
    old_syn, new_syn = sb > MAX_BITS, (p_syn > t) | (sb > MAX_BITS)
    for ds in ["MassBank", "GNPS", "GNPS gold"]:
        for cond in ["noise", "noise_weak"]:
            m = (syn["dataset"] == ds) & (syn["condition"] == cond)
            if not m.any():
                continue
            ys = syn["y"][m]
            row = {"dataset": ds, "condition": cond, "n_added": int(ys.sum()), "n_original": int((ys == 0).sum())}
            for name, s in [("intensity", -np.log10(syn["rel"][m])), ("bits", sb[m]), ("rule", p_syn[m])]:
                row[name] = pp.roc_auc(s[ys == 0], s[ys == 1])
            row["old"] = removal(old_syn[m], ys)
            row["new"] = removal(new_syn[m], ys)
            syn_rows.append(row)
    clean_rows = []
    for ds in ["MassBank", "GNPS", "GNPS gold"]:
        m = (syn["dataset"] == ds) & (syn["condition"] == "clean")
        if m.any():
            clean_rows.append({"dataset": ds, "n_peaks": int(m.sum()),
                               "below_0.1": float((syn["rel_raw"][m] < REL_FLOOR).mean()),
                               "below_1": float((syn["rel_raw"][m] < 0.01).mean()),
                               "old_removed": float(old_syn[m].mean()), "new_removed": float(new_syn[m].mean()),
                               "new_07_removed": float(((p_syn > 0.7) | (sb > MAX_BITS))[m].mean())})
    clean_rows.append({"dataset": "MassBank replicates", "n_peaks": len(y),
                       "below_0.1": float((rep["rel_raw"] < REL_FLOOR).mean()),
                       "below_1": float((rep["rel_raw"] < 0.01).mean())})

    for r in crit_rows + syn_rows + clean_rows + by_inst:
        print(r)

    # ---- outputs
    a.out.mkdir(parents=True, exist_ok=True)
    rule = {
        "version": 1,
        "source": str(a.run),
        "description": "p(noise) = 1 / (1 + exp(-(intercept + c_log10_rel * log10(max(rel, rel_floor)) "
                       "+ c_bits * exact_bits))). clean removes a scored peak with m/z >= min_mz if "
                       "p(noise) > default_threshold or exact_bits > max_bits; the base peak is never removed. "
                       "Since v1.1, peaks with rel >= strong_rel are only flagged for review, never removed.",
        "intercept": float(w[0]),
        "c_log10_rel": float(w[1]),
        "c_bits": float(w[2]),
        "rel_floor": REL_FLOOR,
        "min_mz": LOW_MASS,
        "default_threshold": t,
        "max_bits": MAX_BITS,
        "strong_rel": STRONG_REL,
        "test_cases": [{"rel": r, "bits": b,
                        "p": float(predict(w, np.array([[math.log10(max(r, REL_FLOOR)), b]]))[0])}
                       for r in [0.0002, 0.002, 0.01, 0.05, 0.2, 0.8] for b in [4.0, 8.0, 12.0, 16.0, 20.0]],
    }
    (a.out / "rule.json").write_text(json.dumps(rule, indent=2), encoding="utf-8")
    if a.dotnet_testdata:
        a.dotnet_testdata.parent.mkdir(parents=True, exist_ok=True)
        a.dotnet_testdata.write_text(json.dumps(rule, indent=2), encoding="utf-8")
    metrics = {"n_real": int((y == 0).sum()), "n_singleton": int(y.sum()), "n_groups": len(set(groups)),
               "cv": cv, "rule": rule, "criteria": crit_rows, "thresholds": thr_rows, "calibration": calib,
               "by_instrument": by_inst, "synthetic": syn_rows, "clean_spectra": clean_rows}
    (a.out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    make_figure(rep, oof, w, t, a.out / "figures" / "cleaning_rule.png")
    with open(a.run / "scores.csv", encoding="utf-8") as fh:
        names = {r["sid"]: r["name"] for r in csv.DictReader(fh)}
    metrics["example"] = make_example(peaks_path, rep, oof, w, t, names, a.out / "figures" / "cleaning_example.png")
    (a.out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_summary(a, metrics, variants)
    print("wrote", a.out)


def pct(x):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f} %"


def write_summary(a, m, variants):
    r, t = m["rule"], a.threshold
    md = [f"# Cleaning rule v{r['version']} (fitted on `{r['source']}`)", "",
          f"- MassBank replicate groups: {m['n_groups']} groups, {m['n_real']} reproducible and {m['n_singleton']} "
          f"singleton peaks (m/z ≥ {r['min_mz']:g}).",
          f"- Rule: p(noise) = 1 / (1 + exp(−({r['intercept']:.4f} {r['c_log10_rel']:+.4f} · log10(rel. intensity) "
          f"{r['c_bits']:+.4f} · exact bits))); relative intensities below {100 * r['rel_floor']:g} % count as "
          f"{100 * r['rel_floor']:g} % (lowest value in the MassBank data).",
          f"- New clean default: remove a peak (m/z ≥ {r['min_mz']:g}, not the base peak) if p(noise) > {t:g} "
          f"**or** exact bits > {r['max_bits']:g}.",
          "- Replicate numbers are out-of-fold (5-fold cross-validation by replicate group).", "",
          "## Model variants", "",
          "| Features | ROC-AUC | Log loss | Singletons caught at 1 % / 2 % / 5 % / 10 % reproducible peaks lost |",
          "|---|---|---|---|"]
    for name in variants:
        c = m["cv"][name]
        md.append(f"| {name} | {c['auc']:.3f} | {c['log_loss']:.4f} | "
                  + " / ".join(pct(c[f'recall_at_{f:g}']) for f in FPR_POINTS) + " |")
    md += ["", "## Clean criteria on real noise (replicates)", "",
           "| Criterion | Singletons removed | Reproducible peaks removed | Removed peaks that are singletons |",
           "|---|---|---|---|"]
    md += [f"| {c['criterion']} | {pct(c['pos_removed'])} | {pct(c['neg_removed'])} | {pct(c['precision'])} |"
           for c in m["criteria"]]
    md += ["", "| p(noise) > | Singletons removed | Reproducible peaks removed | Removed peaks that are singletons |",
           "|---|---|---|---|"]
    md += [f"| {c['threshold']:g} | {pct(c['pos_removed'])} | {pct(c['neg_removed'])} | {pct(c['precision'])} |"
           for c in m["thresholds"]]
    md += ["", "## Calibration", "", "| Predicted p(noise) | Peaks | Mean predicted | Observed share of singletons |",
           "|---|---|---|---|"]
    md += [f"| {c['bin']} | {c['n']} | {c['predicted']:.2f} | {c['observed']:.2f} |" for c in m["calibration"]]
    md += ["", "## By instrument class", "",
           f"| Instrument class | Groups | Reproducible | Singletons | AUC intensity | AUC bits | AUC rule | "
           f"New clean: singletons / reproducible removed | With p(noise) > 0.7: singletons / reproducible removed |",
           "|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {b['instrument']} | {b['groups']} | {b['n_real']} | {b['n_singleton']} | {b['intensity']:.2f} | "
           f"{b['bits']:.2f} | {b['intensity + bits']:.2f} | {pct(b['new']['pos_removed'])} / "
           f"{pct(b['new']['neg_removed'])} | {pct(b['new_07']['pos_removed'])} / {pct(b['new_07']['neg_removed'])} |"
           for b in m["by_instrument"]]
    md += ["", "## Synthetic noise peaks (rule fitted on the replicates only)", "",
           "| Data set | Condition | Added | Original | AUC intensity | AUC bits | AUC rule | "
           "Old clean: added / original removed | New clean: added / original removed |",
           "|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {s['dataset']} | {s['condition']} | {s['n_added']} | {s['n_original']} | {s['intensity']:.2f} | "
           f"{s['bits']:.2f} | {s['rule']:.2f} | {pct(s['old']['pos_removed'])} / {pct(s['old']['neg_removed'])} | "
           f"{pct(s['new']['pos_removed'])} / {pct(s['new']['neg_removed'])} |" for s in m["synthetic"]]
    md += ["", "## Clean spectra: how much would be removed?", "",
           "| Data set | Peaks (m/z ≥ 50, scored) | Below 0.1 % intensity | Below 1 % | Old clean | New clean | "
           "New clean with p(noise) > 0.7 |", "|---|---|---|---|---|---|---|"]
    for c in m["clean_spectra"]:
        md.append(f"| {c['dataset']} | {c['n_peaks']} | {pct(c['below_0.1'])} | {pct(c['below_1'])} | "
                  f"{pct(c.get('old_removed'))} | {pct(c.get('new_removed'))} | {pct(c.get('new_07_removed'))} |")
    md += ["", "![Cleaning rule](figures/cleaning_rule.png)", ""]
    if m.get("example"):
        e = m["example"]
        md += [f"Example: `{e['sid']}` ({e['name']}): {e['removed']} of {e['peaks']} peaks removed, "
               f"{e['removed_singletons']} of {e['singletons']} singletons and {e['removed_reproducible']} of "
               f"{e['reproducible']} reproducible peaks.", "", "![Example](figures/cleaning_example.png)", ""]
    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    main()

"""Run 11: UltraMS bits vs. DreaMS bits on the same spectra (paired), plus negative mode (UltraMS only).

Reads the UltraMS scores of run 11 (score_ultrams.py, merged here from the shards if --shards is given) and the DreaMS
scores of runs 4 and 5 (score_spectra.py, one hidden peak per pass). Both models scored exactly the same spectra
(ultrams_jobs.py rebuilds them from the stored peaks). Peak sets are matched: DreaMS never scores the base peak,
UltraMS does; all paired numbers use the peaks both scored (m/z >= 50), so neither model gets extra peaks.

Questions:
  1. Added noise (synthetic): does the most surprising peak separate noisy from clean spectra (spectrum level), and
     do added peaks get more bits than the original ones (peak level)?
  2. Real noise (replicates): singleton peaks vs. reproducible peaks; bits alone, intensity alone, intensity + bits
     (logistic regression, 5-fold cross-validation by replicate group, as summarize.py).
  3. Negative mode (new): the same tests on MassBank spectra in negative mode, UltraMS only.

numpy + matplotlib; no model. Writes summary.md, metrics.json and figures/ into --out.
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
from summarize import grouped_cv_auc, merge

LOW_MASS = 50.0
SYN_SETS = ["MassBank", "GNPS", "GNPS gold"]
NEG_SET = "MassBank negative"
CORR = ["noise", "noise_weak", "chimeric", "wrong_precursor", "random_mz"]
CORR_LABEL = {"noise": "+ noise peaks", "noise_weak": "+ weak noise peaks (0.5–3 %)", "chimeric": "chimeric (2 molecules)",
              "wrong_precursor": "wrong precursor m/z", "random_mz": "random m/z (extreme)"}
REP_SETS = [("run4", "MassBank replicates", "MassBank replicates (run 4)"),
            ("run5", "MassBank replicates", "MassBank replicates, new groups (run 5)"),
            ("run5", "GNPS replicates", "GNPS replicates (run 5)"),
            ("negative", "MassBank negative replicates", "MassBank replicates, negative mode")]


def opener(path: Path):
    if path.exists():
        return open(path, encoding="utf-8")
    return gzip.open(str(path) + ".gz", "rt", encoding="utf-8")


def read_peaks(path: Path, run_of=None) -> dict:
    """(run, dataset, sid) -> dict of arrays; run_of(row) gives the run name."""
    acc = defaultdict(lambda: defaultdict(list))
    with opener(path) as fh:
        for r in csv.DictReader(fh):
            key = (run_of(r), r["dataset"], r["sid"])
            d = acc[key]
            d["mz"].append(float(r["mz"]))
            d["rel"].append(float(r["rel_intensity"]))
            d["scored"].append(r["scored"] == "1")
            d["bits"].append(float(r["bits"]) if r["scored"] == "1" else np.nan)
            d["bits_tol"].append(float(r["bits_tol"]) if r["scored"] == "1" else np.nan)
            d["injected"].append(r["injected"] == "1")
            d["label"].append(r["label"])
            d["group"].append(r["group"])
            d["condition"].append(r["condition"])
            if "top1" in r:
                d["top1"].append(r["top1"] == "1")
    out = {}
    for k, d in acc.items():
        out[k] = {c: np.asarray(v) for c, v in d.items()}
        out[k]["condition"] = d["condition"][0]
        out[k]["group"] = d["group"][0]
    return out


def auc(neg, pos) -> float:
    neg, pos = np.asarray(neg, float), np.asarray(pos, float)
    neg, pos = neg[np.isfinite(neg)], pos[np.isfinite(pos)]
    if neg.size == 0 or pos.size == 0:
        return float("nan")
    return pp.roc_auc(neg, pos)


def fmt(v, d=2):
    return "–" if v is None or (isinstance(v, float) and not math.isfinite(v)) else f"{v:.{d}f}"


# --------------------------------------------------------------------------- pairing

def paired(u: dict, d: dict) -> dict:
    """Join UltraMS and DreaMS peaks of the same spectra. Returns (run, dataset, sid) -> arrays with u_bits, d_bits,
    ... over all peaks, plus 'both' (scored by both)."""
    out, bad = {}, 0
    for key, a in u.items():
        b = d.get(key)
        if b is None:
            continue
        if a["mz"].size != b["mz"].size or np.abs(a["mz"] - b["mz"]).max() > 1e-4:
            bad += 1
            continue
        out[key] = {"mz": a["mz"], "rel": a["rel"], "injected": a["injected"], "label": a["label"],
                    "u": a["bits"], "u_tol": a["bits_tol"], "d": b["bits"], "d_tol": b["bits_tol"],
                    "both": a["scored"] & b["scored"] & (a["mz"] >= LOW_MASS), "u_only": a["scored"] & (a["mz"] >= LOW_MASS),
                    "condition": a["condition"], "group": a["group"]}
    if bad:
        print(f"[pair] {bad} spectra with different peaks skipped")
    return out


def spectrum_score(p: dict, col: str, sel: str = "both", how: str = "max") -> float:
    v = p[col][p[sel]]
    v = v[np.isfinite(v)]
    if v.size == 0:
        return float("nan")
    return float(v.max() if how == "max" else v.mean())


# --------------------------------------------------------------------------- tests

def synthetic(pairs: dict, ds: str, models: list[tuple[str, str, str]]) -> dict:
    """Spectrum level: clean vs. each corruption; models = [(name, column, peak selection)]."""
    by_base = defaultdict(dict)
    for (run, dset, sid), p in pairs.items():
        if dset == ds:
            by_base[p["condition"]][sid] = p
    clean = list(by_base["clean"].values())
    res = {"n_clean": len(clean)}
    for cond in CORR:
        bad = list(by_base[cond].values())
        if not bad or not clean:
            continue
        r = {}
        for name, col, sel in models:
            for how in ("max", "mean"):
                r[f"{name}_{how}"] = auc([spectrum_score(p, col, sel, how) for p in clean],
                                         [spectrum_score(p, col, sel, how) for p in bad])
        ent = lambda p: pp.spectral_entropy(p["rel"])  # noqa: E731
        r["entropy"] = auc([ent(p) for p in clean], [ent(p) for p in bad])
        r["n"] = len(bad)
        res[cond] = r
    return res


def peak_level(pairs: dict, ds: str, cond: str, models: list[tuple[str, str, str]]) -> dict:
    r = {}
    for name, col, sel in models:
        neg, pos, within = [], [], []
        for (run, dset, sid), p in pairs.items():
            if dset != ds or p["condition"] != cond:
                continue
            m = p[sel] & np.isfinite(p[col])
            inj = p["injected"]
            neg.append(p[col][m & ~inj])
            pos.append(p[col][m & inj])
            if (m & inj).sum() >= 3 and (m & ~inj).sum() >= 5:
                within.append(auc(p[col][m & ~inj], p[col][m & inj]))
        if neg:
            r[name] = {"auc": auc(np.concatenate(neg), np.concatenate(pos)),
                       "within": float(np.median(within)) if within else float("nan"),
                       "n_added": int(sum(x.size for x in pos))}
    return r


def replicates(pairs: dict, run: str, ds: str, models: list[tuple[str, str, str]]) -> dict | None:
    rows = defaultdict(list)
    sel = models[0][2]
    for (r_, dset, sid), p in pairs.items():
        if r_ != run or dset != ds:
            continue
        m = p[sel] & np.isin(p["label"], ["real", "singleton"])
        for name, col, _ in models:
            rows[name].append(p[col][m])
        rows["rel"].append(p["rel"][m])
        rows["y"].append((p["label"][m] == "singleton").astype(int))
        rows["group"].append(np.full(m.sum(), p["group"], dtype=object))
    if not rows["y"]:
        return None
    y = np.concatenate(rows["y"])
    if y.sum() < 20 or (y == 0).sum() < 20:
        return None
    rel = np.concatenate(rows["rel"])
    groups = np.concatenate(rows["group"])
    li = np.log10(np.maximum(rel, 1e-6))
    res = {"n_real": int((y == 0).sum()), "n_singleton": int(y.sum()), "groups": int(len(set(groups))),
           "intensity": auc(-li[y == 0], -li[y == 1]),
           "cv_intensity": grouped_cv_auc(li[:, None], y, groups)}
    bits = {}
    for name, _, _ in models:
        b = np.concatenate(rows[name])
        bits[name] = b
        res[f"{name}_bits"] = auc(b[y == 0], b[y == 1])
        res[f"cv_intensity_{name}"] = grouped_cv_auc(np.column_stack([li, b]), y, groups)
        for lo, hi in ((0, 0.01), (0.01, 0.05)):
            m = (rel >= lo) & (rel < hi)
            res[f"{name}_bits_{lo}-{hi}"] = auc(b[m & (y == 0)], b[m & (y == 1)])
    if len(models) == 2:
        names = [m[0] for m in models]
        res["cv_intensity_both"] = grouped_cv_auc(np.column_stack([li, bits[names[0]], bits[names[1]]]), y, groups)
        res["bits_correlation"] = float(np.corrcoef(bits[names[0]], bits[names[1]])[0, 1])
    res["_curves"] = {"y": y, "li": li, "groups": groups, **bits}
    return res


def quality(pairs_u: dict, sets: list[str]) -> dict:
    """UltraMS on unmodified spectra: mean bits and teacher-forced top-1 share (peaks m/z >= 50)."""
    out = {}
    for ds in sets:
        b, t = [], []
        for (run, dset, sid), p in pairs_u.items():
            if dset == ds and p["condition"] in ("clean", "replicate"):
                m = p["scored"] & (p["mz"] >= LOW_MASS)
                b.append(p["bits"][m])
                t.append(p["top1"][m])
        if b:
            b, t = np.concatenate(b), np.concatenate(t)
            out[ds] = {"peaks": int(b.size), "mean_bits": float(b.mean()), "median_bits": float(np.median(b)),
                       "top1": float(t.mean())}
    return out


# --------------------------------------------------------------------------- figures

def figures(out: Path, met: dict, pairs: dict, rep_curves: dict):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
    BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9a9a9a"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": TEXT2,
                         "axes.labelcolor": TEXT, "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlesize": 11,
                         "axes.titleweight": "bold", "axes.titlecolor": TEXT, "figure.facecolor": "white"})
    fdir = out / "figures"
    fdir.mkdir(parents=True, exist_ok=True)

    # ---- 1: AUC overview, paired
    rows = []
    syn = met["synthetic"]
    for ds in SYN_SETS:
        for cond in ("noise", "noise_weak"):
            r = syn.get(ds, {}).get(cond)
            if r:
                rows.append((f"{ds}: {CORR_LABEL[cond]}\n(spectrum, most surprising peak)", r["dreams_max"],
                             r["ultrams_max"], r["entropy"], "spectral entropy"))
    pl = met["peak_level"].get("MassBank", {}).get("noise")
    if pl:
        rows.append(("MassBank: added peaks vs. original\n(peak level)", pl["dreams"]["auc"], pl["ultrams"]["auc"], None, ""))
    for key, label in (("run4|MassBank replicates", "MassBank replicates (run 4)"),
                       ("run5|MassBank replicates", "MassBank replicates (run 5)"),
                       ("run5|GNPS replicates", "GNPS replicates (run 5)")):
        r = met["replicates"].get(key)
        if r:
            rows.append((f"{label}: singletons\n(bits alone)", r["dreams_bits"], r["ultrams_bits"], r["intensity"],
                         "intensity alone"))
            rows.append((f"{label}: singletons\n(intensity + bits)", r["cv_intensity_dreams"], r["cv_intensity_ultrams"],
                         r["intensity"], "intensity alone"))
    fig, ax = plt.subplots(figsize=(8.6, 0.62 * len(rows) + 1.6))
    y = np.arange(len(rows))[::-1]
    h = 0.36
    for i, (label, dv, uv, ref, refname) in enumerate(rows):
        ax.barh(y[i] + h / 2 + 0.01, dv - 0.5, left=0.5, height=h, color=ORANGE, zorder=2)
        ax.barh(y[i] - h / 2 - 0.01, uv - 0.5, left=0.5, height=h, color=BLUE, zorder=2)
        box = dict(facecolor="white", edgecolor="none", pad=0.6)
        ax.text(max(dv, 0.5) + 0.005, y[i] + h / 2, f"{dv:.2f}", va="center", fontsize=8.5, color=TEXT, bbox=box, zorder=4)
        ax.text(max(uv, 0.5) + 0.005, y[i] - h / 2, f"{uv:.2f}", va="center", fontsize=8.5, color=TEXT, bbox=box, zorder=4)
        if ref is not None:
            ax.plot([ref, ref], [y[i] - 0.45, y[i] + 0.45], color=TEXT, linewidth=1.4, linestyle=(0, (2, 1.5)), zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.5)
    lo = min([0.5] + [v for r in rows for v in (r[1], r[2]) if v is not None and math.isfinite(v)])
    ax.set_xlim(min(0.5, math.floor((lo - 0.02) * 20) / 20), 1.0)
    ax.set_xlabel("ROC-AUC (0.5 = chance, 1 = perfect)")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    handles = [Line2D([0], [0], color=ORANGE, linewidth=8, label="DreaMS bits"),
               Line2D([0], [0], color=BLUE, linewidth=8, label="UltraMS bits"),
               Line2D([0], [0], color=TEXT, linewidth=1.4, linestyle=(0, (2, 1.5)),
                      label="without a model (entropy or intensity alone)")]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.35, 1.0), ncol=3, frameon=False, fontsize=8.5)
    ax.set_title("Same spectra, two masked-peak models", pad=26)
    fig.tight_layout()
    fig.savefig(fdir / "auc_comparison.png", dpi=160)
    plt.close(fig)

    # ---- 2: example spectrum with added noise peaks, bits of both models
    cands = [(k, p) for k, p in pairs.items() if k[1] == "MassBank" and p["condition"] == "noise"
             and 12 <= p["mz"].size <= 40 and p["injected"].sum() >= 3]
    if cands:
        def sep(p):
            m = p["both"]
            return min(auc(p["u"][m & ~p["injected"]], p["u"][m & p["injected"]]),
                       auc(p["d"][m & ~p["injected"]], p["d"][m & p["injected"]]))
        # a typical case: median separation of both models among the candidates
        cands.sort(key=lambda kp: sep(kp[1]))
        key, p = cands[len(cands) // 2]
        fig, axes = plt.subplots(3, 1, figsize=(8.6, 6.6), sharex=True, gridspec_kw={"height_ratios": [1.1, 1, 1]})
        inj = p["injected"]
        ax = axes[0]
        for mz, rel, i in zip(p["mz"], p["rel"], inj):
            ax.plot([mz, mz], [0, rel], color=ORANGE if i else TEXT2, linewidth=2.0 if i else 1.4)
        ax.set_ylabel("rel. intensity")
        ax.set_title(f"{key[2].split('|')[0].split(':')[-1]} with {int(inj.sum())} added noise peaks (orange)", fontsize=10)
        for ax, col, name in ((axes[1], "d", "DreaMS"), (axes[2], "u", "UltraMS")):
            m = np.isfinite(p[col]) & p["both"]
            ax.scatter(p["mz"][m & ~inj], p[col][m & ~inj], s=28, color=TEXT2, zorder=3, label="original peak")
            ax.scatter(p["mz"][m & inj], p[col][m & inj], s=40, color=ORANGE, zorder=3, label="added noise peak")
            ax.axhline(14.29, color=GREY, linewidth=1, linestyle=(0, (2, 1.5)))
            ax.text(p["mz"].min(), 14.6, "blind guessing", fontsize=8, color=TEXT2)
            ax.set_ylabel(f"{name} bits")
            a_ = auc(p[col][m & ~inj], p[col][m & inj])
            ax.set_title(f"{name}: AUC added vs. original {a_:.2f}", fontsize=10)
            ax.grid(axis="y", color=GRID)
            ax.set_axisbelow(True)
        axes[0].legend(handles=[Line2D([0], [0], marker="o", linestyle="none", color=TEXT2, label="original peak"),
                                Line2D([0], [0], marker="o", linestyle="none", color=ORANGE, label="added noise peak")],
                       loc="upper left", frameon=False, fontsize=8.5)
        axes[2].set_xlabel("m/z")
        for ax in axes:
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        fig.tight_layout()
        fig.savefig(fdir / "example_noise.png", dpi=160)
        plt.close(fig)
        met["example"] = {"sid": key[2], "dataset": key[1]}

    # ---- 4: bits of original and added peaks, both models (MassBank, noisy copies)
    orig, added = {"d": [], "u": []}, {"d": [], "u": []}
    for (run, ds, sid), p in pairs.items():
        if ds == "MassBank" and p["condition"] == "noise":
            for c in ("d", "u"):
                orig[c].append(p[c][p["both"] & ~p["injected"]])
                added[c].append(p[c][p["both"] & p["injected"]])
    if orig["d"]:
        fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6), sharey=True)
        bins = np.linspace(0, 26, 53)
        for ax, c, name in ((axes[0], "d", "DreaMS"), (axes[1], "u", "UltraMS")):
            o, a_ = np.concatenate(orig[c]), np.concatenate(added[c])
            ax.hist(o, bins=bins, density=True, color=TEXT2, alpha=0.55, label=f"original peaks (mean {o.mean():.1f} bits)")
            ax.hist(a_, bins=bins, density=True, color=ORANGE, alpha=0.65, label=f"added noise peaks (mean {a_.mean():.1f} bits)")
            ax.axvline(14.29, color=TEXT, linewidth=1, linestyle=(0, (2, 1.5)))
            ax.text(14.6, 0.62, "blind\nguessing", fontsize=8, color=TEXT2, va="top", transform=ax.get_xaxis_transform())
            ax.set_title(f"{name}: AUC {auc(o, a_):.2f}")
            ax.set_xlabel("bits of the hidden peak (exact)")
            ax.legend(loc="upper right", frameon=False, fontsize=8)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
        axes[0].set_ylabel("share of peaks")
        fig.tight_layout()
        fig.savefig(fdir / "bits_distribution.png", dpi=160)
        plt.close(fig)

    # ---- 3: ROC curves on the run-4 replicates
    c = rep_curves.get("run4|MassBank replicates")
    if c:
        from cleaning_rule import oof_predictions
        y, li, groups = c["y"], c["li"], c["groups"]
        fig, ax = plt.subplots(figsize=(5.4, 5.0))

        def roc(score):
            order = np.argsort(-score, kind="stable")
            ys = y[order]
            tpr = np.concatenate([[0], np.cumsum(ys) / ys.sum()])
            fpr = np.concatenate([[0], np.cumsum(1 - ys) / (1 - ys).sum()])
            return fpr, tpr

        def oof(X):
            mu, sd = X.mean(0), X.std(0) + 1e-9
            return oof_predictions((X - mu) / sd, y, groups)

        curves = [(-li, "intensity alone", TEXT2, (0, (2, 1.5))),
                  (oof(np.column_stack([li, c["dreams"]])), "intensity + DreaMS bits", ORANGE, "solid"),
                  (oof(np.column_stack([li, c["ultrams"]])), "intensity + UltraMS bits", BLUE, "solid")]
        for score, label, color, ls in curves:
            f, t = roc(score)
            ax.plot(f, t, color=color, linewidth=2, linestyle=ls,
                    label=f"{label}: AUC {auc(score[y == 0], score[y == 1]):.2f}")
        ax.plot([0, 1], [0, 1], color=GRID, linewidth=1)
        ax.set_xlabel("reproducible peaks flagged")
        ax.set_ylabel("singleton peaks flagged")
        ax.set_title("Real noise: MassBank replicates (run 4)")
        ax.legend(loc="lower right", frameon=False, fontsize=8.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        fig.savefig(fdir / "replicates_roc.png", dpi=160)
        plt.close(fig)


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("results/run11"))
    ap.add_argument("--shards", type=Path, default=None, help="merge score_ultrams.py shards into --out first")
    ap.add_argument("--dreams", type=Path, nargs="*", default=[Path("results/run4"), Path("results/run5")])
    ap.add_argument("--verification", type=Path, default=Path("onnx/results_ultrams/verification.json"))
    a = ap.parse_args()
    timing = None
    if a.shards is not None:
        scores, timings = merge(a.shards, a.out)
        with open(a.out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(scores[0].keys()))
            w.writeheader()
            w.writerows(scores)
        timing = float(np.mean(timings)) if timings else None
    elif (a.out / "metrics.json").exists():  # re-run without the shards: keep the timing of the CI run
        timing = json.loads((a.out / "metrics.json").read_text()).get("seconds_per_spectrum")

    u = read_peaks(a.out / "peaks.csv", lambda r: r["run"])
    d = {}
    for run in a.dreams:
        d.update(read_peaks(run / "peaks.csv", lambda r, n=run.name: n))
    pairs = paired(u, d)
    print(f"[data] UltraMS {len(u)} spectra, DreaMS {len(d)}, paired {len(pairs)}")
    models = [("dreams", "d_tol", "both"), ("ultrams", "u_tol", "both")]
    models_exact = [("dreams", "d", "both"), ("ultrams", "u", "both")]

    met = {"paired_spectra": len(pairs), "seconds_per_spectrum": timing, "synthetic": {}, "peak_level": {},
           "replicates": {}}
    # negative mode: UltraMS only, all its peaks
    neg_pairs = {k: {"mz": p["mz"], "rel": p["rel"], "injected": p["injected"], "label": p["label"],
                     "u": p["bits"], "u_tol": p["bits_tol"], "u_only": p["scored"] & (p["mz"] >= LOW_MASS),
                     "condition": p["condition"], "group": p["group"]}
                 for k, p in u.items() if k[0] == "negative"}
    for ds in SYN_SETS:
        met["synthetic"][ds] = synthetic(pairs, ds, models + [("ultrams_all", "u_tol", "u_only")])
        met["peak_level"][ds] = {c: peak_level(pairs, ds, c, models_exact) for c in ("noise", "noise_weak", "chimeric")}
    met["synthetic"][NEG_SET] = synthetic(neg_pairs, NEG_SET, [("ultrams_all", "u_tol", "u_only")])
    met["peak_level"][NEG_SET] = {c: peak_level(neg_pairs, NEG_SET, c, [("ultrams_all", "u", "u_only")])
                                  for c in ("noise", "noise_weak", "chimeric")}
    rep_curves = {}
    for run, ds, label in REP_SETS:
        if run == "negative":
            r = replicates(neg_pairs, run, ds, [("ultrams", "u", "u_only")])
        else:
            r = replicates(pairs, run, ds, models_exact)
        if r is not None:
            rep_curves[f"{run}|{ds}"] = r.pop("_curves")
            met["replicates"][f"{run}|{ds}"] = r
    met["quality"] = quality(u, SYN_SETS + [NEG_SET, "MassBank replicates", "MassBank negative replicates"])
    ver = json.loads(a.verification.read_text()) if a.verification.exists() else None
    figures(a.out, met, pairs, rep_curves)

    # ---------------------------------------------------------------- summary
    md = ["# Run 11: UltraMS bits vs. DreaMS bits", "",
          f"- Paired spectra (scored by both models): {len(pairs)}; negative-mode spectra (UltraMS only): "
          f"{len(neg_pairs)}.",
          "- DreaMS: runs 4 and 5 (one hidden peak per pass, 0.05-Da bins up to m/z 1000). UltraMS: INT8 ONNX model, "
          "mode i7 (each pass hides about 1/7 of the peaks), leaves of 0.1 Da up to m/z 2000.",
          "- Paired numbers use the peaks both models scored (m/z ≥ 50; DreaMS never scores the base peak). Tolerant "
          "bits (± 0.1 Da) for the spectrum level, exact bits for the peak level and the replicates, as in earlier runs."]
    if timing:
        md.append(f"- UltraMS CPU time per spectrum (INT8, GitHub runner, 4 cores): {timing:.2f} s.")
    md += ["", "## 1. Added noise (synthetic), spectrum level", "",
           "ROC-AUC clean vs. corrupted spectrum; score = most surprising peak (max) or mean over peaks.", "",
           "| Data set | Corruption | n | DreaMS max | UltraMS max | DreaMS mean | UltraMS mean | Spectral entropy |",
           "|---|---|---|---|---|---|---|---|"]
    for ds in SYN_SETS:
        for cond in CORR:
            r = met["synthetic"][ds].get(cond)
            if r:
                md.append(f"| {ds} | {CORR_LABEL[cond]} | {r['n']} | {fmt(r['dreams_max'])} | {fmt(r['ultrams_max'])} | "
                          f"{fmt(r['dreams_mean'])} | {fmt(r['ultrams_mean'])} | {fmt(r['entropy'])} |")
    md += ["", "## 2. Added noise, peak level", "",
           "Exact bits of added peaks vs. original peaks in the same spectra (pooled ROC-AUC; median AUC within single "
           "spectra in brackets).", "",
           "| Data set | Corruption | Added peaks | DreaMS | UltraMS |", "|---|---|---|---|---|"]
    for ds in SYN_SETS:
        for cond in ("noise", "noise_weak", "chimeric"):
            r = met["peak_level"][ds].get(cond)
            if r and "dreams" in r:
                md.append(f"| {ds} | {CORR_LABEL[cond]} | {r['ultrams']['n_added']} | {fmt(r['dreams']['auc'])} "
                          f"({fmt(r['dreams']['within'])}) | {fmt(r['ultrams']['auc'])} ({fmt(r['ultrams']['within'])}) |")
    md += ["", "## 3. Real noise: replicate groups", "",
           "Singleton = peak found in no other replicate; real = found in at least half of the others (run 4/5 "
           "labels). Intensity + bits: logistic regression, 5-fold cross-validation by group.", "",
           "| Replicates | Singletons / real | Intensity alone | DreaMS bits | UltraMS bits | Intensity + DreaMS | "
           "Intensity + UltraMS | Intensity + both | r(DreaMS, UltraMS) |", "|---|---|---|---|---|---|---|---|---|"]
    for run, ds, label in REP_SETS:
        r = met["replicates"].get(f"{run}|{ds}")
        if r is None or run == "negative":
            continue
        md.append(f"| {label} | {r['n_singleton']} / {r['n_real']} | {fmt(r['intensity'])} | {fmt(r['dreams_bits'])} | "
                  f"{fmt(r['ultrams_bits'])} | {fmt(r['cv_intensity_dreams'])} | {fmt(r['cv_intensity_ultrams'])} | "
                  f"{fmt(r['cv_intensity_both'])} | {fmt(r['bits_correlation'])} |")
    md += ["", "At the same intensity (bits alone, ROC-AUC):", "",
           "| Replicates | DreaMS, < 1 % | UltraMS, < 1 % | DreaMS, 1–5 % | UltraMS, 1–5 % |", "|---|---|---|---|---|"]
    for run, ds, label in REP_SETS:
        r = met["replicates"].get(f"{run}|{ds}")
        if r is None or run == "negative":
            continue
        md.append(f"| {label} | {fmt(r['dreams_bits_0-0.01'])} | {fmt(r['ultrams_bits_0-0.01'])} | "
                  f"{fmt(r['dreams_bits_0.01-0.05'])} | {fmt(r['ultrams_bits_0.01-0.05'])} |")
    md += ["", "## 4. Negative mode (UltraMS only; DreaMS was trained on positive mode)", "",
           "Same tests on MassBank spectra in negative mode; UltraMS with all its peaks (m/z ≥ 50, incl. the base peak). "
           "For comparison the positive MassBank spectra scored the same way.", "",
           "| Test | Positive mode (MassBank) | Negative mode (MassBank) |", "|---|---|---|"]
    pos_syn, neg_syn = met["synthetic"]["MassBank"], met["synthetic"][NEG_SET]
    for cond in CORR:
        if cond in pos_syn and cond in neg_syn:
            md.append(f"| Spectrum level, {CORR_LABEL[cond]} (max) | {fmt(pos_syn[cond]['ultrams_all_max'])} | "
                      f"{fmt(neg_syn[cond]['ultrams_all_max'])} (n = {neg_syn[cond]['n']}) |")
    npl = met["peak_level"][NEG_SET].get("noise", {}).get("ultrams_all")
    ppl = met["peak_level"]["MassBank"].get("noise", {}).get("ultrams")
    if npl and ppl:
        md.append(f"| Peak level, + noise peaks | {fmt(ppl['auc'])} | {fmt(npl['auc'])} |")
    rn = met["replicates"].get("negative|MassBank negative replicates")
    rp = met["replicates"].get("run4|MassBank replicates")
    if rn and rp:
        md.append(f"| Replicates: intensity alone | {fmt(rp['intensity'])} | {fmt(rn['intensity'])} |")
        md.append(f"| Replicates: UltraMS bits alone | {fmt(rp['ultrams_bits'])} | {fmt(rn['ultrams_bits'])} |")
        md.append(f"| Replicates: intensity + UltraMS bits | {fmt(rp['cv_intensity_ultrams'])} | "
                  f"{fmt(rn['cv_intensity_ultrams'])} ({rn['n_singleton']} singletons / {rn['n_real']} real) |")
    md += ["", "## 5. How well UltraMS predicts hidden peaks (unmodified spectra, m/z ≥ 50)", "",
           "| Spectra | Peaks | Mean bits | Median bits | True leaf is top-1 |", "|---|---|---|---|---|"]
    for ds, q in met["quality"].items():
        md.append(f"| {ds} | {q['peaks']} | {q['mean_bits']:.2f} | {q['median_bits']:.2f} | {100 * q['top1']:.1f} % |")
    md += ["", "Blind guessing: 14.29 bits (20,000 leaves of 0.1 Da up to m/z 2000). DreaMS also has 20,000 classes "
           "(0.05 Da up to m/z 1000), so the mean bits are on a similar scale but not the same."]
    if ver:
        md += ["", "## 6. ONNX models", ""]
        for name, r in ver["results"].items():
            if r.get("size_mb") and "not kept" not in name:
                md.append(f"- {name}: {r['size_mb']} MB, mean abs. difference to PyTorch {r['mean_abs_diff_bits']:.3f} "
                          f"bits (99th percentile {r['p99_abs_diff_bits']:.3f}), noise detection AUC "
                          f"{r['noise_auc_exact']:.3f} (PyTorch {ver['results']['pytorch']['noise_auc_exact']:.3f}).")
    md.append("")
    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    (a.out / "metrics.json").write_text(json.dumps(met, indent=2, default=float), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

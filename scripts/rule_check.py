"""Check a fitted cleaning rule on the replicate groups of another run (data the rule was not fitted on).

For every replicate data set of the run (e.g. MassBank groups not used before, GNPS groups):
  * separation of singletons and reproducible peaks by intensity, bits and the rule (ROC-AUC),
  * what clean would remove: old (bits > max_bits), v1 (p(noise) > 0.5 or bits > max_bits) and v1.1 (the same, but
    peaks at or above strong_rel relative intensity are only flagged for review, never removed), at several
    thresholds, counted in peaks and in intensity,
  * calibration: does p(noise) mean the same here?
  * the same by instrument class and by intensity range (incl. peaks below 0.1 %, outside the fitted range),
  * how much a rule fitted on these data could do better (5-fold cross-validation by group).

Writes <run>/rule_check/summary.md, metrics.json and figures. numpy + matplotlib only.

    python scripts/rule_check.py --run results/run5 --rule results/cleaning_rule/rule.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import numpy as np

import cleaning_rule as cr
import pp_data as pp

INT_BINS = [(0, 0.001), (0.001, 0.003), (0.003, 0.01), (0.01, 0.05), (0.05, 1.01)]
CLASSES = ["QTOF/TOF", "Orbitrap/FT", "Ion trap", "Triple quad", "other"]


def rule_p(rule: dict, rel_raw, bits):
    z = rule["intercept"] + rule["c_log10_rel"] * np.log10(np.maximum(rel_raw, rule["rel_floor"])) + rule["c_bits"] * bits
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def auc(score, y):
    return pp.roc_auc(score[y == 0], score[y == 1]) if (y == 0).any() and (y == 1).any() else float("nan")


def decisions(rule: dict, rel, bits, p) -> dict:
    """Boolean 'remove' masks of the clean variants (and 'review' = flagged but kept, for v1.1)."""
    mb, strong = rule["max_bits"], rule.get("strong_rel", 0.05)
    out = {"old": (bits > mb, None)}
    for t in (0.5, 0.7, 0.9):
        flag = (p > t) | (bits > mb)
        if t == 0.5:
            out["v1"] = (flag, None)
        out[f"v1.1 ({t:g})"] = (flag & (rel < strong), flag & (rel >= strong))
    return out


def decision_stats(remove, review, y, rel) -> dict:
    r = cr.removal(remove, y)
    rep_int, sing_int = rel[y == 0].sum(), rel[y == 1].sum()
    r["repro_intensity_removed"] = float(rel[remove & (y == 0)].sum() / rep_int) if rep_int > 0 else float("nan")
    r["singleton_intensity_removed"] = float(rel[remove & (y == 1)].sum() / sing_int) if sing_int > 0 else float("nan")
    r["review"] = int(review.sum()) if review is not None else 0
    r["review_singletons"] = int((review & (y == 1)).sum()) if review is not None else 0
    return r


def check(d: dict, m: np.ndarray, rule: dict, refit: bool = True) -> dict:
    y, rel, bits = d["y"][m], d["rel_raw"][m], d["bits"][m].astype(float)
    p = rule_p(rule, rel, bits)
    dec = {k: decision_stats(rm, rv, y, rel) for k, (rm, rv) in decisions(rule, rel, bits, p).items()}
    out = {"n_groups": int(len(set(d["group"][m]))), "n_reproducible": int((y == 0).sum()),
           "n_singleton": int((y == 1).sum()),
           "auc_intensity": auc(-np.log10(np.maximum(rel, 1e-6)), y), "auc_bits": auc(bits, y), "auc_rule": auc(p, y),
           "decisions": dec, "old": dec["old"], "new": dec["v1.1 (0.5)"],
           "mean_p": float(p.mean()), "share_singleton": float(y.mean()),
           "recall_at_5_rule": cr.recall_at_fpr(p, y, 0.05) if (y == 1).any() and (y == 0).any() else float("nan")}
    if refit and len(set(d["group"][m])) >= 10 and (y == 1).sum() >= 50:
        X = np.column_stack([np.log10(np.maximum(rel, rule["rel_floor"])), bits])
        oof = cr.oof_predictions(X, y, d["group"][m])
        out["auc_refit_cv"] = auc(oof, y)
        out["recall_at_5_refit_cv"] = cr.recall_at_fpr(oof, y, 0.05)
        w = cr.fit_raw(X, y)
        out["refit_coef"] = {"intercept": float(w[0]), "c_log10_rel": float(w[1]), "c_bits": float(w[2])}
    return out


def calibration(p, y, edges=np.linspace(0, 1, 6)):
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & ((p < hi) if hi < 1 else (p <= hi))
        if m.sum() >= 30:
            rows.append({"bin": f"{lo:.1f}–{hi:.1f}", "n": int(m.sum()), "predicted": float(p[m].mean()),
                         "observed": float(y[m].mean())})
    return rows


def figure(d, m_ds, rule, inst, ds, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT, TEXT2, GRID

    y, rel, bits = d["y"][m_ds], d["rel_raw"][m_ds], d["bits"][m_ds].astype(float)
    p = rule_p(rule, rel, bits)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6), layout="constrained")
    for score, label, color in [(p, "rule v1 (not refitted)", BLUE), (-np.log10(np.maximum(rel, 1e-6)), "intensity alone", ORANGE),
                                (bits, "bits alone", AQUA)]:
        fpr, tpr = cr.curve(score, y)
        ax1.plot(fpr, tpr, color=color, linewidth=2, label=f"{label}: AUC {auc(score, y):.2f}")
    dec = decisions(rule, rel, bits, p)
    pts = [(dec["old"][0], f"old clean (bits > {rule['max_bits']:g})", "s"),
           (dec["v1.1 (0.5)"][0], "clean, --max-noise 0.5 (default)", "o"),
           (dec["v1.1 (0.9)"][0], "clean, --max-noise 0.9", "D")]
    xs = [cr.removal(f, y)["neg_removed"] for f, _, _ in pts]
    xmax = max(0.4, math.ceil((max(xs) + 0.05) * 10) / 10)
    placed = sorted(((cr.removal(f, y), lab, mk) for f, lab, mk in pts), key=lambda t: -t[0]["pos_removed"])
    for k, (r, label, marker) in enumerate(placed):
        ax1.plot(r["neg_removed"], r["pos_removed"], marker=marker, markersize=8, color=TEXT, markeredgecolor="white",
                 markeredgewidth=2, linestyle="none", zorder=5)
        ax1.annotate(label, (r["neg_removed"], r["pos_removed"]), xytext=(xmax * 0.42, 0.40 - 0.09 * k),
                     textcoords="data", fontsize=8, color=TEXT, va="center",
                     arrowprops={"arrowstyle": "-", "color": TEXT2, "linewidth": 0.8, "shrinkB": 5})
    ax1.set_xlim(0, xmax)
    ax1.set_ylim(0, 1.01)
    ticks = np.arange(0, xmax + 1e-9, 0.1)
    ax1.set_xticks(ticks, ["0"] + [f"{100 * t:.0f} %" for t in ticks[1:]])
    ax1.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], ["0", "20 %", "40 %", "60 %", "80 %", "100 %"])
    ax1.set_xlabel("reproducible peaks removed")
    ax1.set_ylabel("singleton peaks removed")
    ax1.set_title(f"{ds}: what would be removed?", loc="left")
    ax1.legend(frameon=False, fontsize=8, loc="lower right")

    ax2.plot([0, 1], [0, 1], color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
    ax2.text(0.62, 0.55, "perfectly calibrated", fontsize=8, color=TEXT2, rotation=38)
    ic = np.array([inst.get(s, "other") for s in d["sid"][m_ds]])
    for cls, color, marker in [("QTOF/TOF", BLUE, "o"), ("Orbitrap/FT", ORANGE, "s")]:
        mm = ic == cls
        rows = calibration(p[mm], y[mm])
        if len(rows) >= 2:
            ax2.plot([r["predicted"] for r in rows], [r["observed"] for r in rows], color=color, marker=marker,
                     linewidth=2, markersize=6, label=f"{cls} ({int(mm.sum())} peaks)")
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25 %", "50 %", "75 %", "100 %"])
    ax2.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", "25 %", "50 %", "75 %", "100 %"])
    ax2.set_xlabel("p(noise) from rule v1 (mean per bin)")
    ax2.set_ylabel("share of singletons (observed)")
    ax2.set_title("Does p(noise) mean the same here?", loc="left")
    ax2.legend(frameon=False, fontsize=8, loc="upper left")
    for ax in (ax1, ax2):
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def pct(x):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f} %"


def f2(x):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--rule", type=Path, default=Path("results/cleaning_rule/rule.json"))
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    out = a.out or a.run / "rule_check"
    rule = json.loads(a.rule.read_text(encoding="utf-8"))
    peaks = a.run / "peaks.csv" if (a.run / "peaks.csv").exists() else a.run / "peaks.csv.gz"
    d, _ = cr.read_peaks(peaks)
    if len(d.get("y", [])) == 0:
        print("no replicate peaks")
        return
    inst = cr.instrument_of(a.run / "scores.csv")
    ic_all = np.array([inst.get(s, "other") for s in d["sid"]])
    metrics = {"rule": str(a.rule), "rule_version": rule["version"], "datasets": {}}
    strong = rule.get("strong_rel", 0.05)
    md = [f"# Check of cleaning rule v{rule['version']} on `{a.run}`", "",
          f"- Rule fitted on `{rule['source']}`, applied unchanged. *Old clean*: bits > {rule['max_bits']:g}. "
          f"*v1*: p(noise) > 0.5 or bits > {rule['max_bits']:g}. *v1.1 (t)*: p(noise) > t or bits > "
          f"{rule['max_bits']:g}, but peaks with ≥ {100 * strong:g} % relative intensity are never removed, only "
          "flagged for review.",
          "- *Intensity removed* = share of the summed relative intensity of the reproducible (or singleton) peaks.",
          "- Singletons = peaks found in no other replicate; reproducible = found in at least half of the others; "
          "peaks with m/z ≥ 50. *Refit (CV)* = the same kind of rule fitted on these data, 5-fold cross-validation "
          "by group: how much better could a rule for these data be?", ""]
    for ds in sorted(set(d["dataset"]), key=lambda x: (x != "MassBank replicates", x)):
        m_ds = d["dataset"] == ds
        res = {"all": check(d, m_ds, rule)}
        for cls in CLASSES:
            mm = m_ds & (ic_all == cls)
            if (d["y"][mm] == 1).sum() >= 20 and (d["y"][mm] == 0).sum() >= 20:
                res[cls] = check(d, mm, rule)
        strata = []
        for lo, hi in INT_BINS:
            mm = m_ds & (d["rel_raw"] >= lo) & (d["rel_raw"] < hi)
            if mm.sum() == 0:
                continue
            c = check(d, mm, rule, refit=False)
            strata.append({"range": f"{100 * lo:g}–{100 * min(hi, 1):g} %", **c})
        p_all = rule_p(rule, d["rel_raw"][m_ds], d["bits"][m_ds].astype(float))
        cal = calibration(p_all, d["y"][m_ds], np.linspace(0, 1, 11))
        metrics["datasets"][ds] = {"by_class": res, "strata": strata, "calibration": cal}
        slug = re.sub(r"[^a-z0-9]+", "_", ds.lower()).strip("_")
        figure(d, m_ds, rule, inst, ds, out / "figures" / f"rule_check_{slug}.png")

        md += [f"## {ds}", "",
               "| Instrument class | Groups | Reproducible | Singletons | AUC intensity | AUC bits | AUC rule v1 | "
               "AUC refit (CV) | Singletons caught at 5 % loss: rule v1 / refit |", "|---|---|---|---|---|---|---|---|---|"]
        for k, r in res.items():
            md.append(f"| {'all' if k == 'all' else k} | {r['n_groups']} | {r['n_reproducible']} | {r['n_singleton']} | "
                      f"{f2(r['auc_intensity'])} | {f2(r['auc_bits'])} | {f2(r['auc_rule'])} | {f2(r.get('auc_refit_cv'))} | "
                      f"{pct(r['recall_at_5_rule'])} / {pct(r.get('recall_at_5_refit_cv'))} |")
        md += ["", "| Clean variant | Instrument class | Singletons removed | Reproducible removed | "
                   "Reproducible intensity removed | Singleton intensity removed | Flagged for review (of them singletons) |",
               "|---|---|---|---|---|---|---|"]
        for name in ["old", "v1", "v1.1 (0.5)", "v1.1 (0.7)", "v1.1 (0.9)"]:
            for k, r in res.items():
                dd = r["decisions"][name]
                md.append(f"| {name} | {k} | {pct(dd['pos_removed'])} | {pct(dd['neg_removed'])} | "
                          f"{pct(dd['repro_intensity_removed'])} | {pct(dd['singleton_intensity_removed'])} | "
                          f"{dd['review']} ({dd['review_singletons']}) |")
        md += ["", "| Relative intensity | Reproducible | Singletons | Share of singletons | Mean p(noise) | "
                   "AUC bits | v1.1 (0.5): singletons / reproducible removed |", "|---|---|---|---|---|---|---|"]
        for s in strata:
            md.append(f"| {s['range']} | {s['n_reproducible']} | {s['n_singleton']} | {pct(s['share_singleton'])} | "
                      f"{pct(s['mean_p'])} | {f2(s['auc_bits'])} | {pct(s['new']['pos_removed'])} / "
                      f"{pct(s['new']['neg_removed'])} |")
        md += ["", "| p(noise) | Peaks | Mean p(noise) | Observed share of singletons |", "|---|---|---|---|"]
        md += [f"| {c['bin']} | {c['n']} | {c['predicted']:.2f} | {c['observed']:.2f} |" for c in cal]
        if "refit_coef" in res["all"]:
            rc = res["all"]["refit_coef"]
            md += ["", f"Refit on these data (all classes): intercept {rc['intercept']:.3f}, log10 intensity "
                       f"{rc['c_log10_rel']:.3f}, bits {rc['c_bits']:.3f} (rule v1: {rule['intercept']:.3f}, "
                       f"{rule['c_log10_rel']:.3f}, {rule['c_bits']:.3f})."]
        md += ["", f"![{ds}](figures/rule_check_{slug}.png)", ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

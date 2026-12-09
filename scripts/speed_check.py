"""Faster scoring: does hiding several peaks per pass give the same answers as hiding one?

Reads a run scored with score_spectra.py --mask-modes (extra columns bits_<mode> in peaks.csv, seconds per mode in
the shards' timing_modes.json) and compares every mode with the reference (mode 1, one hidden peak per pass):
  * speed: time per spectrum and speed-up,
  * agreement: deviation of the exact bits, correlation,
  * quality: peak-level ROC-AUC for added noise peaks (synthetic benchmark) and for singleton peaks in replicate
    groups (bits alone and cleaning rule v1), spectrum-level AUC (max bits, clean vs. noise),
  * clean: share of peaks with the same decision as with the reference, singletons/reproducible peaks removed.
A mode is "equivalent" if no AUC drops by more than --max-loss against the reference.

Writes <run>/speed_check/summary.md, metrics.json and a figure. numpy + matplotlib only.

    python scripts/speed_check.py --run results/run6 --shards shards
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

LOW_MASS = 50.0


def auc(neg, pos):
    neg, pos = np.asarray(neg, float), np.asarray(pos, float)
    neg, pos = neg[np.isfinite(neg)], pos[np.isfinite(pos)]
    return pp.roc_auc(neg, pos) if neg.size and pos.size else float("nan")


def rule_p(rule, rel, bits):
    z = rule["intercept"] + rule["c_log10_rel"] * np.log10(np.maximum(rel, rule["rel_floor"])) + rule["c_bits"] * bits
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def clean_remove(rule, rel, bits, threshold=None):
    t = rule["default_threshold"] if threshold is None else threshold
    flag = (rule_p(rule, rel, bits) > t) | (bits > rule["max_bits"])
    return flag & (rel < rule.get("strong_rel", 0.05))


def load(run: Path):
    path = run / "peaks.csv" if (run / "peaks.csv").exists() else run / "peaks.csv.gz"
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        modes = ["1"] + [c[5:] for c in rd.fieldnames if c.startswith("bits_") and not c.startswith("bits_tol")]
        cols = defaultdict(list)
        for r in rd:
            if r["scored"] != "1" or float(r["mz"]) < LOW_MASS:
                continue
            cols["dataset"].append(r["dataset"])
            cols["condition"].append(r["condition"])
            cols["sid"].append(r["sid"])
            cols["rel"].append(float(r["rel_intensity"]))
            cols["injected"].append(r["injected"] == "1")
            cols["label"].append(r["label"])
            for m in modes:
                cols[f"b:{m}"].append(float(r["bits"] if m == "1" else r[f"bits_{m}"]))
    return modes, {k: np.asarray(v) for k, v in cols.items()}


def timing(run: Path, shards: Path | None):
    if shards is not None and shards.exists():
        tot, n = defaultdict(float), 0
        for f in sorted(shards.glob("*/timing_modes.json")):
            t = json.loads(f.read_text())
            n += t["spectra"]
            for m, sec in t["seconds"].items():
                tot[m] += sec
        if n:
            out = {"spectra": n, "seconds": dict(tot)}
            (run / "timing_modes.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
            return out
    f = run / "timing_modes.json"
    return json.loads(f.read_text()) if f.exists() else None


def evaluate(modes, d, rule):
    ref = d["b:1"]
    res = {}
    syn = sorted({ds for ds, c in zip(d["dataset"], d["condition"]) if c in ("noise", "noise_weak")})
    reps = sorted({ds for ds, c in zip(d["dataset"], d["condition"]) if c == "replicate"})
    for m in modes:
        b = d[f"b:{m}"]
        ok = np.isfinite(b) & np.isfinite(ref)
        r = {"mean_abs_diff": float(np.mean(np.abs(b[ok] - ref[ok]))), "mean_diff": float(np.mean(b[ok] - ref[ok])),
             "p99_abs_diff": float(np.quantile(np.abs(b[ok] - ref[ok]), 0.99)),
             "pearson_r": float(np.corrcoef(b[ok], ref[ok])[0, 1]), "auc": {}}
        for ds in syn:
            for cond in ("noise", "noise_weak"):
                mm = (d["dataset"] == ds) & (d["condition"] == cond)
                if mm.any():
                    r["auc"][f"{ds} {cond}, peaks"] = auc(b[mm & ~d["injected"]], b[mm & d["injected"]])
            # spectrum level: max bits per spectrum, clean vs. noise
            mx = defaultdict(lambda: -np.inf)
            for sid, cond, ds_, v in zip(d["sid"], d["condition"], d["dataset"], b):
                if ds_ == ds and cond in ("clean", "noise") and np.isfinite(v):
                    mx[(cond, sid)] = max(mx[(cond, sid)], v)
            clean = [v for (c, _), v in mx.items() if c == "clean"]
            noise = [v for (c, _), v in mx.items() if c == "noise"]
            if clean and noise:
                r["auc"][f"{ds} noise, spectra (max bits)"] = auc(clean, noise)
        r["clean"] = {}
        for ds in reps:
            mm = (d["dataset"] == ds) & np.isin(d["label"], ["real", "singleton"])
            y = d["label"][mm] == "singleton"
            r["auc"][f"{ds}, bits"] = auc(b[mm][~y], b[mm][y])
            p = rule_p(rule, d["rel"][mm], b[mm])
            r["auc"][f"{ds}, rule v1"] = auc(p[~y], p[y])
            rm = clean_remove(rule, d["rel"][mm], b[mm])
            rm_ref = clean_remove(rule, d["rel"][mm], ref[mm])
            r["clean"][ds] = {"singletons_removed": float(rm[y].mean()), "reproducible_removed": float(rm[~y].mean()),
                              "same_decision": float((rm == rm_ref).mean())}
        res[m] = r
    return res


def figure(modes, d, res, tim, best, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT, TEXT2, GRID

    sec = tim["seconds"] if tim else {}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6), layout="constrained")
    keys = [k for k in res["1"]["auc"] if k.endswith("noise, peaks") or k.endswith(", rule v1")][:4]
    others = modes[1:]
    ax1.axvspan(-0.01, 0.01, color="#eef2f7", zorder=0)
    ax1.axvline(0, color=TEXT2, linewidth=1)
    for j, (k, color, marker) in enumerate(zip(keys, [BLUE, ORANGE, AQUA, TEXT], ["o", "s", "D", "^"])):
        xs = [res[m]["auc"][k] - res["1"]["auc"][k] for m in others]
        ys = np.arange(len(others)) + (j - (len(keys) - 1) / 2) * 0.14
        ax1.plot(xs, ys, color=color, marker=marker, linewidth=0, markersize=7,
                 label=k.replace(", peaks", ": added peaks").replace(", rule v1", ": singletons (rule v1)"))
    ax1.set_yticks(np.arange(len(others)),
                   [f"{m}  ({sec['1'] / sec[m]:.1f}× faster)" if sec.get(m) else m for m in others])
    ax1.invert_yaxis()
    lim = max(0.015, max(abs(res[m]["auc"][k] - res["1"]["auc"][k]) for m in others for k in keys) * 1.15)
    ax1.set_xlim(-lim, lim)
    ax1.set_xlabel("change in ROC-AUC against one hidden peak per pass (shaded: ± 0.01)")
    ax1.set_title("Faster, but still as good?", loc="left")
    ax1.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    ax1.grid(axis="x", color=GRID, linewidth=0.8)

    ref, b = d["b:1"], d[f"b:{best}"]
    ok = np.isfinite(ref) & np.isfinite(b)
    h = ax2.hist2d(ref[ok], b[ok], bins=[np.linspace(0, 25, 51)] * 2, cmap="Blues", cmin=1,
                   norm=matplotlib.colors.LogNorm())
    ax2.plot([0, 25], [0, 25], color=TEXT2, linestyle=(0, (4, 3)), linewidth=1)
    ax2.set_xlabel("bits, one hidden peak per pass")
    ax2.set_ylabel(f"bits, mode {best}")
    ax2.set_title(f"Peak by peak: mode {best} against the reference", loc="left")
    fig.colorbar(h[3], ax=ax2, label="peaks")
    for ax in (ax1, ax2):
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--shards", type=Path, default=None)
    ap.add_argument("--rule", type=Path, default=Path("results/cleaning_rule/rule.json"))
    ap.add_argument("--max-loss", type=float, default=0.01)
    ap.add_argument("--show", default=None, help="mode for the peak-by-peak plot (default: fastest equivalent mode)")
    a = ap.parse_args()
    out = a.run / "speed_check"
    modes, d = load(a.run)
    if len(modes) < 2:
        print("only one mode, nothing to compare")
        return
    rule = json.loads(a.rule.read_text(encoding="utf-8"))
    tim = timing(a.run, a.shards)
    res = evaluate(modes, d, rule)
    sec = tim["seconds"] if tim else {}
    n_spec = tim["spectra"] if tim else 0
    equivalent = []
    for m in modes[1:]:
        losses = [res["1"]["auc"][k] - res[m]["auc"][k] for k in res["1"]["auc"]
                  if np.isfinite(res["1"]["auc"][k]) and np.isfinite(res[m]["auc"][k])]
        res[m]["max_auc_loss"] = float(max(losses)) if losses else float("nan")
        if losses and max(losses) <= a.max_loss:
            equivalent.append(m)
    speed = {m: (sec["1"] / sec[m]) if sec.get(m) else float("nan") for m in modes}
    best = max(equivalent, key=lambda m: speed[m]) if equivalent else max(modes[1:], key=lambda m: -res[m]["max_auc_loss"])

    md = [f"# Faster scoring: several hidden peaks per pass (`{a.run}`)", "",
          "- Mode **1** = one hidden peak per pass (reference). **iG** = peaks split into G groups by m/z order "
          "(every G-th peak), one pass per group. **rG** = G random groups.",
          f"- A mode counts as equivalent if no ROC-AUC below drops by more than {a.max_loss:g} against mode 1.",
          f"- {n_spec} spectra; peaks with m/z ≥ 50; exact bits.", "",
          "| Mode | Seconds per spectrum | Speed-up | Mean deviation of the bits | Mean shift | 99th percentile | "
          "Pearson r | Largest AUC loss | Equivalent |", "|---|---|---|---|---|---|---|---|---|"]
    for m in modes:
        r = res[m]
        sps = sec[m] / n_spec if sec.get(m) and n_spec else float("nan")
        loss = "–" if m == "1" else f"{r['max_auc_loss']:+.3f}"
        verdict = "reference" if m == "1" else ("yes" if m in equivalent else "no")
        md.append(f"| {m} | {sps:.2f} | {speed[m]:.1f}× | {r['mean_abs_diff']:.2f} | {r['mean_diff']:+.2f} | "
                  f"{r['p99_abs_diff']:.2f} | {r['pearson_r']:.3f} | {loss} | {verdict} |")
    md += ["", "| ROC-AUC | " + " | ".join(modes) + " |", "|---|" + "---|" * len(modes)]
    for k in res["1"]["auc"]:
        md.append(f"| {k} | " + " | ".join(f"{res[m]['auc'][k]:.3f}" for m in modes) + " |")
    if res["1"]["clean"]:
        md += ["", "| clean (default) | " + " | ".join(modes) + " |", "|---|" + "---|" * len(modes)]
        for ds in res["1"]["clean"]:
            for k, lab in [("singletons_removed", "singletons removed"), ("reproducible_removed", "reproducible removed"),
                           ("same_decision", "same decision as mode 1")]:
                md.append(f"| {ds}: {lab} | " + " | ".join(f"{100 * res[m]['clean'][ds][k]:.1f} %" for m in modes) + " |")
    md += ["", f"Fastest equivalent mode: **{best if best in equivalent else 'none'}**"
               + (f" ({speed[best]:.1f}× faster)." if best in equivalent else "."), "",
           "![Speed and quality](figures/speed_check.png)", ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps({"modes": modes, "speedup": speed, "timing": tim, "results": res,
                                                  "equivalent": equivalent, "best": best}, indent=2), encoding="utf-8")
    figure(modes, d, res, tim, a.show or best, out / "figures" / "speed_check.png")
    print("\n".join(md))


if __name__ == "__main__":
    main()

"""Run 13: finding noise without the model? Intensity above the spectrum's floor and chemistry.

Runs 4, 5 and 11 found that the bits of DreaMS (and of the much better predictor UltraMS) add only a little over
intensity when it comes to real noise. Run 13 asks whether that limit lies in the task or in the features: can a few
numbers that need no model at all do the same job? All of them come from the spectrum itself:

  * intensity above the spectrum's floor: log10(intensity / weakest peak of the same spectrum), a stand-in for the
    signal-to-noise ratio, which relative intensity (to the base peak) does not measure;
  * chemistry, from m/z and the precursor m/z only (no formula, no structure):
      - mass defect against the precursor's, scaled by m/z (a fragment keeps part of the precursor's atoms);
      - is the loss to the precursor a possible neutral formula? (distance from the CHNOPS mass-defect band);
      - links to other peaks by common neutral losses (H2O, NH3, CO, CO2, hexose ...) and 13C isotope partners;
      - share of mass differences (< 150 Da) to heavier peaks that no neutral formula can have.

Questions:
  1. Real noise (replicate groups of runs 4 and 5): fitted on the run-4 MassBank groups, tested unchanged on the
     run-5 MassBank and GNPS groups, against intensity alone and intensity + DreaMS bits (rule v1, refitted on the
     same peaks). Two kinds of models: a logistic rule (portable to .NET like rule v1) and gradient boosting (how
     much the features carry at most).
  2. Added peaks (synthetic, run 4): do the chemistry features alone (no intensity, the added peaks copy real
     intensities) find added noise peaks and the fragments of a second compound (chimeric)?

numpy, scikit-learn, matplotlib; no model, no download. Writes summary.md, metrics.json, rule_v2_candidate.json and
figures/ into --out.

    python scripts/noise_features.py --results results --out results/run13
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve

LOW_MASS = 50.0
ISO = 1.003355                      # 13C - 12C
REL_FLOOR = 1e-3                    # as rule v1: intensities below 0.1 % count as 0.1 %
BAD_TOL = 0.002                     # a mass difference this far (Da) outside the CHNOPS band counts as impossible
# common neutral losses (monoisotopic masses): CH3, CH4, NH3, H2O, HCN, CO, C2H4, CH2O, CH3OH, H2S, C2H2O, C3H6,
# HNCO, CO2, C2H4O / CH3CHO, HCOOH, C4H8, N(CH3)3, C2H4O2, SO3, H3PO4, pentose, deoxyhexose, hexose, glucuronic acid
LOSSES = np.array([15.023475, 16.0313, 17.026549, 18.010565, 27.010899, 27.994915, 28.0313, 30.010565, 32.026215,
                   34.005479, 42.010565, 42.04695, 43.005814, 43.989829, 44.026215, 46.005479, 56.0626, 59.073499,
                   60.021129, 79.956815, 97.976895, 132.042259, 146.057909, 162.052824, 176.032088])

CONTEXT = ["li", "li_floor", "li_median", "log_n_peaks", "rank_share"]
CHEM = ["mz_share", "above_precursor", "md_dev", "loss_out", "iso_parent", "iso_child", "links_up", "links_down",
        "loss_common", "bad_diff_share", "good_link_int", "bad_link_int", "n_heavier"]
# control for the synthetic test: where a peak sits (m/z relative to the precursor) is partly an artifact of how the
# chimeric spectra were built (fragments of a random second compound, all below the first precursor)
CHEM_NO_POSITION = [c for c in CHEM if c not in ("mz_share", "above_precursor")]
# the portable rule: logistic regression on a few transformed features (see rule_features)
RULE_V2 = ["li", "li_floor", "log_n_peaks", "abs_md_dev", "loss_out_capped", "loss_impossible", "bad_diff_share0",
           "iso_parent", "links", "good_link_int"]
RULE_V2_TEXT = {
    "li": "log10 relative intensity (floor 0.1 %)",
    "li_floor": "log10(intensity / weakest peak of the spectrum)",
    "log_n_peaks": "log10 number of peaks in the spectrum",
    "abs_md_dev": "|mass defect − precursor mass defect × m/z / precursor m/z| (Da)",
    "loss_out_capped": "distance of the loss to the precursor from the CHNOPS band (Da, capped at 0.05)",
    "loss_impossible": "loss to the precursor more than 0.002 Da outside the CHNOPS band (0/1)",
    "bad_diff_share0": "share of mass differences < 150 Da to heavier peaks outside the CHNOPS band (0 if none)",
    "iso_parent": "a stronger peak 1.00336 Da below (this peak is a 13C isotope) (0/1)",
    "links": "number of common neutral losses linking the peak to heavier and lighter peaks",
    "good_link_int": "log10(0.001 + summed relative intensity of heavier peaks linked by a possible loss < 150 Da)",
    "bits": "DreaMS bits, exact (one hidden peak per pass)",
}
INT_BINS = [(0.0, 0.01, "< 1 %"), (0.01, 0.05, "1–5 %"), (0.05, 1.01, "≥ 5 %")]
SYN_SETS = ["MassBank", "GNPS", "GNPS gold"]
SYN_CONDS = {"noise": "+ noise peaks", "noise_weak": "+ weak noise peaks (0.5–3 %)", "chimeric": "chimeric (2 molecules)"}


# --------------------------------------------------------------------------- chemistry helpers

def mass_defect_band(nmax: int = 1200):
    """Lowest and highest mass defect of a plausible neutral CHNOPS formula, per nominal mass (0 ... nmax).
    Plausible: hydrogen at most 2C + N + P + 3, element ratios as in the 'seven golden rules' (generous)."""
    m = dict(C=12.0, H=1.00782503207, N=14.0030740048, O=15.99491461956, S=31.97207100, P=30.97376163)
    lo, hi = np.full(nmax + 1, np.inf), np.full(nmax + 1, -np.inf)
    c = np.arange(0, 86)[:, None]
    for n in range(11):
        for o in range(26):
            for s in range(4):
                for p in range(3):
                    h = np.arange(0, 2 * 85 + n + p + 4)[None, :]
                    ok = h <= 2 * c + n + p + 3
                    ok &= np.where(c >= 1, (h <= 3.1 * c + 4) & (o <= 1.2 * c + 2) & (n <= 1.3 * c + 1)
                                   & (s <= 0.8 * c + 1) & (p <= 0.3 * c + 1),
                                   (h <= 4) & (o <= 4) & (n <= 2) & (s <= 1) & (p <= 1))
                    ok &= (c + h + n + o + s + p) > 0
                    mass = c * m["C"] + h * m["H"] + n * m["N"] + o * m["O"] + s * m["S"] + p * m["P"]
                    nom = c * 12 + h + n * 14 + o * 16 + s * 32 + p * 31
                    sel = ok & (nom <= nmax)
                    nn = np.broadcast_to(nom, sel.shape)[sel]
                    md = (mass - nom)[sel]
                    np.minimum.at(lo, nn, md)
                    np.maximum.at(hi, nn, md)
    return lo, hi


BAND_LO, BAND_HI = mass_defect_band()


def band_distance(delta: np.ndarray) -> np.ndarray:
    """Distance (Da) of a neutral mass from the CHNOPS band; 0 = some plausible formula has this mass.
    The nominal mass is unknown for large defects, so the three nearest nominal masses are tried."""
    delta = np.asarray(delta, float)
    best = np.full(delta.shape, np.inf)
    for k in (-1, 0, 1):
        n = np.clip(np.round(delta).astype(int) + k, 1, len(BAND_LO) - 1)
        md = delta - n
        best = np.minimum(best, np.where(md < BAND_LO[n], BAND_LO[n] - md, np.where(md > BAND_HI[n], md - BAND_HI[n], 0.0)))
    return np.where(delta < 0.9, np.nan, best)


def tol(mz):
    return 0.003 + 10e-6 * np.asarray(mz, float)


def spectrum_features(mz: np.ndarray, rel: np.ndarray, prec: float) -> dict:
    """Features of every peak of one spectrum, from its own peaks and precursor m/z only."""
    n = mz.size
    f = {}
    rel = np.maximum(rel, 1e-9)
    f["li"] = np.log10(np.maximum(rel, REL_FLOOR))
    f["li_floor"] = np.log10(rel / rel.min())
    f["li_median"] = np.log10(rel / np.median(rel))
    f["log_n_peaks"] = np.full(n, math.log10(n))
    f["rank_share"] = (np.argsort(np.argsort(-rel)) + 0.5) / n
    f["mz_share"] = mz / prec
    f["above_precursor"] = (mz > prec + 0.5).astype(float)
    md, mdp = mz - np.round(mz), prec - round(prec)
    f["md_dev"] = md - mdp * mz / prec
    f["loss_out"] = band_distance(prec - mz)
    d = mz[None, :] - mz[:, None]            # d[i, j] = m/z of peak j minus m/z of peak i
    t = tol(mz)[:, None]
    f["iso_parent"] = ((np.abs(d + ISO) < t) & (rel[None, :] > rel[:, None])).any(1).astype(float)
    f["iso_child"] = ((np.abs(d - ISO) < t) & (rel[None, :] < rel[:, None])).any(1).astype(float)
    up, down = np.zeros(n), np.zeros(n)
    for loss in LOSSES:
        up += (np.abs(d - loss) < t).any(1)
        down += (np.abs(d + loss) < t).any(1)
    f["links_up"], f["links_down"] = up, down
    f["loss_common"] = (np.abs((prec - mz)[:, None] - LOSSES[None, :]) < tol(prec)).any(1).astype(float)
    heavier = (d > 0.9) & (d < 150)
    bd = band_distance(np.where(heavier, d, 0.0))
    bad, good = heavier & (bd > BAD_TOL), heavier & (bd <= BAD_TOL)
    nh = heavier.sum(1)
    f["n_heavier"] = nh.astype(float)
    f["bad_diff_share"] = np.where(nh > 0, bad.sum(1) / np.maximum(nh, 1), np.nan)
    f["good_link_int"] = np.log10(1e-3 + (good * rel[None, :]).sum(1))
    f["bad_link_int"] = np.log10(1e-3 + (bad * rel[None, :]).sum(1))
    # transformed features of the portable rule
    f["abs_md_dev"] = np.abs(f["md_dev"])
    lo = np.nan_to_num(f["loss_out"], nan=0.0)
    f["loss_out_capped"] = np.minimum(lo, 0.05)
    f["loss_impossible"] = (lo > BAD_TOL).astype(float)
    f["bad_diff_share0"] = np.nan_to_num(f["bad_diff_share"], nan=0.0)
    f["links"] = up + down
    return f


# --------------------------------------------------------------------------- data

def opener(path: Path):
    if path.exists():
        return open(path, encoding="utf-8")
    return gzip.open(str(path) + ".gz", "rt", encoding="utf-8")


def read_run(run_dir: Path, datasets: set, conditions: set | None = None) -> dict:
    """Peaks of the chosen data sets with features; one entry per array, aligned by peak."""
    meta = {}
    with open(run_dir / "scores.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            meta[r["sid"]] = (float(r["precursor_mz"]), r["instrument_class"])
    spectra = defaultdict(list)
    with opener(run_dir / "peaks.csv") as fh:
        for r in csv.DictReader(fh):
            if r["dataset"] not in datasets or (conditions and r["condition"] not in conditions):
                continue
            spectra[r["sid"]].append(r)
    cols = defaultdict(list)
    for sid, rows in spectra.items():
        if sid not in meta:
            continue
        prec, inst = meta[sid]
        mz = np.array([float(r["mz"]) for r in rows])
        rel = np.array([float(r["rel_intensity"]) for r in rows])
        feats = spectrum_features(mz, rel, prec)
        for k, v in feats.items():
            cols[k].append(v)
        cols["mz"].append(mz)
        cols["rel"].append(rel)
        cols["bits"].append(np.array([float(r["bits"]) if r["scored"] == "1" else np.nan for r in rows]))
        cols["use"].append(np.array([r["scored"] == "1" and float(r["mz"]) >= LOW_MASS for r in rows]))
        cols["label"].append(np.array([r["label"] for r in rows], dtype=object))
        cols["injected"].append(np.array([r["injected"] == "1" for r in rows]))
        for key, val in (("dataset", rows[0]["dataset"]), ("condition", rows[0]["condition"]),
                         ("group", rows[0]["group"]), ("base", rows[0]["base"]), ("sid", sid), ("instrument", inst)):
            cols[key].append(np.array([val] * len(rows), dtype=object))
    return {k: np.concatenate(v) for k, v in cols.items()}


def subset(d: dict, m: np.ndarray) -> dict:
    return {k: v[m] for k, v in d.items()}


def matrix(d: dict, names: list) -> np.ndarray:
    return np.column_stack([d[n].astype(float) for n in names])


# --------------------------------------------------------------------------- models and metrics

def make_model(kind: str):
    if kind == "logistic":
        return LogisticRegression(max_iter=3000, C=1.0)
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, min_samples_leaf=50,
                                          l2_regularization=1.0, early_stopping=False, random_state=0)


class Model:
    """Standardizes (logistic) and fills missing values with the training median, then fits."""

    def __init__(self, kind: str, names: list):
        self.kind, self.names = kind, names

    def fit(self, d: dict, y: np.ndarray):
        x = matrix(d, self.names)
        self.median = np.nanmedian(x, axis=0)
        x = np.where(np.isfinite(x), x, self.median)
        self.mu, self.sd = x.mean(0), x.std(0) + 1e-9
        self.m = make_model(self.kind).fit((x - self.mu) / self.sd if self.kind == "logistic" else x, y)
        return self

    def score(self, d: dict) -> np.ndarray:
        x = matrix(d, self.names)
        x = np.where(np.isfinite(x), x, self.median)
        return self.m.predict_proba((x - self.mu) / self.sd if self.kind == "logistic" else x)[:, 1]

    def raw_coefficients(self) -> dict:
        w = self.m.coef_[0] / self.sd
        b = float(self.m.intercept_[0] - (self.m.coef_[0] * self.mu / self.sd).sum())
        return {"intercept": b, **{n: float(c) for n, c in zip(self.names, w)}}


def auc(score, y) -> float:
    score, y = np.asarray(score, float), np.asarray(y)
    ok = np.isfinite(score)
    if ok.sum() == 0 or len(set(y[ok])) < 2:
        return float("nan")
    return float(roc_auc_score(y[ok], score[ok]))


def recall_at(score, y, fpr=0.05) -> float:
    """Share of positives caught when a share fpr of the negatives is flagged. Ties are split evenly (the ROC curve
    is interpolated), so a score with many equal values, e.g. intensity at the 0.1 % floor, is not penalized."""
    if (y == 0).sum() == 0 or (y == 1).sum() == 0:
        return float("nan")
    f, t, _ = roc_curve(y, score)
    return float(np.interp(fpr, f, t))


def removal_curve(score, y):
    f, t, _ = roc_curve(y, score)
    return f, t


def grouped_folds(groups: np.ndarray, k: int = 5, seed: int = 0) -> np.ndarray:
    uniq = np.unique(groups)
    rng = np.random.default_rng(seed)
    fold_of = dict(zip(uniq, rng.permutation(len(uniq)) % k))
    return np.array([fold_of[g] for g in groups])


def oof_scores(kind, names, d, y, folds) -> np.ndarray:
    out = np.zeros(len(y))
    for f in np.unique(folds):
        tr, te = folds != f, folds == f
        out[te] = Model(kind, names).fit(subset(d, tr), y[tr]).score(subset(d, te))
    return out


def bootstrap_diff(s_a, s_b, y, groups, n=400, seed=0):
    """95 % interval of AUC(a) - AUC(b), resampling whole replicate groups."""
    rng = np.random.default_rng(seed)
    uniq = np.unique(groups)
    idx_of = {g: np.flatnonzero(groups == g) for g in uniq}
    diffs = []
    for _ in range(n):
        idx = np.concatenate([idx_of[g] for g in rng.choice(uniq, size=uniq.size, replace=True)])
        if len(set(y[idx])) < 2:
            continue
        diffs.append(roc_auc_score(y[idx], s_a[idx]) - roc_auc_score(y[idx], s_b[idx]))
    return [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))]


def calibration(p, y, edges=np.linspace(0, 1, 11)):
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & ((p < hi) if hi < 1 else (p <= hi))
        if m.sum() >= 30:
            rows.append({"bin": f"{lo:.1f}–{hi:.1f}", "n": int(m.sum()), "predicted": float(p[m].mean()),
                         "observed": float(y[m].mean())})
    return rows


# --------------------------------------------------------------------------- formatting

def f2(x):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.2f}"


def f3(x):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.3f}"


def pct(x):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f} %"


def style(ax, grid=True):
    from make_figures import GRID
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if grid:
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)


# --------------------------------------------------------------------------- part 1: replicates

VARIANTS = [
    # key, label, kind, features
    ("intensity", "intensity alone", "logistic", ["li"]),
    ("rule_v1", "intensity + DreaMS bits (rule v1, refitted)", "logistic", ["li", "bits"]),
    ("floor", "intensity + intensity above the floor", "logistic", ["li", "li_floor"]),
    ("rule_v2", "rule v2 candidate: intensity, floor, chemistry (logistic, no model)", "logistic", RULE_V2),
    ("rule_v2_bits", "rule v2 candidate + DreaMS bits (logistic)", "logistic", RULE_V2 + ["bits"]),
    ("gb_chem", "gradient boosting: intensity context + chemistry (no model)", "gb", CONTEXT + CHEM),
    ("gb_bits", "gradient boosting: intensity context + DreaMS bits", "gb", CONTEXT + ["bits"]),
    ("gb_all", "gradient boosting: intensity context + chemistry + DreaMS bits", "gb", CONTEXT + CHEM + ["bits"]),
]


def replicates(results: Path, out: Path, metrics: dict, md: list):
    t0 = time.time()
    r4 = read_run(results / "run4", {"MassBank replicates"})
    r5 = read_run(results / "run5", {"MassBank replicates", "GNPS replicates"})

    def labelled(d):
        m = d["use"] & np.isin(d["label"], ["real", "singleton"])
        s = subset(d, m)
        s["y"] = (s["label"] == "singleton").astype(int)
        return s

    train = labelled(r4)
    r5 = labelled(r5)
    tests = {"MassBank, new groups (run 5)": subset(r5, r5["dataset"] == "MassBank replicates"),
             "GNPS (run 5)": subset(r5, r5["dataset"] == "GNPS replicates")}
    print(f"replicates read and featurized in {time.time() - t0:.0f} s")
    folds = grouped_folds(train["group"])
    res = {"train": {"n_reproducible": int((train["y"] == 0).sum()), "n_singleton": int(train["y"].sum()),
                     "n_groups": int(len(np.unique(train["group"])))},
           "tests": {k: {"n_reproducible": int((v["y"] == 0).sum()), "n_singleton": int(v["y"].sum()),
                         "n_groups": int(len(np.unique(v["group"])))} for k, v in tests.items()},
           "variants": {}}
    scores = {name: {} for name in tests}
    fitted = {}
    for key, label, kind, names in VARIANTS:
        oof = oof_scores(kind, names, train, train["y"], folds)
        model = Model(kind, names).fit(train, train["y"])
        fitted[key] = model
        r = {"label": label, "kind": kind, "features": names,
             "cv_run4": {"auc": auc(oof, train["y"]), "recall_at_5": recall_at(oof, train["y"])}}
        for name, d in tests.items():
            s = model.score(d)
            scores[name][key] = s
            r[name] = {"auc": auc(s, d["y"]), "recall_at_5": recall_at(s, d["y"])}
        res["variants"][key] = r
        print(f"  {label}: CV {r['cv_run4']['auc']:.3f}, " +
              ", ".join(f"{n} {r[n]['auc']:.3f}" for n in tests))

    # intervals for the differences that matter
    res["differences"] = {}
    for name, d in tests.items():
        res["differences"][name] = {
            f"{a} - {b}": {"diff": auc(scores[name][a], d["y"]) - auc(scores[name][b], d["y"]),
                           "ci95": bootstrap_diff(scores[name][a], scores[name][b], d["y"], d["group"])}
            for a, b in [("rule_v2", "rule_v1"), ("gb_chem", "gb_bits"), ("gb_all", "gb_chem"),
                         ("rule_v2_bits", "rule_v2"), ("floor", "rule_v1")]}

    # by intensity range, by instrument class
    strata, classes = {}, {}
    for name, d in tests.items():
        rows = []
        for lo, hi, lab in INT_BINS:
            m = (d["rel"] >= lo) & (d["rel"] < hi)
            row = {"range": lab, "n_reproducible": int((d["y"][m] == 0).sum()), "n_singleton": int(d["y"][m].sum()),
                   "auc_bits": auc(d["bits"][m], d["y"][m])}
            for key in ("rule_v1", "rule_v2", "gb_chem", "gb_all"):
                row[f"auc_{key}"] = auc(scores[name][key][m], d["y"][m])
            rows.append(row)
        strata[name] = rows
        crow = []
        for cls in ("QTOF/TOF", "Orbitrap/FT"):
            m = d["instrument"] == cls
            if d["y"][m].sum() >= 50 and (d["y"][m] == 0).sum() >= 50:
                crow.append({"class": cls, "n_reproducible": int((d["y"][m] == 0).sum()), "n_singleton": int(d["y"][m].sum()),
                             **{f"auc_{k}": auc(scores[name][k][m], d["y"][m])
                                for k in ("intensity", "rule_v1", "rule_v2", "gb_chem", "gb_all")}})
        classes[name] = crow
    res["by_intensity"], res["by_instrument"] = strata, classes

    # calibration of the portable rule, its coefficients, importance in the boosted model
    res["calibration_rule_v2"] = {name: calibration(scores[name]["rule_v2"], d["y"]) for name, d in tests.items()}
    coef = fitted["rule_v2"].raw_coefficients()
    rule = {"version": "2-candidate", "source": "results/run4 (MassBank replicate groups), run 13",
            "kind": "logistic", "p_noise": "1 / (1 + exp(-(intercept + sum(c_i * x_i))))",
            "intercept": coef.pop("intercept"), "coefficients": coef,
            "features": {n: RULE_V2_TEXT[n] for n in RULE_V2}, "rel_floor": REL_FLOOR,
            "mass_tolerance": "0.003 Da + 10 ppm (links, isotopes)", "bad_tolerance_da": BAD_TOL,
            "neutral_losses": LOSSES.tolist(),
            "band": "neutral CHNOPS formulas, C <= 85, N <= 10, O <= 25, S <= 3, P <= 2, H <= 2C+N+P+3, "
                    "H/C <= 3.1, O/C <= 1.2, N/C <= 1.3, S/C <= 0.8, P/C <= 0.3 (with small allowances)",
            "note": "Candidate only: fitted on mostly QTOF MassBank groups; not used by clean yet."}
    (out / "rule_v2_candidate.json").write_text(json.dumps(rule, indent=2), encoding="utf-8")
    name0 = "MassBank, new groups (run 5)"
    imp = permutation_importance(fitted["gb_chem"].m, np.where(np.isfinite(matrix(tests[name0], CONTEXT + CHEM)),
                                 matrix(tests[name0], CONTEXT + CHEM), fitted["gb_chem"].median),
                                 tests[name0]["y"], scoring="roc_auc", n_repeats=3, random_state=0)
    res["importance_gb_chem"] = sorted(([n, float(v)] for n, v in zip(CONTEXT + CHEM, imp.importances_mean)),
                                       key=lambda t: -t[1])
    metrics["replicates"] = res
    figure_replicates(tests, scores, res, out / "figures" / "replicates.png")

    # --- summary
    v = res["variants"]
    md += ["## 1. Real noise: replicate groups", "",
           f"Fitted on the run-4 MassBank groups ({res['train']['n_groups']} groups, "
           f"{res['train']['n_singleton']} singletons / {res['train']['n_reproducible']} reproducible peaks), tested "
           "unchanged on the run-5 groups. Singleton = found in no other replicate; reproducible = found in at least "
           "half of the others; scored peaks with m/z ≥ 50 (as in runs 4 and 5). *Caught at 5 %*: share of the "
           "singletons removed when 5 % of the reproducible peaks are removed.", "",
           "| Features | Model | Run 4 (CV by group) | " + " | ".join(f"{n}: AUC" for n in tests) + " | " +
           " | ".join(f"{n}: caught at 5 %" for n in tests) + " |",
           "|---|---|---|" + "---|" * (2 * len(tests))]
    for key, label, kind, _ in VARIANTS:
        r = v[key]
        md.append(f"| {label} | {kind} | {f3(r['cv_run4']['auc'])} | " +
                  " | ".join(f3(r[n]["auc"]) for n in tests) + " | " +
                  " | ".join(pct(r[n]["recall_at_5"]) for n in tests) + " |")
    md += ["", "Test groups: " + "; ".join(f"{n}: {t['n_groups']} groups, {t['n_singleton']} singletons / "
                                           f"{t['n_reproducible']} reproducible" for n, t in res["tests"].items()) + ".",
           "", "| Difference in AUC (95 % interval, groups resampled) | " + " | ".join(tests) + " |",
           "|---|" + "---|" * len(tests)]
    for pair in res["differences"][name0]:
        md.append(f"| {pair} | " + " | ".join(
            f"{res['differences'][n][pair]['diff']:+.3f} ({res['differences'][n][pair]['ci95'][0]:+.3f} to "
            f"{res['differences'][n][pair]['ci95'][1]:+.3f})" for n in tests) + " |")
    md += ["", "**By intensity** (AUC within the range):", "",
           "| Data | Range | Singletons / reproducible | Bits alone | Rule v1 (intensity + bits) | Rule v2 candidate (no model) | "
           "Boosting, no model | Boosting + bits |", "|---|---|---|---|---|---|---|---|"]
    for n, rows in strata.items():
        for r in rows:
            md.append(f"| {n} | {r['range']} | {r['n_singleton']} / {r['n_reproducible']} | {f3(r['auc_bits'])} | "
                      f"{f3(r['auc_rule_v1'])} | {f3(r['auc_rule_v2'])} | {f3(r['auc_gb_chem'])} | {f3(r['auc_gb_all'])} |")
    md += ["", "**By instrument class:**", "",
           "| Data | Class | Singletons / reproducible | Intensity | Rule v1 | Rule v2 candidate | Boosting, no model | Boosting + bits |",
           "|---|---|---|---|---|---|---|---|"]
    for n, rows in classes.items():
        for r in rows:
            md.append(f"| {n} | {r['class']} | {r['n_singleton']} / {r['n_reproducible']} | {f3(r['auc_intensity'])} | "
                      f"{f3(r['auc_rule_v1'])} | {f3(r['auc_rule_v2'])} | {f3(r['auc_gb_chem'])} | {f3(r['auc_gb_all'])} |")
    md += ["", "**Rule v2 candidate** (logistic, raw units; `rule_v2_candidate.json`): intercept "
           f"{rule['intercept']:.3f}; " + "; ".join(f"`{k}` {c:+.3f}" for k, c in rule["coefficients"].items()) + ".", "",
           "| Feature | Meaning |", "|---|---|"]
    md += [f"| `{n}` | {RULE_V2_TEXT[n]} |" for n in RULE_V2]
    md += ["", "**Calibration of the rule v2 candidate** (predicted p(noise) vs. observed share of singletons):", "",
           "| p(noise) | " + " | ".join(f"{n}: peaks, predicted, observed" for n in tests) + " |", "|---|" + "---|" * len(tests)]
    bins = sorted({c["bin"] for n in tests for c in res["calibration_rule_v2"][n]})
    for b in bins:
        cells = []
        for n in tests:
            c = next((c for c in res["calibration_rule_v2"][n] if c["bin"] == b), None)
            cells.append("–" if c is None else f"{c['n']}, {c['predicted']:.2f}, {c['observed']:.2f}")
        md.append(f"| {b} | " + " | ".join(cells) + " |")
    md += ["", "**What carries the boosted model without bits** (permutation importance, drop in AUC on the run-5 "
           "MassBank groups):", "", "| Feature | Drop in AUC |", "|---|---|"]
    md += [f"| `{n}` | {x:.4f} |" for n, x in res["importance_gb_chem"][:10]]
    md += ["", "![Real noise: singletons removed against reproducible peaks removed](figures/replicates.png)", ""]


def figure_replicates(tests, scores, res, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT, TEXT2

    curves = [("intensity", "intensity alone", TEXT2, (0, (4, 3))), ("rule_v1", "intensity + DreaMS bits (rule v1)", ORANGE, "-"),
              ("rule_v2", "rule v2 candidate, no model", BLUE, "-"), ("gb_all", "boosting: no-model features + bits", AQUA, "-")]
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), layout="constrained")
    for ax, (name, d) in zip(axes[:2], tests.items()):
        for key, label, color, ls in curves:
            x, y = removal_curve(scores[name][key], d["y"])
            ax.plot(x, y, color=color, linestyle=ls, linewidth=2,
                    label=f"{label}: AUC {res['variants'][key][name]['auc']:.2f}")
        ax.axvline(0.05, color=TEXT2, linewidth=0.8, linestyle=":")
        ax.set_xlim(0, 0.3)
        ax.set_ylim(0, 1.0)
        ax.set_xticks([0, 0.05, 0.1, 0.2, 0.3], ["0", "5 %", "10 %", "20 %", "30 %"])
        ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], ["0", "20 %", "40 %", "60 %", "80 %", "100 %"])
        ax.set_xlabel("reproducible peaks removed")
        ax.set_ylabel("singleton peaks removed")
        ax.set_title(f"{name}: what would be removed?", loc="left", fontsize=11)
        ax.legend(frameon=False, fontsize=8, loc="lower right")
        style(ax)
    ax = axes[2]
    keys = [("auc_bits", "bits alone", TEXT2), ("auc_rule_v1", "rule v1 (intensity + bits)", ORANGE),
            ("auc_rule_v2", "rule v2 candidate (no model)", BLUE)]
    labels, xpos = [], []
    for i, (name, rows) in enumerate(res["by_intensity"].items()):
        for j, r in enumerate(rows):
            x0 = i * 4 + j
            labels.append(f"{r['range']}\n{'MassBank' if 'MassBank' in name else 'GNPS'}")
            xpos.append(x0)
            for k, (key, lab, color) in enumerate(keys):
                ax.bar(x0 + (k - 1) * 0.26, r[key], width=0.24, color=color, label=lab if (i, j) == (0, 0) else None)
    ax.axhline(0.5, color=TEXT2, linewidth=0.8)
    ax.set_ylim(0.45, 1.0)
    ax.set_xticks(xpos, labels, fontsize=8)
    ax.set_ylabel("ROC-AUC within the intensity range")
    ax.set_title("At the same intensity", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=1)
    style(ax)
    ax.grid(axis="x", visible=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------- part 2: added peaks

def synthetic(results: Path, out: Path, metrics: dict, md: list):
    t0 = time.time()
    d = read_run(results / "run4", set(SYN_SETS), set(SYN_CONDS))
    d = subset(d, d["use"])
    print(f"synthetic spectra read and featurized in {time.time() - t0:.0f} s")
    res = {}
    for ds in SYN_SETS:
        for cond in SYN_CONDS:
            m = (d["dataset"] == ds) & (d["condition"] == cond)
            s = subset(d, m)
            y = s["injected"].astype(int)
            if y.sum() < 50:
                continue
            folds = grouped_folds(s["base"], k=2)   # never train and test on copies of the same spectrum
            r = {"n_added": int(y.sum()), "n_original": int((y == 0).sum()),
                 "auc_bits": auc(s["bits"], y),
                 "auc_position": auc(-s["mz_share"], y),
                 "auc_abs_md_dev": auc(s["abs_md_dev"], y),
                 "auc_loss_out": auc(np.nan_to_num(s["loss_out"], nan=0.0), y),
                 "auc_bad_diff_share": auc(s["bad_diff_share0"], y),
                 "auc_links": auc(-s["links"], y)}
            r["auc_chem"] = auc(oof_scores("gb", CHEM, s, y, folds), y)
            r["auc_chem_no_position"] = auc(oof_scores("gb", CHEM_NO_POSITION, s, y, folds), y)
            r["auc_chem_bits"] = auc(oof_scores("gb", CHEM + ["bits"], s, y, folds), y)
            res.setdefault(ds, {})[cond] = r
            print(f"  {ds} {cond}: bits {r['auc_bits']:.3f}, chemistry {r['auc_chem']:.3f} "
                  f"(without position {r['auc_chem_no_position']:.3f}), both {r['auc_chem_bits']:.3f}")
    metrics["synthetic"] = res
    figure_synthetic(res, out / "figures" / "added_peaks.png")
    md += ["## 2. Added peaks (synthetic, run 4)", "",
           "Added vs. original peaks in the same spectra (scored peaks, m/z ≥ 50), pooled ROC-AUC. The chemistry "
           "features get **no intensity**: added noise peaks copy the spectrum's own intensities, weak noise peaks are "
           "weak by construction. *Chemistry*: gradient boosting on the chemistry features, 2-fold "
           "cross-validation by source spectrum; *without position*: the same without m/z relative to the precursor. "
           "*Position alone*: lower m/z relative to the precursor = more suspicious. Single features need no fitting.", "",
           "| Data | Added | Added / original peaks | DreaMS bits | Position alone | Chemistry without position | "
           "Chemistry | Chemistry + bits | \\|mass-defect deviation\\| alone |",
           "|---|---|---|---|---|---|---|---|---|"]
    for ds, conds in res.items():
        for cond, r in conds.items():
            md.append(f"| {ds} | {SYN_CONDS[cond]} | {r['n_added']} / {r['n_original']} | {f3(r['auc_bits'])} | "
                      f"{f3(r['auc_position'])} | {f3(r['auc_chem_no_position'])} | {f3(r['auc_chem'])} | "
                      f"{f3(r['auc_chem_bits'])} | {f3(r['auc_abs_md_dev'])} |")
    md += ["", "Caveats: the added noise peaks sit at uniformly random m/z, so their mass defect is random too. That is "
           "the easy case for a mass-defect check (as noted in runs 1 and 2), not a model of real noise. The "
           "chimeric peaks are real fragments of another library compound, but of a *random* one: its mass defect has "
           "nothing to do with the first precursor's, and its fragments all lie below that precursor (hence part of "
           "the signal from position alone). Co-isolated compounds lie within about 1 Da of the precursor and have "
           "similar mass defects; run 10a built such spectra on MassSpecGym and is the fairer test (not repeated "
           "here).", "",
           "![Added peaks: DreaMS bits against the chemistry features](figures/added_peaks.png)", ""]


def figure_synthetic(res, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT2

    fig, ax = plt.subplots(figsize=(11, 4.2), layout="constrained")
    keys = [("auc_bits", "DreaMS bits", ORANGE), ("auc_chem_no_position", "chemistry without position, no intensity, no model", BLUE),
            ("auc_chem_bits", "all chemistry + bits", AQUA)]
    labels, xpos = [], []
    x0 = 0
    for ds, conds in res.items():
        for cond, r in conds.items():
            labels.append(f"{ds}\n{ {'noise': '+ noise', 'noise_weak': '+ weak noise', 'chimeric': 'chimeric'}[cond]}")
            xpos.append(x0)
            for k, (key, lab, color) in enumerate(keys):
                ax.bar(x0 + (k - 1) * 0.27, r[key], width=0.25, color=color, label=lab if x0 == 0 else None)
            x0 += 1
        x0 += 0.5
    ax.axhline(0.5, color=TEXT2, linewidth=0.8)
    ax.set_ylim(0.4, 1.0)
    ax.set_xticks(xpos, labels, fontsize=8)
    ax.set_ylabel("ROC-AUC, added vs. original peaks")
    ax.set_title("Added peaks: model surprise against chemistry from m/z alone", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=3)
    style(ax)
    ax.grid(axis="x", visible=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=Path("results"))
    ap.add_argument("--out", type=Path, default=Path("results/run13"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    metrics = {"band_tolerance_da": BAD_TOL, "low_mass": LOW_MASS}
    md = ["# Run 13: noise without the model? Intensity above the floor and chemistry", "",
          "- No model is run: the features come from the stored peaks of runs 4 and 5 (m/z, relative intensity, "
          "precursor m/z). The DreaMS bits are those of runs 4 and 5 (exact, one hidden peak per pass).",
          "- *Intensity above the floor*: log10 of the intensity over the weakest peak of the same spectrum. "
          "*Chemistry*: mass defect against the precursor's, whether the loss to the precursor and the mass "
          "differences to heavier peaks are possible for a neutral CHNOPS formula, links by common neutral losses "
          "and 13C isotopes (tolerance 0.003 Da + 10 ppm). No formula or structure is used.",
          "- *Rule v2 candidate*: logistic regression on ten such features (no bits), fitted on the run-4 groups, "
          "portable like rule v1. *Boosting*: gradient boosting on all features, to see how much they carry.", ""]
    replicates(a.results, a.out, metrics, md)
    synthetic(a.results, a.out, metrics, md)
    md.insert(1, f"\n*Computed in {time.time() - t0:.0f} s, no model.*")
    (a.out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (a.out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

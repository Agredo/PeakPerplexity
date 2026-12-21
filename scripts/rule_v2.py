"""Cleaning rule v2: which peaks are noise, without any model (run 13; ported to .NET in run 14).

Every feature comes from the spectrum itself: m/z, intensity relative to the base peak and the precursor m/z.
No formula, no structure, no DreaMS bits. The rule is a logistic regression fitted in run 13
(scripts/noise_features.py) on the MassBank replicate groups of run 4; its coefficients are in
results/run13/rule_v2_candidate.json.

  p(noise) = 1 / (1 + exp(-(intercept + sum_i c_i * x_i)))

over ten features (RULE_V2): intensity, intensity above the spectrum's weakest peak, number of peaks, mass defect
against the precursor's, whether the loss to the precursor and the mass differences to heavier peaks are possible for
a neutral CHNOPS formula, 13C isotope partner, links by common neutral losses, and the intensity of heavier peaks
linked by a possible loss.

Like rule v1 (clean v1.1), clean v2 removes a peak with m/z >= 50 if p(noise) > threshold, never the base peak, and
only flags peaks at or above 5 % relative intensity ('review'). As in training, the features are computed on at most
the 200 most intense peaks of a spectrum (pp_data.cap_peaks); clean removes the weaker rest ('cap').

numpy only. Writes the test vectors for the .NET port:

    python scripts/rule_v2.py --vectors dotnet/tests/PeakPerplexity.Tests/testdata/noise_rule_v2.json
    python scripts/rule_v2.py --check dotnet/tests/PeakPerplexity.Tests/testdata/noise_rule_v2.json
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
ISO = 1.003355                      # 13C - 12C
REL_FLOOR = 1e-3                    # as rule v1: intensities below 0.1 % count as 0.1 %
BAD_TOL = 0.002                     # a mass difference this far (Da) outside the CHNOPS band counts as impossible
MAX_PEAKS = 200                     # features are computed on at most the 200 most intense peaks (as in training)
STRONG_REL = 0.05                   # peaks at or above 5 % are only flagged, never removed (as clean v1.1)
BAND_MAX = 1200                     # largest nominal mass of the band
RULE_PATH = Path(__file__).resolve().parent.parent / "results" / "run13" / "rule_v2_candidate.json"
# common neutral losses (monoisotopic masses): CH3, CH4, NH3, H2O, HCN, CO, C2H4, CH2O, CH3OH, H2S, C2H2O, C3H6,
# HNCO, CO2, C2H4O / CH3CHO, HCOOH, C4H8, N(CH3)3, C2H4O2, SO3, H3PO4, pentose, deoxyhexose, hexose, glucuronic acid
LOSSES = np.array([15.023475, 16.0313, 17.026549, 18.010565, 27.010899, 27.994915, 28.0313, 30.010565, 32.026215,
                   34.005479, 42.010565, 42.04695, 43.005814, 43.989829, 44.026215, 46.005479, 56.0626, 59.073499,
                   60.021129, 79.956815, 97.976895, 132.042259, 146.057909, 162.052824, 176.032088])

RULE_V2 = ["li", "li_floor", "log_n_peaks", "abs_md_dev", "loss_out_capped", "loss_impossible", "bad_diff_share0",
           "iso_parent", "links", "good_link_int"]


# --------------------------------------------------------------------------- chemistry

def mass_defect_band(nmax: int = BAND_MAX):
    """Lowest and highest mass defect of a plausible neutral CHNOPS formula, per nominal mass (0 ... nmax).
    Plausible: C <= 85, N <= 10, O <= 25, S <= 3, P <= 2, hydrogen at most 2C + N + P + 3, element ratios as in the
    'seven golden rules' (generous); without carbon at most H4, O4, N2, S1, P1. Nominal masses no formula reaches
    keep lo = +inf, hi = -inf."""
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
    """Distance (Da) of a neutral mass from the CHNOPS band; 0 = some plausible formula has this mass; NaN below
    0.9 Da. The nominal mass is unknown for large defects, so the three nearest nominal masses are tried."""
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
    """Features of every peak of one spectrum, from its own peaks and precursor m/z only (peaks sorted by m/z)."""
    mz = np.asarray(mz, float)
    n = mz.size
    f = {}
    rel = np.maximum(np.asarray(rel, float), 1e-9)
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
    # transformed features of the logistic rule
    f["abs_md_dev"] = np.abs(f["md_dev"])
    lo = np.nan_to_num(f["loss_out"], nan=0.0)
    f["loss_out_capped"] = np.minimum(lo, 0.05)
    f["loss_impossible"] = (lo > BAD_TOL).astype(float)
    f["bad_diff_share0"] = np.nan_to_num(f["bad_diff_share"], nan=0.0)
    f["links"] = up + down
    return f


# --------------------------------------------------------------------------- the rule

def load_rule(path: Path = RULE_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def probability(rule: dict, f: dict) -> np.ndarray:
    """p(noise) per peak; summed in the order of RULE_V2, as in .NET."""
    z = np.full(len(f["li"]), float(rule["intercept"]))
    for name in RULE_V2:
        z = z + rule["coefficients"][name] * f[name]
    return 1.0 / (1.0 + np.exp(-z))


def cap_order(rel: np.ndarray, n: int = MAX_PEAKS) -> np.ndarray:
    """Indices of the n most intense peaks, in m/z order (as pp_data.cap_peaks: stable sort by intensity)."""
    if rel.size <= n:
        return np.arange(rel.size)
    return np.sort(np.argsort(rel, kind="stable")[-n:])


def decide(rule: dict, mz: np.ndarray, rel: np.ndarray, prec: float, threshold: float = 0.5,
           strong: float = STRONG_REL):
    """Per peak: 'keep', 'noise' (removed), 'review' (suspicious but strong, kept) or 'cap' (beyond the 200 most
    intense peaks, removed), and p(noise) (NaN where not decided). The base peak and peaks below m/z 50 are kept.
    Peaks sorted by m/z; rel relative to the base peak."""
    mz, rel = np.asarray(mz, float), np.asarray(rel, float)
    out = np.array(["keep"] * mz.size, dtype=object)
    p_all = np.full(mz.size, np.nan)
    if mz.size == 0:
        return out, p_all
    idx = cap_order(rel)
    out[np.setdiff1d(np.arange(mz.size), idx)] = "cap"
    f = spectrum_features(mz[idx], rel[idx], prec)
    p = probability(rule, f)
    base = idx[int(np.argmax(rel[idx]))]
    for j, i in enumerate(idx):
        if i == base or mz[i] < LOW_MASS:
            continue
        p_all[i] = p[j]
        if p[j] > threshold:
            out[i] = "review" if rel[i] >= strong else "noise"
    return out, p_all


# --------------------------------------------------------------------------- test vectors for .NET

def _read_spectra(run_dir: Path, dataset: str, n: int) -> list[dict]:
    """The first n spectra of a data set in a run's peaks.csv(.gz), with their precursor m/z."""
    prec = {}
    with open(run_dir / "scores.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            prec[r["sid"]] = float(r["precursor_mz"])
    path = run_dir / "peaks.csv.gz"
    spectra = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["dataset"] != dataset:
                continue
            if r["sid"] not in spectra and len(spectra) >= n:
                break
            spectra[r["sid"]].append((float(r["mz"]), float(r["rel_intensity"])))
    return [{"id": sid, "precursor_mz": prec[sid], "mz": [m for m, _ in pk], "rel": [x for _, x in pk]}
            for sid, pk in spectra.items() if sid in prec]


def build_vectors(results: Path) -> dict:
    rule = load_rule()
    spectra = _read_spectra(results / "run4", "MassBank replicates", 8) + _read_spectra(results / "run5", "GNPS replicates", 4)
    # one spectrum with more than 200 peaks (cap), made from a GNPS one: copies shifted by +0.3 Da at a tenth of the
    # intensity
    big = max(spectra, key=lambda s: len(s["mz"]))
    mz = np.concatenate([big["mz"], np.asarray(big["mz"]) + 0.3])
    rel = np.concatenate([big["rel"], np.asarray(big["rel"]) * 0.1])
    order = np.argsort(mz, kind="stable")
    spectra.append({"id": big["id"] + "+shifted", "precursor_mz": big["precursor_mz"],
                    "mz": mz[order].tolist(), "rel": rel[order].tolist()})
    cases = []
    for s in spectra:
        mz, rel = np.asarray(s["mz"]), np.asarray(s["rel"])
        decision, p = decide(rule, mz, rel, s["precursor_mz"], threshold=0.5)
        idx = cap_order(rel)
        f = spectrum_features(mz[idx], rel[idx], s["precursor_mz"])
        cases.append({**s, "capped": idx.tolist(),
                      "features": {k: f[k].tolist() for k in RULE_V2},
                      "p": [None if math.isnan(x) else float(x) for x in p],
                      "decision": decision.tolist()})
    band = {"lo": [None if math.isinf(x) else float(x) for x in BAND_LO],
            "hi": [None if math.isinf(x) else float(x) for x in BAND_HI]}
    doc = {"version": 2, "source": "results/run13/rule_v2_candidate.json, scripts/rule_v2.py",
           "threshold": 0.5, "strong_rel": STRONG_REL, "min_mz": LOW_MASS, "max_peaks": MAX_PEAKS,
           "intercept": rule["intercept"], "coefficients": rule["coefficients"], "features": RULE_V2,
           "losses": LOSSES.tolist(), "band": band, "spectra": cases}
    return doc


def _close(a, b, tol=1e-10) -> bool:
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_close(a[k], b[k], tol) for k in a)
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(a))
    return a == b


def check_vectors(path: Path, results: Path) -> bool:
    """True if the committed vectors still match this code and rule (floats within 1e-10, the rest exactly)."""
    old = json.loads(path.read_text(encoding="utf-8"))
    new = build_vectors(results)
    ok = _close(new, old)
    print(f"{path}: {'up to date' if ok else 'OUT OF DATE, regenerate with --vectors'}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vectors", type=Path, help="write .NET test vectors to this JSON file")
    ap.add_argument("--check", type=Path, help="check that the .NET test vectors in this file are up to date")
    ap.add_argument("--results", type=Path, default=Path(__file__).resolve().parent.parent / "results")
    a = ap.parse_args()
    if a.vectors:
        doc = build_vectors(a.results)
        a.vectors.write_text(json.dumps(doc, indent=1), encoding="utf-8")
        print(f"{len(doc['spectra'])} spectra, {sum(len(c['mz']) for c in doc['spectra'])} peaks -> {a.vectors}")
    if a.check and not check_vectors(a.check, a.results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

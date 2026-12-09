"""Which library spectra should a curator look at? (since run 8)

Combines the model's view (strong peaks flagged by clean v1.1, from library_report.py) with two checks that do not
use the model at all:
  * mass check: does the precursor m/z match the stated compound and adduct? (exact mass from the record, else from
    the formula, else from SMILES/InChI with RDKit; tolerance 0.02 Da + 20 ppm, 0.6 Da for low-resolution instruments)
  * strong peak far above the precursor: a peak with >= 5 % intensity more than 10 Da above the precursor cannot be a
    fragment of it (isotopes stay within a few Da).
If spectra with many flagged peaks fail these independent checks much more often than other spectra, the flags point
to real errors. The review list ranks spectra by how many signals agree.

Writes <out>/summary.md, review_list.csv, metrics.json and figures.

    python scripts/review_list.py --runs results/run7 results/run8 --meta library_meta.csv.gz --out results/review
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

PROTON = 1.007276
ELECTRON = 0.000549
ION = {"H": PROTON, "Na": 22.989218, "K": 38.963158, "Li": 7.015455, "NH4": 18.033823, "Ag": 106.904544}
NEUTRAL = {"H2O": 18.010565, "NH3": 17.026549, "CO2": 43.989829, "CO": 27.994915, "CH3OH": 32.026215,
           "MeOH": 32.026215, "ACN": 41.026549, "HCOOH": 46.005479, "FA": 46.005479, "CH3COOH": 60.021129,
           "HAc": 60.021129, "C2H4O2": 60.021129}
LOW_RES = {"Ion trap", "Triple quad", "other"}
FAR_ABOVE = 10.0
STRONG = 0.05


def adduct_shift(adduct: str, mass: float) -> float | None:
    """m/z of [adduct] for a neutral monoisotopic mass, singly charged positive ions; None if not understood.
    Groups that are neither a known ion nor an abbreviation are read as formulas (in-source losses like -C6H10O5)."""
    m = re.fullmatch(r"(\d*)M((?:[+-]\d*[A-Za-z0-9]+)*)", adduct.strip())
    if not m:
        return None
    total = (int(m.group(1)) if m.group(1) else 1) * mass
    terms = re.findall(r"([+-])(\d*)([A-Za-z][A-Za-z0-9]*)", m.group(2))
    if not terms:  # "M": a permanently charged cation or a radical cation
        return total - ELECTRON
    for sign, n, grp in terms:
        k = int(n) if n else 1
        val = ION.get(grp, NEUTRAL.get(grp))
        if val is None:
            val = formula_mass(grp)
        if val is None:
            return None
        total += (1 if sign == "+" else -1) * k * val
    return total


_ISO: dict[str, float] = {}


def formula_mass(formula: str) -> float | None:
    f = re.sub(r"[+-]\d*$", "", formula.strip()).strip("[]")
    if not f or not re.fullmatch(r"([A-Z][a-z]?\d*)+", f):
        return None
    try:
        from rdkit import Chem
        pt = Chem.GetPeriodicTable()
    except ImportError:
        return None
    total = 0.0
    for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", f):
        if el not in _ISO:
            try:
                _ISO[el] = pt.GetMostCommonIsotopeMass(el)
            except Exception:
                return None
        total += _ISO[el] * (int(n) if n else 1)
    return total


def structure_mass(smiles: str, inchi: str) -> float | None:
    """Monoisotopic mass of the largest component (salts and solvents dropped); for a charged structure the mass of
    the neutral atoms, so that adduct 'M' gives the cation's m/z."""
    try:
        from rdkit import Chem, RDLogger
        from rdkit.Chem import Descriptors
        RDLogger.DisableLog("rdApp.*")
    except ImportError:
        return None
    for src, parse in ((inchi, Chem.MolFromInchi), (smiles, Chem.MolFromSmiles)):
        src = (src or "").strip()
        if not src or src.lower() in ("n/a", "na", "none", "nan", "-"):
            continue
        if parse is Chem.MolFromInchi and not src.startswith("InChI="):
            continue
        mol = parse(src)
        if mol is None:
            continue
        frags = Chem.GetMolFrags(mol, asMols=True)
        mol = max(frags, key=lambda f: f.GetNumHeavyAtoms())
        return Descriptors.ExactMolWt(mol) + ELECTRON * Chem.GetFormalCharge(mol)
    return None


ALTERNATIVES = ["M+H", "M+Na", "M+K", "M+NH4", "M", "M+H-H2O", "M+H-2H2O", "M+H-NH3", "M+Li", "2M+H", "2M+Na",
                "M+ACN+H", "M+CH3OH+H"]


def mass_check(meta: dict) -> dict:
    """Expected precursor m/z from the stated compound and adduct, its deviation from the stated precursor m/z, and,
    if it does not fit, a common adduct or the M+1 isotope that would fit."""
    # the formula first: some records hold the average molecular weight in the exact mass field
    mass, source = (formula_mass(meta["formula"]) if meta.get("formula") else None), "formula"
    if mass is None:
        mass, source = structure_mass(meta.get("smiles", ""), meta.get("inchi", "")), "structure"
    stated = None
    try:
        v = float(meta.get("exactmass") or "nan")
        stated = v if math.isfinite(v) and v > 0 else None
    except ValueError:
        pass
    exact_mass_off = bool(mass and stated and abs(stated - mass) > 0.01)
    if mass is None and stated:
        mass, source = stated, "exact mass"
    if mass is None or not meta.get("adduct"):
        return {"checked": False, "exact_mass_off": exact_mass_off, "stated_mass": stated, "mass": mass}
    exp = adduct_shift(meta["adduct"], mass)
    if exp is None:
        return {"checked": False, "exact_mass_off": exact_mass_off, "stated_mass": stated, "mass": mass}
    prec = float(meta["precursor_mz"])
    coarse = abs(prec * 10 - round(prec * 10)) < 1e-6  # stated with at most one decimal
    low_res = meta.get("instrument_class") in LOW_RES or coarse
    tol = 0.6 if low_res else 0.02 + 20e-6 * prec
    delta = prec - exp
    out = {"checked": True, "expected": exp, "delta": delta, "mismatch": abs(delta) > tol, "kind": "",
           "fits_instead": "", "mass_source": source, "tolerance": tol, "exact_mass_off": exact_mass_off,
           "stated_mass": stated, "mass": mass}
    if not out["mismatch"]:
        return out
    if not low_res and abs(delta - 1.00336) <= tol:
        out["kind"] = "isotope peak as precursor"
        return out
    out["kind"] = "does not match"
    for alt in ALTERNATIVES:
        if alt == meta["adduct"]:
            continue
        e2 = adduct_shift(alt, mass)
        if e2 is not None and abs(prec - e2) <= tol:
            out["fits_instead"] = f"[{alt}]+"
            break
    return out


def strong_far_above(path: Path, sids: set[str]) -> dict[str, tuple[int, float]]:
    """Per spectrum: number of peaks >= 5 % more than 10 Da above the precursor, and the strongest of them."""
    prec = {}
    out = {}
    opener = gzip.open if path.suffix == ".gz" else open
    scores = path.parent / "scores.csv"
    with open(scores, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["sid"] in sids:
                prec[r["sid"]] = float(r["precursor_mz"])
    with opener(path, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            sid = r["sid"]
            if sid not in prec or r["condition"] != "library":
                continue
            rel = float(r["rel_intensity"])
            if rel >= STRONG and float(r["mz"]) > prec[sid] + FAR_ABOVE:
                n, mx = out.get(sid, (0, 0.0))
                out[sid] = (n + 1, max(mx, rel))
    return out


def figure(groups_stats, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, TEXT2, GRID

    libs = list(groups_stats)
    fig, axes = plt.subplots(1, len(libs), figsize=(6 * len(libs), 4.2), layout="constrained", squeeze=False)
    for ax, lib in zip(axes[0], libs):
        gs = groups_stats[lib]
        labels = [g["group"] for g in gs]
        x = np.arange(len(labels))
        ax.bar(x - 0.2, [g["mismatch_share"] for g in gs], width=0.38, color=BLUE,
               label="precursor m/z does not fit the compound")
        ax.bar(x + 0.2, [g["far_above_share"] for g in gs], width=0.38, color=ORANGE,
               label="strong peak > 10 Da above the precursor")
        for xi, g in zip(x, gs):
            ax.text(xi, -0.1, f"{g['spectra']:,} spectra", ha="center", va="top", fontsize=7.5, color=TEXT2,
                    transform=ax.get_xaxis_transform())
        ax.set_xticks(x, labels)
        ax.set_xlabel("strong peaks flagged by PeakPerplexity", labelpad=20)
        ax.set_ylabel("share of the spectra")
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
        ax.set_title(lib, loc="left")
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0][0].legend(frameon=False, fontsize=8, loc="upper left")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def example_spectra(review: list[dict], out_dir: Path) -> dict[str, str]:
    """Per library up to three spectra from the top of the list, one per kind of finding."""
    from library_report import read_peaks, figure_examples
    rule = json.loads(Path("results/cleaning_rule/rule.json").read_text(encoding="utf-8"))
    figs = {}
    for lib in sorted({r["library"] for r in review}):
        rl = [r for r in review if r["library"] == lib]
        picks, used = [], set()
        for title, want in [("precursor m/z does not fit", lambda r: "precursor m/z does not fit" in r["signals"]),
                            ("isotope peak as precursor", lambda r: "isotope" in r["signals"]),
                            ("strong peaks above the precursor", lambda r: "> 10 Da" in r["signals"]
                             and not r["mass_mismatch"]),
                            ("many flagged peaks only", lambda r: r["n_signals"] == 1)]:
            hit = next((r for r in rl if want(r) and r["sid"] not in used), None)
            if hit and len(picks) < 3:
                picks.append((title, hit))
                used.add(hit["sid"])
        if not picks:
            continue
        by_file = defaultdict(set)
        for _, r in picks:
            by_file[r["peaks_file"]].add(r["sid"])
        peaks = {}
        for f, sids in by_file.items():
            peaks.update(read_peaks(Path(f), sids))
        slug = re.sub(r"[^a-z0-9]+", "_", lib.lower()).strip("_")
        path = out_dir / f"review_examples_{slug}.png"
        figure_examples(picks, peaks, rule, path)
        figs[lib] = path.name
    return figs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, nargs="+", required=True)
    ap.add_argument("--meta", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("results/review"))
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()
    import matplotlib.ticker  # noqa: F401  (used in figure)

    with gzip.open(a.meta, "rt", encoding="utf-8") as fh:
        meta = {r["sid"]: r for r in csv.DictReader(fh)}
    rows = []
    for run in a.runs:
        spec_csv = run / "library" / "spectra.csv"
        if not spec_csv.exists():
            print(f"{run}: no library report, skipped")
            continue
        with open(spec_csv, encoding="utf-8") as fh:
            lib_rows = list(csv.DictReader(fh))
        peaks = run / "peaks.csv" if (run / "peaks.csv").exists() else run / "peaks.csv.gz"
        far = strong_far_above(peaks, {r["sid"] for r in lib_rows})
        with open(run / "library" / "metrics.json", encoding="utf-8") as fh:
            library = ", ".join(json.load(fh)["library"])
        for r in lib_rows:
            m = meta.get(r["sid"], {})
            mc = mass_check(m) if m else {"checked": False}
            n_far, max_far = far.get(r["sid"], (0, 0.0))
            flagged = int(r["review_09"])
            rows.append({"library": library, "run": run.name, "sid": r["sid"], "id": r["sid"].split(":", 1)[-1],
                         "name": r["name"], "instrument_class": r["instrument_class"],
                         "instrument_type": r["instrument_type"], "adduct": m.get("adduct", ""),
                         "precursor_mz": float(r["precursor_mz"]), "n_peaks": int(r["n_peaks"]), "flagged": flagged,
                         "review_09": flagged, "removed_09": int(r["removed_09"]), "peaks_file": str(peaks),
                         "flag_group": "none" if flagged == 0 else ("1–9" if flagged < 10 else "≥ 10"),
                         "mass_checked": mc["checked"], "expected_mz": round(mc.get("expected", float("nan")), 4),
                         "delta_mz": round(mc.get("delta", float("nan")), 4), "mass_mismatch": bool(mc.get("mismatch")),
                         "mass_kind": mc.get("kind", ""), "mass_source": mc.get("mass_source", ""),
                         "fits_instead": mc.get("fits_instead", ""), "exact_mass_off": mc.get("exact_mass_off", False),
                         "stated_mass": mc.get("stated_mass"), "mass": mc.get("mass"),
                         "strong_far_above": n_far, "strongest_far_above": round(max_far, 3)})

    # how often do the independent checks fail, by flag group?
    groups_stats, metrics = {}, {"libraries": {}}
    for lib in sorted({r["library"] for r in rows}):
        lr = [r for r in rows if r["library"] == lib]
        gs = []
        for g in ("none", "1–9", "≥ 10"):
            gr = [r for r in lr if r["flag_group"] == g]
            chk = [r for r in gr if r["mass_checked"]]
            gs.append({"group": g, "spectra": len(gr), "mass_checked": len(chk),
                       "mismatch_share": (sum(r["mass_mismatch"] for r in chk) / len(chk)) if chk else float("nan"),
                       "far_above_share": (sum(r["strong_far_above"] > 0 for r in gr) / len(gr)) if gr else float("nan")})
        groups_stats[lib] = gs
        metrics["libraries"][lib] = {"spectra": len(lr), "mass_checked": sum(r["mass_checked"] for r in lr),
                                     "groups": gs}

    # review list: spectra where at least two signals agree, or very many peaks are flagged
    def signals(r):
        fit = "precursor m/z does not fit" + (f" (fits {r['fits_instead']})" if r["fits_instead"] else "")
        return [s for s, ok in (("many flagged peaks", r["flagged"] >= 10),
                                (fit, r["mass_mismatch"] and r["mass_kind"] == "does not match"),
                                ("isotope peak as precursor", r["mass_kind"] == "isotope peak as precursor"),
                                ("strong peaks > 10 Da above precursor", r["strong_far_above"] > 0)) if ok]
    review = []
    for r in rows:
        sig = signals(r)
        if r["flagged"] >= 1 and (len(sig) >= 2 or r["flagged"] >= 10):
            review.append(dict(r, signals="; ".join(sig), n_signals=len(sig)))
    review.sort(key=lambda r: (-r["n_signals"], -r["flagged"], r["sid"]))
    a.out.mkdir(parents=True, exist_ok=True)
    cols = ["library", "id", "name", "instrument_type", "adduct", "precursor_mz", "expected_mz", "delta_mz",
            "fits_instead", "mass_source",
            "n_peaks", "flagged", "strong_far_above", "strongest_far_above", "signals", "n_signals", "run"]
    with open(a.out / "review_list.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(review)
    # every metadata finding, with or without flagged peaks: precursor m/z that does not fit, exact-mass field that
    # does not fit the formula (often the average molecular weight); the spectra themselves may be fine
    issues = []
    for r in rows:
        if r["mass_mismatch"]:
            issues.append(dict(r, issue=r["mass_kind"] if r["mass_kind"] != "does not match"
                               else "precursor m/z does not fit compound and adduct"))
        if r["exact_mass_off"]:
            issues.append(dict(r, issue="exact mass field does not fit the formula",
                               expected_mz=round(r["mass"], 4), delta_mz=round(r["stated_mass"] - r["mass"], 4)))
    issues.sort(key=lambda r: (r["library"], r["issue"], -r["flagged"], r["sid"]))
    with open(a.out / "metadata_issues.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["library", "id", "name", "issue", "adduct", "precursor_mz", "expected_mz",
                                           "delta_mz", "fits_instead", "mass_source", "stated_mass", "instrument_type",
                                           "flagged", "run"], extrasaction="ignore")
        w.writeheader()
        w.writerows(issues)
    for lib in groups_stats:
        li = [r for r in issues if r["library"] == lib]
        metrics["libraries"][lib]["metadata_issues"] = {k: sum(r["issue"] == k for r in li)
                                                        for k in sorted({r["issue"] for r in li})}
        metrics["libraries"][lib]["fits_other_adduct"] = sum(bool(r["fits_instead"]) for r in li)
    metrics["review_list"] = {lib: {"spectra": sum(r["library"] == lib for r in review),
                                    "with_2_or_more_signals": sum(r["library"] == lib and r["n_signals"] >= 2 for r in review),
                                    "with_3_signals": sum(r["library"] == lib and r["n_signals"] >= 3 for r in review)}
                              for lib in groups_stats}
    (a.out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    figure(groups_stats, a.out / "figures" / "review_checks.png")
    example_figures = example_spectra(review, a.out / "figures")

    pct = lambda x: "–" if x != x else f"{100 * x:.1f} %"  # noqa: E731
    md = ["# Spectra for a curator to look at", "",
          "- **Model:** strong peaks (≥ 5 %) that `clean` v1.1 flags for review (`--max-noise 0.9`).",
          "- **Checks without the model:** (1) the precursor m/z does not fit the stated compound and adduct "
          "(0.02 Da + 20 ppm; 0.6 Da for low-resolution instruments); (2) a peak with ≥ 5 % intensity more than 10 Da "
          "above the precursor, which cannot be a fragment of it.",
          "- The review list holds spectra with at least one flagged peak and at least two agreeing signals, or with "
          "≥ 10 flagged peaks. *On the list* means *look here*, not *wrong*.", ""]
    for lib, gs in groups_stats.items():
        md += [f"## {lib}", "", "| Flagged strong peaks | Spectra | Mass check possible | Precursor m/z does not fit | "
                                "Strong peak > 10 Da above precursor |", "|---|---|---|---|---|"]
        md += [f"| {g['group']} | {g['spectra']:,} | {g['mass_checked']:,} | {pct(g['mismatch_share'])} | "
               f"{pct(g['far_above_share'])} |" for g in gs]
        mi = metrics["libraries"][lib]["metadata_issues"]
        if mi:
            md += ["", "Metadata findings for all spectra, flagged or not (`metadata_issues.csv`): "
                   + "; ".join(f"{k}: {v:,}" for k, v in mi.items())
                   + f"; {metrics['libraries'][lib]['fits_other_adduct']:,} of the precursor mismatches fit another "
                     "common adduct."]
        rl = [r for r in review if r["library"] == lib]
        md += ["", f"Review list: {len(rl)} spectra, {sum(r['n_signals'] >= 2 for r in rl)} with two or more signals, "
                   f"{sum(r['n_signals'] >= 3 for r in rl)} with three. The first {min(a.top, len(rl))}:", "",
               "| Spectrum | Name | Instrument | Adduct | Precursor m/z | Expected | Peaks | Flagged | Signals |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in rl[:a.top]:
            exp = "–" if r["expected_mz"] != r["expected_mz"] else f"{r['expected_mz']:.4f}"
            md.append(f"| `{r['id']}` | {r['name'][:45].replace('|', '/')} | {r['instrument_type'][:22]} | {r['adduct']} | "
                      f"{r['precursor_mz']:.4f} | {exp} | {r['n_peaks']} | {r['flagged']} | {r['signals']} |")
        md.append("")
        if lib in example_figures:
            md += [f"![Examples from the review list ({lib})](figures/{example_figures[lib]})", ""]
    md += ["![Checks without the model, by number of flagged peaks](figures/review_checks.png)", ""]
    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:40]))


if __name__ == "__main__":
    main()

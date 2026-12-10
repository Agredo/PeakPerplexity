"""Which library spectra should a curator look at? (since run 8)

Combines the model's view (strong peaks flagged by clean v1.1, from library_report.py) with two checks that do not
use the model at all:
  * mass check: does the precursor m/z match the stated compound and adduct? (mass from the formula, else from
    SMILES/InChI with RDKit, else the record's exact mass; tolerance 0.03 Da + 30 ppm, 0.6 Da for low-resolution
    instruments; the M+2, M+4 ... peak of Cl/Br compounds counts as fitting)
  * strong peak far above the precursor: a peak with >= 5 % intensity more than 10 Da above the precursor cannot be a
    fragment of it (isotopes stay within a few Da).
If spectra with many flagged peaks fail these independent checks much more often than other spectra, the flags point
to real errors. The review list ranks spectra by how many signals agree.

Writes <out>/summary.md, review_list.csv, metrics.json and figures.

    python scripts/review_list.py --runs results/run7 results/run8 --meta library_meta.csv.gz --out results/review
(library_meta.csv.gz is written by prepare_jobs.py; the workflow review.yml rebuilds it without the model)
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


def adduct_shift(adduct: str, mass: float, single: bool = False) -> float | None:
    """m/z of [adduct] for a neutral monoisotopic mass, positive ions; None if not understood.
    The charge is the number of charge carriers (H, Na, K, NH4 ...), so [M+2H] and [M+H+Na] are doubly charged;
    single=True gives the singly charged reading instead (some records write [M+2H]+ for an anion plus two protons).
    Groups that are neither a known ion nor an abbreviation are read as formulas (in-source losses like -C6H10O5).
    Not understood (None): negative-mode labels ([M-H2O-H], [M+Cl]), labels without a charge carrier ([M-H2O],
    [M+NH3]) and numeric losses ([M+H-99])."""
    a = re.sub(r"(?<=[+-])(\d*)H20(?![0-9A-Za-z])", r"\1H2O", adduct.strip())  # a common typo: H20 for H2O
    m = re.fullmatch(r"(\d*)M((?:[+-]\d*[A-Za-z][A-Za-z0-9]*)*)", a)
    if not m:
        return None
    total = (int(m.group(1)) if m.group(1) else 1) * mass
    terms = re.findall(r"([+-])(\d*)([A-Za-z][A-Za-z0-9]*)", m.group(2))
    if not terms:  # "M": a permanently charged cation or a radical cation
        return total - ELECTRON
    charge = 0
    for sign, n, grp in terms:
        k = (int(n) if n else 1) * (1 if sign == "+" else -1)
        if grp in ION:
            total += k * ION[grp]
            charge += k
            continue
        val = NEUTRAL.get(grp)
        if val is None:
            fm = formula_mass(grp)
            val = fm[0] if fm else None
        if val is None:
            return None
        total += k * val
    if charge < 1:
        return None
    return total if single else total / charge


_ISO: dict[str, float] = {}


def formula_mass(formula: str) -> tuple[float, int, int] | None:
    """Monoisotopic mass of the neutral atoms, the charge written after the formula, and the number of Cl + Br."""
    f = formula.strip()
    m = re.search(r"([+-])(\d*)$", f)
    charge = (1 if m.group(1) == "+" else -1) * (int(m.group(2)) if m.group(2) else 1) if m else 0
    f = re.sub(r"[+-]\d*$", "", f).strip().strip("[]")
    if not f or not re.fullmatch(r"([A-Z][a-z]?\d*)+", f):
        return None
    try:
        from rdkit import Chem
        pt = Chem.GetPeriodicTable()
    except ImportError:
        return None
    total, halo = 0.0, 0
    for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", f):
        if el not in _ISO:
            try:
                _ISO[el] = pt.GetMostCommonIsotopeMass(el)
            except Exception:
                return None
            if _ISO[el] <= 0:
                return None
        k = int(n) if n else 1
        total += _ISO[el] * k
        halo += k if el in ("Cl", "Br") else 0
    return total, charge, halo


def structure_mass(smiles: str, inchi: str) -> tuple[float, int, int, str] | None:
    """Monoisotopic mass of the largest component (salts and solvents dropped) as the sum of its neutral atoms, so that
    adduct 'M' gives a cation's m/z; its formal charge, its number of Cl + Br, and the text that was parsed."""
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
        charge = Chem.GetFormalCharge(mol)
        halo = sum(a.GetSymbol() in ("Cl", "Br") for a in mol.GetAtoms())
        return Descriptors.ExactMolWt(mol) + ELECTRON * charge, charge, halo, src
    return None


ALTERNATIVES = ["M+H", "M+Na", "M+K", "M+NH4", "M", "M+H-H2O", "M+H-2H2O", "M+H-NH3", "2M+H", "2M+Na", "M+ACN+H",
                "M+CH3OH+H"]
D_STEP = 1.006277  # 2H - 1H
LABEL = re.compile(r"(?:\b|[\[(\-_])(?:d|D)\d{1,2}(?:\b|[\])])|deuter|13C|15N", re.I)
ISSUE = {"does not match": "precursor m/z does not fit compound and adduct",
         "adduct does not fit": "precursor m/z fits another adduct",
         "isotope peak as precursor": "M+1 isotope peak as precursor",
         "permanent cation labelled with an adduct": "permanent cation labelled with an adduct (fits [M]+)",
         "isotope label missing": "labelled compound, label missing from formula or structure"}
LABEL_SLIPS = ("permanent cation labelled with an adduct", "isotope label missing")
CL_BR_STEP = 1.9975  # 37Cl - 35Cl = 1.99705, 81Br - 79Br = 1.99795


def mass_check(meta: dict) -> dict:
    """Expected precursor m/z from the stated compound and adduct, its deviation from the stated precursor m/z, and,
    if it does not fit, what would fit: the M+1 isotope, another common adduct, or [M]+ for a permanent cation.
    A precursor on the M+2, M+4 ... peak of a Cl/Br compound is common practice and counts as fitting."""
    # the formula first: some records hold the average molecular weight in the exact mass field
    info = formula_mass(meta["formula"]) if meta.get("formula") else None
    if info:
        mass, charge, halo = info
        source, compared = "formula", meta["formula"]
    else:
        st = structure_mass(meta.get("smiles", ""), meta.get("inchi", ""))
        mass, charge, halo, compared = st if st else (None, 0, 0, "")
        source = "structure"
    stated = None
    try:
        v = float(meta.get("exactmass") or "nan")
        stated = v if math.isfinite(v) and v > 0 else None
    except ValueError:
        pass
    exact_mass_off = bool(mass and stated and abs(stated - mass) > 0.01)
    if mass is None and stated:
        mass, source, compared = stated, "exact mass", meta.get("exactmass", "")
    base = {"checked": False, "exact_mass_off": exact_mass_off, "stated_mass": stated, "mass": mass,
            "compared_with": compared, "charge": charge}
    if mass is None or not meta.get("adduct"):
        return base
    exp = adduct_shift(meta["adduct"], mass)
    if exp is None:
        return base
    prec = float(meta["precursor_mz"])
    if meta["adduct"] == "M" and charge > 1:  # a multiply charged cation, e.g. pancuronium [M]2+
        exp = (mass - charge * ELECTRON) / charge
    exp1 = adduct_shift(meta["adduct"], mass, single=True)
    if abs(prec - exp1) < abs(prec - exp):  # the record may mean a singly charged ion
        exp = exp1
    coarse = abs(prec * 10 - round(prec * 10)) < 1e-6  # stated with at most one decimal
    low_res = meta.get("instrument_class") in LOW_RES or coarse
    tol = 0.6 if low_res else 0.03 + 30e-6 * prec
    delta = prec - exp
    out = dict(base, checked=True, expected=exp, delta=delta, mismatch=abs(delta) > tol, kind="", fits_instead="",
               mass_source=source, tolerance=tol, halogen_isotope=False)
    if not out["mismatch"]:
        return out
    if halo and any(abs(delta - k * CL_BR_STEP) <= tol for k in range(1, halo + 1)):
        out.update(mismatch=False, halogen_isotope=True)
        return out
    if LABEL.search(meta.get("name", "")) and any(abs(delta - k * D_STEP) <= tol or abs(delta - k * 1.00336) <= tol
                                                   for k in range(2, 13)):
        out["kind"] = "isotope label missing"
        return out
    if not low_res and abs(delta - 1.00336) <= tol:
        out["kind"] = "isotope peak as precursor"
        return out
    for alt in ALTERNATIVES:
        if alt == meta["adduct"]:
            continue
        e2 = adduct_shift(alt, mass)
        if e2 is not None and abs(prec - e2) <= tol:
            out["fits_instead"] = f"[{alt}]+"
            break
    if out["fits_instead"] == "[M]+" and charge > 0:
        out["kind"] = "permanent cation labelled with an adduct"
    elif out["fits_instead"]:
        out["kind"] = "adduct does not fit"
    else:
        out["kind"] = "does not match"
    return out


IMPOSSIBLE_MARGIN = 0.012  # one hydrogen more or less (0.0078) plus a 13C or 37Cl isotope (about 0.004)
IMPOSSIBLE_SHARE = 0.10   # finding from this share of the intensity on (since run 10)


def element_counts(meta: dict) -> tuple[dict[str, int], int] | None:
    """Element counts and formal charge of the stated compound: the formula first, else the largest component of the
    structure (as in mass_check). None for isotope-labelled structures and if neither can be read."""
    f = (meta.get("formula") or "").strip()
    ch = re.search(r"([+-])(\d*)$", f)
    charge = (1 if ch.group(1) == "+" else -1) * (int(ch.group(2)) if ch.group(2) else 1) if ch else 0
    f = re.sub(r"[+-]\d*$", "", f).strip().strip("[]")
    if f and re.fullmatch(r"([A-Z][a-z]?\d*)+", f):
        counts: dict[str, int] = {}
        for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", f):
            if _iso_mass(el) is None:  # e.g. D: fall back to the structure, as mass_check does
                counts = {}
                break
            counts[el] = counts.get(el, 0) + (int(n) if n else 1)
        if counts:
            return counts, charge
    try:
        from rdkit import Chem, RDLogger
        RDLogger.DisableLog("rdApp.*")
    except ImportError:
        return None
    for src, parse in ((meta.get("inchi", ""), Chem.MolFromInchi), (meta.get("smiles", ""), Chem.MolFromSmiles)):
        src = (src or "").strip()
        if not src or src.lower() in ("n/a", "na", "none", "nan", "-"):
            continue
        if parse is Chem.MolFromInchi and not src.startswith("InChI="):
            continue
        mol = parse(src)
        if mol is None:
            continue
        mol = max(Chem.GetMolFrags(mol, asMols=True), key=lambda m: m.GetNumHeavyAtoms())
        counts = {}
        for a in mol.GetAtoms():
            if a.GetIsotope():
                return None
            counts[a.GetSymbol()] = counts.get(a.GetSymbol(), 0) + 1
            if a.GetTotalNumHs():
                counts["H"] = counts.get("H", 0) + a.GetTotalNumHs()
        if not all(_iso_mass(el) is not None for el in counts):
            return None
        return counts, Chem.GetFormalCharge(mol)
    return None


def _iso_mass(el: str) -> float | None:
    if el not in _ISO:
        try:
            from rdkit import Chem
            v = Chem.GetPeriodicTable().GetMostCommonIsotopeMass(el)
        except Exception:
            return None
        _ISO[el] = v
    return _ISO[el] if _ISO[el] > 0 else None


def defect_window(counts: dict[str, int], adduct: str) -> tuple[float, float] | None:
    """Range of mass defects (m/z minus the nearest whole number) that any fragment ion of the compound can have:
    each element's defect times its count, negative and positive parts summed separately (a fragment keeps a subset
    of the atoms), plus the adduct ion or a proton, widened by IMPOSSIBLE_MARGIN. None for multiply charged adducts."""
    shift = adduct_shift(adduct, 0.0)
    if shift is None or shift != adduct_shift(adduct, 0.0, single=True):
        return None
    k = re.match(r"(\d*)M", adduct.strip())
    mult = int(k.group(1)) if k and k.group(1) else 1
    lo = hi = 0.0
    for el in sorted(counts):
        d = _iso_mass(el) - round(_iso_mass(el))
        if d < 0:
            lo += counts[el] * d
        else:
            hi += counts[el] * d
    d_ion = shift - round(shift)
    return (mult * lo + min(d_ion, -ELECTRON) - IMPOSSIBLE_MARGIN,
            mult * hi + max(d_ion, PROTON - 1.0) + IMPOSSIBLE_MARGIN)


def impossible_share(mz, intensity, comp: tuple[dict[str, int], int] | None, adduct: str, precursor_mz: float,
                     low_res: bool = False) -> float | None:
    """Share of the intensity (peaks up to 2.5 Da above the precursor) at masses that no fragment of the stated
    compound can have: outside its defect window, with 20 ppm (at least 0.005 Da) for the measurement. None if it
    cannot be judged: no composition (element_counts), multiply charged compound or adduct, low-resolution
    instrument, or peak m/z given with at most two decimals."""
    if comp is None or not adduct or low_res or comp[1] > 1:
        return None
    win = defect_window(comp[0], adduct)
    if win is None:
        return None
    mz = np.asarray(mz, float)
    it = np.asarray(intensity, float)
    if mz.size == 0 or it.sum() <= 0:
        return None
    if np.mean(np.abs(mz * 100 - np.round(mz * 100)) < 1e-6) >= 0.9:
        return None
    keep = mz <= precursor_mz + 2.5
    if not keep.any() or it[keep].sum() <= 0:
        return None
    lo, hi = win
    tol = np.maximum(20e-6 * mz, 0.005)
    v = mz - (lo - tol)
    possible = (v - np.floor(v)) <= (hi - lo) + 2 * tol
    return float(it[keep & ~possible].sum() / it[keep].sum())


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


def ions_in_spectrum(rows: list[dict]) -> None:
    """For each precursor finding: is there an ion at the stated precursor m/z, or at the expected one? Relative
    intensity of the strongest peak within 0.02 Da (0.5 Da for low-resolution or rounded precursors), in place."""
    by_file = defaultdict(list)
    for r in rows:
        by_file[r["peaks_file"]].append(r)
    for f, rs in by_file.items():
        want = {r["sid"]: r for r in rs}
        for r in rs:
            r["stated_in_spectrum"] = r["expected_in_spectrum"] = 0.0
        opener = gzip.open if f.endswith(".gz") else open
        with opener(f, "rt", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                r = want.get(row["sid"])
                if r is None or row["condition"] != "library":
                    continue
                mz, rel = float(row["mz"]), float(row["rel_intensity"])
                tol = 0.5 if r["tolerance"] >= 0.5 else 0.02
                if abs(mz - r["precursor_mz"]) <= tol:
                    r["stated_in_spectrum"] = max(r["stated_in_spectrum"], rel)
                if r["expected_mz"] == r["expected_mz"] and abs(mz - r["expected_mz"]) <= tol:
                    r["expected_in_spectrum"] = max(r["expected_in_spectrum"], rel)
    for r in rows:
        s, e = r["stated_in_spectrum"] >= 0.01, r["expected_in_spectrum"] >= 0.01
        r["reading"] = {(True, False): "spectrum has an ion at the stated precursor, none at the expected m/z: "
                                       "compound, structure or adduct may be wrong",
                        (False, True): "spectrum has an ion at the expected m/z, none at the stated precursor: "
                                       "the stated precursor m/z may be wrong",
                        (True, True): "ions at both m/z (two precursors isolated together?)",
                        (False, False): ""}[(s, e)]
        r["stated_in_spectrum"] = round(100 * r["stated_in_spectrum"], 1)
        r["expected_in_spectrum"] = round(100 * r["expected_in_spectrum"], 1)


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
    rows = {}
    # the same spectrum in several runs: the latest run counts
    for run in sorted(set(a.runs), key=lambda r: int(re.sub(r"\D", "", r.name) or 0)):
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
            rows[r["sid"]] = ({"library": library, "run": run.name, "sid": r["sid"], "id": r["sid"].split(":", 1)[-1],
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
                         "compared_with": mc.get("compared_with", ""), "charge": mc.get("charge", 0),
                         "halogen_isotope": bool(mc.get("halogen_isotope")), "tolerance": mc.get("tolerance", 0.0),
                         # a permanent cation labelled [M+H]+ or a missing isotope label is a slip in the metadata, not a sign of a
                         # wrong spectrum
                         "mass_problem": bool(mc.get("mismatch")) and mc.get("kind") not in LABEL_SLIPS,
                         "strong_far_above": n_far, "strongest_far_above": round(max_far, 3)})
    rows = list(rows.values())

    # how often do the independent checks fail, by flag group?
    groups_stats, metrics = {}, {"libraries": {}}
    for lib in sorted({r["library"] for r in rows}):
        lr = [r for r in rows if r["library"] == lib]
        gs = []
        for g in ("none", "1–9", "≥ 10"):
            gr = [r for r in lr if r["flag_group"] == g]
            chk = [r for r in gr if r["mass_checked"]]
            gs.append({"group": g, "spectra": len(gr), "mass_checked": len(chk),
                       "mismatch_share": (sum(r["mass_problem"] for r in chk) / len(chk)) if chk else float("nan"),
                       "far_above_share": (sum(r["strong_far_above"] > 0 for r in gr) / len(gr)) if gr else float("nan")})
        groups_stats[lib] = gs
        metrics["libraries"][lib] = {"spectra": len(lr), "mass_checked": sum(r["mass_checked"] for r in lr),
                                     "cl_br_isotope_as_precursor": sum(r["halogen_isotope"] for r in lr),
                                     "groups": gs}

    # review list: spectra where at least two signals agree, or very many peaks are flagged
    def signals(r):
        fit = "precursor m/z does not fit" + (f" (fits {r['fits_instead']})" if r["fits_instead"] else "")
        return [s for s, ok in (("many flagged peaks", r["flagged"] >= 10),
                                (fit, r["mass_kind"] in ("does not match", "adduct does not fit")),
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
            issues.append(dict(r, issue=ISSUE[r["mass_kind"]]))
        if r["exact_mass_off"]:
            issues.append(dict(r, issue="exact mass field does not fit the formula",
                               expected_mz=round(r["mass"], 4), delta_mz=round(r["stated_mass"] - r["mass"], 4)))
    ions_in_spectrum([r for r in issues if "exact mass" not in r["issue"]])
    issues.sort(key=lambda r: (r["library"], r["issue"], -r["flagged"], r["sid"]))
    with open(a.out / "metadata_issues.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["library", "id", "name", "issue", "adduct", "precursor_mz", "expected_mz",
                                           "delta_mz", "fits_instead", "mass_source", "compared_with", "charge",
                                           "stated_mass", "instrument_type", "stated_in_spectrum",
                                           "expected_in_spectrum", "reading", "flagged", "run"], extrasaction="ignore")
        w.writeheader()
        w.writerows(issues)
    for lib in groups_stats:
        li = [r for r in issues if r["library"] == lib]
        metrics["libraries"][lib]["metadata_issues"] = {k: sum(r["issue"] == k for r in li)
                                                        for k in sorted({r["issue"] for r in li})}
        metrics["libraries"][lib]["fits_other_adduct"] = sum(bool(r["fits_instead"]) for r in li
                                                             if r["mass_kind"] == "adduct does not fit")
        pi = [r for r in li if "exact mass" not in r["issue"]]
        metrics["libraries"][lib]["what_the_spectrum_shows"] = {
            "ion at stated precursor only": sum(r["reading"].startswith("spectrum has an ion at the stated") for r in pi),
            "ion at expected m/z only": sum(r["reading"].startswith("spectrum has an ion at the expected") for r in pi),
            "both": sum(r["reading"].startswith("ions at both") for r in pi),
            "neither": sum(r["reading"] == "" for r in pi)}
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
          "(0.03 Da + 30 ppm; 0.6 Da for low-resolution instruments or a precursor given with at most one decimal; "
          "M+2, M+4 … of Cl/Br compounds count as fitting; a permanent cation labelled [M+H]+ and a labelled compound "
          "whose formula lacks the label are listed but not counted as a mismatch); (2) a peak with ≥ 5 % intensity more than 10 Da "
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
                   + "; ".join(f"{k}: {v:,}" for k, v in mi.items()) + ". Not counted: "
                   + f"{metrics['libraries'][lib]['cl_br_isotope_as_precursor']:,} spectra of Cl/Br compounds whose "
                     "precursor is the M+2 (M+4 …) isotope peak, which is common practice."]
            ws = metrics["libraries"][lib]["what_the_spectrum_shows"]
            md += ["", f"What the spectra show for these precursor findings: an ion at the stated precursor but none "
                       f"at the expected m/z in {ws['ion at stated precursor only']:,} (compound, structure or adduct "
                       f"may be wrong), the reverse in {ws['ion at expected m/z only']:,} (the stated precursor m/z may "
                       f"be wrong), both in {ws['both']:,}, neither in {ws['neither']:,}."]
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

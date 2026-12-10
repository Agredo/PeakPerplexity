"""Test vectors for the .NET library checks (dotnet/src/PeakPerplexity/Checks), from the Python reference.

Takes records of a MassBank MSP export and writes, with the results of scripts/review_list.py (RDKit):
  * structures: SMILES and InChI with exact mass of the largest component, formal charge and number of Cl + Br;
  * cases: record metadata with adduct, instrument class and the outcome of the precursor check; all records with a
    finding, the Cl/Br isotope cases, records whose exact-mass field does not fit, a random sample of the rest, and the
    same records in GNPS style (no formula or precursor type; adduct at the end of the name, compound from SMILES/InChI).

    python scripts/check_vectors.py MassBank_NISTformat.msp --out dotnet/tests/PeakPerplexity.Tests/testdata/check_vectors.json
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pp_data as pp  # noqa: E402
import review_list as rl  # noqa: E402

KEYS = ["name", "precursor_type", "formula", "smiles", "inchi", "exactmass", "instrument_type", "ion_mode", "spectrum_type"]


def records(path: Path):
    for block in path.read_text(encoding="utf-8", errors="replace").split("\n\n"):
        meta, peaks = {}, []
        for line in block.splitlines():
            if line[:1].isdigit():
                parts = line.split()
                if len(parts) >= 2:
                    peaks.append((float(parts[0]), float(parts[1])))
            elif ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip()
        if "precursormz" in meta and peaks and meta.get("ion_mode", "P").upper().startswith("P"):
            try:
                meta["precursor_mz"] = float(meta["precursormz"].split()[0])
            except ValueError:
                continue
            yield meta, peaks


def outcome(meta: dict, peaks=None) -> dict:
    m = {"adduct": pp.adduct(meta), "precursor_mz": meta["precursor_mz"], "instrument_class": pp.instrument_class(meta),
         "exactmass": meta.get("exactmass", ""), "formula": meta.get("formula", ""), "smiles": meta.get("smiles", ""),
         "inchi": meta.get("inchi", ""), "name": meta.get("name", "")}
    r = rl.mass_check(m)
    share = None
    if peaks:
        share = rl.impossible_share([p[0] for p in peaks], [p[1] for p in peaks], rl.element_counts(m), m["adduct"],
                                    meta["precursor_mz"], low_res=m["instrument_class"] in rl.LOW_RES)
    return {"adduct": m["adduct"], "instrument_class": m["instrument_class"], "checked": r["checked"],
            "expected": round(r["expected"], 6) if r.get("checked") else None,
            "finding": rl.ISSUE.get(r.get("kind", ""), "") if r.get("mismatch") else "",
            "fits_instead": r.get("fits_instead", ""), "halogen_isotope": bool(r.get("halogen_isotope")),
            "exact_mass_off": bool(r.get("exact_mass_off")),
            "impossible_share": None if share is None else round(share, 9)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("msp", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")

    recs = [(meta, peaks) for meta, peaks in records(a.msp) if meta.get("spectrum_type", "MS2") == "MS2"]
    finding, halogen, exact, impossible, rest = [], [], [], [], []
    for meta, peaks in recs:
        o = outcome(meta, sorted(peaks, key=lambda p: -p[1])[:15])
        (finding if o["finding"] else halogen if o["halogen_isotope"] else exact if o["exact_mass_off"]
         else impossible if (o["impossible_share"] or 0) >= rl.IMPOSSIBLE_SHARE else rest).append((meta, peaks, o))
    chosen = (finding + halogen + rnd.sample(exact, min(60, len(exact))) + rnd.sample(impossible, min(60, len(impossible)))
              + rnd.sample(rest, min(150, len(rest))))
    cases = []
    for meta, peaks, o in chosen:
        top = sorted(peaks, key=lambda p: -p[1])[:15]
        kept = {k: meta.get(k, "") for k in KEYS}
        if rl.formula_mass(kept["formula"] or "-"):  # the structure is not used when the formula can be read
            kept.update(smiles="", inchi="")
        cases.append({"id": meta.get("db#", ""), "meta": kept, "precursor_mz": meta["precursor_mz"], "peaks": top, **o})
    # GNPS style: no formula, no precursor type, exact mass absent; adduct as the last word of the name
    for meta, peaks, o in rnd.sample(chosen, 120):
        if not o["adduct"] or not (meta.get("smiles") or meta.get("inchi")):
            continue
        g = {k: meta.get(k, "") for k in KEYS}
        g.update(formula="", precursor_type="", exactmass="", name=f"{meta.get('name', '')} {o['adduct']}")
        top = sorted(peaks, key=lambda p: -p[1])[:15]
        go = outcome({**g, "precursor_mz": meta["precursor_mz"]}, top)
        cases.append({"id": meta.get("db#", "") + " (GNPS style)", "meta": g, "precursor_mz": meta["precursor_mz"],
                      "peaks": top, **go})

    structures = []
    smiles = sorted({m.get("smiles", "") for m, _ in recs if m.get("smiles")})
    inchis = sorted({m.get("inchi", "") for m, _ in recs if m.get("inchi", "").startswith("InChI=")})
    labelled = [s for s in inchis if "/i" in s or "/p" in s or "." in s.split("/")[1]]
    tricky = [s for s in smiles if re.search(r"\[[^\]]*[+-]|\.|\[\d|\[nH\]|Cl|Br", s)]
    for kind, pool, n, parse in (("smiles", tricky, 250, Chem.MolFromSmiles), ("smiles", smiles, 250, Chem.MolFromSmiles),
                                  ("inchi", inchis, 250, Chem.MolFromInchi), ("inchi", labelled, 150, Chem.MolFromInchi)):
        for s in rnd.sample(pool, min(n, len(pool))):
            r = rl.structure_mass(s if kind == "smiles" else "", s if kind == "inchi" else "")
            if r is None or "*" in s:
                continue
            mass, charge, halo, _ = r
            structures.append({"kind": kind, "text": s, "mass": round(mass, 6), "charge": charge, "halogens": halo})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"source": a.msp.name, "structures": structures, "cases": cases}, separators=(",", ":")),
                     encoding="utf-8")
    print(f"{len(structures)} structures, {len(cases)} cases ({len(finding)} findings, {len(halogen)} Cl/Br isotope, "
          f"{sum((c['impossible_share'] or 0) >= rl.IMPOSSIBLE_SHARE for c in cases)} with intensity at impossible masses, "
          f"{sum(c['impossible_share'] is not None for c in cases)} judged) -> {a.out}")


if __name__ == "__main__":
    main()

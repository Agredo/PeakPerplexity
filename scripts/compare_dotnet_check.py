"""Compares `peakperplexity check` (.NET) with the Python reference (scripts/review_list.py, RDKit).

For every library spectrum in library_meta.csv.gz (the spectra of the scored library runs), compares whether the
precursor could be checked, the expected m/z, the finding, the Cl/Br isotope case and the exact-mass finding; with
--library also the share of the intensity at impossible masses (since run 10), from the spectra themselves.

    python scripts/compare_dotnet_check.py --meta library_meta.csv.gz --dotnet check_massbank.csv check_gnps.csv \
        --library MassBank_NISTformat.msp gnps.mgf --log dotnet_check.log --out results/review/dotnet_check.md
"""
from __future__ import annotations

import argparse
import csv
import gzip
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pp_data as pp  # noqa: E402
import review_list as rl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", type=Path, required=True)
    ap.add_argument("--dotnet", type=Path, nargs="+", required=True)
    ap.add_argument("--library", type=Path, nargs="*", default=[])
    ap.add_argument("--log", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    net = {}
    for f in a.dotnet:
        with open(f, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                net[r["id"]] = r
    counts, diffs, idiffs = Counter(), [], []
    metas = {}
    with gzip.open(a.meta, "rt", encoding="utf-8") as fh:
        for m in csv.DictReader(fh):
            metas[m["sid"]] = m
    for path in a.library:
        source = "MassBank_NISTformat" if path.suffix.lower() == ".msp" else "GNPS"  # as in prepare_jobs.py
        for spec in pp.read_spectra(path, source):
            m = metas.get(spec.sid)
            n = net.get(spec.sid.split(":", 1)[-1])
            if m is None or n is None:
                continue
            lib = "GNPS" if source == "GNPS" else "MassBank"
            py = rl.impossible_share(spec.mz, spec.intensity, rl.element_counts(m), m["adduct"], spec.precursor_mz,
                                     low_res=m["instrument_class"] in rl.LOW_RES)
            ns = n.get("impossible_mass_share", "")
            same = (py is None and ns == "") or (py is not None and ns != "" and abs(100 * py - float(ns)) < 0.002)
            counts[(lib, "imp same" if same else "imp different")] += 1
            counts[(lib, "imp judged")] += py is not None
            counts[(lib, "imp finding")] += py is not None and py >= rl.IMPOSSIBLE_SHARE
            if not same and len(idiffs) < 25:
                idiffs.append(f"| {lib} | `{spec.sid.split(':', 1)[-1]}` | {m['adduct']} | {m['formula'] or m['smiles'][:40]} | "
                              f"{'–' if py is None else f'{100 * py:.3f}'} / {ns or '–'} |")
    for m in metas.values():
        lib = "GNPS" if m["source"].upper().startswith("GNPS") else "MassBank"
        n = net.get(m["sid"].split(":", 1)[-1])
        if n is None:
            counts[(lib, "not in .NET output")] += 1
            continue
        p = rl.mass_check(m)
        py_finding = rl.ISSUE.get(p.get("kind", ""), "") if p.get("mismatch") else ""
        same = (p["checked"] == bool(n["expected_mz"])
                and (not p["checked"] or abs(p["expected"] - float(n["expected_mz"])) < 1e-3)
                and py_finding == n["precursor_finding"]
                and bool(p.get("exact_mass_off")) == bool(n["exact_mass_finding"]))
        counts[(lib, "same" if same else "different")] += 1
        counts[(lib, "checked")] += p["checked"]
        counts[(lib, "finding")] += bool(py_finding)
        if not same and len(diffs) < 25:
            diffs.append(f"| {lib} | `{m['sid'].split(':', 1)[-1]}` | {m['adduct']} | {m['precursor_mz']} | "
                         f"{p.get('expected', float('nan')):.4f} / {n['expected_mz'] or '–'} | "
                         f"{py_finding or '–'} / {n['precursor_finding'] or '–'} | {p.get('mass_source', '')} / "
                         f"{n['mass_source']} |")
    md = ["# `peakperplexity check` (.NET) against the Python reference", "",
          "Same spectra as the library runs; Python uses RDKit for structures, .NET its own formula, InChI and SMILES "
          "reader.", "", "| Library | Spectra compared | Identical | Different | Precursor checkable | With a finding |",
          "|---|---|---|---|---|---|"]
    for lib in ("MassBank", "GNPS"):
        tot = counts[(lib, "same")] + counts[(lib, "different")]
        if tot:
            md.append(f"| {lib} | {tot:,} | {counts[(lib, 'same')]:,} ({100 * counts[(lib, 'same')] / tot:.2f} %) | "
                      f"{counts[(lib, 'different')]:,} | {counts[(lib, 'checked')]:,} | {counts[(lib, 'finding')]:,} |")
    if a.library:
        md += ["", "Share of the intensity at impossible masses (since run 10):", "",
               "| Library | Spectra compared | Identical | Different | Could be judged | With a finding (≥ 10 %) |",
               "|---|---|---|---|---|---|"]
        for lib in ("MassBank", "GNPS"):
            tot = counts[(lib, "imp same")] + counts[(lib, "imp different")]
            if tot:
                md.append(f"| {lib} | {tot:,} | {counts[(lib, 'imp same')]:,} ({100 * counts[(lib, 'imp same')] / tot:.2f} %) | "
                          f"{counts[(lib, 'imp different')]:,} | {counts[(lib, 'imp judged')]:,} | {counts[(lib, 'imp finding')]:,} |")
        if idiffs:
            md += ["", "First differences (Python / .NET, % of the intensity):", "",
                   "| Library | Spectrum | Adduct | Compound | Share |", "|---|---|---|---|---|", *idiffs]
    if diffs:
        md += ["", "First differences (Python / .NET):", "",
               "| Library | Spectrum | Adduct | Precursor | Expected m/z | Finding | Mass from |", "|---|---|---|---|---|---|---|",
               *diffs]
    if a.log and a.log.exists():
        md += ["", "Output of `peakperplexity check` on the whole libraries (all positive-mode MS2 spectra):", "", "```",
               a.log.read_text(encoding="utf-8").strip(), "```"]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

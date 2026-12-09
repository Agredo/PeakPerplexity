"""Compares `peakperplexity check` (.NET) with the Python reference (scripts/review_list.py, RDKit).

For every library spectrum in library_meta.csv.gz (the spectra of the scored library runs), compares whether the
precursor could be checked, the expected m/z, the finding, the Cl/Br isotope case and the exact-mass finding.

    python scripts/compare_dotnet_check.py --meta library_meta.csv.gz --dotnet check_massbank.csv check_gnps.csv \
        --log dotnet_check.log --out results/review/dotnet_check.md
"""
from __future__ import annotations

import argparse
import csv
import gzip
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_list as rl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", type=Path, required=True)
    ap.add_argument("--dotnet", type=Path, nargs="+", required=True)
    ap.add_argument("--log", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    net = {}
    for f in a.dotnet:
        with open(f, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                net[r["id"]] = r
    counts, diffs = Counter(), []
    with gzip.open(a.meta, "rt", encoding="utf-8") as fh:
        for m in csv.DictReader(fh):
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

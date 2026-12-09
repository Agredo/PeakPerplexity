"""Hand check of the review list and the metadata findings (9 December 2026).

Every MassBank precursor finding was looked at in the record (MassBank_NISTformat.msp): stated precursor, precursor
type, formula, structure and peaks. The notes below are the result, grouped where a whole series has the same problem.
GNPS findings were sorted by rules that were first checked by hand on examples (and, for a few spectra, against the
GNPS spectrum page). Writes results/review/hand_check.csv and hand_check.md.

    python scripts/hand_check.py --review results/review --peaks results/run7/peaks.csv.gz results/run8/peaks.csv.gz

Verdicts: confirmed (the inconsistency is plain from the record or the peaks), plausible (likely, but other readings
remain), unclear, no independent evidence (only the model's flags).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import re
from collections import Counter, defaultdict
from pathlib import Path

# MassBank: one note per series, by record-ID prefix (checked record by record)
MB_NOTES = [
    (r"Fukuyama_Univ-FU", "confirmed", "precursor/formula",
     "Stated precursor is 148.7 to 149.0 Da above the [M+H]+ of formula and structure, in all 54 records of this "
     "series; the stated precursor ion is present in the spectra. Formula and structure probably lack a group "
     "(a derivatization label?)."),
    (r"Keio_Univ-KO00(25|4[12]0)", "confirmed", "precursor value",
     "Integer precursor one too high (carnitine 163, betaine 119, trigonelline 139); the low-energy spectra show the "
     "intact ion at the [M+H]+ of the compound (162.1, 118.1, 138.1)."),
    (r"Keio_Univ-KO00(8|9)", "confirmed", "adduct label",
     "Permanent cation (e.g. berberine, thiamine, methylene blue) labelled [M+H]+; the precursor is [M]+."),
    (r"MPI_for_Chemical_Ecology", "confirmed", "formula/label",
     "Deuterium-labelled standard (d5/d6): the precursor fits the labelled compound, formula and structure are "
     "unlabelled."),
    (r"Waters-WA0001", "confirmed", "adduct label",
     "Labelled [M+H]+, but the precursor fits [M+NH4]+ (phenmedipham 318.2 vs. [M+H]+ 301.1; butafenacil 492.27 vs. "
     "475.09); the 10 eV phenmedipham spectrum shows the NH3 loss 318 -> 301."),
    (r"PFOS_research_group-FFF0025", "confirmed", "adduct label",
     "Androsterone labelled [M-H2O+H]+ (273.2), but the precursor 255.3 fits [M+H-2H2O]+."),
    (r"IPB_Halle-PN0000(78|79|92|93|96)", "confirmed", "precursor value",
     "Stated precursor 0.26 to 0.37 Da above [M+H]+; the spectrum has the ion at the [M+H]+ of the compound."),
    (r"IPB_Halle-PN000109", "plausible", "precursor value",
     "Stated precursor 285.171 is 0.095 Da above [M+H]+ 285.076 (biochanin A); no ion at either m/z."),
    (r"IPB_Halle-PN000049", "confirmed", "formula",
     "Formula given as the protonated ion (C25H25O14); the precursor 549.127 fits the malonylated glucoside."),
    (r"Eawag-EQ0119070", "confirmed", "precursor/compound",
     "Deoxyguanosine series: precursor 186.091 and the spectra fit that ion, but [M+H]+ of deoxyguanosine is 268.104; "
     "another compound or a mix-up of records?"),
    (r"MSSJ-MSJ00123", "confirmed", "precursor value",
     "Astaxanthin: stated precursor 597.873, the spectrum has the ion at [M+H]+ 597.39."),
    (r"MSSJ-MSJ02996", "confirmed", "precursor value",
     "Spinosyn A: stated precursor 731.46 is the neutral monoisotopic mass; [M+H]+ is 732.468."),
    (r"ACES_SU-AS001047", "confirmed", "formula/structure",
     "Auranofin: formula, SMILES and InChI describe only the acetylated thioglucose (C14H20O9S); Au-PEt3 is missing. "
     "The precursor 679.138 fits auranofin."),
    (r"BAFG-CSL23111018939", "confirmed", "precursor value",
     "Sucralose [M+Na]+: stated precursor 191.082, the spectrum shows [M+Na]+ at 419.00."),
    (r"CPU-ACYL_PAS_000002", "confirmed", "formula",
     "Formula C15H34N4O does not fit the name, the exact-mass field (339.2158) or the precursor (340.224)."),
    (r"Eawag_Additional_Specs-ETS00116", "confirmed", "precursor value",
     "Precursor 164.184 = average molecular weight + H; [M+H]+ is 164.0818."),
    (r"UoB-XB000203", "confirmed", "adduct label",
     "Labelled [M+Na]+, but the precursor fits [M+H]+."),
    (r"RIKEN-PR310737", "plausible", "calibration",
     "Sinapoylhexoside: precursor and fragments about 0.07 Da too high (sinapoyl ion 207.065 appears at 207.14); "
     "a calibration offset?"),
]
MB_EXACT = [
    (r".", "confirmed", "exact-mass field",
     "The exact-mass field holds the average molecular weight, not the monoisotopic mass."),
]
MB_SPECTRA = {
    "MSBNK-mFam-MC21_000750": ("confirmed", "peaks above precursor",
                               "Cluster ion [2M+2Na-3H]+ at 309.03 with 8 strong peaks (up to 16 %) between m/z 327 "
                               "and 890, which cannot be fragments of it."),
    "MSBNK-NILU-NL0363": ("confirmed", "peaks above precursor",
                          "Precursor 365.175 ([M+H]+ of bisphenol A dimethacrylate), but strong peaks at 829 to 922 "
                          "(up to 28 %) and a second ion at 365.104 (85 %): co-isolated ions."),
    "MSBNK-MPI_for_Chemical_Ecology-CE000606": ("confirmed", "peaks above precursor",
                                                "DP5 [M+Na]+ 851.26, but strong peaks at 995, 1013, 1175, 1337 and "
                                                "1499 (+162 series, larger oligosaccharides): not an MS2 spectrum of "
                                                "851 alone."),
    "MSBNK-mFam-MC02_000063": ("confirmed", "peaks above precursor",
                               "[M+H]+ 958.82, but [M+Na]+ 980.80 (88 %) and its isotopes are in the spectrum: "
                               "co-isolated."),
    "MSBNK-mFam-MC02_000064": ("confirmed", "peaks above precursor",
                               "Same as MC02_000063: [M+Na]+ 980.80 co-isolated."),
    "MSBNK-mFam-MC02_000175": ("confirmed", "peaks above precursor",
                               "[M+H]+ 816.78, but [M+Na]+ 838.76 is the base peak: co-isolated."),
    "MSBNK-MPI_for_Chemical_Ecology-CE000542": ("plausible", "peaks above precursor",
                                                "Six weak peaks (7 to 9 %) between m/z 365 and 398, above the "
                                                "precursor 352.16."),
    "MSBNK-MSSJ-MSJ00287": ("unclear", "peaks above precursor", "One peak (8 %) at 560 above the precursor 521.25."),
}
GNPS_SPECIAL = {
    "CCMSLIB00005788022": ("confirmed", "placeholder or test entry",
                           "'statins': precursor 50.0, no structure, exact mass 0; peaks only around m/z 56."),
    "CCMSLIB00011431503": ("confirmed", "placeholder or test entry",
                           "Name 'none', precursor 369.0, no structure, integer m/z values only."),
    "CCMSLIB00003134485": ("confirmed", "placeholder or test entry", "Name 'test1'."),
    "CCMSLIB00012060380": ("confirmed", "placeholder or test entry", "Name 'Test'."),
    "CCMSLIB00005884701": ("confirmed", "chimeric spectrum",
                           "Named 4-aminobutanoate (GABA, [M+H]+ 104.0706), but the base peak is choline [M]+ "
                           "104.1072 with the choline fragment 60.081; GABA appears only as weak ions (104.071, 87.044, "
                           "86.060). Choline and GABA were isolated together; the stated precursor is choline's."),
}
AA = dict(G=57.02146, A=71.03711, S=87.03203, P=97.05276, V=99.06841, T=101.04768, C=103.00919, L=113.08406,
          I=113.08406, N=114.04293, D=115.02694, Q=128.05858, K=128.09496, E=129.04259, M=131.04049, H=137.05891,
          F=147.06841, R=156.10111, Y=163.06333, W=186.07931)


def average_weight(formula: str) -> float | None:
    f = re.sub(r"[+-]\d*$", "", formula.strip()).strip("[]")
    if not re.fullmatch(r"([A-Z][a-z]?\d*)+", f or "-"):
        return None
    from rdkit import Chem
    pt = Chem.GetPeriodicTable()
    return sum(pt.GetAtomicWeight(el) * (int(n) if n else 1) for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", f))


def peptide_charge(name: str, prec: float) -> tuple[int, float] | None:
    m = re.match(r"PSM\w*_(formyl-)?([A-Z]+)\.?\s", name)
    if not m:
        return None
    mass = sum(AA[a] for a in m.group(2)) + 18.01056 + (27.99491 if m.group(1) else 0)
    z = min(range(1, 5), key=lambda z: abs((mass + z * 1.00728) / z - prec))
    return z, (mass + z * 1.00728) / z


def far_peaks(paths: list[Path], sids: dict[str, float]) -> tuple[dict, dict]:
    """Strong peaks more than 10 Da above the precursor, and the strongest peak half a mass unit above it (the
    isotope spacing of a doubly charged precursor)."""
    out, half = defaultdict(list), defaultdict(float)
    for p in paths:
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                prec = sids.get(r["sid"])
                if prec is None or r["condition"] != "library":
                    continue
                mz, rel = float(r["mz"]), float(r["rel_intensity"])
                if rel >= 0.05 and mz > prec + 10:
                    out[r["sid"]].append((mz, rel))
                if abs(mz - prec - 0.5017) <= 0.01:
                    half[r["sid"]] = max(half[r["sid"]], rel)
    return out, half


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", type=Path, default=Path("results/review"))
    ap.add_argument("--peaks", type=Path, nargs="+",
                    default=[Path("results/run7/peaks.csv.gz"), Path("results/run8/peaks.csv.gz")])
    a = ap.parse_args()
    review = list(csv.DictReader(open(a.review / "review_list.csv", encoding="utf-8")))
    issues = list(csv.DictReader(open(a.review / "metadata_issues.csv", encoding="utf-8")))
    out = []

    def add(r, verdict, category, note, source):
        out.append({"library": r["library"].replace(" library", ""), "id": r["id"], "name": r["name"],
                    "verdict": verdict, "category": category, "note": note, "source": source,
                    "precursor_mz": r["precursor_mz"], "adduct": r.get("adduct", ""), "flagged": r.get("flagged", "")})

    # metadata findings
    for r in issues:
        if r["library"].startswith("MassBank"):
            if r["issue"].startswith("exact mass"):
                avg = average_weight(r["compared_with"])
                if avg and abs(avg - float(r["stated_mass"])) < 0.06:
                    add(r, *MB_EXACT[0][1:], "metadata check")
                else:
                    add(r, "confirmed", "exact-mass field", f"Exact-mass field {r['stated_mass']} does not fit the "
                        f"formula (monoisotopic {float(r['expected_mz']):.4f}).", "metadata check")
                continue
            hit = next((x for x in MB_NOTES if re.search(x[0], r["id"])), None)
            if hit:
                add(r, *hit[1:], "metadata check")
            else:
                add(r, "unclear", r["issue"], "Not looked at individually.", "metadata check")
            continue
        sid = r["id"]
        if sid in GNPS_SPECIAL:
            v, c, n = GNPS_SPECIAL[sid]
            add(r, v, c, n, "metadata check")
        elif r["issue"].startswith("permanent cation"):
            add(r, "confirmed", "adduct label", "Permanent cation (charged structure) labelled with an adduct; the "
                "precursor is [M]+.", "metadata check")
        elif r["issue"] == "precursor m/z fits another adduct":
            add(r, "confirmed", "adduct label", f"Precursor fits {r['fits_instead']}, not the stated [{r['adduct']}]+.",
                "metadata check")
        elif r["reading"].startswith("spectrum has an ion at the expected"):
            add(r, "confirmed", "precursor value", f"Stated precursor {r['precursor_mz']}, but the spectrum has the ion "
                f"at the expected {r['expected_mz']} ({r['expected_in_spectrum']} %).", "metadata check")
        elif r["reading"].startswith("spectrum has an ion at the stated"):
            add(r, "confirmed", "precursor/compound", f"The spectrum fits the stated precursor {r['precursor_mz']}, but "
                f"compound and adduct give {r['expected_mz']}: compound, structure or adduct label may be wrong.",
                "metadata check")
        else:
            add(r, "plausible", "precursor/compound", f"Stated precursor {r['precursor_mz']}, expected {r['expected_mz']}"
                "; the spectrum has no ion at either (or at both).", "metadata check")

    # review list (model + far-above check)
    seen = {(o["id"], o["source"]) for o in out}
    prec_of = {}
    for r in review:
        prefix = "MassBank_NISTformat:" if r["library"].startswith("MassBank") else "GNPS:"
        prec_of[prefix + r["id"]] = float(r["precursor_mz"])
    far, half = far_peaks(a.peaks, prec_of)
    for r in review:
        sid = ("MassBank_NISTformat:" if r["library"].startswith("MassBank") else "GNPS:") + r["id"]
        fp = sorted(far.get(sid, []), key=lambda t: -t[1])
        pc = peptide_charge(r["name"], float(r["precursor_mz"]))
        if r["id"] in MB_SPECTRA:
            v, c, n = MB_SPECTRA[r["id"]]
        elif r["id"] in GNPS_SPECIAL:
            v, c, n = GNPS_SPECIAL[r["id"]]
        elif pc and pc[0] > 1:
            v, c, n = ("confirmed", "charge state",
                       f"Peptide labelled [M+H]+, but the precursor fits [M+{pc[0]}H]{pc[0]}+ ({pc[1]:.2f}); the "
                       "peaks above the precursor are then ordinary fragments.")
        elif fp and half.get(sid, 0) >= 0.01 and max(m for m, _ in fp) < 2 * float(r["precursor_mz"]):
            v, c, n = ("plausible", "charge state",
                       "Peaks above the precursor, but a peak half a mass unit above the precursor and none above "
                       "twice its m/z suggest a doubly charged precursor labelled as singly charged.")
        elif len(fp) >= 3:
            singly = (r["expected_mz"] not in ("", "nan") and "precursor m/z does not fit" not in r["signals"]
                      and abs(float(r["expected_mz"]) - float(r["precursor_mz"])) < 0.6)
            beyond = max(m for m, _ in fp) > 2 * float(r["precursor_mz"]) + 2
            listed = ", ".join(f"{m:.2f} ({100 * x:.0f} %)" for m, x in fp[:3])
            if singly or beyond:
                v, c, n = ("confirmed", "peaks above precursor",
                           f"{len(fp)} strong peaks more than 10 Da above the precursor (e.g. {listed}), which cannot "
                           "be fragments of it" + (" (the precursor fits the compound as [M+adduct]+)." if singly
                                                   else " (some lie above twice the precursor m/z)."))
            else:
                v, c, n = ("plausible", "peaks above precursor",
                           f"{len(fp)} strong peaks more than 10 Da above the precursor (e.g. {listed}); impossible "
                           "as fragments unless the precursor is multiply charged.")
        elif fp:
            v, c, n = ("plausible", "peaks above precursor",
                       f"{len(fp)} strong peak(s) above the precursor: " + ", ".join(f"{m:.2f} ({100 * x:.0f} %)"
                                                                                     for m, x in fp) + ".")
        elif "precursor m/z does not fit" in r["signals"] or "isotope" in r["signals"]:
            continue  # already listed with the metadata findings
        else:
            v, c, n = ("no independent evidence", "flagged peaks only",
                       "Many peaks flagged by the model, but both checks without the model pass.")
        add(r, v, c, n, "review list")
    out.sort(key=lambda o: (o["library"], ["confirmed", "plausible", "unclear", "no independent evidence"].index(
        o["verdict"]), o["category"], o["id"]))
    cols = ["library", "id", "name", "verdict", "category", "note", "precursor_mz", "adduct", "flagged", "source"]
    with open(a.review / "hand_check.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    cnt = Counter((o["library"], o["verdict"], o["category"]) for o in out)
    md = ["# Hand check of the review list and the metadata findings", "",
          "See `scripts/hand_check.py` for how each finding was checked. Verdicts: *confirmed* (plain from the record "
          "or the peaks), *plausible*, *unclear*, *no independent evidence* (only the model's flags).", "",
          "| Library | Verdict | Category | Spectra |", "|---|---|---|---|"]
    md += [f"| {lib} | {v} | {c} | {n:,} |" for (lib, v, c), n in sorted(cnt.items())]
    (a.review / "hand_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

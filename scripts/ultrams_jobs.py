"""Job list for run 11 (UltraMS bits vs DreaMS bits), in the format of prepare_jobs.py.

Two parts:
  * positive mode: the exact spectra DreaMS scored in runs 4 and 5, rebuilt from results/run*/peaks.csv.gz and
    scores.csv (m/z and relative intensity as stored there, 5 decimals). Same spectra, same added noise, same replicate
    labels, so every comparison is paired.
  * negative mode (new, DreaMS was trained on positive mode only): MassBank spectra with charge -1, the same
    synthetic corruptions (clean, noise, weak noise, chimeric, wrong precursor, random m/z) and replicate groups.

numpy (+ the MassBank file for the negative part); no model.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

import pp_data as pp
import prepare_jobs as pj


def _is_single_negative_charge(meta: dict) -> bool | None:
    for key in ("precursor_type", "precursortype", "adduct", "precursor type"):
        if key in meta:
            v = meta[key].replace(" ", "")
            return v.endswith("]-") or v.endswith("]1-")
    if "charge" in meta:
        v = meta["charge"].strip()
        try:
            c = int(float(v.replace("-", ""))) * (-1 if "-" in v else 1)
        except ValueError:
            return None
        return None if c == 0 else c == -1
    return None


def clean_negative(spec: pp.Spectrum, min_peaks: int = 5) -> pp.Spectrum | None:
    """Negative-mode counterpart of pp.clean_and_check: ion mode negative, charge -1, MS2, m/z <= 1000 (as for the
    positive spectra, so that the two modes are compared on the same m/z range)."""
    if pp._is_positive(spec.meta) is not False:   # unknown or positive
        return None
    if _is_single_negative_charge(spec.meta) is False:
        return None
    meta = spec.meta
    # pp.clean_and_check rejects negative mode and charges other than +1; bypass those two checks, keep the rest
    saved = {k: meta.pop(k) for k in ("precursor_type", "precursortype", "adduct", "precursor type", "charge",
                                      "ionmode", "ion_mode", "ion mode", "polarity") if k in meta}
    try:
        out = pp.clean_and_check(spec, min_peaks)
    finally:
        meta.update(saved)
    return out


def load_negative(path: Path, cap: int = 200) -> list[pp.Spectrum]:
    pool, seen, total = [], set(), 0
    for spec in pp.read_spectra(path, "MassBank_NISTformat"):
        total += 1
        spec = clean_negative(spec)
        if spec is None or spec.sid in seen:
            continue
        seen.add(spec.sid)
        pool.append(pp.cap_peaks(spec, cap))
    print(f"[data] {path.name}: {total} read, {len(pool)} usable in negative mode (charge -1, MS2, m/z <= 1000); "
          f"instrument classes {Counter(pp.instrument_class(s.meta) for s in pool).most_common()}")
    return pool


def from_run(run: Path, skip: set[tuple[str, str]]) -> list[dict]:
    """Rebuild the jobs of an earlier DreaMS run from its stored peaks."""
    meta = {}
    with open(run / "scores.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            meta[(r["dataset"], r["sid"])] = r   # the same spectrum can be in "GNPS" and "GNPS gold"
    peaks = defaultdict(list)
    with gzip.open(run / "peaks.csv.gz", "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            peaks[(r["dataset"], r["sid"])].append(r)
    jobs = []
    for key, m in meta.items():
        sid = key[1]
        if key in skip or key not in peaks:
            continue
        rows = peaks[key]
        mz = np.array([float(r["mz"]) for r in rows])
        rel = np.array([float(r["rel_intensity"]) for r in rows])
        inj = [float(r["mz"]) for r in rows if r["injected"] == "1"]
        labels = [r["label"] for r in rows]
        jobs.append({
            "condition": m["condition"], "dataset": m["dataset"], "sid": sid, "base": m["base"], "name": m["name"],
            "instrument_type": m["instrument_type"], "instrument_class": m["instrument_class"],
            "precursor_mz": float(m["precursor_mz"]), "mz": mz.tolist(), "intensity": rel.tolist(),
            "injected_mz": inj, "group": m["group"], "labels": labels if any(labels) else None,
            "run": run.name,
        })
        skip.add(key)
    print(f"[{run.name}] {len(jobs)} spectra rebuilt: {Counter((j['dataset'], j['condition']) for j in jobs).most_common()}")
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, nargs="*", default=[Path("results/run4"), Path("results/run5")])
    ap.add_argument("--massbank", type=Path, default=None, help="MassBank_NISTformat.msp for the negative-mode part")
    ap.add_argument("--n-negative", type=int, default=300, help="clean negative-mode spectra for the synthetic benchmark")
    ap.add_argument("--negative-replicate-windows", type=int, default=1500)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=Path("jobs_ultrams.jsonl.gz"))
    a = ap.parse_args()

    jobs, skip = [], set()
    for run in a.runs:
        jobs += from_run(run, skip)
    if a.massbank is not None:
        neg = load_negative(a.massbank)
        syn = pj.synthetic(neg, a.n_negative, a.seed + 11, "MassBank negative")
        for j in syn:
            j["run"] = "negative"
        jobs += syn
        if a.negative_replicate_windows > 0:
            groups = pp.replicate_groups(neg, min_cos=0.7)
            rep = pj.add_replicates(groups, "MassBank negative replicates", a.negative_replicate_windows, 5,
                                    np.random.default_rng(a.seed + 12), True, "M")
            for j in rep:
                j["run"] = "negative"
            jobs += rep
    print(f"[jobs] {len(jobs)} jobs: {Counter((j['dataset'], j['condition']) for j in jobs).most_common()}")
    with gzip.open(a.out, "wt", encoding="utf-8") as fh:
        for j in jobs:
            fh.write(json.dumps(j) + "\n")


if __name__ == "__main__":
    main()

"""Build the job list for a run (numpy only, no model) and write it as gzipped JSON lines.

Parts (each can be switched off by a zero budget):
  1. synthetic benchmark on MassBank: clean spectra + five corrupted copies each (same selection as run 2),
  2. the same benchmark on GNPS (second data set), if a GNPS file is given,
  3. real ground truth: MassBank replicate groups; every peak is labelled 'real' (found in most replicates),
     'singleton' (found in no other replicate) or 'ambiguous',
  4. since run 5: GNPS replicate groups (same labels), and MassBank groups that were not used before
     (--exclude), with the compute budget shared evenly between instrument classes (--balance).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

import pp_data as pp


def n_windows(n_peaks: int, max_peaks: int = 60, context: int = 30) -> int:
    return 1 if n_peaks <= max_peaks else math.ceil((n_peaks - context) / (max_peaks - context))


def load(path: Path | None, source: str, cap: int = 200) -> list[pp.Spectrum]:
    if path is None or not path.exists():
        print(f"[skip] {path}")
        return []
    pool, seen, total = [], set(), 0
    for spec in pp.read_spectra(path, source):
        total += 1
        spec = pp.clean_and_check(spec)
        if spec is None or spec.sid in seen:
            continue
        seen.add(spec.sid)
        pool.append(pp.cap_peaks(spec, cap))
    n_capped = sum("capped_from" in s.meta for s in pool)
    print(f"[data] {path.name}: {total} read, {len(pool)} usable (positive mode, charge 1, MS2, m/z <= 1000); "
          f"{n_capped} capped to the {cap} most intense peaks")
    print(f"       instrument classes: {Counter(pp.instrument_class(s.meta) for s in pool).most_common()}")
    return pool


def synthetic(pool: list[pp.Spectrum], n: int, seed: int, dataset: str) -> list[dict]:
    pool = sorted(pool, key=lambda s: s.sid)
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(pool))
    chosen = [pool[i] for i in order[:n]]
    others = [pool[i] for i in order[n:]] or chosen
    jobs = []
    for j, s in enumerate(chosen):
        r = np.random.default_rng([seed, j])
        variants = [("clean", s), ("noise", pp.add_noise_peaks(s, r)), ("noise_weak", pp.add_weak_noise_peaks(s, r)),
                    ("chimeric", pp.make_chimeric(s, others[int(r.integers(len(others)))]))]
        wp = pp.wrong_precursor(s, others[:2000], r)
        if wp is not None:
            variants.append(("wrong_precursor", wp))
        variants.append(("random_mz", pp.random_mz(s, r)))
        for cond, v in variants:
            jobs.append(to_job(v, cond, dataset, base=s.sid))
    return jobs


def to_job(s: pp.Spectrum, cond: str, dataset: str, base: str, group: str = "", labels=None) -> dict:
    return {
        "condition": cond, "dataset": dataset, "sid": s.sid, "base": base, "name": s.name,
        "instrument_type": pp.instrument_text(s.meta), "instrument_class": pp.instrument_class(s.meta),
        "precursor_mz": s.precursor_mz, "mz": s.mz.round(5).tolist(), "intensity": s.intensity.tolist(),
        "injected_mz": s.injected_mz.round(5).tolist(), "group": group,
        "labels": None if labels is None else list(map(str, labels)),
    }


META_COLS = ["sid", "source", "name", "adduct", "precursor_mz", "instrument_class", "instrument_type", "exactmass",
             "formula", "smiles", "inchi", "inchikey"]


def write_meta(path: Path, spectra: list[pp.Spectrum]) -> None:
    """Metadata needed for checks that do not use the model (since run 8): stated compound and adduct."""
    import re
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(META_COLS)
        for s in spectra:
            m = s.meta
            smiles = m.get("smiles", "")
            if not smiles:
                hit = re.search(r'SMILES=([^"\s]+)', m.get("comments", ""))
                smiles = hit.group(1) if hit else ""
            w.writerow([s.sid, s.source, s.name, pp.adduct(m), s.precursor_mz, pp.instrument_class(m),
                        pp.instrument_text(m), m.get("exactmass", m.get("exact_mass", "")), m.get("formula", ""),
                        smiles, m.get("inchi", ""), m.get("inchikey", m.get("inchiaux", ""))])


def used_before(paths: list[Path]) -> set[str]:
    """Spectrum ids used as replicates in earlier runs (scores.csv of those runs)."""
    out = set()
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            out |= {r["sid"].removesuffix("#rep") for r in csv.DictReader(fh) if r["condition"] == "replicate"}
    return out


def add_replicates(groups: list[list[pp.Spectrum]], dataset: str, budget: int, max_members: int,
                   rng: np.random.Generator, balance: bool, prefix: str) -> list[dict]:
    """Pick groups at random until the window budget is used up. With balance=True the instrument classes take
    turns, so that a class with few groups (e.g. Orbitrap in MassBank) is not crowded out."""
    order = list(rng.permutation(len(groups)))
    if balance:
        by_cls: dict[str, list[int]] = {}
        for gi in order:
            by_cls.setdefault(pp.instrument_class(groups[gi][0].meta), []).append(gi)
        order = [gi for rnd in range(max(map(len, by_cls.values()), default=0))
                 for cls in sorted(by_cls) if rnd < len(by_cls[cls]) for gi in [by_cls[cls][rnd]]]
    jobs, used, n_groups, lab_count, cls_count = [], 0, 0, Counter(), Counter()
    for gi in order:
        g = groups[gi]
        members = list(range(min(len(g), max_members)))
        cost = sum(n_windows(g[m].n_peaks) for m in members)
        if used + cost > budget:
            continue
        labels = pp.label_replicate_peaks(g)
        used += cost
        n_groups += 1
        cls_count[pp.instrument_class(g[0].meta)] += 1
        gid = f"{prefix}{gi}"
        for m in members:
            job = to_job(g[m], "replicate", dataset, g[m].sid, group=gid, labels=labels[m])
            job["sid"] = g[m].sid + "#rep"  # the same spectrum may also be in the synthetic benchmark
            jobs.append(job)
            lab_count.update(labels[m].tolist())
    avail = Counter(pp.instrument_class(g[0].meta) for g in groups)
    print(f"[replicates] {dataset}: {len(groups)} groups available {dict(avail.most_common())}, {n_groups} used "
          f"{dict(cls_count.most_common())}, {used} windows, peak labels {dict(lab_count)}")
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--massbank", type=Path, required=True)
    ap.add_argument("--gnps", type=Path, default=None)
    ap.add_argument("--examples", type=Path, default=None)
    ap.add_argument("--n-massbank", type=int, default=500)
    ap.add_argument("--n-gnps", type=int, default=250)
    ap.add_argument("--n-gnps-curated", type=int, default=200)
    ap.add_argument("--peak-cap", type=int, default=200)
    ap.add_argument("--min-cos", type=float, default=0.7, help="replicates must be this similar to each other")
    ap.add_argument("--replicate-windows", type=int, default=1500, help="compute budget for replicate spectra")
    ap.add_argument("--max-members", type=int, default=5)
    ap.add_argument("--gnps-replicate-windows", type=int, default=0, help="compute budget for GNPS replicate groups")
    ap.add_argument("--exclude", type=Path, nargs="*", default=[],
                    help="scores.csv of earlier runs: MassBank groups with a spectrum used there are skipped")
    ap.add_argument("--balance", action="store_true", help="instrument classes take turns in the replicate budget")
    ap.add_argument("--library", choices=["", "gnps", "massbank"], default="",
                    help="since run 7: score every usable spectrum of this library (condition 'library')")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=Path("jobs.jsonl.gz"))
    a = ap.parse_args()

    mb = load(a.massbank, "MassBank_NISTformat", a.peak_cap)
    gn = load(a.gnps, "GNPS", a.peak_cap) if a.gnps else []
    ex = load(a.examples, "example_5_spectra", a.peak_cap) if a.examples else []

    jobs = [to_job(s, "example", "examples", s.sid) for s in ex]
    write_meta(a.out.parent / "library_meta.csv.gz", mb + gn)
    if a.library:
        lib, name = (gn, "GNPS library") if a.library == "gnps" else (mb, "MassBank library")
        jobs += [to_job(s, "library", name, s.sid) for s in lib]
        capped = sum("capped_from" in s.meta for s in lib)
        print(f"[library] {name}: {len(lib)} usable spectra, {capped} capped at {a.peak_cap} peaks, "
              f"{sum(n_windows(s.n_peaks) for s in lib)} windows; instrument classes "
              f"{dict(Counter(pp.instrument_class(s.meta) for s in lib).most_common())}")
    jobs += synthetic(mb, a.n_massbank, a.seed, "MassBank")
    if gn:
        jobs += synthetic(gn, a.n_gnps, a.seed, "GNPS")
        quality = Counter(s.meta.get("libraryquality", "?") for s in gn)
        print(f"[gnps] library quality values: {quality.most_common(6)}")
        gold = [s for s in gn if s.meta.get("libraryquality", "").strip() == "1"]
        if len(gold) >= 4 * a.n_gnps_curated:
            curated, name = gold, "GNPS gold"
        else:  # fallback: compact spectra without peaks above the precursor
            curated = [s for s in gn if s.n_peaks <= 100 and "capped_from" not in s.meta
                       and s.mz.max() <= s.precursor_mz + 1.0]
            name = "GNPS curated"
        print(f"[gnps] curated subset '{name}': {len(curated)} spectra, median peaks "
              f"{np.median([s.n_peaks for s in curated]) if curated else 0}")
        if curated:
            jobs += synthetic(curated, a.n_gnps_curated, a.seed + 7, name)

    # replicate groups (real ground truth)
    if a.replicate_windows > 0:
        groups = pp.replicate_groups(mb, min_cos=a.min_cos)
        if a.exclude:
            before = used_before(a.exclude)
            n0 = len(groups)
            groups = [g for g in groups if not any(s.sid in before for s in g)]
            print(f"[replicates] MassBank: {n0 - len(groups)} groups skipped (used in {', '.join(map(str, a.exclude))})")
        jobs += add_replicates(groups, "MassBank replicates", a.replicate_windows, a.max_members,
                               np.random.default_rng(a.seed + 1), a.balance, "G")
    if gn and a.gnps_replicate_windows > 0:
        keyed = sum(bool(pp.compound_key(s.meta)) for s in gn)
        with_adduct = sum(bool(pp.adduct(s.meta)) for s in gn)
        print(f"[replicates] GNPS: {keyed} of {len(gn)} spectra with a compound key, {with_adduct} with an adduct")
        groups = pp.gnps_replicate_groups(gn, min_cos=a.min_cos)
        jobs += add_replicates(groups, "GNPS replicates", a.gnps_replicate_windows, a.max_members,
                               np.random.default_rng(a.seed + 2), a.balance, "N")

    est = sum(n_windows(len(j["mz"])) for j in jobs)
    print(f"[jobs] {len(jobs)} jobs, about {est} model windows; by condition: "
          f"{Counter((j['dataset'], j['condition']) for j in jobs).most_common()}")
    with gzip.open(a.out, "wt", encoding="utf-8") as fh:
        for j in jobs:
            fh.write(json.dumps(j) + "\n")


if __name__ == "__main__":
    main()

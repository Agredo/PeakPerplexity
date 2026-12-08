"""Build the job list for a run (numpy only, no model) and write it as gzipped JSON lines.

Three parts:
  1. synthetic benchmark on MassBank: clean spectra + five corrupted copies each (same selection as run 2),
  2. the same benchmark on GNPS (second data set), if a GNPS file is given,
  3. real ground truth: MassBank replicate groups; every peak is labelled 'real' (found in most replicates),
     'singleton' (found in no other replicate) or 'ambiguous'.
"""
from __future__ import annotations

import argparse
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
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=Path("jobs.jsonl.gz"))
    a = ap.parse_args()

    mb = load(a.massbank, "MassBank_NISTformat", a.peak_cap)
    gn = load(a.gnps, "GNPS", a.peak_cap) if a.gnps else []
    ex = load(a.examples, "example_5_spectra", a.peak_cap) if a.examples else []

    jobs = [to_job(s, "example", "examples", s.sid) for s in ex]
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
    groups = pp.replicate_groups(mb, min_cos=a.min_cos)
    rng = np.random.default_rng(a.seed + 1)
    budget, used, n_groups, lab_count = a.replicate_windows, 0, 0, Counter()
    for gi in rng.permutation(len(groups)):
        g = groups[gi]
        labels = pp.label_replicate_peaks(g)
        members = list(range(min(len(g), a.max_members)))
        cost = sum(n_windows(g[m].n_peaks) for m in members)
        if used + cost > budget:
            continue
        used += cost
        n_groups += 1
        gid = f"G{gi}"
        for m in members:
            job = to_job(g[m], "replicate", "MassBank replicates", g[m].sid, group=gid, labels=labels[m])
            job["sid"] = g[m].sid + "#rep"  # the same spectrum may also be in the synthetic benchmark
            jobs.append(job)
            lab_count.update(labels[m].tolist())
    print(f"[replicates] {len(groups)} groups available, {n_groups} used, {used} windows, peak labels {dict(lab_count)}")

    est = sum(n_windows(len(j["mz"])) for j in jobs)
    print(f"[jobs] {len(jobs)} jobs, about {est} model windows; by condition: "
          f"{Counter((j['dataset'], j['condition']) for j in jobs).most_common()}")
    with gzip.open(a.out, "wt", encoding="utf-8") as fh:
        for j in jobs:
            fh.write(json.dumps(j) + "\n")


if __name__ == "__main__":
    main()

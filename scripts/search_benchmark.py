"""Does cleaning help library search? (run 9, no model needed: uses the bits of runs 7 and 8)

A query spectrum is searched in a library: candidates within 0.02 Da of its precursor m/z, ranked by cosine
similarity (square-root intensities, peaks matched within 0.02 Da). The query is identified if the best-scoring
compound (first block of the InChIKey) is the right one. Counted are only queries whose compound is in the library.

Experiments (high-resolution spectra only: QTOF/TOF and Orbitrap/FT):
  * MassBank across labs: each MassBank spectrum against the MassBank spectra of the other contributors;
  * GNPS against MassBank, and MassBank against GNPS (the raw library as query or as library).
Variants, applied to query and library alike unless stated:
  * raw:       all peaks of the scored spectra (the 200 strongest, m/z < 1000);
  * clean:     clean v1.1 (--max-noise 0.5 for MassBank, 0.9 for GNPS; strong peaks are kept);
  * intensity: per spectrum the same number of peaks removed as clean, the weakest ones;
  * random:    per spectrum the same number of peaks removed as clean, chosen at random;
  * and clean on one side only.
If clean beats raw but not intensity, the model adds nothing to removing weak peaks.
With --rule-v2 (run 14) also: clean v2 (no model, scripts/rule_v2.py; same thresholds and strong-peak decision),
the same number of weakest and of random peaks removed, and clean v2 on the library side only.

    python scripts/search_benchmark.py --massbank results/run8 --gnps results/run7 --meta library_meta.csv.gz \
        --out results/search
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

import pp_data as pp
from library_report import LOW_MASS, decide, read_peaks

HIRES = {"QTOF/TOF", "Orbitrap/FT"}
VARIANTS = ["raw", "clean", "intensity", "random"]
MEASURES = ["cosine", "entropy", "binary"]
OPEN_MEASURES = ["cosine", "binary"]
COMBOS = [("raw", "raw"), ("clean", "clean"), ("intensity", "intensity"), ("random", "random"),
          ("clean", "raw"), ("raw", "clean")]
LABEL = {"raw": "raw", "clean": "clean (model)", "intensity": "weakest peaks removed",
         "random": "random peaks removed", "clean2": "clean v2 (no model)",
         "intensity2": "weakest removed, as many as v2", "random2": "random removed, as many as v2"}
V2_VARIANTS = ["clean2", "intensity2", "random2"]
V2_COMBOS = [("clean2", "clean2"), ("intensity2", "intensity2"), ("random2", "random2"), ("raw", "clean2")]


def same_count_masks(d: dict, n: int, eligible: np.ndarray, sid: str, salt: str = "") -> dict:
    """Masks with the n weakest and n random eligible peaks removed."""
    cand = np.flatnonzero(eligible)
    weakest = cand[np.argsort(d["rel"][cand], kind="stable")[:n]]
    rnd = np.random.default_rng(zlib.crc32((sid + salt).encode()))
    chosen = rnd.choice(cand, size=min(n, len(cand)), replace=False) if n else np.array([], dtype=int)
    out = {}
    for name, idx in (("intensity", weakest), ("random", chosen)):
        mk = np.ones(len(d["mz"]), bool)
        mk[idx] = False
        out[name] = mk
    return out


def load(run: Path, meta: dict, threshold: float, rule: dict, library: str, rule2: dict | None = None) -> dict:
    """High-resolution spectra with a known compound, with the peak masks of the four variants (seven with rule2)."""
    out = {}
    for sid, d in read_peaks(run / "peaks.csv.gz").items():
        m = meta.get(sid)
        if m is None or m["instrument_class"] not in HIRES:
            continue
        ik = pp.compound_key(m)[:14]
        if len(ik) < 14 or not ik.isalpha():
            continue
        remove, _, _ = decide(rule, d, threshold)
        eligible = d["scored"] & (d["mz"] >= LOW_MASS) & (d["rel"] < rule.get("strong_rel", 0.05))
        n = int(remove.sum())
        cand = np.flatnonzero(eligible)
        weakest = cand[np.argsort(d["rel"][cand], kind="stable")[:n]]
        rnd = np.random.default_rng(zlib.crc32(sid.encode()))
        chosen = rnd.choice(cand, size=min(n, len(cand)), replace=False) if n else np.array([], dtype=int)
        masks = {"raw": np.ones(len(d["mz"]), bool), "clean": ~remove}
        for name, idx in (("intensity", weakest), ("random", chosen)):
            mk = np.ones(len(d["mz"]), bool)
            mk[idx] = False
            masks[name] = mk
        n2 = 0
        if rule2 is not None:
            import rule_v2
            decision, _ = rule_v2.decide(rule2, d["mz"], d["rel"], float(m["precursor_mz"]), threshold)
            remove2 = np.isin(decision, ["noise", "cap"])
            n2 = int(remove2.sum())
            masks["clean2"] = ~remove2
            same = same_count_masks(d, n2, eligible, sid, salt=":v2")
            masks["intensity2"], masks["random2"] = same["intensity"], same["random"]
        contributor = sid.split(":", 1)[-1].split("-")[1] if library == "MassBank" else library
        out[sid] = {"mz": d["mz"], "x": d["rel"], "masks": masks, "ik": ik, "prec": float(m["precursor_mz"]),
                    "contributor": contributor, "removed": n, "removed2": n2, "peaks": len(d["mz"]),
                    "library": library, "name": m["name"]}
    return out


def _entropy(p: np.ndarray) -> float:
    p = p[p > 0]
    return float(-(p * np.log(p)).sum())


def _weighted(x: np.ndarray) -> np.ndarray:
    """Intensities summing to 1, low-entropy spectra flattened as in Li et al. (2021)."""
    p = x / x.sum()
    h = _entropy(p)
    if h < 3:
        p = p ** (0.25 + 0.25 * h)
        p = p / p.sum()
    return p


def similarity(mz1, x1, mz2, x2, tol=0.02) -> tuple[float, float, float]:
    """Cosine of square-root intensities, entropy similarity and binary cosine (every peak counts the same: matched
    peaks / sqrt(n1 * n2)), from one greedy assignment: peak pairs within tol, largest intensity products first, each
    peak used once."""
    if len(mz1) == 0 or len(mz2) == 0:
        return 0.0, 0.0, 0.0
    lo = np.searchsorted(mz2, mz1 - tol, "left")
    hi = np.searchsorted(mz2, mz1 + tol, "right")
    cnt = hi - lo
    pairs: list[tuple[int, int]] = []
    if cnt.sum():
        i = np.repeat(np.arange(len(mz1)), cnt)
        j = np.concatenate([np.arange(a, b) for a, b in zip(lo, hi) if b > a])
        used1, used2 = set(), set()
        for k in np.argsort(-(x1[i] * x2[j]), kind="stable"):
            a, b = int(i[k]), int(j[k])
            if a not in used1 and b not in used2:
                used1.add(a)
                used2.add(b)
                pairs.append((a, b))
    w1, w2 = np.sqrt(x1), np.sqrt(x2)
    cos = sum(w1[a] * w2[b] for a, b in pairs) / (np.linalg.norm(w1) * np.linalg.norm(w2))
    p, q = _weighted(x1), _weighted(x2)
    merged = np.concatenate([p, q]) / 2
    for a, b in pairs:
        merged[a] += q[b] / 2
        merged[len(p) + b] = 0.0
    ent = 1 - (2 * _entropy(merged) - _entropy(p) - _entropy(q)) / np.log(4)
    return float(cos), float(ent), len(pairs) / float(np.sqrt(len(mz1) * len(mz2)))


def view(s: dict, variant: str):
    mk = s["masks"][variant]
    return s["mz"][mk], s["x"][mk]


def search(queries: dict, library: dict, same_contributor_excluded: bool, max_queries: int, seed: int,
           tol: float = 0.02) -> dict:
    """Per combo: for each identifiable query, whether the right compound comes first, and its rank."""
    lib_ids = sorted(library, key=lambda k: library[k]["prec"])
    lib_prec = np.array([library[k]["prec"] for k in lib_ids])
    qids = sorted(queries)
    random.Random(seed).shuffle(qids)
    results = {(measure, c): {} for measure in MEASURES for c in COMBOS}
    n = 0
    for q in qids:
        qs = queries[q]
        lo, hi = np.searchsorted(lib_prec, qs["prec"] - tol), np.searchsorted(lib_prec, qs["prec"] + tol, "right")
        cands = [lib_ids[k] for k in range(lo, hi) if lib_ids[k] != q
                 and not (same_contributor_excluded and library[lib_ids[k]]["contributor"] == qs["contributor"])]
        if not any(library[c]["ik"] == qs["ik"] for c in cands):
            continue
        n += 1
        for combo in COMBOS:
            qmz, qx = view(qs, combo[0])
            best = [defaultdict(float) for _ in MEASURES]
            for c in cands:
                lmz, lx = view(library[c], combo[1])
                for b, val in zip(best, similarity(qmz, qx, lmz, lx)):
                    b[library[c]["ik"]] = max(b[library[c]["ik"]], val)
            for measure, b in zip(MEASURES, best):
                right = b[qs["ik"]]
                rank = 1 + sum(v > right for k, v in b.items() if k != qs["ik"])
                wrong = max((v for k, v in b.items() if k != qs["ik"]), default=0.0)
                results[(measure, combo)][q] = {"rank": rank, "right": right, "wrong": wrong, "compounds": len(b)}
        if n >= max_queries:
            break
    return results


def binned(spectra: list[dict], variant: str, measure: str, width: float = 0.02):
    """Spectra as unit vectors over m/z bins of 0.02 Da (square-root intensities, or 1 per peak for binary)."""
    from scipy import sparse
    rows, cols, vals = [], [], []
    for r, s in enumerate(spectra):
        mz, x = view(s, variant)
        rows.append(np.full(len(mz), r))
        cols.append(np.round(mz / width).astype(np.int64))
        vals.append(np.sqrt(x) if measure == "cosine" else np.ones(len(mz)))
    m = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                          shape=(len(spectra), int(1000 / width) + 2), dtype=np.float32)
    norm = np.sqrt(np.asarray(m.multiply(m).sum(axis=1)).ravel())
    norm[norm == 0] = 1
    return sparse.diags(1 / norm) @ m


def open_search(queries: dict, library: dict, same_contributor_excluded: bool, max_queries: int, seed: int) -> dict:
    """Search without a precursor filter: every library spectrum is a candidate (binned cosine, 0.02 Da bins)."""
    lib_ids = sorted(library)
    lib = [library[k] for k in lib_ids]
    codes = {ik: i for i, ik in enumerate(sorted({s["ik"] for s in lib}))}
    lib_ik = np.array([codes[s["ik"]] for s in lib])
    lib_con = np.array([s["contributor"] for s in lib])
    pos = {k: i for i, k in enumerate(lib_ids)}
    qids = sorted(queries)
    random.Random(seed).shuffle(qids)
    chosen = []
    for q in qids:
        qs = queries[q]
        ok = lib_ik == codes.get(qs["ik"], -1)
        if same_contributor_excluded:
            ok &= lib_con != qs["contributor"]
        if q in pos:
            ok[pos[q]] = False
        if ok.any():
            chosen.append(q)
        if len(chosen) >= max_queries:
            break
    results = {}
    mats = {}
    for measure in OPEN_MEASURES:
        for v in VARIANTS:
            mats[(measure, v)] = binned(lib, v, measure)
        for combo in COMBOS:
            res = results[(measure, combo)] = {}
            Q = binned([queries[q] for q in chosen], combo[0], measure)
            L = mats[(measure, combo[1])]
            for start in range(0, len(chosen), 256):
                S = (Q[start:start + 256] @ L.T).toarray()
                for row, q in enumerate(chosen[start:start + 256]):
                    sc = S[row]
                    qs = queries[q]
                    bad = np.zeros(len(lib), bool)
                    if same_contributor_excluded:
                        bad |= lib_con == qs["contributor"]
                    if q in pos:
                        bad[pos[q]] = True
                    sc = np.where(bad, -1.0, sc)
                    right_mask = lib_ik == codes[qs["ik"]]
                    right = float(sc[right_mask].max())
                    above = lib_ik[(sc > right) & ~right_mask]
                    wrong = float(sc[~right_mask].max()) if (~right_mask).any() else 0.0
                    res[q] = {"rank": 1 + len(np.unique(above)), "right": right, "wrong": wrong,
                              "compounds": len(codes)}
    return results


def summarize(results: dict) -> dict:
    out = {}
    for measure in [m for m in MEASURES if (m, ("raw", "raw")) in results]:
        raw = results[(measure, ("raw", "raw"))]
        for combo in COMBOS:
            r = results[(measure, combo)]
            if not r:
                continue
            top1 = np.array([v["rank"] == 1 for v in r.values()])
            rr = np.array([1 / v["rank"] for v in r.values()])
            gained = sum(r[q]["rank"] == 1 and raw[q]["rank"] > 1 for q in r)
            lost = sum(r[q]["rank"] > 1 and raw[q]["rank"] == 1 for q in r)
            boot = np.random.default_rng(0).integers(0, len(top1), (500, len(top1)))
            diff = top1.astype(float) - np.array([raw[q]["rank"] == 1 for q in r], float)
            lo, hi = np.percentile(diff[boot].mean(1), [2.5, 97.5])
            out[f"{measure}|{combo[0]}|{combo[1]}"] = {
                "queries": len(r), "top1": float(top1.mean()), "mrr": float(rr.mean()), "gained": int(gained),
                "lost": int(lost), "diff_ci": [float(lo), float(hi)],
                "right_score": float(np.median([v["right"] for v in r.values()])),
                "wrong_score": float(np.median([v["wrong"] for v in r.values()])),
                "candidates": float(np.median([v["compounds"] for v in r.values()]))}
    return out


PAIRS = [(("clean", "clean"), ("intensity", "intensity")), (("raw", "clean"), ("intensity", "intensity")),
         (("clean2", "clean2"), ("intensity2", "intensity2")), (("raw", "clean2"), ("intensity2", "intensity2")),
         (("clean2", "clean2"), ("clean", "clean"))]


def paired(results: dict) -> dict:
    """Does a rule pick better peaks than removing as many of the weakest? Difference in queries identified between
    two variants on the same queries, with a 95 % bootstrap interval (queries resampled)."""
    out = {}
    for measure in MEASURES:
        for a, b in PAIRS:
            ra, rb = results.get((measure, a)), results.get((measure, b))
            if not ra or not rb:
                continue
            qs = sorted(set(ra) & set(rb))
            diff = np.array([float(ra[q]["rank"] == 1) - float(rb[q]["rank"] == 1) for q in qs])
            boot = np.random.default_rng(0).integers(0, len(diff), (500, len(diff)))
            lo, hi = np.percentile(diff[boot].mean(1), [2.5, 97.5])
            out[f"{measure}|{a[0]}|{a[1]}|vs|{b[0]}|{b[1]}"] = {
                "queries": len(qs), "diff": float(diff.mean()), "ci": [float(lo), float(hi)],
                "only_a": int((diff > 0).sum()), "only_b": int((diff < 0).sum())}
    return out


def figure(all_metrics: dict, out: Path):
    """Change in identified queries against raw spectra, with 95 % bootstrap intervals; one panel per experiment."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT, GRID

    exps = list(all_metrics)
    cols = min(3, len(exps))
    rows = (len(exps) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(4.6 * cols, 4.1 * rows), layout="constrained", squeeze=False,
                             sharey=True)
    shown = [("clean", "clean"), ("intensity", "intensity"), ("random", "random"), ("clean", "raw"), ("raw", "clean")]
    names = ["clean\n(model)", "weakest\nremoved", "random\nremoved", "clean\nquery only", "clean\nlibrary only"]
    if any(k.endswith("|clean2|clean2") for m in all_metrics.values() for k in m):
        shown = [("clean", "clean"), ("intensity", "intensity"), ("raw", "clean"),
                 ("clean2", "clean2"), ("intensity2", "intensity2"), ("random2", "random2"), ("raw", "clean2")]
        names = ["v1\n(model)", "weakest,\nas v1", "v1\nlibrary", "v2\n(no model)", "weakest,\nas v2",
                 "random,\nas v2", "v2\nlibrary"]
    style = [("cosine", BLUE, -0.18), ("entropy", ORANGE, 0.0), ("binary", AQUA, 0.18)]
    for n, exp in enumerate(exps):
        ax = axes[n // cols][n % cols]
        m = all_metrics[exp]
        raws = []
        for measure, color, dx in style:
            if f"{measure}|raw|raw" not in m:
                continue
            raws.append(f"{100 * m[f'{measure}|raw|raw']['top1']:.1f} % ({measure})")
            for x, combo in enumerate(shown):
                v = m.get(f"{measure}|{combo[0]}|{combo[1]}")
                if v is None:
                    continue
                d = 100 * (v["top1"] - m[f"{measure}|raw|raw"]["top1"])
                lo, hi = 100 * v["diff_ci"][0], 100 * v["diff_ci"][1]
                ax.errorbar(x + dx, d, yerr=[[d - lo], [hi - d]], fmt="o", color=color, markersize=5.5, capsize=3,
                            linewidth=1.3, label=measure if x == 0 else None)
        ax.axhline(0, color=TEXT, linewidth=0.9)
        ax.set_xticks(range(len(shown)), names, fontsize=8)
        q = next(iter(m.values()))["queries"]
        ax.set_title(f"{exp}, {q:,} queries\nidentified with raw spectra:\n" + ", ".join(raws), loc="left", fontsize=9)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        if n % cols == 0:
            ax.set_ylabel("change in queries identified vs. raw\n(percentage points, 95 % interval)")
    for n in range(len(exps), rows * cols):
        axes[n // cols][n % cols].set_visible(False)
    handles = [plt.Line2D([], [], color=c, marker="o", linestyle="", label=mname) for mname, c, _ in style]
    fig.legend(handles=handles, loc="outside lower center", ncol=3, frameon=False, fontsize=9)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--massbank", type=Path, default=Path("results/run8"))
    ap.add_argument("--gnps", type=Path, default=Path("results/run7"))
    ap.add_argument("--meta", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("results/search"))
    ap.add_argument("--max-queries", type=int, default=6000)
    ap.add_argument("--max-open", type=int, default=3000, help="queries per open-search experiment (0: none)")
    ap.add_argument("--seed", type=int, default=9)
    ap.add_argument("--rule-v2", action="store_true", help="also clean v2 without a model (run 14)")
    a = ap.parse_args()
    rule = json.loads(Path("results/cleaning_rule/rule.json").read_text(encoding="utf-8"))
    rule2 = None
    if a.rule_v2:
        import rule_v2
        rule2 = rule_v2.load_rule()
        VARIANTS.extend(V2_VARIANTS)
        COMBOS.extend(V2_COMBOS)
    with gzip.open(a.meta, "rt", encoding="utf-8") as fh:
        meta = {r["sid"]: r for r in csv.DictReader(fh)}
    mb = load(a.massbank, meta, 0.5, rule, "MassBank", rule2) if (a.massbank / "peaks.csv.gz").exists() else {}
    gn = load(a.gnps, meta, 0.9, rule, "GNPS", rule2) if (a.gnps / "peaks.csv.gz").exists() else {}
    print(f"MassBank: {len(mb):,} high-resolution spectra with a compound; GNPS: {len(gn):,}")
    experiments = {}
    if mb:
        experiments["MassBank across labs"] = search(mb, mb, True, a.max_queries, a.seed)
    if mb and gn:
        experiments["GNPS against MassBank"] = search(gn, mb, False, a.max_queries, a.seed)
        experiments["MassBank against GNPS"] = search(mb, gn, False, a.max_queries, a.seed)
    if mb and a.max_open > 0:
        experiments["MassBank across labs, open search"] = open_search(mb, mb, True, a.max_open, a.seed)
    if mb and gn and a.max_open > 0:
        experiments["GNPS against MassBank, open search"] = open_search(gn, mb, False, a.max_open, a.seed)
        experiments["MassBank against GNPS, open search"] = open_search(mb, gn, False, a.max_open, a.seed)
    metrics = {e: summarize(r) for e, r in experiments.items()}
    metrics = {e: m for e, m in metrics.items() if m}
    pairs = {e: paired(r) for e, r in experiments.items()} if a.rule_v2 else {}
    a.out.mkdir(parents=True, exist_ok=True)
    removed = {lib: (sum(s["removed"] for s in d.values()), sum(s["peaks"] for s in d.values()))
               for lib, d in (("MassBank", mb), ("GNPS", gn)) if d}
    removed2 = {lib: (sum(s["removed2"] for s in d.values()), sum(s["peaks"] for s in d.values()))
                for lib, d in (("MassBank", mb), ("GNPS", gn)) if d} if a.rule_v2 else {}
    # how far v1 and v2 agree on which peaks to remove
    overlap = {}
    for lib, d in (("MassBank", mb), ("GNPS", gn)):
        if d and a.rule_v2:
            both = sum(int((~s["masks"]["clean"] & ~s["masks"]["clean2"]).sum()) for s in d.values())
            overlap[lib] = {"both": both, "v1_only": removed[lib][0] - both, "v2_only": removed2[lib][0] - both}
    (a.out / "metrics.json").write_text(json.dumps({"experiments": metrics, "removed": removed,
                                                    "removed_v2": removed2, "v1_v2_overlap": overlap,
                                                    "paired": pairs}, indent=2),
                                        encoding="utf-8")
    with gzip.open(a.out / "queries.csv.gz", "wt", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["experiment", "measure", "query", "compound", "query_variant", "library_variant", "rank",
                    "right_score", "best_wrong_score"])
        for e, res in experiments.items():
            for (measure, combo), r in res.items():
                for q, v in r.items():
                    w.writerow([e, measure, q.split(":", 1)[-1], (mb.get(q) or gn.get(q))["ik"], combo[0], combo[1],
                                v["rank"], round(v["right"], 4), round(v["wrong"], 4)])
    if metrics:
        figure(metrics, a.out / "figures" / "search.png")
    md = ["# Does cleaning help library search?", "",
          "- **Search with precursor filter:** candidates within 0.02 Da of the query's precursor m/z, ranked by "
          "cosine similarity (square-root intensities), entropy similarity (Li et al. 2021) or binary cosine (every "
          "peak counts the same); peaks matched within 0.02 Da.",
          "- **Open search:** every library spectrum is a candidate, spectra binned to 0.02 Da (cosine and binary "
          "cosine).",
          "- Identified if the right compound (first block of the InChIKey) ranks first. Only queries whose compound "
          "is among the candidates; high-resolution spectra only (QTOF/TOF, Orbitrap/FT).", "",
          "Peaks removed by clean: " + "; ".join(f"{lib} {r:,} of {t:,} ({100 * r / max(t, 1):.1f} %)"
                                                for lib, (r, t) in removed.items()) + ".", ""]
    if a.rule_v2:
        md[-1:-1] = ["Peaks removed by clean v2 (no model; threshold 0.5 for MassBank, 0.9 for GNPS, strong peaks kept): " +
                     "; ".join(f"{lib} {r:,} of {t:,} ({100 * r / max(t, 1):.1f} %)" for lib, (r, t) in removed2.items()) +
                     ". Removed by both rules: " +
                     "; ".join(f"{lib} {o['both']:,} (v1 only {o['v1_only']:,}, v2 only {o['v2_only']:,})"
                               for lib, o in overlap.items()) + ".", ""]
    for e, m in metrics.items():
        for measure in MEASURES:
            if f"{measure}|raw|raw" not in m:
                continue
            base = m[f"{measure}|raw|raw"]
            md += [f"## {e}: {measure}", "",
                   "| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | "
                   "Median score, right / best wrong |", "|---|---|---|---|---|---|---|---|"]
            for combo in COMBOS:
                k = f"{measure}|{combo[0]}|{combo[1]}"
                if k not in m:
                    continue
                v = m[k]
                ch = "–" if combo == ("raw", "raw") else (
                    f"{100 * (v['top1'] - base['top1']):+.2f} points ({100 * v['diff_ci'][0]:+.2f} to "
                    f"{100 * v['diff_ci'][1]:+.2f})")
                md.append(f"| {LABEL[combo[0]]} | {LABEL[combo[1]]} | {v['queries']:,} | {100 * v['top1']:.2f} % | "
                          f"{ch} | {v['gained']} | {v['lost']} | {v['right_score']:.3f} / {v['wrong_score']:.3f} |")
            md.append("")
    if pairs:
        if a.rule_v2:
            md[0] = "# Run 14: does clean v2 (no model) help library search?"
        pair_label = {"clean|clean|vs|intensity|intensity": "v1 vs. weakest (as many as v1)",
                      "raw|clean|vs|intensity|intensity": "v1 library only vs. weakest (as many as v1)",
                      "clean2|clean2|vs|intensity2|intensity2": "**v2 vs. weakest (as many as v2)**",
                      "raw|clean2|vs|intensity2|intensity2": "v2 library only vs. weakest (as many as v2)",
                      "clean2|clean2|vs|clean|clean": "v2 vs. v1"}
        md += ["## Does the rule pick better peaks than removing as many of the weakest?", "",
               "Difference in queries identified on the same queries (percentage points, 95 % bootstrap interval); "
               "*a* / *b*: queries identified only with the first / only with the second variant.", "",
               "| Experiment | Measure | Comparison | Difference | a / b |", "|---|---|---|---|---|"]
        for e, pm in pairs.items():
            for k, v in pm.items():
                measure, rest = k.split("|", 1)
                md.append(f"| {e} | {measure} | {pair_label[rest]} | {100 * v['diff']:+.2f} ({100 * v['ci'][0]:+.2f} to "
                          f"{100 * v['ci'][1]:+.2f}) | {v['only_a']} / {v['only_b']} |")
        md.append("")
    md += ["![Change in queries identified against raw spectra, per variant, with 95 % bootstrap intervals]"
           "(figures/search.png)", ""]
    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

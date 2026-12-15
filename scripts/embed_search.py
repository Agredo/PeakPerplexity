"""Run 12: library search with UltraMS embeddings against cosine and entropy similarity (the setting of run 9).

Same queries and libraries as scripts/search_benchmark.py (high-resolution spectra with a known compound from runs 7
and 8, the same seed): a query is identified if the right compound (first block of the InChIKey) ranks first.
  * with precursor filter: candidates within 0.02 Da of the query's precursor m/z;
  * open search: every library spectrum is a candidate.
Scores: cosine (square-root intensities) and entropy similarity on the raw peaks, binned cosine for open search
(as in run 9), and the cosine of the embeddings of each UltraMS model (embed_library.py).

Besides the hit rate: how well does each score tell the right compound from the best wrong one, i.e. could it flag a
spectrum stored under the wrong compound? ROC-AUC of the best score of the stated compound vs. the best score of
another compound among the candidates (a spectrum whose own compound scores like a foreign one is suspicious).

numpy + matplotlib; no model. Writes summary.md, metrics.json, figures/ into --out.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np

import pp_data as pp
from search_benchmark import binned, load, similarity

LABEL = {"cosine": "cosine (peaks)", "entropy": "entropy similarity (peaks)", "binned": "cosine (0.02-Da bins)",
         "unsupervised": "UltraMS Unsupervised (embedding)", "mona": "UltraMS MoNA contrastive (embedding)",
         "search": "UltraMS Search (embedding)"}


def load_embeddings(shards: Path, kinds: list[str]) -> dict:
    out = {}
    for kind in kinds:
        ids, embs = [], []
        for f in sorted(shards.glob(f"*/{kind}.npz")):
            d = np.load(f)
            ids += d["sid"].tolist()
            embs.append(d["emb"].astype(np.float32))
        if ids:
            e = np.concatenate(embs)
            out[kind] = {sid: e[i] for i, sid in enumerate(ids)}
            print(f"[emb] {kind}: {len(ids)} spectra")
    return out


def choose(queries: dict, library: dict, exclude_same: bool, max_queries: int, seed: int, tol: float | None):
    """The query order and selection of run 9: shuffled with the seed, kept if the compound is among the candidates."""
    lib_ids = sorted(library, key=lambda k: library[k]["prec"])
    lib_prec = np.array([library[k]["prec"] for k in lib_ids])
    qids = sorted(queries)
    random.Random(seed).shuffle(qids)
    chosen = []
    for q in qids:
        qs = queries[q]
        if tol is None:
            cands = lib_ids
        else:
            lo, hi = np.searchsorted(lib_prec, qs["prec"] - tol), np.searchsorted(lib_prec, qs["prec"] + tol, "right")
            cands = lib_ids[lo:hi]
        cands = [c for c in cands if c != q and not (exclude_same and library[c]["contributor"] == qs["contributor"])]
        if any(library[c]["ik"] == qs["ik"] for c in cands):
            chosen.append((q, cands))
        if len(chosen) >= max_queries:
            break
    return chosen


def rank_and_margin(best: dict, ik: str):
    right = best.get(ik, -np.inf)
    wrong = max((v for k, v in best.items() if k != ik), default=-np.inf)
    return 1 + sum(v > right for k, v in best.items() if k != ik), right, wrong


def precursor_search(queries, library, emb, exclude_same, max_queries, seed):
    chosen = choose(queries, library, exclude_same, max_queries, seed, 0.02)
    res = defaultdict(dict)
    for q, cands in chosen:
        qs = queries[q]
        best = defaultdict(lambda: defaultdict(lambda: -np.inf))
        for c in cands:
            ls = library[c]
            cos, ent, _ = similarity(qs["mz"], qs["x"], ls["mz"], ls["x"])
            for name, v in (("cosine", cos), ("entropy", ent)):
                best[name][ls["ik"]] = max(best[name][ls["ik"]], v)
            for kind, e in emb.items():
                if q in e and c in e:
                    best[kind][ls["ik"]] = max(best[kind][ls["ik"]], float(e[q] @ e[c]))
        for name, b in best.items():
            if name in emb and q not in emb[name]:
                continue
            res[name][q] = rank_and_margin(b, qs["ik"])
    return res, len(chosen)


def open_search(queries, library, emb, exclude_same, max_queries, seed):
    chosen = choose(queries, library, exclude_same, max_queries, seed, None)
    lib_ids = sorted(library)
    lib = [library[k] for k in lib_ids]
    pos = {k: i for i, k in enumerate(lib_ids)}
    codes = {ik: i for i, ik in enumerate(sorted({s["ik"] for s in lib}))}
    lib_ik = np.array([codes[s["ik"]] for s in lib])
    lib_con = np.array([s["contributor"] for s in lib])
    mats = {"binned": (binned([queries[q] for q, _ in chosen], "raw", "cosine"), binned(lib, "raw", "cosine"))}
    for kind, e in emb.items():
        dim = len(next(iter(e.values())))
        L = np.stack([e.get(k, np.zeros(dim, np.float32)) for k in lib_ids])
        Q = np.stack([e.get(q, np.zeros(dim, np.float32)) for q, _ in chosen])
        mats[kind] = (Q, L)
    res = defaultdict(dict)
    for name, (Q, L) in mats.items():
        for start in range(0, len(chosen), 256):
            S = Q[start:start + 256] @ L.T
            S = S.toarray() if hasattr(S, "toarray") else S
            for row, (q, _) in enumerate(chosen[start:start + 256]):
                if name in emb and q not in emb[name]:
                    continue
                qs = queries[q]
                sc = S[row].astype(np.float64)
                bad = np.zeros(len(lib), bool)
                if exclude_same:
                    bad |= lib_con == qs["contributor"]
                if q in pos:
                    bad[pos[q]] = True
                sc = np.where(bad, -np.inf, sc)
                right_mask = lib_ik == codes[qs["ik"]]
                right = float(sc[right_mask].max())
                above = lib_ik[(sc > right) & ~right_mask]
                wrong = float(sc[~right_mask].max())
                res[name][q] = (1 + len(np.unique(above)), right, wrong)
    return res, len(chosen)


def summarize(res: dict) -> dict:
    out = {}
    for name, r in res.items():
        v = np.array(list(r.values()), dtype=float)
        if not len(v):
            continue
        ranks, right, wrong = v[:, 0], v[:, 1], v[:, 2]
        ok = np.isfinite(right) & np.isfinite(wrong)
        out[name] = {"queries": int(len(v)), "top1": float((ranks == 1).mean()), "mrr": float((1 / ranks).mean()),
                     "right_score": float(np.median(right[ok])) if ok.any() else float("nan"),
                     "wrong_score": float(np.median(wrong[ok])) if ok.any() else float("nan"),
                     "auc_right_vs_wrong": pp.roc_auc(wrong[ok], right[ok]) if ok.sum() > 10 else float("nan")}
    return out


def paired_ci(res: dict, a: str, b: str, n_boot: int = 2000, seed: int = 0):
    """Bootstrap 95 % interval of top1(b) - top1(a) on the queries both scored."""
    qs = sorted(set(res[a]) & set(res[b]))
    if not qs:
        return None
    x = np.array([res[b][q][0] == 1 for q in qs], float) - np.array([res[a][q][0] == 1 for q in qs], float)
    rng = np.random.default_rng(seed)
    boots = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(n_boot)]
    return float(x.mean()), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def figure(metrics: dict, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
    COL = {"cosine": "#9a9a9a", "entropy": "#666666", "binned": "#9a9a9a", "unsupervised": "#84b9f3",
           "mona": "#00b894", "search": "#257de0"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": TEXT2,
                         "axes.labelcolor": TEXT, "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlesize": 11,
                         "axes.titleweight": "bold", "axes.titlecolor": TEXT})
    exps = list(metrics)
    order = ["cosine", "entropy", "binned", "unsupervised", "mona", "search"]
    fig, ax = plt.subplots(figsize=(9.2, 0.55 * len(exps) * 4 + 1.2))
    y, labels, ticks = 0.0, [], []
    for e in exps:
        names = [n for n in order if n in metrics[e]]
        for j, n in enumerate(names):
            v = 100 * metrics[e][n]["top1"]
            ax.barh(y - j * 0.8, v, height=0.7, color=COL[n])
            ax.text(v + 0.6, y - j * 0.8, f"{v:.1f} %", va="center", fontsize=8.5, color=TEXT)
        ticks.append(y - (len(names) - 1) * 0.4)
        labels.append(e.replace(", ", ",\n"))
        y -= len(names) * 0.8 + 1.0
    ax.set_yticks(ticks)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlim(0, 105)
    ax.set_xlabel("queries with the right compound first (%)")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    handles = [Line2D([0], [0], color=COL[n], linewidth=8, label=LABEL[n]) for n in order
               if any(n in metrics[e] for e in exps)]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2, frameon=False, fontsize=8.5)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--massbank", type=Path, default=Path("results/run8"))
    ap.add_argument("--gnps", type=Path, default=Path("results/run7"))
    ap.add_argument("--meta", type=Path, required=True)
    ap.add_argument("--shards", type=Path, required=True, help="output folders of embed_library.py")
    ap.add_argument("--kinds", nargs="+", default=["unsupervised", "mona", "search"])
    ap.add_argument("--out", type=Path, default=Path("results/run12"))
    ap.add_argument("--max-queries", type=int, default=6000)
    ap.add_argument("--max-open", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=9)
    ap.add_argument("--verification", type=Path, nargs="*", default=[])
    a = ap.parse_args()
    rule = json.loads(Path("results/cleaning_rule/rule.json").read_text(encoding="utf-8"))
    with gzip.open(a.meta, "rt", encoding="utf-8") as fh:
        meta = {r["sid"]: r for r in csv.DictReader(fh)}
    mb = load(a.massbank, meta, 0.5, rule, "MassBank") if (a.massbank / "peaks.csv.gz").exists() else {}
    gn = load(a.gnps, meta, 0.9, rule, "GNPS") if (a.gnps / "peaks.csv.gz").exists() else {}
    emb = load_embeddings(a.shards, a.kinds)
    print(f"MassBank: {len(mb):,} high-resolution spectra with a compound; GNPS: {len(gn):,}")

    experiments, n_chosen = {}, {}
    plan = []
    if mb:
        plan.append(("MassBank across labs", precursor_search, mb, mb, True, a.max_queries))
    if mb and gn:
        plan += [("GNPS against MassBank", precursor_search, gn, mb, False, a.max_queries),
                 ("MassBank against GNPS", precursor_search, mb, gn, False, a.max_queries)]
    if mb and a.max_open:
        plan.append(("MassBank across labs, open search", open_search, mb, mb, True, a.max_open))
    if mb and gn and a.max_open:
        plan += [("GNPS against MassBank, open search", open_search, gn, mb, False, a.max_open),
                 ("MassBank against GNPS, open search", open_search, mb, gn, False, a.max_open)]
    for name, fn, q, lib, excl, n in plan:
        experiments[name], n_chosen[name] = fn(q, lib, emb, excl, n, a.seed)
        print(f"[{name}] {n_chosen[name]} queries")
    metrics = {e: summarize(r) for e, r in experiments.items()}
    cis = {}
    for e, r in experiments.items():
        base = "binned" if "open search" in e else "cosine"
        cis[e] = {k: paired_ci(r, base, k) for k in a.kinds if k in r}
    a.out.mkdir(parents=True, exist_ok=True)
    timing = {}
    for kind in a.kinds:
        secs = [float(np.load(f)["seconds"][0]) for f in a.shards.glob(f"*/{kind}.npz")]
        n = sum(len(np.load(f)["sid"]) for f in a.shards.glob(f"*/{kind}.npz"))
        if n:
            timing[kind] = sum(secs) / n
    ver = {}
    for v in a.verification:
        if v.exists():
            d = json.loads(v.read_text())
            ver[d["kind"]] = d
    (a.out / "metrics.json").write_text(json.dumps({"experiments": metrics, "vs_baseline": cis, "seconds_per_spectrum":
                                                    timing, "embedded": {k: len(v) for k, v in emb.items()}},
                                                   indent=2), encoding="utf-8")
    figure(metrics, a.out / "figures" / "search_embeddings.png")

    md = ["# Run 12: library search with UltraMS embeddings", "",
          "- Same queries and libraries as run 9 (`results/search`): high-resolution spectra with a known compound, "
          "MassBank (run 8) and GNPS (run 7), raw peaks. Identified if the right compound ranks first.",
          "- **With precursor filter:** candidates within 0.02 Da; **open search:** every library spectrum is a "
          "candidate. Peak-based scores as in run 9; embedding score = cosine of the UltraMS embeddings (INT8 ONNX).",
          "- **Right vs. wrong (AUC):** how well the score of the stated compound's best spectrum separates from the "
          "best spectrum of another compound, i.e. how well a low score could flag a spectrum stored under the wrong "
          "compound.",
          "- Caveat: the MoNA model was trained on MoNA, which contains MassBank; the Search model on public libraries "
          "(SpectraVerse, which includes MassBank and GNPS spectra). They may have seen many of these spectra with "
          "their compound labels, so their numbers are optimistic. The Unsupervised model saw spectra without labels.",
          ""]
    if timing:
        md.append("- CPU time per spectrum for one embedding (INT8, GitHub runner): " +
                  ", ".join(f"{k} {v:.3f} s" for k, v in timing.items()) + ".")
        md.append("")
    for e, m in metrics.items():
        base = "binned" if "open search" in e else "cosine"
        md += [f"## {e}", "", "| Score | Queries | Right compound first | Change vs. " + LABEL[base] +
               " (95 % CI) | Mean reciprocal rank | Median score right / best wrong | Right vs. wrong (AUC) |",
               "|---|---|---|---|---|---|---|"]
        for name in ["cosine", "entropy", "binned", "unsupervised", "mona", "search"]:
            if name not in m:
                continue
            v = m[name]
            ci = cis[e].get(name)
            ch = "–" if ci is None else f"{100 * ci[0]:+.1f} points ({100 * ci[1]:+.1f} to {100 * ci[2]:+.1f})"
            md.append(f"| {LABEL[name]} | {v['queries']:,} | {100 * v['top1']:.1f} % | {ch} | {v['mrr']:.3f} | "
                      f"{v['right_score']:.3f} / {v['wrong_score']:.3f} | {v['auc_right_vs_wrong']:.3f} |")
        md.append("")
    if ver:
        md += ["## ONNX models", "", "| Model | Variant | Size | Cosine to PyTorch (min) | Same nearest neighbour |",
               "|---|---|---|---|---|"]
        for kind, d in ver.items():
            for name, r in d["results"].items():
                if r.get("size_mb") and "not kept" not in name:
                    md.append(f"| {kind} | {name} | {r['size_mb']} MB | {r['cosine_to_pytorch_min']:.5f} | "
                              f"{100 * r['same_nearest_neighbour']:.1f} % |")
        md += ["", "Masked-peak heads after the fine-tuning (mean bits on unmodified spectra; Unsupervised: 2.5 positive, "
               "3.7 negative; blind guessing 14.3):", ""]
        for kind, d in ver.items():
            h = d.get("heads", {})
            if "quality" in h:
                q = h["quality"]
                md.append(f"- {kind}: " + ", ".join(f"{pol} {v['mean_bits']:.1f} bits" for pol, v in q.items()) +
                          f"; noise detection AUC {h['noise_auc_exact']:.3f}")
        md.append("")
    md += ["![Share of queries with the right compound first, per experiment and score](figures/search_embeddings.png)", ""]
    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

"""Run 10a: does stage 2 find wrong structures and chimeric spectra?

Stage 2 asks whether a spectrum fits its stated structure. Two signals:

- FLARE (https://github.com/Agredo/FLARE.Net): how well each atom of a structure explains the peaks. Its scores are
  only comparable within one spectrum, so the signal is the *rank* of the stated structure among candidate
  structures with the same formula (MassSpecGym's formula candidates, up to 256 per molecule): a percentile.
- Explained intensity, no model: the share of the intensity that subformulas of the stated formula (plus the adduct)
  can explain. Fragments of a co-isolated second compound mostly cannot be explained.

FLARE was trained on the MassSpecGym training fold, which comes from MassBank, MoNA and GNPS. The test fold is at
least 10 MCES edits away from every training molecule, so it is the fair test; a training-fold sample shows how much
better FLARE looks on spectra it has seen.

Experiments (all on MassSpecGym, all spectra keep their true formula, adduct and precursor m/z):
- wrong structure: the stated structure is replaced by a random candidate with the same formula, or by the most
  similar one (highest Tanimoto similarity to the true structure);
- chimeric spectrum: the peaks of a second compound with a precursor at most 1 Da away are mixed in, its base peak at
  25 %, 50 % or 100 % of the first compound's.

    python scripts/stage2_benchmark.py --msg MassSpecGym.tsv --candidates MassSpecGym_retrieval_candidates_formula.json \
        --model flare.int8.onnx --out results/stage2
"""
from __future__ import annotations

import argparse
import csv
import gc
import json
import math
import multiprocessing as mp
import sys
import time
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flare_ref as fr  # noqa: E402
from pp_data import roc_auc  # noqa: E402

WEIGHTS = (0.25, 0.5, 1.0)
# explained intensity: tolerance (ppm, at least min_da), fragments ± H, 13C isotope peaks, peaks below 1 % ignored
EI_GRID = {f"ei_{ppm}ppm{'_h' if h else ''}{'_iso' if iso else ''}{'_r1' if r else ''}":
           dict(ppm=ppm, min_da=md, hydrogen_shift=h, isotope=iso, min_rel=0.01 if r else 0.0)
           for ppm, md in ((3, 0.001), (5, 0.0015), (10, 0.003))
           for h in (False, True) for iso in (False, True) for r in (False, True)}
EI_MAIN = "ei_10ppm_h"
EI_VARIANTS = (EI_MAIN, "ei_mist")


def ei_name(v):
    if v == "ei_mist":
        return "share of FLARE's input peaks with a subformula (MIST, √ intensity)"
    k = EI_GRID[v]
    extra = [x for x, on in (("fragments ± H", k["hydrogen_shift"]), ("13C isotope peaks", k["isotope"]),
                             ("peaks ≥ 1 %", k["min_rel"] > 0)) if on]
    return f"explained intensity ({k['ppm']} ppm" + (", " + ", ".join(extra) if extra else "") + ")"


# --------------------------------------------------------------------------- data

def read_msg(path: Path):
    csv.field_size_limit(sys.maxsize)
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        r = csv.DictReader(fh, delimiter="\t")
        print("MassSpecGym columns:", r.fieldnames, flush=True)
        for row in r:
            if row.get("fold") not in ("train", "val", "test"):
                continue
            if not row.get("smiles") or not row.get("formula"):
                continue
            if fr.standardize_adduct(row.get("adduct", "")) is None:
                continue
            try:
                pmz = float(row["precursor_mz"])
            except (TypeError, ValueError):
                continue
            pm = row.get("parent_mass")
            rows.append({
                "id": row["identifier"], "fold": row["fold"], "smiles": row["smiles"], "formula": row["formula"],
                "adduct": row["adduct"], "precursor_mz": pmz,
                "parent_mass": float(pm) if pm not in (None, "", "nan") else None,
                "instrument": row.get("instrument_type", ""), "mzs": row["mzs"], "intensities": row["intensities"],
            })
    return rows


def peaks_of(row):
    mz = np.array([float(v) for v in row["mzs"].split(",") if v], float)
    it = np.array([float(v) for v in row["intensities"].split(",") if v], float)
    return mz, it


def sample(rows, fold, n, per_molecule, cand, rng):
    pool = [r for r in rows if r["fold"] == fold and len(cand.get(r["smiles"], ())) >= 2]
    order = rng.permutation(len(pool))
    seen, out = defaultdict(int), []
    for i in order:
        r = pool[i]
        if seen[r["smiles"]] >= per_molecule:
            continue
        seen[r["smiles"]] += 1
        out.append(r)
        if len(out) >= n:
            break
    return out


def chimeras(hosts, pool, rng, max_delta=1.0):
    """For each host: a second spectrum of another compound (other formula) with |Δ precursor| <= max_delta."""
    pool = sorted(pool, key=lambda r: r["precursor_mz"])
    pmz = np.array([r["precursor_mz"] for r in pool])
    out = {}
    for h in hosts:
        lo, hi = np.searchsorted(pmz, h["precursor_mz"] - max_delta), np.searchsorted(pmz, h["precursor_mz"] + max_delta)
        idx = [i for i in range(lo, hi) if pool[i]["formula"] != h["formula"] and pool[i]["smiles"] != h["smiles"]]
        if not idx:
            continue
        o = pool[int(rng.choice(idx))]
        out[h["id"]] = (o["id"], o["precursor_mz"] - h["precursor_mz"], o["mzs"], o["intensities"])
    return out


def mix(mz, it, omz, oit, w):
    a = it / it.max()
    b = oit / oit.max() * w
    return np.concatenate([mz, omz]), np.concatenate([a, b])


# --------------------------------------------------------------------------- worker

_FLARE = None


def _init(model):
    global _FLARE
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")
    _FLARE = fr.Flare(model, threads=1)


def _skeleton_and_fp(smiles):
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None, None
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    return Chem.MolToSmiles(mol, isomericSmiles=False), gen.GetFingerprint(mol)


def _pct(scores, i, keys):
    """Share of the candidates with another skeleton that score lower than candidate i (ties half)."""
    other = np.array([k != keys[i] for k in keys])
    if other.sum() == 0:
        return float("nan"), 0
    s = scores[other]
    return float((s < scores[i]).mean() + 0.5 * (s == scores[i]).mean()), int(other.sum())


def _z(scores, i, keys):
    s = scores[np.array([k != keys[i] for k in keys])]
    return float((scores[i] - s.mean()) / s.std()) if s.size > 1 and s.std() > 0 else float("nan")


def _ei(mz, it, r, prep=None):
    out = {}
    for name, kw in EI_GRID.items():
        v = fr.explained_intensity(mz, it, r["formula"], r["adduct"], r["precursor_mz"], **kw)
        out[name] = v[0] if v else float("nan")
    if prep is None:
        try:
            prep = fr.prepare(mz, it, r["formula"], r["adduct"], r["precursor_mz"], r["parent_mass"])
        except ValueError:
            prep = None
    if prep is not None and prep.processed:
        out["ei_mist"] = sum(p[1] for p in prep.assigned) / sum(p[1] for p in prep.processed)
    else:
        out["ei_mist"] = 0.0 if prep is None else float("nan")
    return out, prep


def work(task):
    from rdkit import DataStructs
    true_smiles, cands, spectra, chim = task
    if true_smiles not in cands:
        cands = [true_smiles] + list(cands)
    graphs, keys, fps, smis = [], [], [], []
    for s in cands:
        g = fr.mol_graph(s)
        k, fp = _skeleton_and_fp(s)
        if g is None or k is None:
            continue
        graphs.append(g), keys.append(k), fps.append(fp), smis.append(s)
    if true_smiles not in smis:
        return [], []
    ti = smis.index(true_smiles)
    tani = np.array(DataStructs.BulkTanimotoSimilarity(fps[ti], fps))
    rows, crow = [], []
    for r in spectra:
        rng = np.random.default_rng(zlib.crc32(r["id"].encode()))
        mz, it = peaks_of(r)
        base = {"id": r["id"], "fold": r["fold"], "formula": r["formula"], "adduct": r["adduct"],
                "instrument": r["instrument"], "precursor_mz": r["precursor_mz"], "n_candidates": len(graphs)}
        ei, prep = _ei(mz, it, r)
        base.update(ei)
        if prep is None:
            rows.append({**base, "status": "no peak assigned"})
            continue
        sc = _FLARE.score(prep.features, graphs)
        pct_t, n_dec = _pct(sc, ti, keys)
        decoys = [i for i in range(len(keys)) if keys[i] != keys[ti]]
        row = {**base, "status": "ok", "n_decoys": n_dec, "n_processed": len(prep.processed),
               "n_assigned": len(prep.assigned), "score_true": float(sc[ti]), "pct_true": pct_t,
               "z_true": _z(sc, ti, keys), "rank_true": 1 + int(sum(sc[i] > sc[ti] for i in decoys))}
        if decoys:
            w = int(rng.choice(decoys))
            hard = max(decoys, key=lambda i: (tani[i], -i))
            for tag, i in (("wrong", w), ("similar", hard)):
                p, _ = _pct(sc, i, keys)
                row.update({f"score_{tag}": float(sc[i]), f"pct_{tag}": p, f"z_{tag}": _z(sc, i, keys),
                            f"tanimoto_{tag}": float(tani[i])})
        rows.append(row)
        if r["id"] in chim:
            oid, delta, omzs, oints = chim[r["id"]]
            omz, oit = peaks_of({"mzs": omzs, "intensities": oints})
            for wgt in WEIGHTS:
                cmz, cit = mix(mz, it, omz, oit, wgt)
                cei, cprep = _ei(cmz, cit, r)
                c = {"id": r["id"], "fold": r["fold"], "other": oid, "delta_precursor": delta, "weight": wgt,
                     "precursor_mz": r["precursor_mz"], **cei}
                if cprep is not None:
                    csc = _FLARE.score(cprep.features, graphs)
                    c["pct_true"], _ = _pct(csc, ti, keys)
                    c["score_true"] = float(csc[ti])
                crow.append(c)
    return rows, crow


# --------------------------------------------------------------------------- metrics

def _arr(rows, key):
    return np.array([r.get(key, float("nan")) for r in rows], float)


def tpr_at(neg, pos, fpr=0.05):
    neg, pos = neg[np.isfinite(neg)], pos[np.isfinite(pos)]
    if not neg.size or not pos.size:
        return float("nan")
    thr = np.quantile(neg, 1 - fpr)
    return float((pos > thr).mean())


def auc_ci(neg, pos, rng, n=400):
    """AUC with a paired bootstrap over spectra (neg[i] and pos[i] come from the same spectrum)."""
    ok = np.isfinite(neg) & np.isfinite(pos)
    neg, pos = neg[ok], pos[ok]
    if not neg.size:
        return float("nan"), (float("nan"), float("nan"))
    a = roc_auc(neg, pos)
    bs = []
    for _ in range(n):
        i = rng.integers(0, neg.size, neg.size)
        bs.append(roc_auc(neg[i], pos[i]))
    return a, (float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975)))


def wrong_metrics(rows, rng):
    ok = [r for r in rows if r.get("status") == "ok" and r.get("n_decoys", 0) >= 1]
    rank = _arr(ok, "rank_true")
    m = {"spectra": len(rows), "scored": len(ok),
         "molecules": len({r["formula"] + "|" + str(r["precursor_mz"]) for r in ok}),
         "median_candidates": float(np.median(_arr(ok, "n_decoys"))) if ok else float("nan"),
         "top1": float((rank == 1).mean()) if ok else float("nan"),
         "top5": float((rank <= 5).mean()) if ok else float("nan"),
         "median_pct_true": float(np.nanmedian(_arr(ok, "pct_true"))) if ok else float("nan")}
    for tag in ("wrong", "similar"):
        for meas, sign in (("pct", -1), ("z", -1), ("score", -1)):
            neg, pos = sign * _arr(ok, f"{meas}_true"), sign * _arr(ok, f"{meas}_{tag}")
            a, ci = auc_ci(neg, pos, rng)
            m[f"{tag}|{meas}"] = {"auc": a, "ci": ci, "tpr5": tpr_at(neg, pos)}
        m[f"{tag}|median_pct"] = float(np.nanmedian(_arr(ok, f"pct_{tag}")))
        m[f"{tag}|median_tanimoto"] = float(np.nanmedian(_arr(ok, f"tanimoto_{tag}")))
    return m


def _ei_metrics(clean, cw, v, rng=None):
    neg = -np.array([clean[c["id"]][v] for c in cw], float)
    pos = -_arr(cw, v)
    a, ci = auc_ci(neg, pos, rng) if rng is not None else (roc_auc(neg, pos), (float("nan"), float("nan")))
    return {"auc": a, "ci": ci, "tpr5": tpr_at(neg, pos), "median_clean": float(np.nanmedian(-neg)),
            "median_chimeric": float(np.nanmedian(-pos))}


def chimera_metrics(rows, crows, rng):
    """Clean vs. chimeric. The best explained-intensity setting is chosen on half of the hosts (mean share caught at
    5 % false alarms over the three weights) and reported on the other half, so the choice does not flatter it."""
    clean = {r["id"]: r for r in rows}
    hosts = sorted({c["id"] for c in crows if c["id"] in clean})
    half = {h: zlib.crc32(h.encode()) % 2 for h in hosts}
    m = {}
    for w in WEIGHTS:
        cw = [c for c in crows if c["weight"] == w and c["id"] in clean]
        d = {"pairs": len(cw), "median_delta": float(np.median(np.abs(_arr(cw, "delta_precursor")))) if cw else float("nan")}
        for v in list(EI_GRID) + ["ei_mist"]:
            d[v] = _ei_metrics(clean, cw, v)
        for v in EI_VARIANTS:
            d[v] = _ei_metrics(clean, cw, v, rng)
        neg = -np.array([clean[c["id"]].get("pct_true", float("nan")) for c in cw], float)
        pos = -_arr(cw, "pct_true")
        a, ci = auc_ci(neg, pos, rng)
        d["flare_pct"] = {"auc": a, "ci": ci, "tpr5": tpr_at(neg, pos)}
        m[str(w)] = d
    sel = {}
    for v in EI_GRID:
        sel[v] = float(np.mean([_ei_metrics(clean, [c for c in crows if c["weight"] == w and half.get(c["id"]) == 0], v)["tpr5"]
                                for w in WEIGHTS]))
    best = max(sel, key=sel.get)
    m["best"] = {"variant": best, "selection_tpr5": sel[best],
                 "holdout": {str(w): _ei_metrics(clean, [c for c in crows if c["weight"] == w and half.get(c["id"]) == 1],
                                                 best, rng) for w in WEIGHTS}}
    for w in WEIGHTS:
        m[str(w)][best] = _ei_metrics(clean, [c for c in crows if c["weight"] == w and c["id"] in clean], best, rng)
    # explained intensity by precursor m/z: larger formulas explain more by chance
    by_mass = {}
    for v in (EI_MAIN, best):
        for lo, hi in ((0, 300), (300, 500), (500, 2000)):
            cw = [c for c in crows if c["weight"] == 0.5 and c["id"] in clean and lo <= c["precursor_mz"] < hi]
            by_mass[f"{v}|{lo}-{hi}"] = {"pairs": len(cw), **(_ei_metrics(clean, cw, v) if cw else {})}
    m["by_mass_w0.5"] = by_mass
    return m


# --------------------------------------------------------------------------- report

def fmt(x, d=2):
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{d}f}"


def pc(x):
    return "–" if x is None or not math.isfinite(x) else f"{100 * x:.1f} %"


def write_summary(metrics, out: Path, minutes: float):
    L = ["# Run 10a: does stage 2 find wrong structures and chimeric spectra?", "",
         "FLARE (INT8) rates how well a structure explains a spectrum. Its scores are only comparable within one "
         "spectrum, so the signal is the percentile of the stated structure among MassSpecGym's candidates with the "
         "same formula (other skeletons only; stereoisomers of the same skeleton are not counted). Explained intensity "
         "needs no model. FLARE was trained on the MassSpecGym training fold; the test fold is at least 10 MCES edits "
         "away from every training molecule.", "",
         f"Run time: {minutes:.0f} minutes.", ""]
    L += ["## Wrong structure", "",
          "Each spectrum keeps its formula, adduct and precursor; the stated structure is either the true one, a random "
          "candidate with the same formula, or the candidate most similar to the true one. Detection: AUC of "
          "1 − percentile (and of the raw FLARE score), and the share of wrong structures caught when 5 % of correct "
          "ones are flagged.", "",
          "| Fold | Spectra | Median candidates | True structure ranked first | Median percentile, true | Wrong structure | Median Tanimoto to true | AUC percentile (95 % CI) | Caught at 5 % false alarms | AUC raw score |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for fold in ("test", "train"):
        m = metrics.get(f"wrong_{fold}")
        if not m:
            continue
        for tag, name in (("wrong", "random"), ("similar", "most similar")):
            a = m[f"{tag}|pct"]
            L.append(f"| {fold} | {m['scored']:,} | {fmt(m['median_candidates'], 0)} | {pc(m['top1'])} | "
                     f"{fmt(m['median_pct_true'])} | {name} | {fmt(m[f'{tag}|median_tanimoto'])} | "
                     f"{fmt(a['auc'])} ({fmt(a['ci'][0])}–{fmt(a['ci'][1])}) | {pc(a['tpr5'])} | "
                     f"{fmt(m[f'{tag}|score']['auc'])} |")
    L += ["", "## Chimeric spectrum", "",
          "A second compound's peaks mixed in (precursor at most 1 Da away, other formula); its base peak at the given "
          "share of the first compound's. Detection: AUC clean vs. chimeric, and the share of chimeric spectra caught "
          "when 5 % of clean spectra are flagged.", "",
          "| Second compound | Pairs | Signal | Median, clean | Median, chimeric | AUC (95 % CI) | Caught at 5 % false alarms |",
          "|---|---|---|---|---|---|---|"]
    cm = metrics.get("chimera_test", {})
    best = cm.get("best", {}).get("variant")
    for w in WEIGHTS:
        d = cm.get(str(w))
        if not d:
            continue
        for v in [EI_MAIN] + ([best] if best and best != EI_MAIN else []) + ["ei_mist"]:
            a = d[v]
            L.append(f"| {int(100 * w)} % | {d['pairs']:,} | {ei_name(v)}{' (best)' if v == best else ''} | "
                     f"{pc(a['median_clean'])} | {pc(a['median_chimeric'])} | {fmt(a['auc'])} "
                     f"({fmt(a['ci'][0])}–{fmt(a['ci'][1])}) | {pc(a['tpr5'])} |")
        a = d["flare_pct"]
        L.append(f"| {int(100 * w)} % | {d['pairs']:,} | FLARE percentile of the true structure | – | – | "
                 f"{fmt(a['auc'])} ({fmt(a['ci'][0])}–{fmt(a['ci'][1])}) | {pc(a['tpr5'])} |")
    if best:
        b = cm["best"]
        L += ["", f"**Best setting:** {ei_name(best)}, chosen on half of the hosts (caught at 5 % false alarms, mean over "
              f"the three shares: {pc(b['selection_tpr5'])}); on the other half: "
              + ", ".join(f"{int(100 * w)} %: AUC {fmt(b['holdout'][str(w)]['auc'])}, caught {pc(b['holdout'][str(w)]['tpr5'])}"
                          for w in WEIGHTS) + ".", "",
              "All settings (whole test sample; AUC and share caught at 5 % false alarms):", "",
              "| Setting | AUC 25 % | AUC 50 % | AUC 100 % | Caught 25 % | Caught 50 % | Caught 100 % |",
              "|---|---|---|---|---|---|---|"]
        for v in list(EI_GRID) + ["ei_mist"]:
            L.append(f"| {ei_name(v)} | " + " | ".join(fmt(cm[str(w)][v]["auc"]) for w in WEIGHTS) + " | "
                     + " | ".join(pc(cm[str(w)][v]["tpr5"]) for w in WEIGHTS) + " |")
    bm = cm.get("by_mass_w0.5", {})
    if bm:
        L += ["", "By precursor m/z, second compound at 50 %:", "",
              "| Setting | Precursor m/z | Pairs | Median, clean | AUC | Caught at 5 % false alarms |", "|---|---|---|---|---|---|"]
        for k, v in bm.items():
            var, rngm = k.split("|")
            L.append(f"| {ei_name(var)} | {rngm} | {v['pairs']:,} | {pc(v.get('median_clean', float('nan')))} | "
                     f"{fmt(v.get('auc', float('nan')))} | {pc(v.get('tpr5', float('nan')))} |")
    (out / "summary.md").write_text("\n".join(L) + "\n")


def figures(rows, crows, out: Path, best=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT, GRID, TEXT2

    def ecdf(ax, v, color, label, ls="-"):
        v = np.sort(v[np.isfinite(v)])
        if v.size:
            ax.step(v, np.arange(1, v.size + 1) / v.size, where="post", color=color, linewidth=2, label=label, linestyle=ls)

    def style(ax):
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained", sharey=True)
    for ax, fold in zip(axes, ("test", "train")):
        ok = [r for r in rows if r["fold"] == fold and r.get("status") == "ok" and r.get("n_decoys", 0) >= 1]
        ecdf(ax, _arr(ok, "pct_true"), BLUE, "true structure")
        ecdf(ax, _arr(ok, "pct_similar"), AQUA, "wrong: most similar candidate")
        ecdf(ax, _arr(ok, "pct_wrong"), ORANGE, "wrong: random candidate")
        ax.set_title(f"{'Test fold (unseen by FLARE)' if fold == 'test' else 'Training fold (seen by FLARE)'}, "
                     f"{len(ok):,} spectra", loc="left", fontsize=10, color=TEXT)
        ax.set_xlabel("percentile of the stated structure among candidates\nwith the same formula (FLARE)")
        style(ax)
    axes[0].set_ylabel("share of spectra at or below")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="outside lower center", ncol=3, frameon=False, fontsize=9)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "figures" / "wrong_structure.png", dpi=160)
    plt.close(fig)

    clean = {r["id"]: r for r in rows}
    v = best or EI_MAIN
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
    ax = axes[0]
    ids = {c["id"] for c in crows}
    ecdf(ax, np.array([clean[i][v] for i in ids if i in clean], float), BLUE, "clean")
    for w, color, ls in ((0.25, AQUA, "-"), (0.5, ORANGE, "-"), (1.0, ORANGE, "--")):
        ecdf(ax, _arr([c for c in crows if c["weight"] == w], v), color, f"chimeric, second compound at {int(100 * w)} %", ls)
    ax.set_xlabel("explained intensity: share of the intensity that subformulas\nof the stated formula explain (no model)")
    ax.set_ylabel("share of spectra at or below")
    ax.set_title(f"Explained intensity\n{ei_name(v)[len('explained intensity '):]}", loc="left", fontsize=10, color=TEXT)
    style(ax)
    ax = axes[1]
    ecdf(ax, np.array([clean[i].get("pct_true", np.nan) for i in ids if i in clean], float), BLUE, "clean")
    for w, color, ls in ((0.25, AQUA, "-"), (0.5, ORANGE, "-"), (1.0, ORANGE, "--")):
        ecdf(ax, _arr([c for c in crows if c["weight"] == w], "pct_true"), color, f"chimeric, {int(100 * w)} %", ls)
    ax.set_xlabel("percentile of the true structure among candidates\nwith the same formula (FLARE)")
    ax.set_title(f"FLARE\nMassSpecGym test fold, {len(ids):,} spectra", loc="left", fontsize=10, color=TEXT)
    style(ax)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="outside lower center", ncol=4, frameon=False, fontsize=9)
    fig.savefig(out / "figures" / "chimeric.png", dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--msg", required=True, type=Path)
    ap.add_argument("--candidates", required=True, type=Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--n-test", type=int, default=3000)
    ap.add_argument("--n-train", type=int, default=1500)
    ap.add_argument("--per-molecule", type=int, default=2)
    ap.add_argument("--n-chimera", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=max(1, (mp.cpu_count() or 2)))
    ap.add_argument("--seed", type=int, default=10)
    a = ap.parse_args()
    t0 = time.time()
    rng = np.random.default_rng(a.seed)
    rows = read_msg(a.msg)
    print(f"{len(rows):,} spectra; folds:", {f: sum(r['fold'] == f for r in rows) for f in ('train', 'val', 'test')}, flush=True)
    with open(a.candidates) as fh:
        cand = json.load(fh)
    print(f"{len(cand):,} molecules with formula candidates; test spectra with candidates: "
          f"{sum(r['fold'] == 'test' and r['smiles'] in cand for r in rows):,} of "
          f"{sum(r['fold'] == 'test' for r in rows):,}", flush=True)
    test = sample(rows, "test", a.n_test, a.per_molecule, cand, rng)
    train = sample(rows, "train", a.n_train, a.per_molecule, cand, rng)
    hosts = test[:a.n_chimera]
    chim = chimeras(hosts, [r for r in rows if r["fold"] == "test"], rng)
    groups = defaultdict(list)
    for r in test + train:
        groups[r["smiles"]].append(r)
    tasks = [(smi, list(cand[smi]), sp, {r["id"]: chim[r["id"]] for r in sp if r["id"] in chim})
             for smi, sp in groups.items()]
    del cand, rows
    gc.collect()
    print(f"{len(test):,} test and {len(train):,} training spectra of {len(tasks):,} molecules; "
          f"{len(chim):,} chimeric hosts; {sum(len(t[1]) for t in tasks):,} candidate structures", flush=True)
    out_rows, out_c = [], []
    ctx = mp.get_context("fork")
    with ctx.Pool(a.workers, initializer=_init, initargs=(a.model,)) as pool:
        for k, (r, c) in enumerate(pool.imap_unordered(work, tasks, chunksize=1), 1):
            out_rows += r
            out_c += c
            if k % 200 == 0:
                print(f"  {k:,}/{len(tasks):,} molecules, {(time.time() - t0) / 60:.1f} min", flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    mrng = np.random.default_rng(a.seed + 1)
    metrics = {"wrong_test": wrong_metrics([r for r in out_rows if r["fold"] == "test"], mrng),
               "wrong_train": wrong_metrics([r for r in out_rows if r["fold"] == "train"], mrng),
               "chimera_test": chimera_metrics([r for r in out_rows if r["fold"] == "test"], out_c, mrng)}
    (a.out / "metrics.json").write_text(json.dumps(metrics, indent=1))
    import gzip
    for name, data in (("spectra.csv.gz", out_rows), ("chimeric.csv.gz", out_c)):
        keys = sorted({k for r in data for k in r})
        with gzip.open(a.out / name, "wt", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in sorted(data, key=lambda r: (r["id"], r.get("weight", 0))):
                w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    write_summary(metrics, a.out, (time.time() - t0) / 60)
    figures(out_rows, out_c, a.out, metrics["chimera_test"].get("best", {}).get("variant"))
    print((a.out / "summary.md").read_text())


if __name__ == "__main__":
    main()

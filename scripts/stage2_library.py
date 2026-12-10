"""Run 10b: stage 2 on whole libraries (MassBank, GNPS), checked against independent evidence, combined with stage 1.

For every high-resolution positive-mode library spectrum whose precursor fits its stated formula and adduct:
- FLARE percentile: the rank of the stated structure among candidates with the same formula (MassSpecGym's formula
  candidates, pooled by formula; other skeletons only). Low = the structure explains the peaks worse than most
  alternatives with the same formula.
- Explained intensity (no model): share of the intensity that subformulas of the stated formula explain (10 ppm,
  fragments ± H, 13C isotope peaks; the best setting of run 10a).
- Stage 1: strong peaks flagged by the cleaning rule (runs 7 and 8).

Independent evidence, without any model: spectra of the same compound (InChIKey) and adduct from *other*
contributors at a similar collision energy (within a factor of 2, normalized energies converted to eV). A spectrum
that matches none of them (best cosine < 0.3, at least two such spectra) is suspicious; one that matches well (best
cosine >= 0.7) is probably right. Also the share of the intensity at impossible masses (scripts/review_list.py). FLARE was trained on
MassSpecGym, which contains many MassBank and GNPS spectra, so results are also given for compounds outside the
MassSpecGym training fold.

    python scripts/stage2_library.py --meta jobinfo/library_meta.csv.gz --library data/massbank/MassBank_NISTformat.msp \
        --library data/gnps/gnps.mgf --runs results/run7 results/run8 --msg MassSpecGym.tsv \
        --candidates MassSpecGym_retrieval_candidates_formula.json --model flare.int8.onnx --out results/stage2_library
"""
from __future__ import annotations

import argparse
import csv
import gc
import gzip
import json
import math
import multiprocessing as mp
import re
import sys
import time
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flare_ref as fr  # noqa: E402
import pp_data as pp  # noqa: E402
import review_list as rl  # noqa: E402
from stage2_benchmark import _init, _skeleton_and_fp, auc_ci, tpr_at  # noqa: E402

EI = dict(ppm=10, min_da=0.003, hydrogen_shift=True, isotope=True)
AGREE, DISAGREE = 0.7, 0.3
ENERGY_FACTOR = 2.0  # compare only spectra whose collision energies differ by at most this factor


def energy_ev(text: str, instrument: str, precursor_mz: float) -> float | None:
    """Collision energy in eV, roughly: the mean of the numbers given (ramps, stepped energies); normalized energies
    (%, 'nominal', NCE, HCD, or no unit on an Orbitrap) converted with eV = NCE * m/z / 500. None if unknown, written
    in a form that cannot be read reliably (e.g. scaled with m/z), or ion-trap CID on an Orbitrap."""
    t = (text or "").lower()
    if not t or "m/z" in t or "mz" in t:
        return None
    if instrument == "Orbitrap/FT" and re.search(r"it-?ms|cid", t):
        return None  # resonance CID in the ion trap: a different kind of fragmentation, not comparable
    nums = [abs(float(x)) for x in re.findall(r"\d+(?:\.\d+)?", t)]
    if not nums:
        return None
    v = sum(nums) / len(nums)
    normalized = any(k in t for k in ("%", "nominal", "nce", "hcd")) or (
        instrument == "Orbitrap/FT" and not re.search(r"\d\s*(ev|v)\b|ev", t))
    return v * precursor_mz / 500.0 if normalized else v


def similar_energy(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return False
    a, b = max(a, 1.0), max(b, 1.0)
    return max(a, b) / min(a, b) <= ENERGY_FACTOR


# --------------------------------------------------------------------------- data

def neutral_formula(meta_row) -> str | None:
    """Formula of the stated compound: the formula field, else RDKit from the structure (largest fragment)."""
    f = (meta_row.get("formula") or "").strip().strip("[]")
    f = re.sub(r"[+-]\d*$", "", f).strip("[]")
    if f and re.fullmatch(r"([A-Z][a-z]?\d*)+", f):
        return f
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors
    src = (meta_row.get("inchi") or "").strip() or (meta_row.get("smiles") or "").strip()
    if not src:
        return None
    mol = Chem.MolFromInchi(src) if src.startswith("InChI=") else Chem.MolFromSmiles(src)
    if mol is None:
        return None
    frags = Chem.GetMolFrags(mol, asMols=True)
    mol = max(frags, key=lambda m: m.GetNumHeavyAtoms())
    return re.sub(r"[+-]\d*$", "", rdMolDescriptors.CalcMolFormula(mol))


def stated_smiles(meta_row) -> str | None:
    from rdkit import Chem
    smi = (meta_row.get("smiles") or "").strip()
    mol = Chem.MolFromSmiles(smi) if smi and smi.lower() not in ("n/a", "na", "nan", "none") else None
    if mol is None and (meta_row.get("inchi") or "").startswith("InChI="):
        mol = Chem.MolFromInchi(meta_row["inchi"])
    if mol is None:
        return None
    frags = Chem.GetMolFrags(mol, asMols=True)
    return Chem.MolToSmiles(max(frags, key=lambda m: m.GetNumHeavyAtoms()))


def source_of(spec: pp.Spectrum) -> str:
    acc = spec.sid.split(":", 1)[-1]
    if acc.startswith("MSBNK-"):
        return "MassBank/" + acc.split("-")[1]
    for k in ("submituser", "pi", "datacollector"):
        v = spec.meta.get(k, "").strip()
        if v:
            return "GNPS/" + v
    return spec.source


def load(meta_path: Path, libraries: list[Path], runs: list[Path]):
    meta = {}
    with gzip.open(meta_path, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            meta[r["sid"]] = r
    stage1 = {}
    for run in runs:
        with open(run / "library" / "spectra.csv", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                stage1[r["sid"]] = int(r["review_09"])
    spectra, counts = [], defaultdict(int)
    for path in libraries:
        source = "MassBank_NISTformat" if path.suffix.lower() == ".msp" else "GNPS"  # as in prepare_jobs.py
        for s in pp.read_spectra(path, source):
            counts["read"] += 1
            m = meta.get(s.sid)
            if m is None or pp._is_positive(s.meta) is False or pp._is_ms2(s.meta) is False or not pp.is_high_res(s):
                continue
            counts["high-res positive MS2 with metadata"] += 1
            adduct = fr.standardize_adduct(m.get("adduct", ""))
            if adduct is None:
                counts["adduct not supported by FLARE"] += 1
                continue
            formula = neutral_formula(m)
            smiles = stated_smiles(m)
            if not formula or not smiles or s.mz.size < 3:
                counts["no formula or structure"] += 1
                continue
            try:
                expected = fr.mono_mass(formula) + fr.ION_TO_MASS[adduct]
            except Exception:
                counts["no formula or structure"] += 1
                continue
            if abs(expected - s.precursor_mz) > 0.01 + 1e-5 * s.precursor_mz:
                counts["precursor does not fit formula and adduct"] += 1
                continue
            counts["eligible"] += 1
            ins = m.get("instrument_class", "")
            spectra.append({"sid": s.sid, "library": "MassBank" if path.suffix.lower() == ".msp" else "GNPS",
                            "source": source_of(s), "name": s.name, "key": pp.compound_key(m)[:14],
                            "formula": formula, "adduct": adduct, "smiles": smiles,
                            "precursor_mz": s.precursor_mz, "instrument": ins,
                            "energy": pp.collision_energy(s.meta), "energy_ev": energy_ev(pp.collision_energy(s.meta), ins, s.precursor_mz),
                            "impossible": rl.impossible_share(s.mz, s.intensity, rl.element_counts(m), m.get("adduct", ""),
                                                              s.precursor_mz),
                            "mz": s.mz, "intensity": s.intensity, "stage1": stage1.get(s.sid)})
    return spectra, dict(counts)


def candidate_pools(cand_path: Path, msg_path: Path, max_candidates: int):
    """Formula -> candidate SMILES (MassSpecGym's formula candidates pooled by the formula of their query molecule),
    and InChIKey first block -> MassSpecGym fold."""
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors
    with open(cand_path) as fh:
        cand = json.load(fh)
    pools = defaultdict(list)
    for q, lst in cand.items():
        mol = Chem.MolFromSmiles(q)
        if mol is None:
            continue
        pools[re.sub(r"[+-]\d*$", "", rdMolDescriptors.CalcMolFormula(mol))].extend(lst)
    del cand
    gc.collect()
    out = {}
    for f, lst in pools.items():
        uniq = list(dict.fromkeys(lst))
        if len(uniq) > max_candidates:
            rng = np.random.default_rng(zlib.crc32(f.encode()))
            uniq = [uniq[i] for i in sorted(rng.choice(len(uniq), max_candidates, replace=False))]
        out[f] = uniq
    folds = {}
    csv.field_size_limit(sys.maxsize)
    with open(msg_path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            k = (r.get("inchikey") or "")[:14]
            if k:
                # a compound counts as seen if any of its spectra is in the training fold
                if folds.get(k) != "train":
                    folds[k] = r["fold"]
    return out, folds


# --------------------------------------------------------------------------- independent evidence

def consensus(spectra):
    """Best cosine of each spectrum to spectra of the same compound and adduct from other contributors, at a similar
    collision energy (within ENERGY_FACTOR)."""
    groups = defaultdict(list)
    for i, s in enumerate(spectra):
        if s["key"]:
            groups[(s["key"], s["adduct"])].append(i)
    for idx in groups.values():
        srcs = {spectra[i]["source"] for i in idx}
        if len(srcs) < 2:
            continue
        objs = {i: pp.Spectrum(sid=spectra[i]["sid"], name="", precursor_mz=spectra[i]["precursor_mz"],
                               mz=spectra[i]["mz"], intensity=spectra[i]["intensity"], source="",
                               meta={"instrument_type": "qtof"}) for i in idx}
        for i in idx:
            others = [j for j in idx if spectra[j]["source"] != spectra[i]["source"]
                      and similar_energy(spectra[i]["energy_ev"], spectra[j]["energy_ev"])]
            if len(others) < 2:
                continue
            spectra[i]["n_other"] = len(others)
            # the 25 closest in energy (all of them in most groups)
            e = max(spectra[i]["energy_ev"], 1.0)
            others = sorted(others, key=lambda j: (abs(math.log(max(spectra[j]["energy_ev"], 1.0) / e)), spectra[j]["sid"]))[:25]
            cos = [pp.spectral_cosine(objs[i], objs[j]) for j in others]
            spectra[i]["best_cos_other"] = float(max(cos))


# --------------------------------------------------------------------------- worker

def work(task):
    import flare_ref
    import stage2_benchmark as sb
    formula, cands, items = task
    stated = list(dict.fromkeys(it["smiles"] for it in items))
    graphs, keys = {}, {}
    for s in list(cands) + stated:
        if s in graphs:
            continue
        g = flare_ref.mol_graph(s)
        k, _ = _skeleton_and_fp(s)
        if g is not None and k is not None:
            graphs[s], keys[s] = g, k
    cand_ok = [c for c in cands if c in graphs]
    rows = []
    for it in items:
        r = {k: it[k] for k in ("sid", "library", "source", "name", "key", "formula", "adduct", "precursor_mz",
                                "instrument", "energy", "energy_ev", "impossible", "stage1", "n_other",
                                "best_cos_other") if k in it}
        v = flare_ref.explained_intensity(it["mz"], it["intensity"], formula, it["adduct"], it["precursor_mz"], **EI)
        r["explained"] = v[0] if v else float("nan")
        if it["smiles"] not in graphs:
            r["status"] = "structure not readable"
            rows.append(r)
            continue
        others = [c for c in cand_ok if keys[c] != keys[it["smiles"]]]
        if not others:
            r["status"] = "no candidates"
            rows.append(r)
            continue
        try:
            prep = flare_ref.prepare(it["mz"], it["intensity"], formula, it["adduct"], it["precursor_mz"])
        except ValueError as e:
            r["status"] = str(e)
            rows.append(r)
            continue
        sc = sb._FLARE.score(prep.features, [graphs[it["smiles"]]] + [graphs[c] for c in others])
        r.update({"status": "ok", "n_candidates": len(others), "score": float(sc[0]),
                  "pct": float((sc[1:] < sc[0]).mean() + 0.5 * (sc[1:] == sc[0]).mean()),
                  "rank": 1 + int((sc[1:] > sc[0]).sum()), "n_assigned": len(prep.assigned)})
        rows.append(r)
    return rows


# --------------------------------------------------------------------------- report

def fmt(x, d=2):
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{d}f}"


def pc(x):
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{100 * x:.1f} %"


def _a(rows, k):
    return np.array([r.get(k, float("nan")) if r.get(k) not in (None, "") else float("nan") for r in rows], float)


def analyse(rows, thr_pct, thr_ei, rng):
    ok = [r for r in rows if r.get("status") == "ok"]
    m = {"thresholds": {"pct": thr_pct, "explained": thr_ei}}
    for lib in ("MassBank", "GNPS"):
        lr = [r for r in ok if r["library"] == lib]
        allr = [r for r in rows if r["library"] == lib]
        m[lib] = {"eligible": len(allr), "scored": len(lr),
                  "median_candidates": float(np.median(_a(lr, "n_candidates"))) if lr else float("nan"),
                  "ranked_first": float((_a(lr, "rank") == 1).mean()) if lr else float("nan"),
                  "flagged_flare": float((_a(lr, "pct") < thr_pct).mean()) if lr else float("nan"),
                  "flagged_explained": float((_a(allr, "explained") < thr_ei).mean()) if allr else float("nan")}
    # independent evidence
    ev = {}
    for name, sel in (("all", lambda r: True),
                      ("outside MassSpecGym training fold", lambda r: r.get("msg_fold") != "train"),
                      ("in MassSpecGym training fold", lambda r: r.get("msg_fold") == "train")):
        rr = [r for r in ok if sel(r) and np.isfinite(r.get("best_cos_other", float("nan")))]
        agree = [r for r in rr if r["best_cos_other"] >= AGREE]
        dis = [r for r in rr if r["best_cos_other"] < DISAGREE]
        d = {"agree": len(agree), "disagree": len(dis)}
        for sig, key, sign in (("flare", "pct", -1), ("explained", "explained", -1), ("stage1", "stage1", 1),
                               ("impossible", "impossible", 1)):
            neg, pos = sign * _a(agree, key), sign * _a(dis, key)
            from pp_data import roc_auc
            d[sig] = {"auc": roc_auc(neg[np.isfinite(neg)], pos[np.isfinite(pos)])}
        d["flare"]["flagged_agree"] = float((_a(agree, "pct") < thr_pct).mean()) if agree else float("nan")
        d["flare"]["flagged_disagree"] = float((_a(dis, "pct") < thr_pct).mean()) if dis else float("nan")
        d["explained"]["flagged_agree"] = float((_a(agree, "explained") < thr_ei).mean()) if agree else float("nan")
        d["explained"]["flagged_disagree"] = float((_a(dis, "explained") < thr_ei).mean()) if dis else float("nan")
        d["stage1"]["flagged_agree"] = float((_a(agree, "stage1") >= 1).mean()) if agree else float("nan")
        d["stage1"]["flagged_disagree"] = float((_a(dis, "stage1") >= 1).mean()) if dis else float("nan")
        d["impossible"]["flagged_agree"] = float((_a(agree, "impossible") >= rl.IMPOSSIBLE_SHARE).mean()) if agree else float("nan")
        d["impossible"]["flagged_disagree"] = float((_a(dis, "impossible") >= rl.IMPOSSIBLE_SHARE).mean()) if dis else float("nan")
        ev[name] = d
    m["evidence"] = ev
    # four fields: stage 1 (plausible?) x stage 2 (fits the structure?)
    four = {}
    for r in ok:
        if r.get("stage1") is None:
            continue
        cell = ("implausible" if r["stage1"] >= 1 else "plausible") + " | " + \
               ("does not fit" if r["pct"] < thr_pct else "fits")
        f = four.setdefault(cell, {"spectra": 0, "with_evidence": 0, "disagree": 0})
        f["spectra"] += 1
        c = r.get("best_cos_other", float("nan"))
        if np.isfinite(c):
            f["with_evidence"] += 1
            f["disagree"] += int(c < DISAGREE)
    m["four_fields"] = four
    return m


def write_summary(m, counts, out: Path, minutes: float, examples):
    t = m["thresholds"]
    L = ["# Run 10b: stage 2 on whole libraries", "",
         "High-resolution positive-mode spectra whose precursor fits the stated formula and adduct (within 0.01 Da + "
         "10 ppm). FLARE percentile: rank of the stated structure among MassSpecGym's candidates with the same formula "
         f"(at most 128, other skeletons only). Thresholds from the MassSpecGym test fold (run 10a), each flagging 5 % "
         f"of correct, unseen spectra: FLARE percentile < {fmt(t['pct'])}, explained intensity < {pc(t['explained'])}.",
         "", f"Run time: {minutes:.0f} minutes.", "", "## Spectra", "", "| Step | Spectra |", "|---|---|"]
    for k, v in counts.items():
        L.append(f"| {k} | {v:,} |")
    L += ["", "| Library | Eligible | Scored by FLARE | Median candidates | Stated structure ranked first | "
          "Flagged by FLARE | Flagged by explained intensity |", "|---|---|---|---|---|---|---|"]
    for lib in ("MassBank", "GNPS"):
        d = m[lib]
        L.append(f"| {lib} | {d['eligible']:,} | {d['scored']:,} | {fmt(d['median_candidates'], 0)} | "
                 f"{pc(d['ranked_first'])} | {pc(d['flagged_flare'])} | {pc(d['flagged_explained'])} |")
    L += ["", "## Independent evidence: spectra of the same compound from other contributors", "",
          f"Only spectra of the same compound and adduct from other contributors at a similar collision energy (within a "
          f"factor of {ENERGY_FACTOR:g}; normalized energies converted with eV = NCE · m/z / 500) are compared. Agrees: best "
          f"cosine ≥ {AGREE} to at least one of ≥ 2 such spectra. Disagrees: best cosine < {DISAGREE}. Disagreeing "
          "spectra include wrong annotations and chimeric or contaminated spectra, but also other instruments and energy "
          "scales.", "",
          "| Compounds | Agree | Disagree | Signal | AUC disagree vs. agree | Flagged, agree | Flagged, disagree |",
          "|---|---|---|---|---|---|---|"]
    names = {"flare": "FLARE percentile", "explained": "explained intensity", "stage1": "stage 1 (flagged strong peaks)",
             "impossible": "intensity at impossible masses (≥ 10 %, no model)"}
    for grp, d in m["evidence"].items():
        for sig in ("flare", "explained", "stage1", "impossible"):
            L.append(f"| {grp} | {d['agree']:,} | {d['disagree']:,} | {names[sig]} | {fmt(d[sig]['auc'])} | "
                     f"{pc(d[sig]['flagged_agree'])} | {pc(d[sig]['flagged_disagree'])} |")
    L += ["", "## Four fields: stage 1 × stage 2", "",
          "Stage 1: at least one strong peak flagged (runs 7 and 8). Stage 2: FLARE percentile below the threshold. "
          "Disagree: share of the spectra with independent evidence that match no other-contributor spectrum.", "",
          "| Stage 1 | Stage 2 | Spectra | With independent evidence | Of these, disagree |", "|---|---|---|---|---|"]
    for cell in ("plausible | fits", "plausible | does not fit", "implausible | fits", "implausible | does not fit"):
        f = m["four_fields"].get(cell, {"spectra": 0, "with_evidence": 0, "disagree": 0})
        s1, s2 = cell.split(" | ")
        L.append(f"| {s1} | {s2} | {f['spectra']:,} | {f['with_evidence']:,} | "
                 f"{pc(f['disagree'] / f['with_evidence']) if f['with_evidence'] else '–'} |")
    L += ["", "## Spectra to look at first", "",
          "Stated structure ranked low by FLARE (at least 10 candidates) and no match among other contributors' spectra of "
          "the same compound.", "",
          "| Library | ID | Name | Contributor | Energy | FLARE percentile | Explained intensity | Intensity at impossible masses | Best cosine, other contributors | Flagged strong peaks |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in examples:
        L.append(f"| {r['library']} | `{r['sid'].split(':', 1)[-1]}` | {r['name'][:50]} | {r['source']} | "
                 f"{r.get('energy') or '–'} | {fmt(r['pct'])} | {pc(r['explained'])} | "
                 f"{pc(r['impossible']) if r.get('impossible') is not None else '–'} | {fmt(r['best_cos_other'])} | "
                 f"{r.get('stage1', '–')} |")
    (out / "summary.md").write_text("\n".join(L) + "\n")


def figure(rows, thr_pct, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, AQUA, TEXT, GRID
    ok = [r for r in rows if r.get("status") == "ok" and np.isfinite(r.get("best_cos_other", float("nan")))]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained", sharey=True)
    for ax, (title, sel) in zip(axes, (("outside the MassSpecGym training fold\n(unseen by FLARE)", lambda r: r.get("msg_fold") != "train"),
                                       ("in the MassSpecGym training fold\n(seen by FLARE)", lambda r: r.get("msg_fold") == "train"))):
        rr = [r for r in ok if sel(r)]
        for lab, color, cond in (("agrees with other contributors (cosine ≥ 0.7)", BLUE, lambda c: c >= AGREE),
                                 ("in between", AQUA, lambda c: DISAGREE <= c < AGREE),
                                 ("matches none (cosine < 0.3)", ORANGE, lambda c: c < DISAGREE)):
            v = np.sort(_a([r for r in rr if cond(r["best_cos_other"])], "pct"))
            if v.size:
                ax.step(v, np.arange(1, v.size + 1) / v.size, where="post", color=color, linewidth=2,
                        label=f"{lab}")
        ax.axvline(thr_pct, color=TEXT, linewidth=0.9, linestyle=":",
                   label="threshold (5 % false alarms on unseen spectra)")
        ax.set_title(f"Compounds {title}, {len(rr):,} spectra", loc="left", fontsize=10, color=TEXT)
        ax.set_xlabel("FLARE percentile of the stated structure\namong candidates with the same formula")
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("share of spectra at or below")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="outside lower center", ncol=2, frameon=False, fontsize=9)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "figures" / "library_evidence.png", dpi=160)
    plt.close(fig)


def four_fields_figure(m, out: Path):
    """Share of spectra that match no other contributor's spectrum, per field of stage 1 x stage 2."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from make_figures import BLUE, ORANGE, TEXT, GRID, TEXT2
    cells = [("plausible | fits", "stage 1: plausible\nstage 2: fits"),
             ("plausible | does not fit", "stage 1: plausible\nstage 2: does not fit"),
             ("implausible | fits", "stage 1: implausible\nstage 2: fits"),
             ("implausible | does not fit", "stage 1: implausible\nstage 2: does not fit")]
    fig, ax = plt.subplots(figsize=(8.6, 3.8), layout="constrained")
    vals = []
    for k, (cell, label) in enumerate(cells):
        f = m["four_fields"].get(cell, {"with_evidence": 0, "disagree": 0, "spectra": 0})
        v = 100 * f["disagree"] / f["with_evidence"] if f["with_evidence"] else 0
        vals.append(v)
        ax.barh(k, v, height=0.55, color=BLUE if k == 0 else ORANGE)
        ax.text(v + 0.6, k, f"{v:.1f} %  ({f['disagree']:,} of {f['with_evidence']:,}; {f['spectra']:,} spectra)",
                va="center", fontsize=9, color=TEXT)
    ax.set_yticks(range(len(cells)), [c[1] for c in cells], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, max(vals) * 1.6 + 1)
    ax.set_xlabel("spectra that match none of the other contributors' spectra of the same compound (%)")
    ax.set_title("Independent evidence by stage 1 × stage 2 (MassBank and GNPS)", loc="left", fontsize=10, color=TEXT)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.savefig(out / "figures" / "four_fields.png", dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------- main

def thresholds(stage2_dir: Path):
    """5 % false-alarm thresholds on correct, unseen spectra (MassSpecGym test fold, run 10a)."""
    pct, ei = [], []
    with gzip.open(stage2_dir / "spectra.csv.gz", "rt") as fh:
        for r in csv.DictReader(fh):
            if r["fold"] != "test":
                continue
            if r.get("status") == "ok" and r.get("pct_true"):
                pct.append(float(r["pct_true"]))
            v = r.get("ei_10ppm_h_iso")
            if v not in (None, "", "nan"):
                ei.append(float(v))
    return float(np.quantile(pct, 0.05)), float(np.quantile(ei, 0.05))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--meta", required=True, type=Path)
    ap.add_argument("--library", action="append", required=True, type=Path)
    ap.add_argument("--runs", nargs="+", type=Path, default=[Path("results/run7"), Path("results/run8")])
    ap.add_argument("--msg", required=True, type=Path)
    ap.add_argument("--candidates", required=True, type=Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--stage2", type=Path, default=Path("results/stage2"))
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--max-candidates", type=int, default=128)
    ap.add_argument("--workers", type=int, default=max(1, mp.cpu_count() or 2))
    a = ap.parse_args()
    t0 = time.time()
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")
    thr_pct, thr_ei = thresholds(a.stage2)
    print(f"thresholds: FLARE percentile < {thr_pct:.3f}, explained intensity < {thr_ei:.3f}", flush=True)
    spectra, counts = load(a.meta, a.library, a.runs)
    print(counts, flush=True)
    consensus(spectra)
    print(f"consensus done, {(time.time() - t0) / 60:.1f} min; "
          f"{sum('best_cos_other' in s for s in spectra):,} spectra with other-contributor spectra", flush=True)
    pools, folds = candidate_pools(a.candidates, a.msg, a.max_candidates)
    for s in spectra:
        s["msg_fold"] = folds.get(s["key"], "")
    counts["formula among MassSpecGym candidates"] = sum(s["formula"] in pools for s in spectra)
    print(f"{len(pools):,} formulas with candidates; {counts['formula among MassSpecGym candidates']:,} spectra covered", flush=True)
    by_f = defaultdict(list)
    for s in spectra:
        by_f[s["formula"]].append(s)
    tasks = [(f, pools.get(f, []), items) for f, items in by_f.items()]
    del pools
    gc.collect()
    rows = []
    with mp.get_context("fork").Pool(a.workers, initializer=_init, initargs=(a.model,)) as pool:
        for k, r in enumerate(pool.imap_unordered(work, tasks, chunksize=4), 1):
            rows += r
            if k % 1000 == 0:
                print(f"  {k:,}/{len(tasks):,} formulas, {(time.time() - t0) / 60:.1f} min", flush=True)
    fold_of = {s["sid"]: s["msg_fold"] for s in spectra}
    for r in rows:
        r["msg_fold"] = fold_of.get(r["sid"], "")
    a.out.mkdir(parents=True, exist_ok=True)
    m = analyse(rows, thr_pct, thr_ei, np.random.default_rng(10))
    m["counts"] = counts
    (a.out / "metrics.json").write_text(json.dumps(m, indent=1))
    keys = sorted({k for r in rows for k in r})
    with gzip.open(a.out / "spectra.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in sorted(rows, key=lambda r: r["sid"]):
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    ex = sorted([r for r in rows if r.get("status") == "ok" and r.get("best_cos_other", 1) < DISAGREE
                 and r["pct"] < thr_pct and r["n_candidates"] >= 10],
                key=lambda r: (r["pct"], r["best_cos_other"]))[:30]
    write_summary(m, counts, a.out, (time.time() - t0) / 60, ex)
    figure(rows, thr_pct, a.out)
    four_fields_figure(m, a.out)
    print((a.out / "summary.md").read_text())


if __name__ == "__main__":
    main()

"""Step 2: per-peak surprisal ("bits") of MS/MS spectra with the DreaMS masked-peak head.

For every scorable peak we hide its m/z (as in DreaMS pre-training), let the model predict a
distribution over the 20,000 m/z bins and record -log2 p(true bin). On top:

* temperature scaling: bits for a grid of temperatures, T* fitted on clean calibration spectra,
* an MC-30 variant that masks random 30 % subsets like in pre-training,
* a sanity benchmark: clean spectra vs. synthetically corrupted copies
  (noise peaks, chimeric, wrong precursor, random m/z), compared with simple baselines.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

import dreams.utils.data as du
import dreams.utils.dformats as dformats
import dreams.utils.spectra as su
from dreams.models.dreams.dreams import DreaMS as DreaMSModel

import pp_data as pp

TEMPERATURES = np.round(np.geomspace(0.25, 4.0, 41), 4)
T1 = int(np.argmin(np.abs(TEMPERATURES - 1.0)))

LABELS = {
    "clean_calib": "Sauber (Kalibrierung)",
    "clean_eval": "Sauber (Auswertung)",
    "example": "DreaMS-Beispiele",
    "noise": "+ Rauschpeaks",
    "chimeric": "Chimär (2 Moleküle)",
    "wrong_precursor": "Falsche Präkursormasse",
    "random_mz": "Zufällige m/z (Extremfall)",
}
CORRUPTIONS = ["noise", "chimeric", "wrong_precursor", "random_mz"]


# --------------------------------------------------------------------------- model

def load_model(ckpt: Path) -> DreaMSModel:
    model = DreaMSModel.load_from_checkpoint(ckpt, map_location="cpu")
    model.eval()
    if getattr(model, "ff_out", None) is None:
        raise RuntimeError("Checkpoint has no masked-peak head (ff_out). Use ssl_model.ckpt.")
    return model


class Scorer:
    def __init__(self, model: DreaMSModel, n_highest_peaks: int, mc_rounds: int, seed: int):
        self.model = model
        self.mask_val = float(model.mask_val)
        self.bin = float(model.hot_mz_bin_size)
        self.max_mz = float(model.dformat.max_mz)
        self.n_classes = su.num_hot_classes(max_val=self.max_mz, bin_size=self.bin)
        self.pre = du.SpectrumPreprocessor(dformat=dformats.DataFormatA(), n_highest_peaks=n_highest_peaks, prec_intens=1.1)
        self.mc_rounds = mc_rounds
        self.rng = np.random.default_rng(seed)
        self.temps = torch.tensor(TEMPERATURES, dtype=torch.float64)

    def preprocess(self, spec: pp.Spectrum) -> np.ndarray:
        peaks = np.stack([spec.mz, spec.intensity], axis=1).astype(np.float64)
        return self.pre(peaks, prec_mz=spec.precursor_mz, high_form=True)  # (L, 2), row 0 = precursor

    @torch.inference_mode()
    def _logits_at(self, batch: np.ndarray, rows: np.ndarray, cols: np.ndarray) -> torch.Tensor:
        emb = self.model(torch.from_numpy(batch).to(dtype=self.model.dtype))
        h = emb[torch.from_numpy(rows), torch.from_numpy(cols)]
        return self.model.ff_out(h).to(torch.float64)

    def _classes(self, mzs: np.ndarray) -> torch.Tensor:
        vals = torch.from_numpy(mzs.astype(np.float32)).unsqueeze(-1)
        return su.to_classes(vals, max_val=self.max_mz, bin_size=self.bin).squeeze(-1)

    def score(self, spec: pp.Spectrum) -> dict | None:
        x = self.preprocess(spec)
        mz, inten = x[:, 0], x[:, 1]
        idx = np.arange(x.shape[0])
        # same eligibility as DreaMS pre-training: real peaks, not the precursor (1.1), not the base peak (1.0)
        scor = idx[(idx > 0) & (inten > 0) & (inten < 1.0)]
        k = scor.size
        if k < 2:
            return None

        # --- single-peak pseudo-log-likelihood: one copy per peak, that peak's m/z masked
        batch = np.repeat(x[None], k, axis=0)
        batch[np.arange(k), scor, 0] = self.mask_val
        logits = self._logits_at(batch, np.arange(k), scor)  # (k, n_classes)
        cls = self._classes(mz[scor])
        true = logits.gather(1, cls[:, None]).squeeze(1)
        rank = (logits > true[:, None]).sum(1).numpy()
        z = logits.unsqueeze(0) / self.temps[:, None, None]  # (nT, k, C)
        lp = true.unsqueeze(0) / self.temps[:, None] - torch.logsumexp(z, dim=2)
        bits = (-lp / math.log(2)).numpy()  # (nT, k)

        # --- MC-30: random 30 % subsets sampled proportionally to intensity, as in pre-training
        mc_sum = np.zeros(k)
        mc_cnt = np.zeros(k)
        if self.mc_rounds > 0:
            m = max(2, round(0.3 * k))
            m = min(m, k)
            p = inten[scor] / inten[scor].sum()
            rows, cols, which = [], [], []
            batch = np.repeat(x[None], self.mc_rounds, axis=0)
            for r in range(self.mc_rounds):
                pick = self.rng.choice(k, size=m, replace=False, p=p)
                batch[r, scor[pick], 0] = self.mask_val
                rows += [r] * m
                cols += list(scor[pick])
                which += list(pick)
            mlog = self._logits_at(batch, np.asarray(rows), np.asarray(cols))
            mcls = self._classes(mz[np.asarray(cols)])
            mtrue = mlog.gather(1, mcls[:, None]).squeeze(1)
            mbits = (-(mtrue - torch.logsumexp(mlog, dim=1)) / math.log(2)).numpy()
            np.add.at(mc_sum, np.asarray(which), mbits)
            np.add.at(mc_cnt, np.asarray(which), 1)
        mc_bits = np.where(mc_cnt > 0, mc_sum / np.maximum(mc_cnt, 1), np.nan)

        injected = np.zeros(k, dtype=bool)
        if spec.injected_mz.size:
            d = np.abs(mz[scor][:, None] - spec.injected_mz[None, :].astype(np.float32))
            injected = d.min(axis=1) < 1e-3

        real = idx[(idx > 0) & (inten > 0)]
        return {
            "n_peaks_model": int(real.size),
            "peaks_mz": mz[scor].astype(float),
            "peaks_int": inten[scor].astype(float),
            "bits": bits,
            "rank": rank,
            "mc_bits": mc_bits,
            "injected": injected,
            "entropy": pp.spectral_entropy(inten[real]),
        }


# --------------------------------------------------------------------------- data

def load_pool(inputs: list[Path]) -> dict[str, list[pp.Spectrum]]:
    pools: dict[str, list[pp.Spectrum]] = {}
    for path in inputs:
        if not path.exists():
            print(f"[skip] {path} not found", flush=True)
            continue
        source = path.stem
        good, total = [], 0
        for spec in pp.read_spectra(path, source):
            total += 1
            spec = pp.clean_and_check(spec)
            if spec is not None:
                good.append(spec)
        print(f"[data] {path.name}: {total} spectra read, {len(good)} in DreaMS domain", flush=True)
        pools[source] = good
    return pools


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, type=Path)
    ap.add_argument("--library", nargs="*", type=Path, default=[], help="MSP/MGF library to sample clean spectra from")
    ap.add_argument("--examples", nargs="*", type=Path, default=[], help="small MGF files that are always scored")
    ap.add_argument("--n-spectra", type=int, default=120, help="clean library spectra (half calibration, half evaluation)")
    ap.add_argument("--n-highest-peaks", type=int, default=60)
    ap.add_argument("--mc-rounds", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=Path("results"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 2)
    rng = np.random.default_rng(a.seed)

    t0 = time.time()
    model = load_model(a.ckpt)
    scorer = Scorer(model, a.n_highest_peaks, a.mc_rounds, a.seed)
    print(f"[model] loaded in {time.time() - t0:.1f}s, bin={scorer.bin}, classes={scorer.n_classes}, mask_val={scorer.mask_val}", flush=True)

    lib_pools = load_pool(a.library)
    ex_pools = load_pool(a.examples)
    library = [s for pool in lib_pools.values() for s in pool]
    examples = [s for pool in ex_pools.values() for s in pool]

    if len(library) < 10:
        print("[data] library too small, using example spectra as clean set", flush=True)
        library, examples = examples, []
    order = rng.permutation(len(library))
    chosen = [library[i] for i in order[: a.n_spectra]]
    others = [library[i] for i in order[a.n_spectra:]] or chosen
    half = len(chosen) // 2
    calib, evals = chosen[:half], chosen[half:]

    jobs: list[tuple[str, pp.Spectrum, str]] = []  # (condition, spectrum, base id)
    jobs += [("clean_calib", s, s.sid) for s in calib]
    jobs += [("clean_eval", s, s.sid) for s in evals]
    jobs += [("example", s, s.sid) for s in examples]
    for s in evals:
        jobs.append(("noise", pp.add_noise_peaks(s, rng), s.sid))
        jobs.append(("chimeric", pp.make_chimeric(s, others[int(rng.integers(len(others)))]), s.sid))
        wp = pp.wrong_precursor(s, others, rng)
        if wp is not None:
            jobs.append(("wrong_precursor", wp, s.sid))
        jobs.append(("random_mz", pp.random_mz(s, rng), s.sid))
    print(f"[plan] {len(calib)} calibration, {len(evals)} evaluation, {len(examples)} example spectra, {len(jobs)} jobs", flush=True)

    results = []
    t1 = time.time()
    for i, (cond, spec, base) in enumerate(jobs, 1):
        try:
            r = scorer.score(spec)
        except Exception as exc:  # keep going, report at the end
            print(f"[error] {spec.sid}: {exc!r}", flush=True)
            r = None
        if r is not None:
            r.update(condition=cond, sid=spec.sid, base=base, name=spec.name, precursor_mz=spec.precursor_mz,
                     n_peaks_input=spec.n_peaks)
            results.append(r)
        if i % 25 == 0 or i == len(jobs):
            el = time.time() - t1
            print(f"[score] {i}/{len(jobs)} ({el:.0f}s, {el / i:.2f}s/spectrum)", flush=True)
    secs_per_spec = (time.time() - t1) / max(len(jobs), 1)

    # --- temperature fitted on clean calibration peaks
    calib_bits = [r["bits"] for r in results if r["condition"] == "clean_calib"]
    if calib_bits:
        nll = np.concatenate(calib_bits, axis=1).mean(axis=1)
        t_star = int(np.argmin(nll))
    else:
        nll, t_star = np.full(len(TEMPERATURES), np.nan), T1

    rows = []
    for r in results:
        b1, bt = r["bits"][T1], r["bits"][t_star]
        rows.append({
            "condition": r["condition"],
            "sid": r["sid"],
            "name": r["name"],
            "precursor_mz": round(r["precursor_mz"], 4),
            "n_peaks_input": r["n_peaks_input"],
            "n_peaks_model": r["n_peaks_model"],
            "n_scored": int(b1.size),
            "bits_per_peak": float(b1.mean()),
            "bits_per_peak_Tstar": float(bt.mean()),
            "max_bits": float(b1.max()),
            "perplexity": float(2 ** b1.mean()),
            "mc30_bits_per_peak": float(np.nanmean(r["mc_bits"])) if np.isfinite(r["mc_bits"]).any() else float("nan"),
            "top1_acc": float((r["rank"] == 0).mean()),
            "spectral_entropy": r["entropy"],
        })

    with open(a.out / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(a.out / "peaks.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["condition", "sid", "mz", "rel_intensity", "bits", "bits_Tstar", "mc30_bits", "rank", "injected"])
        for r in results:
            for j in range(r["peaks_mz"].size):
                w.writerow([r["condition"], r["sid"], round(r["peaks_mz"][j], 4), round(r["peaks_int"][j], 4),
                            round(float(r["bits"][T1][j]), 3), round(float(r["bits"][t_star][j]), 3),
                            round(float(r["mc_bits"][j]), 3) if np.isfinite(r["mc_bits"][j]) else "",
                            int(r["rank"][j]), int(r["injected"][j])])

    # --- summary
    def col(cond, key):
        return np.array([x[key] for x in rows if x["condition"] == cond], dtype=float)

    def fmt(v, d=2):
        return "–" if v is None or not np.isfinite(v) else f"{v:.{d}f}"

    md = ["# PeakPerplexity: erster Lauf mit DreaMS", ""]
    md += [
        f"- Spektren: {len(calib)} Kalibrierung, {len(evals)} Auswertung, {len(examples)} DreaMS-Beispiele, "
        f"{len(results)} bewertet (von {len(jobs)})",
        f"- Quelle: {', '.join(f'`{k}` ({len(v)} im DreaMS-Bereich)' for k, v in {**lib_pools, **ex_pools}.items())}",
        f"- Rechenzeit: {secs_per_spec:.2f} s pro Spektrum auf CPU",
        f"- Referenz: ein Modell ohne Wissen bräuchte log2(20.000) = **{pp.UNIFORM_BITS:.2f} Bits pro Peak**",
        "",
        "## Bits pro Peak je Bedingung",
        "",
        "| Bedingung | n | Bits/Peak (T=1) | Bits/Peak (T*) | Perplexität (Median) | Max-Bits (Median) | Top-1-Treffer | MC-30 Bits/Peak |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for cond in ["clean_calib", "clean_eval", "example", *CORRUPTIONS]:
        v = col(cond, "bits_per_peak")
        if v.size == 0:
            continue
        md.append(
            f"| {LABELS[cond]} | {v.size} | {fmt(v.mean())} | {fmt(col(cond, 'bits_per_peak_Tstar').mean())} | "
            f"{fmt(np.median(col(cond, 'perplexity')), 1)} | {fmt(np.median(col(cond, 'max_bits')))} | "
            f"{fmt(100 * col(cond, 'top1_acc').mean(), 0)} % | {fmt(np.nanmean(col(cond, 'mc30_bits_per_peak')))} |"
        )

    md += [
        "",
        "## Trennschärfe: sauber vs. gestört (ROC-AUC)",
        "",
        "1,0 = perfekt getrennt, 0,5 = Zufall. Spektrale Entropie und Peakzahl sind die einfachen Vergleichsmaße.",
        "",
        "| Störung | Bits/Peak | Bits/Peak (T*) | Max-Bits | MC-30 | Spektrale Entropie | Peakzahl |",
        "|---|---|---|---|---|---|---|",
    ]
    auc_table = {}
    for cond in CORRUPTIONS:
        if col(cond, "bits_per_peak").size == 0:
            continue
        aucs = {key: pp.roc_auc(col("clean_eval", key), col(cond, key))
                for key in ["bits_per_peak", "bits_per_peak_Tstar", "max_bits", "mc30_bits_per_peak", "spectral_entropy", "n_peaks_model"]}
        auc_table[cond] = aucs
        md.append(f"| {LABELS[cond]} | " + " | ".join(fmt(aucs[k]) for k in aucs) + " |")

    md += ["", "## Peak-Ebene: sind eingefügte Peaks überraschender als echte?", "",
           "| Störung | echte Peaks (Bits, Mittel) | eingefügte Peaks (Bits, Mittel) | ROC-AUC |", "|---|---|---|---|"]
    peak_auc = {}
    for cond in ["noise", "chimeric", "random_mz"]:
        orig = np.concatenate([r["bits"][T1][~r["injected"]] for r in results if r["condition"] == cond] or [np.zeros(0)])
        inj = np.concatenate([r["bits"][T1][r["injected"]] for r in results if r["condition"] == cond] or [np.zeros(0)])
        if inj.size == 0:
            continue
        peak_auc[cond] = pp.roc_auc(orig, inj)
        md.append(f"| {LABELS[cond]} | {fmt(orig.mean() if orig.size else float('nan'))} ({orig.size}) | "
                  f"{fmt(inj.mean())} ({inj.size}) | {fmt(peak_auc[cond])} |")

    md += ["", "## Temperatur-Kalibrierung", "",
           f"- Beste Temperatur auf den Kalibrierungsspektren: **T* = {TEMPERATURES[t_star]:.2f}**",
           f"- Mittlere Bits pro Peak dort: {fmt(nll[T1])} bei T = 1, {fmt(nll[t_star])} bei T*",
           "- T* > 1 heißt: das Modell ist zu selbstsicher; T* < 1: zu vorsichtig (erwartet wegen Focal Loss).",
           ""]

    clean_rows = sorted([x for x in rows if x["condition"] in ("clean_calib", "clean_eval")], key=lambda x: -x["bits_per_peak"])
    if clean_rows:
        md += ["## Auffälligste saubere Bibliotheksspektren (Kandidaten zum Ansehen)", "",
               "| Spektrum | Name | Präkursor | Peaks | Bits/Peak | Max-Bits |", "|---|---|---|---|---|---|"]
        for x in clean_rows[:8]:
            md.append(f"| `{x['sid']}` | {x['name'][:60]} | {x['precursor_mz']} | {x['n_peaks_model']} | "
                      f"{fmt(x['bits_per_peak'])} | {fmt(x['max_bits'])} |")
        md.append("")

    (a.out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    (a.out / "metrics.json").write_text(json.dumps({
        "t_star": float(TEMPERATURES[t_star]),
        "nll_calib_by_T": dict(zip(map(float, TEMPERATURES), map(float, nll))),
        "auc": auc_table,
        "peak_auc": peak_auc,
        "seconds_per_spectrum": secs_per_spec,
        "n_results": len(results),
    }, indent=2), encoding="utf-8")
    print("\n".join(md), flush=True)


if __name__ == "__main__":
    main()

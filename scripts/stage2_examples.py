"""Run 10b example figure: flagged library spectra against a spectrum of the same compound from another contributor.

Mirror plots (top: the flagged spectrum, bottom: the other contributor's spectrum of the same compound and adduct with
the closest collision energy on the same kind of instrument). Peaks that subformulas of the stated formula cannot
explain are drawn in orange.

    python scripts/stage2_examples.py --library data/massbank/MassBank_NISTformat.msp \
        --rows results/stage2_library/spectra.csv.gz --out results/stage2_library/figures/examples.png
"""
from __future__ import annotations

import argparse
import csv
import gzip
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flare_ref as fr  # noqa: E402
import pp_data as pp  # noqa: E402
from make_figures import BLUE, ORANGE, TEXT, TEXT2, GRID  # noqa: E402

CASES = [
    ("MSBNK-Athens_Univ-AU115804", "Phenylbutazone"),
    ("MSBNK-LCSB-LU119505", "Dodecylamine"),
]


def energy(s) -> float:
    """Collision energy in eV (normalized energies converted), as in stage2_library.py."""
    from stage2_library import energy_ev
    v = energy_ev(pp.collision_energy(s.meta), pp.instrument_class(s.meta), s.precursor_mz)
    return float("nan") if v is None else v


def explained_mask(s, formula, adduct):
    sub = fr.subformulas(formula)
    masses = np.sort(sub[1] + fr.ION_TO_MASS[adduct])
    h = 1.007825032
    masses = np.sort(np.concatenate([masses - h, masses, masses + h]))
    masses = np.sort(np.concatenate([masses, masses + 1.0033548]))
    tol = np.maximum(s.mz * 1e-5, 0.003)
    pos = np.searchsorted(masses, s.mz)
    lo = masses[np.clip(pos - 1, 0, len(masses) - 1)]
    hi = masses[np.clip(pos, 0, len(masses) - 1)]
    return np.minimum(np.abs(s.mz - lo), np.abs(s.mz - hi)) <= tol


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--library", required=True, type=Path)
    ap.add_argument("--rows", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    rows = {}
    with gzip.open(a.rows, "rt") as fh:
        for r in csv.DictReader(fh):
            rows[r["sid"].split(":", 1)[-1]] = r
    keys = {rows[c]["key"]: c for c, _ in CASES}
    specs = {}
    for s in pp.read_spectra(a.library, "MassBank_NISTformat"):
        acc = s.sid.split(":", 1)[-1]
        r = rows.get(acc)
        if r and r["key"] in keys:
            specs[acc] = s
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(CASES), figsize=(11, 4.8), layout="constrained")
    for ax, (acc, name) in zip(axes, CASES):
        r, s = rows[acc], specs[acc]
        others = [o for oacc, o in specs.items() if rows[oacc]["key"] == r["key"] and rows[oacc]["source"] != r["source"]
                  and rows[oacc]["adduct"] == r["adduct"] and pp.instrument_class(o.meta) == pp.instrument_class(s.meta)]
        if not others:
            others = [o for oacc, o in specs.items() if rows[oacc]["key"] == r["key"] and rows[oacc]["source"] != r["source"]]
        e = energy(s)
        other = min(others, key=lambda o: (abs(energy(o) - e) if np.isfinite(energy(o)) else 1e9,
                                           -pp.spectral_cosine(s, o)))
        ok = rows[other.sid.split(":", 1)[-1]]
        cos = pp.spectral_cosine(s, other)
        for spec, sign, row in ((s, 1, r), (other, -1, ok)):
            rel = spec.intensity / spec.intensity.max() * 100
            expl = explained_mask(spec, row["formula"], row["adduct"])
            for m, h, x in zip(spec.mz, rel, expl):
                ax.vlines(m, 0, sign * h, color=BLUE if x else ORANGE, linewidth=1.4)
        top = np.argsort(-s.intensity)[:3]
        for i in top:
            ax.text(s.mz[i], s.intensity[i] / s.intensity.max() * 100 + 2, f"{s.mz[i]:.2f}", ha="center", fontsize=7,
                    color=TEXT2)
        for i in np.argsort(-other.intensity)[:3]:
            ax.text(other.mz[i], -other.intensity[i] / other.intensity.max() * 100 - 7, f"{other.mz[i]:.2f}",
                    ha="center", fontsize=7, color=TEXT2)
        ax.axhline(0, color=TEXT, linewidth=0.8)
        ax.set_ylim(-118, 118)
        ax.set_yticks([-100, -50, 0, 50, 100], ["100", "50", "0", "50", "100"])
        ax.set_xlim(0, s.precursor_mz * 1.08)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_xlabel("m/z")
        ax.set_title(f"{name} [M+H]+\n"
                     f"top: {acc.replace('MSBNK-', '')} ({pp.collision_energy(s.meta)}), "
                     f"FLARE percentile {float(r['pct']):.2f}\n"
                     f"bottom: {other.sid.split(':', 1)[-1].replace('MSBNK-', '')} ({pp.collision_energy(other.meta)}), "
                     f"cosine {cos:.2f}", loc="left", fontsize=9, color=TEXT)
    axes[0].set_ylabel("relative intensity (%)")
    from matplotlib.lines import Line2D
    fig.legend([Line2D([0], [0], color=BLUE, linewidth=2), Line2D([0], [0], color=ORANGE, linewidth=2)],
               ["peak explained by a subformula of the stated formula", "not explained"],
               loc="outside lower center", ncol=2, frameon=False, fontsize=9)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=160)
    print("written", a.out)


if __name__ == "__main__":
    main()

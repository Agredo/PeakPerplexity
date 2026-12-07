"""Spectrum I/O, synthetic corruptions and evaluation metrics for PeakPerplexity.

Pure numpy, no torch, so it can be tested without the model.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import numpy as np

MAX_MZ = 1000.0  # DreaMS DataFormatA.max_mz / max_prec_mz


@dataclass
class Spectrum:
    sid: str
    name: str
    precursor_mz: float
    mz: np.ndarray
    intensity: np.ndarray
    source: str
    meta: dict = field(default_factory=dict)
    # m/z values of peaks that were injected by a corruption (for peak-level evaluation)
    injected_mz: np.ndarray = field(default_factory=lambda: np.zeros(0))

    @property
    def n_peaks(self) -> int:
        return int(self.mz.size)


# --------------------------------------------------------------------------- parsing

_NUM = re.compile(r"^[+-]?\d")


def _first_float(text: str) -> float | None:
    try:
        return float(text.strip().split()[0])
    except (ValueError, IndexError):
        return None


def read_mgf(path: Path, source: str) -> Iterator[Spectrum]:
    meta: dict = {}
    peaks: list[tuple[float, float]] = []
    inside = False
    idx = 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                continue
            if line == "BEGIN IONS":
                inside, meta, peaks = True, {}, []
                continue
            if line == "END IONS":
                inside = False
                idx += 1
                prec = _first_float(meta.get("pepmass", ""))
                if prec is None or not peaks:
                    continue
                arr = np.asarray(peaks, dtype=np.float64)
                yield Spectrum(
                    sid=f"{source}:{idx}",
                    name=meta.get("name", meta.get("title", f"spectrum {idx}")),
                    precursor_mz=prec,
                    mz=arr[:, 0],
                    intensity=arr[:, 1],
                    source=source,
                    meta=meta,
                )
                continue
            if not inside:
                continue
            if _NUM.match(line):
                parts = line.replace("\t", " ").split()
                if len(parts) >= 2:
                    try:
                        peaks.append((float(parts[0]), float(parts[1])))
                    except ValueError:
                        pass
            elif "=" in line:
                k, v = line.split("=", 1)
                meta[k.strip().lower()] = v.strip()


def read_msp(path: Path, source: str) -> Iterator[Spectrum]:
    meta: dict = {}
    peaks: list[tuple[float, float]] = []
    idx = 0

    def flush():
        nonlocal meta, peaks, idx
        if meta or peaks:
            idx += 1
            prec = None
            for key in ("precursormz", "precursor_mz", "precursor m/z", "pepmass"):
                if key in meta:
                    prec = _first_float(meta[key])
                    break
            if prec is not None and peaks:
                arr = np.asarray(peaks, dtype=np.float64)
                spec = Spectrum(
                    sid=f"{source}:{meta.get('db#', meta.get('accession', idx))}",
                    name=meta.get("name", f"spectrum {idx}"),
                    precursor_mz=prec,
                    mz=arr[:, 0],
                    intensity=arr[:, 1],
                    source=source,
                    meta=meta,
                )
                meta, peaks = {}, []
                return spec
        meta, peaks = {}, []
        return None

    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                spec = flush()
                if spec is not None:
                    yield spec
                continue
            if _NUM.match(line):
                for chunk in line.split(";"):
                    parts = chunk.replace("\t", " ").split()
                    if len(parts) >= 2:
                        try:
                            peaks.append((float(parts[0]), float(parts[1])))
                        except ValueError:
                            pass
            elif ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip()
    spec = flush()
    if spec is not None:
        yield spec


def read_spectra(path: Path, source: str) -> Iterator[Spectrum]:
    suffix = path.suffix.lower()
    if suffix == ".mgf":
        return read_mgf(path, source)
    if suffix == ".msp":
        return read_msp(path, source)
    raise ValueError(f"Unsupported file type: {path}")


# --------------------------------------------------------------------------- filtering

def _is_positive(meta: dict) -> bool | None:
    for key in ("ionmode", "ion_mode", "ion mode", "polarity"):
        if key in meta:
            return meta[key].strip().lower().startswith("p")
    return None


def _is_single_positive_charge(meta: dict) -> bool | None:
    for key in ("precursor_type", "precursortype", "adduct", "precursor type"):
        if key in meta:
            v = meta[key].replace(" ", "")
            return v.endswith("]+") or v.endswith("]1+")
    if "charge" in meta:
        v = meta["charge"].replace("+", "").strip()
        try:
            return int(v) == 1
        except ValueError:
            return None
    return None


def _is_ms2(meta: dict) -> bool | None:
    for key in ("spectrum_type", "spectrumtype", "mslevel", "ms_level"):
        if key in meta:
            v = meta[key].strip().upper()
            return v in {"MS2", "2"}
    return None


def clean_and_check(spec: Spectrum, min_peaks: int = 5) -> Spectrum | None:
    """Restrict to the domain DreaMS was trained on: positive mode, charge 1, MS2, m/z <= 1000."""
    if _is_positive(spec.meta) is False:
        return None
    if _is_single_positive_charge(spec.meta) is False:
        return None
    if _is_ms2(spec.meta) is False:
        return None
    if not (0 < spec.precursor_mz <= MAX_MZ):
        return None
    keep = (spec.mz > 0) & (spec.mz < MAX_MZ) & (spec.intensity > 0) & np.isfinite(spec.mz) & np.isfinite(spec.intensity)
    mz, inten = spec.mz[keep], spec.intensity[keep]
    if mz.size < min_peaks:
        return None
    order = np.argsort(mz)
    mz, inten = mz[order], inten[order]
    # merge exact duplicates
    uniq, inv = np.unique(mz, return_inverse=True)
    if uniq.size != mz.size:
        inten = np.bincount(inv, weights=inten)
        mz = uniq
    if mz.size < min_peaks:
        return None
    spec.mz, spec.intensity = mz, inten
    return spec


# --------------------------------------------------------------------------- corruptions

def _copy(spec: Spectrum, suffix: str) -> Spectrum:
    return Spectrum(
        sid=f"{spec.sid}|{suffix}",
        name=spec.name,
        precursor_mz=spec.precursor_mz,
        mz=spec.mz.copy(),
        intensity=spec.intensity.copy(),
        source=spec.source,
        meta=dict(spec.meta),
    )


def _merge(spec: Spectrum, add_mz: np.ndarray, add_int: np.ndarray) -> Spectrum:
    mz = np.concatenate([spec.mz, add_mz])
    inten = np.concatenate([spec.intensity, add_int])
    order = np.argsort(mz)
    spec.mz, spec.intensity = mz[order], inten[order]
    return spec


def add_noise_peaks(spec: Spectrum, rng: np.random.Generator, frac: float = 0.3, max_peaks: int = 60) -> Spectrum:
    """Add random peaks whose intensities are drawn from the spectrum's own non-base peaks,
    so they cannot be spotted by intensity alone."""
    out = _copy(spec, "noise")
    n_ref = min(spec.n_peaks, max_peaks)
    k = max(3, round(frac * n_ref))
    lo = 50.0 if spec.precursor_mz > 80 else 10.0
    hi = max(lo + 5.0, spec.precursor_mz - 1.0)
    add_mz = rng.uniform(lo, hi, size=k)
    # avoid collisions with existing peaks (DreaMS bins are 0.05 Da)
    add_mz = add_mz[np.min(np.abs(add_mz[:, None] - spec.mz[None, :]), axis=1) > 0.1]
    base = spec.intensity.max()
    pool = spec.intensity[spec.intensity < base]
    if pool.size == 0:
        pool = spec.intensity
    add_int = rng.choice(pool, size=add_mz.size, replace=True)
    out.injected_mz = add_mz.copy()
    return _merge(out, add_mz, add_int)


def add_weak_noise_peaks(spec: Spectrum, rng: np.random.Generator, frac: float = 0.3, max_peaks: int = 60,
                         rel_lo: float = 0.005, rel_hi: float = 0.03) -> Spectrum:
    """Like add_noise_peaks, but every added peak is weak (0.5-3 % of the base peak), as typical baseline noise."""
    out = _copy(spec, "noise_weak")
    n_ref = min(spec.n_peaks, max_peaks)
    k = max(3, round(frac * n_ref))
    lo = 50.0 if spec.precursor_mz > 80 else 10.0
    hi = max(lo + 5.0, spec.precursor_mz - 1.0)
    add_mz = rng.uniform(lo, hi, size=k)
    add_mz = add_mz[np.min(np.abs(add_mz[:, None] - spec.mz[None, :]), axis=1) > 0.1]
    add_int = rng.uniform(rel_lo, rel_hi, size=add_mz.size) * spec.intensity.max()
    out.injected_mz = add_mz.copy()
    return _merge(out, add_mz, add_int)


def make_chimeric(spec: Spectrum, other: Spectrum, scale: float = 0.5) -> Spectrum:
    """Mix in the fragments of a second compound (co-isolation)."""
    out = _copy(spec, "chimeric")
    sel = other.mz < spec.precursor_mz
    add_mz = other.mz[sel]
    add_int = other.intensity[sel] / other.intensity.max() * spec.intensity.max() * scale
    keep = np.min(np.abs(add_mz[:, None] - spec.mz[None, :]), axis=1) > 0.1 if add_mz.size else np.zeros(0, bool)
    add_mz, add_int = add_mz[keep], add_int[keep]
    out.injected_mz = add_mz.copy()
    return _merge(out, add_mz, add_int)


def wrong_precursor(spec: Spectrum, candidates: list[Spectrum], rng: np.random.Generator) -> Spectrum | None:
    """Swap in the precursor m/z of another spectrum that is still above all fragments
    (so the swap is not trivially impossible)."""
    ok = [c.precursor_mz for c in candidates
          if c.precursor_mz > spec.mz.max() + 1.0 and abs(c.precursor_mz - spec.precursor_mz) > 5.0]
    if not ok:
        return None
    out = _copy(spec, "wrong_precursor")
    out.precursor_mz = float(rng.choice(ok))
    return out


def random_mz(spec: Spectrum, rng: np.random.Generator) -> Spectrum:
    """Extreme sanity check: keep intensities, replace every m/z by a random value."""
    out = _copy(spec, "random_mz")
    lo = 50.0 if spec.precursor_mz > 80 else 10.0
    hi = max(lo + 5.0, spec.precursor_mz - 1.0)
    out.mz = rng.uniform(lo, hi, size=spec.n_peaks)
    order = np.argsort(out.mz)
    out.mz, out.intensity = out.mz[order], out.intensity[order]
    out.injected_mz = out.mz.copy()
    return out


# --------------------------------------------------------------------------- metrics

def spectral_entropy(intensity: np.ndarray) -> float:
    p = intensity[intensity > 0]
    if p.size == 0:
        return float("nan")
    p = p / p.sum()
    return float(-(p * np.log(p)).sum())


def roc_auc(neg: np.ndarray, pos: np.ndarray) -> float:
    """P(score_pos > score_neg) with ties counted half (Mann-Whitney U)."""
    neg = np.asarray(neg, float)
    pos = np.asarray(pos, float)
    neg, pos = neg[np.isfinite(neg)], pos[np.isfinite(pos)]
    if neg.size == 0 or pos.size == 0:
        return float("nan")
    allv = np.concatenate([neg, pos])
    order = allv.argsort(kind="mergesort")
    ranks = np.empty_like(order, dtype=float)
    sorted_v = allv[order]
    # average ranks for ties
    i = 0
    while i < sorted_v.size:
        j = i
        while j + 1 < sorted_v.size and sorted_v[j + 1] == sorted_v[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    r_pos = ranks[neg.size:].sum()
    u = r_pos - pos.size * (pos.size + 1) / 2.0
    return float(u / (pos.size * neg.size))


UNIFORM_BITS = math.log2(20000)  # 14.29 bits: a model that learned nothing

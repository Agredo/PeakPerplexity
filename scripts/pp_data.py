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
                prec = None
                for key in ("pepmass", "precursor_mz", "precursormz"):
                    if key in meta:
                        prec = _first_float(meta[key])
                        break
                if prec is None or not peaks:
                    continue
                arr = np.asarray(peaks, dtype=np.float64)
                sid = meta.get("spectrumid") or meta.get("spectrum_id") or idx
                yield Spectrum(
                    sid=f"{source}:{sid}",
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
            c = int(float(v))
        except ValueError:
            return None
        return None if c == 0 else c == 1  # GNPS uses 0 for "unknown"
    return None


def instrument_text(meta: dict) -> str:
    for key in ("instrument_type", "source_instrument", "instrument", "instrument type"):
        if meta.get(key):
            return meta[key]
    return ""


def instrument_class(meta: dict) -> str:
    """Coarse instrument class shared by MassBank and GNPS metadata."""
    t = " ".join(meta.get(k, "") for k in ("instrument_type", "source_instrument", "instrument")).upper()
    if any(x in t for x in ("ORBITRAP", "EXACTIVE", "FT", "LUMOS", "ELITE", "FUSION")):
        return "Orbitrap/FT"
    if "TOF" in t:
        return "QTOF/TOF"
    if any(x in t for x in ("QQQ", "-QQ", " QQ", "TRIPLE", "TQD", "TQS")) or t.startswith("QQ"):
        return "Triple quad"
    if any(x in t for x in ("TRAP", "-IT", " IT", "QIT", "LTQ")):
        return "Ion trap"
    return "other"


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


# --------------------------------------------------------------------------- replicates (real ground truth)

def is_high_res(spec: Spectrum) -> bool:
    return instrument_class(spec.meta) in ("Orbitrap/FT", "QTOF/TOF")


def cap_peaks(spec: Spectrum, n: int = 200) -> Spectrum:
    """Keep the n most intense peaks (keeps compute bounded for raw spectra with thousands of peaks)."""
    if spec.n_peaks <= n:
        return spec
    keep = np.sort(np.argsort(spec.intensity)[-n:])
    spec.mz, spec.intensity = spec.mz[keep], spec.intensity[keep]
    spec.meta["capped_from"] = str(spec.n_peaks)
    return spec


def spectral_cosine(a: Spectrum, b: Spectrum) -> float:
    """Cosine of sqrt intensities over peaks matched within the replicate tolerance (nearest neighbour)."""
    tol = 0.01 + 1e-5 * a.mz if is_high_res(a) else np.full(a.mz.size, 0.3)
    d = np.abs(a.mz[:, None] - b.mz[None, :])
    j = d.argmin(axis=1)
    ok = d[np.arange(a.mz.size), j] <= tol
    wa, wb = np.sqrt(a.intensity / a.intensity.max()), np.sqrt(b.intensity / b.intensity.max())
    # each peak of b used at most once: keep the best match per b peak
    best = {}
    for i in np.where(ok)[0]:
        if j[i] not in best or d[i, j[i]] < d[best[j[i]], j[i]]:
            best[j[i]] = i
    num = sum(wa[i] * wb[k] for k, i in best.items())
    return float(num / (np.linalg.norm(wa) * np.linalg.norm(wb) + 1e-12))


_INCHIKEY = re.compile(r"^[A-Z]{14}-[A-Z]{10}-[A-Z]$")
_ADDUCT = re.compile(r"^\[?(M(?:[+\-][A-Za-z0-9+\-]*)?)\]?\d*[+\-]?$")
_MISSING = {"", "n/a", "na", "none", "null", "nan", "-", " "}
_KEY_CACHE: dict[str, str] = {}


def compound_key(meta: dict) -> str:
    """Full InChIKey of the compound: taken from the metadata if present, otherwise computed from the InChI or SMILES
    with RDKit (if installed). Without RDKit, the InChI or SMILES string itself is the key (stricter: two spellings of
    the same molecule then count as different compounds)."""
    for k in ("inchikey", "inchiaux"):
        v = meta.get(k, "").strip()
        if _INCHIKEY.match(v):
            return v
    inchi = meta.get("inchi", "").strip()
    smiles = meta.get("smiles", "").strip()
    inchi = inchi if inchi.lower() not in _MISSING and inchi.startswith("InChI=") else ""
    smiles = smiles if smiles.lower() not in _MISSING else ""
    src = inchi or smiles
    if not src:
        return ""
    if src in _KEY_CACHE:
        return _KEY_CACHE[src]
    key = src
    try:
        from rdkit import Chem, RDLogger  # optional
        RDLogger.DisableLog("rdApp.*")
        mol = Chem.MolFromInchi(src) if src.startswith("InChI=") else Chem.MolFromSmiles(src)
        if mol is not None:
            key = Chem.MolToInchiKey(mol) or src
    except ImportError:
        pass
    _KEY_CACHE[src] = key
    return key


_CE_PATTERNS = [
    re.compile(r"\(([^()]*\d\s*(?:e?V|NCE|HCD|%)[^()]*)\)", re.I),        # "(10-30V+20V)", "(NCE 35)"
    re.compile(r"(\d+(?:\.\d+)?\s*e?V)\b", re.I),                            # "20.0 eV", "35 V"
    re.compile(r"\b((?:N?CE|HCD|CID)\s*[=:]?\s*\d+(?:\.\d+)?\s*%?)", re.I),  # "CE 20", "NCE=35", "HCD 30"
]


def collision_energy(meta: dict) -> str:
    """Collision energy as text: from the metadata if present, otherwise from the name (GNPS often writes it there,
    e.g. 'TYRAMINE - 20.0 eV M+H'). Empty if unknown."""
    for k in ("collision_energy", "collisionenergy", "ce"):
        v = meta.get(k, "").strip()
        if v and v.lower() not in _MISSING:
            return re.sub(r"\s+", "", v.lower())
    name = meta.get("name", "")
    for pat in _CE_PATTERNS:
        m = pat.search(name)
        if m:
            return re.sub(r"\s+", "", m.group(1).lower())
    return ""


def adduct(meta: dict) -> str:
    """Precursor ion type, e.g. 'M+H': from precursor_type/adduct, otherwise the last word of the name (GNPS)."""
    for k in ("precursor_type", "adduct", "precursortype", "ion_type"):
        v = meta.get(k, "").strip()
        if v and v.lower() not in _MISSING:
            break
    else:
        words = meta.get("name", "").split()
        v = words[-1] if words else ""
    m = _ADDUCT.match(v.strip())
    return m.group(1) if m else ""


def _finalize_groups(groups: dict, min_size: int, min_cos: float) -> list[list[Spectrum]]:
    """Remove exact duplicates; with min_cos > 0, drop members whose median similarity to the others is below
    min_cos, one at a time; keep groups with at least min_size members."""
    out = []
    for key in sorted(groups):
        seen, uniq = set(), []
        for s in sorted(groups[key], key=lambda x: x.sid):
            sig = (round(s.precursor_mz, 2), tuple(np.round(s.mz, 3)))
            if sig not in seen:
                seen.add(sig)
                uniq.append(s)
        while min_cos > 0 and len(uniq) >= min_size:
            sims = np.array([[spectral_cosine(x, y) if x is not y else np.nan for y in uniq] for x in uniq])
            med = np.nanmedian(sims, axis=1)
            worst = int(np.argmin(med))
            if med[worst] >= min_cos:
                break
            uniq.pop(worst)
        if len(uniq) >= min_size:
            out.append(uniq)
    return out


def replicate_groups(pool: list[Spectrum], min_size: int = 3, single_lab: bool = True,
                     min_cos: float = 0.0) -> list[list[Spectrum]]:
    """MassBank technical replicates: same compound (full InChIKey), adduct, instrument type and collision energy,
    and (by default) the same MassBank contributor. Exact duplicate spectra are removed. With min_cos > 0,
    members whose median similarity to the others is below min_cos are dropped (since run 4)."""
    groups: dict[tuple, list[Spectrum]] = {}
    for s in pool:
        m = s.meta
        ik = m.get("inchikey", "")  # full key: stereoisomers are different compounds
        ce = m.get("collision_energy", "")
        if not ik or not ce:
            continue
        lab = s.sid.split(":", 1)[-1].rsplit("-", 1)[0] if single_lab else ""
        key = (ik, m.get("precursor_type", ""), m.get("instrument_type", ""), ce, lab)
        groups.setdefault(key, []).append(s)
    return _finalize_groups(groups, min_size, min_cos)


def gnps_replicate_groups(pool: list[Spectrum], min_size: int = 3, min_cos: float = 0.7) -> list[list[Spectrum]]:
    """GNPS replicates (since run 5): same compound (InChIKey, computed from InChI/SMILES if needed), adduct,
    instrument, principal investigator, precursor m/z (0.1 Da) and collision energy where it is known (GNPS has no
    field for it, but many names contain it, e.g. 'TYRAMINE - 20.0 eV M+H'). Spectra without a stated energy are
    only kept together if they resemble each other (cosine >= min_cos)."""
    groups: dict[tuple, list[Spectrum]] = {}
    for s in pool:
        m = s.meta
        ck, ad = compound_key(m), adduct(m)
        pi = m.get("pi", "").strip() or m.get("datacollector", "").strip()
        if not ck or not ad or not pi:
            continue
        key = (ck, ad, instrument_text(m), pi, round(s.precursor_mz, 1), collision_energy(m))
        groups.setdefault(key, []).append(s)
    return _finalize_groups(groups, min_size, min_cos)


def label_replicate_peaks(group: list[Spectrum], real_frac: float = 0.5) -> list[np.ndarray]:
    """Per peak: 'real' if found in >= real_frac of the other replicates, 'singleton' if in none, else 'ambiguous'.
    Tolerance 0.01 Da + 10 ppm for high-resolution instruments, 0.3 Da otherwise."""
    labels = []
    for i, s in enumerate(group):
        others = [o for j, o in enumerate(group) if j != i]
        tol = 0.01 + 1e-5 * s.mz if is_high_res(s) else np.full(s.mz.size, 0.3)
        found = np.zeros(s.mz.size)
        for o in others:
            d = np.abs(s.mz[:, None] - o.mz[None, :]).min(axis=1)
            found += d <= tol
        frac = found / len(others)
        lab = np.where(frac >= real_frac, "real", np.where(frac == 0, "singleton", "ambiguous"))
        labels.append(lab)
    return labels

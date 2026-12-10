"""FLARE in Python: preprocessing, molecule features and ONNX scoring (reference for stage 2).

A port of FLARE.Net (https://github.com/Agredo/FLARE.Net), which itself ports the original
FLARE/MIST pipeline (https://huggingface.co/spaces/HassounLab/FLARE). It is checked against the
FLARE.Net reference fixture (40 MassSpecGym spectra x 40 candidates from the original pipeline):

    python scripts/flare_ref.py --model flare.int8.onnx --fixture reference.json

Also used by stage2_benchmark.py, and for the "explained intensity" check: the share of the
spectrum's intensity that subformulas of the stated formula (plus the adduct) can explain.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

ELECTRON = 0.00054858
VALID_ELEMENTS = ["C", "H", "As", "B", "Br", "Cl", "Co", "F", "Fe", "I", "K", "N", "Na", "O", "P", "S", "Se", "Si"]
VALID_MONO = np.array([
    12.0, 1.007825032, 74.9215965, 11.0093054, 78.9183371, 34.96885268, 58.933195, 18.99840322,
    55.9349375, 126.904473, 38.96370668, 14.003074, 22.98976928, 15.99491462, 30.97376163,
    31.972071, 79.9165213, 27.97692653])
VIDX = {e: i for i, e in enumerate(VALID_ELEMENTS)}
FEATURE_ELEMENTS = ["H", "C", "O", "N", "P", "S", "Cl", "F", "Br", "I", "B", "As", "Si", "Se"]
NORM = np.array([102, 59, 25, 13, 3, 6, 6, 17, 4, 4, 1, 1, 5, 2], dtype=float)
PRECURSOR_INTENSITY = 1.1


def _m(e):
    return VALID_MONO[VIDX[e]]


ION_TO_MASS = {
    "[M+H]+": _m("H") - ELECTRON,
    "[M+Na]+": _m("Na") - ELECTRON,
    "[M+K]+": _m("K") - ELECTRON,
    "[M-H2O+H]+": -_m("O") - _m("H") - ELECTRON,
    "[M+H3N+H]+": _m("N") + _m("H") * 4 - ELECTRON,
    "[M]+": -ELECTRON,
    "[M-H4O2+H]+": -_m("O") * 2 - _m("H") * 3 - ELECTRON,
    "[M-H]-": _m("H") + ELECTRON,
}
ION_REMAP = {
    "[M+NH4]+": "[M+H3N+H]+", "M+H": "[M+H]+", "M+Na": "[M+Na]+", "M+K": "[M+K]+",
    "M+H-H2O": "[M-H2O+H]+", "M-H2O+H": "[M-H2O+H]+", "[M+H-H2O]+": "[M-H2O+H]+",
    "M+NH4": "[M+H3N+H]+", "M-2H2O+H": "[M-H4O2+H]+", "[M-2H2O+H]+": "[M-H4O2+H]+",
    "M+H-2H2O": "[M-H4O2+H]+", "[M+H-2H2O]+": "[M-H4O2+H]+", "M": "[M]+", "M+": "[M]+",
}
FORMULA_RE = re.compile(r"([A-Z][a-z]*)([0-9]*)")
RDBE_MULT = np.zeros(len(VALID_ELEMENTS))
for _e, _w in zip(["C", "N", "P", "H", "Cl", "Br", "I", "F"], [2, 1, 1, -1, -1, -1, -1, -1]):
    RDBE_MULT[VIDX[_e]] = _w


def standardize_adduct(adduct: str) -> str | None:
    a = adduct.replace(" ", "")
    a = ION_REMAP.get(a, a)
    return a if a in ION_TO_MASS else None


def parse_formula(formula: str):
    return [(e, int(c) if c else 1) for e, c in FORMULA_RE.findall(formula)]


def formula_to_dense(formula: str) -> np.ndarray:
    v = np.zeros(len(VALID_ELEMENTS), dtype=int)
    for e, c in parse_formula(formula):
        if e in VIDX:
            v[VIDX[e]] += c
    return v


def vec_to_formula(v) -> str:
    return "".join(e + (str(c) if c > 1 else "") for e, c in zip(VALID_ELEMENTS, v) if c > 0)


def mono_mass(formula: str) -> float:
    return float(formula_to_dense(formula) @ VALID_MONO)


@lru_cache(maxsize=4096)
def subformulas(formula: str, max_subsets: int = 10_000_000):
    """All subformulas with RDBE >= 0 (MIST order: first VALID_ELEMENTS element varies fastest).

    Returns (vectors [S, 18], neutral masses [S]); None if the formula is too large."""
    dense = formula_to_dense(formula)
    nz = np.nonzero(dense)[0]
    total = int(np.prod(dense[nz] + 1)) if len(nz) else 1
    if total > max_subsets:
        return None
    # meshgrid with indexing="ij" and reversed axes so the first element varies fastest after ravel
    ranges = [np.arange(dense[i] + 1) for i in nz[::-1]]
    grids = np.meshgrid(*ranges, indexing="ij")
    vecs = np.zeros((total, len(VALID_ELEMENTS)), dtype=np.int32)
    for k, i in enumerate(nz[::-1]):
        vecs[:, i] = grids[k].ravel()
    rdbe = 1 + 0.5 * (vecs @ RDBE_MULT)
    vecs = vecs[rdbe >= 0]
    return vecs, vecs @ VALID_MONO


def process_spectrum(mzs, intens, parent_mass, precision=4, min_inten=0.001, max_peaks=60):
    """MIST process_spec_file / max_inten_spec: merge, filter, sqrt-normalise, top peaks (by intensity)."""
    seen, merged = {}, []
    for mz, it in zip(mzs, intens):
        key = round(mz * 10 ** precision) / 10 ** precision
        j = seen.get(key)
        if j is None:
            seen[key] = len(merged)
            merged.append([mz, it])
        elif it > merged[j][1]:
            merged[j][1] = it
    kept = [p for p in merged if p[0] <= parent_mass + 1]
    if not kept:
        return []
    mx = max(p[1] for p in kept)
    peaks = [(p[0], float(np.sqrt(p[1] / mx))) for p in kept]
    order = sorted(range(len(peaks)), key=lambda i: -peaks[i][1])[:max_peaks]
    return [peaks[i] for i in order if peaks[i][1] > min_inten]


def assign(peaks, formula, adduct, ppm=20.0):
    """Closest subformula (+ ion mass) per peak; keeps peaks with error < ppm (denominator >= 200)."""
    sub = subformulas(formula)
    if sub is None:
        return None
    vecs, masses = sub
    ion = masses + ION_TO_MASS[adduct]
    out = []
    for mz, it in peaks:
        d = np.abs(ion - mz)
        b = int(np.argmin(d))
        if d[b] / max(mz, 200.0) * 1e6 < ppm:
            out.append((mz, it, vec_to_formula(vecs[b])))
    return out


def spec_features(assigned, formula, precursor_mz, max_mz=1000.0):
    peaks = list(assigned)
    idx = next((i for i, p in enumerate(peaks) if p[2] == formula), None)
    if idx is None:
        peaks.append((precursor_mz, PRECURSOR_INTENSITY, formula))
    else:
        peaks[idx] = (peaks[idx][0], PRECURSOR_INTENSITY, formula)
    peaks.sort(key=lambda p: p[0])
    peaks = [p for p in peaks if p[0] <= max_mz]
    x = np.zeros((len(peaks), 15), dtype=np.float32)
    fpos = {e: i for i, e in enumerate(FEATURE_ELEMENTS)}
    for r, (_, it, f) in enumerate(peaks):
        counts = np.zeros(14)
        for e, c in parse_formula(f):
            if e in fpos:
                counts[fpos[e]] += c
        x[r, :14] = (counts / NORM).astype(np.float32)
        x[r, 14] = np.float32(it)
    return x, peaks


@dataclass
class Prepared:
    features: np.ndarray          # [P, 15]
    peaks: list                   # model peaks (mz, intensity, formula)
    processed: list               # processed peaks (mz, sqrt intensity)
    assigned: list                # assigned peaks


def prepare(mzs, intens, formula, adduct, precursor_mz, parent_mass=None):
    a = standardize_adduct(adduct)
    if a is None:
        raise ValueError(f"adduct {adduct!r} not supported")
    proc = process_spectrum(mzs, intens, parent_mass if parent_mass is not None else precursor_mz)
    asg = assign(proc, formula, a) if proc else []
    if asg is None:
        raise ValueError("formula too large")
    if not asg:
        raise ValueError("no peak assigned")
    x, peaks = spec_features(asg, formula, precursor_mz)
    return Prepared(x, peaks, proc, asg)


# ---------------------------------------------------------------- explained intensity (no model)

def explained_intensity(mzs, intens, formula, adduct, precursor_mz, ppm=10.0, min_da=0.003,
                        min_rel=0.0, hydrogen_shift=True, isotope=False):
    """Share of the (linear) intensity of peaks up to precursor + 1 that a subformula of the stated
    neutral formula plus the adduct ion explains (tolerance max(ppm, min_da)). With hydrogen_shift,
    fragments one hydrogen lighter or heavier also count (radical ions, hydrogen transfers); with isotope, the
    13C isotope peak (+1.003355) of every explained mass counts too.

    Returns (explained share, number of peaks considered) or None if the formula is too large."""
    a = standardize_adduct(adduct)
    sub = subformulas(formula)
    if a is None or sub is None:
        return None
    masses = np.sort(sub[1] + ION_TO_MASS[a])
    if hydrogen_shift:
        h = _m("H")
        masses = np.sort(np.concatenate([masses - h, masses, masses + h]))
    if isotope:
        masses = np.sort(np.concatenate([masses, masses + 1.0033548]))
    mz = np.asarray(mzs, float)
    it = np.asarray(intens, float)
    if it.size == 0 or it.max() <= 0:
        return None
    rel = it / it.max()
    keep = (mz <= precursor_mz + 1) & (rel >= min_rel)
    mz, it = mz[keep], it[keep]
    if it.sum() <= 0:
        return None
    tol = np.maximum(mz * ppm * 1e-6, min_da)
    pos = np.searchsorted(masses, mz)
    lo = masses[np.clip(pos - 1, 0, len(masses) - 1)]
    hi = masses[np.clip(pos, 0, len(masses) - 1)]
    err = np.minimum(np.abs(mz - lo), np.abs(mz - hi))
    hit = err <= tol
    return float(it[hit].sum() / it.sum()), int(len(mz))


# ---------------------------------------------------------------- molecule features (dgllife "full")

def _valence(atom, explicit: bool) -> int:
    from rdkit import Chem
    vt = getattr(Chem, "ValenceType", None)
    if vt is not None:  # RDKit >= 2024.09
        return atom.GetValence(vt.EXPLICIT if explicit else vt.IMPLICIT)
    return atom.GetExplicitValence() if explicit else atom.GetImplicitValence()


def mol_graph(smiles: str):
    """78 atom features and the edge list (both directions per bond, then self loops)."""
    from rdkit import Chem
    from rdkit.Chem import rdchem
    mol = Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumAtoms() == 0:
        return None
    hyb = [rdchem.HybridizationType.SP, rdchem.HybridizationType.SP2, rdchem.HybridizationType.SP3,
           rdchem.HybridizationType.SP3D, rdchem.HybridizationType.SP3D2]
    chir = [rdchem.ChiralType.CHI_UNSPECIFIED, rdchem.ChiralType.CHI_TETRAHEDRAL_CW,
            rdchem.ChiralType.CHI_TETRAHEDRAL_CCW, rdchem.ChiralType.CHI_OTHER]
    n = mol.GetNumAtoms()
    x = np.zeros((n, 78), dtype=np.float32)

    def onehot(row, o, idx, length):
        if idx is not None and 0 <= idx < length:
            x[row, o + idx] = 1
        return o + length

    def rng(row, o, v, lo, hi):
        return onehot(row, o, v - lo if lo <= v <= hi else None, hi - lo + 1)

    for atom in mol.GetAtoms():
        i = atom.GetIdx()
        o = 0
        x[i, o] = np.float32(atom.GetMass() * 0.01); o += 1
        sym = atom.GetSymbol()
        o = onehot(i, o, FEATURE_ELEMENTS.index(sym) if sym in FEATURE_ELEMENTS else 14, 15)
        types = {b.GetBondType() for b in atom.GetBonds()}
        for k, bt in enumerate([rdchem.BondType.SINGLE, rdchem.BondType.DOUBLE,
                                rdchem.BondType.TRIPLE, rdchem.BondType.AROMATIC]):
            if bt in types:
                x[i, o + k] = 1
        o += 4
        o = rng(i, o, atom.GetDegree(), 0, 10)
        o = rng(i, o, atom.GetTotalDegree(), 0, 5)
        o = rng(i, o, _valence(atom, True), 1, 6)
        o = rng(i, o, _valence(atom, False), 0, 6)
        h = atom.GetHybridization()
        o = onehot(i, o, hyb.index(h) if h in hyb else None, 5)
        o = rng(i, o, atom.GetTotalNumHs(), 0, 4)
        o = rng(i, o, atom.GetFormalCharge(), -2, 2)
        o = rng(i, o, atom.GetNumRadicalElectrons(), 0, 4)
        o = onehot(i, o, 1 if atom.GetIsAromatic() else 0, 2)
        o = onehot(i, o, 1 if atom.IsInRing() else 0, 2)
        c = atom.GetChiralTag()
        o = onehot(i, o, chir.index(c) if c in chir else None, 4)
        assert o == 78
    edges = []
    for b in mol.GetBonds():
        u, v = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        edges += [(u, v), (v, u)]
    edges += [(i, i) for i in range(n)]
    return x, edges


class Flare:
    def __init__(self, path: str, threads: int = 0):
        import onnxruntime as ort
        so = ort.SessionOptions()
        if threads:
            so.intra_op_num_threads = threads
        self.s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])

    def score(self, spec: np.ndarray, graphs: list, batch: int = 64) -> np.ndarray:
        out = np.zeros(len(graphs), dtype=np.float32)
        for st in range(0, len(graphs), batch):
            chunk = graphs[st:st + batch]
            n = max(g[0].shape[0] for g in chunk)
            b = len(chunk)
            atoms = np.zeros((b, n, 78), np.float32)
            adj = np.zeros((b, n, n), np.float32)
            mask = np.zeros((b, n), np.float32)
            for k, (x, edges) in enumerate(chunk):
                atoms[k, :x.shape[0]] = x
                mask[k, :x.shape[0]] = 1
                for s_, d_ in edges:
                    adj[k, d_, s_] += 1
            out[st:st + b] = self.s.run(["scores"], {"spec": spec, "atoms": atoms, "adj": adj, "atom_mask": mask})[0]
        return out


def _check_fixture(model_path, fixture_path):
    import ast
    d = json.load(open(fixture_path))
    graphs, feat_diff, edge_ok = [], 0.0, 0
    for m in d["molecules"]:
        g = mol_graph(m["smiles"])
        ref = np.asarray(m["atom_features"], np.float32)
        feat_diff = max(feat_diff, float(np.abs(g[0] - ref[:g[0].shape[0]]).max()))
        edge_ok += [tuple(e) for e in m["edges"]] == g[1]
        graphs.append(g)
    print(f"molecules: {len(graphs)}, max |atom feature diff| {feat_diff:.2e}, edges identical {edge_ok}/{len(graphs)}")
    flare = Flare(model_path)
    spec_exact, max_diff, top1, n = 0, 0.0, 0, 0
    for s in d["spectra"]:
        inp = ast.literal_eval(s["input"]) if isinstance(s["input"], str) else s["input"]
        p = prepare(inp["mzs"], inp["intensities"], inp["formula"], inp["adduct"], inp["precursor_mz"],
                    inp.get("parent_mass"))
        ref = np.asarray(json.loads(s["spec_features"]) if isinstance(s["spec_features"], str) else s["spec_features"], np.float32)
        spec_exact += p.features.shape == ref.shape and np.array_equal(p.features, ref)
        sc = flare.score(p.features, graphs)
        rs = np.asarray(json.loads(s["scores"]) if isinstance(s["scores"], str) else s["scores"], np.float32)
        max_diff = max(max_diff, float(np.abs(sc - rs).max()))
        top1 += int(np.argmax(sc) == np.argmax(rs))
        n += 1
    print(f"spectra: {n}, spec features identical {spec_exact}/{n}, max |score diff| {max_diff:.3g}, same top-1 {top1}/{n}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--fixture", required=True)
    a = ap.parse_args()
    _check_fixture(a.model, a.fixture)

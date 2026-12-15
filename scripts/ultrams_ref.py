"""UltraMS masked-peak surprisal ("UltraMS bits") for PeakPerplexity stage 1 (run 11).

UltraMS (Apache-2.0, github.com/Dsadd4/UltraMS) is a BERT-style encoder pretrained on 160 million GNPS/MassIVE
spectra of both ion modes by hiding 15 % of the peaks and predicting their m/z. The released "Unsupervised"
checkpoint keeps the prediction heads. They predict m/z coarse to fine:

  level 0: which 10-Da interval (200 classes, 0-2000)
  level 1: which 1-Da interval inside it (10 classes), conditioned on the centre of the level-0 interval
  level 2: which 0.1-Da step inside that (10 classes, round(fraction / 0.1), 9 also covers 0.85-1.0),
           conditioned on the centre of the 1-Da interval

In pre-training the condition was the true interval half of the time (teacher forcing 0.5), so conditioning on the
true parents is in the training distribution. The chain rule then gives a proper distribution over 20,000 leaves of
(mostly) 0.1 Da:

  bits     = -log2 [ P(l0) * P(l1 | l0) * P(l2 | l0, l1) ]           (true leaf)
  bits_tol = -log2 [ P(leaf - 1) + P(leaf) + P(leaf + 1) ]             (+- one leaf, about +- 0.1 Da)

Differences to DreaMS bits (scripts/score_spectra.py): 0.1 Da instead of 0.05 Da leaves, m/z up to 2000 instead of
1000, up to 150 peaks per window instead of 60, both ion modes, and a hidden peak loses its intensity too (DreaMS keeps
it). The base peak can be scored as well; comparisons with DreaMS use the peaks both scored.

The same pipeline runs on PyTorch (reference) and on the ONNX export (onnx/export_ultrams.py); PeakPerplexity.Net
mirrors it (UltraMsModel.cs). Spectra: mz > 0 kept, intensities divided by the largest and clipped to [0, 1],
sorted by m/z. Up to 150 peaks form one window; longer spectra are split into windows of the 75 strongest peaks as
shared context plus 75 further peaks each (as DreaMS with 30 + 30).
"""
from __future__ import annotations

import math
import zlib
from dataclasses import dataclass

import numpy as np

MAX_PEAKS = 150
CONTEXT = 75
MZ_MAX = 2000.0
LEAVES = 20000
LOW_MASS = 50.0
DEFAULT_MODE = "i7"   # 7 interleaved groups: each pass hides about 1/7 = 14 % of the peaks (pre-training: 15 %)
UNIFORM_BITS = math.log2(LEAVES)          # 14.29 bits: no knowledge at all
UNIFORM_BITS_TOL = math.log2(LEAVES / 3)  # 12.70 bits
LN2 = math.log(2.0)


# --------------------------------------------------------------------------- leaves

def leaf_index(mz) -> np.ndarray:
    """Global leaf 0..19999 of each m/z, as the pre-training targets but computed without float32 division slips:
    p = floor(m) (1-Da interval), l0 = p // 10, l1 = p % 10, l2 = round_half_even(fmod(m, 1) / 0.1) clipped to 0..9.
    m is the float32 value the model sees. Peaks outside (0, 2000) get -1."""
    m = np.asarray(mz, dtype=np.float32)
    ok = (m > 0) & (m < np.float32(MZ_MAX))
    p = np.floor(m).astype(np.int64)
    frac = np.fmod(m, np.float32(1.0))
    l2 = np.clip(np.round(frac / np.float32(0.1)).astype(np.int64), 0, 9)
    return np.where(ok, np.clip(p, 0, 1999) * 10 + l2, -1)


def leaf_logprob(lp0: np.ndarray, lp1: np.ndarray, lp2: np.ndarray, leaf: int, g: int) -> float:
    """log P(leaf g) for one query whose outputs were conditioned on the true leaf `leaf`:
    lp0 [200], lp1 [3, 10] (conditions l0-1, l0, l0+1), lp2 [3, 10] (conditions p-1, p, p+1). g must lie within one
    1-Da interval of the true leaf (g = leaf - 1 .. leaf + 1)."""
    if g < 0 or g >= LEAVES:
        return -math.inf
    p_true, p = leaf // 10, g // 10
    l0_true, l0 = p_true // 10, p // 10
    return float(lp0[l0]) + float(lp1[l0 - l0_true + 1, p % 10]) + float(lp2[p - p_true + 1, g % 10])


def bits_from_outputs(lp0, lp1, lp2, leaves) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Exact bits, tolerant bits (+- one leaf), rank of the true 10-Da interval (0 = most likely) and a flag whether
    the true leaf is the teacher-forced top-1 at all three levels. lp0 [Q, 200], lp1/lp2 [Q, 3, 10] (float32 or
    float64), leaves [Q]."""
    q = len(leaves)
    exact, tol = np.empty(q), np.empty(q)
    rank0 = np.empty(q, dtype=np.int64)
    top1 = np.zeros(q, dtype=bool)
    for i in range(q):
        g = int(leaves[i])
        a = np.asarray(lp0[i], dtype=np.float64)
        b = np.asarray(lp1[i], dtype=np.float64)
        c = np.asarray(lp2[i], dtype=np.float64)
        t = leaf_logprob(a, b, c, g, g)
        nb = [leaf_logprob(a, b, c, g, g + d) for d in (-1, 1)]
        tol_lp = np.logaddexp(t, np.logaddexp(nb[0], nb[1]))
        exact[i] = -t / LN2
        tol[i] = -tol_lp / LN2
        l0, l1, l2 = g // 100, (g // 10) % 10, g % 10
        rank0[i] = int((a > a[l0]).sum())
        top1[i] = rank0[i] == 0 and int(np.argmax(b[1])) == l1 and int(np.argmax(c[1])) == l2
    return exact, tol, rank0, top1


# --------------------------------------------------------------------------- spectra, windows, passes

@dataclass
class Pass:
    """One model call: B = passes of one window, L = peaks in the window, M = hidden peaks per pass (padded)."""
    window: int
    members: np.ndarray      # [L] indices into the spectrum
    peaks: np.ndarray        # [B, L, 2] float32, hidden peaks set to (0, 0)
    attention: np.ndarray    # [B, L] int64
    precursor: np.ndarray    # [B] float32
    query_pos: np.ndarray    # [B, M] int64 (position in the window)
    leaf: np.ndarray         # [B, M] int64
    slot: np.ndarray         # [B, M] spectrum index of the hidden peak, -1 = padding


def normalise(intensity: np.ndarray) -> np.ndarray:
    mx = float(np.max(intensity)) if intensity.size else 0.0
    rel = intensity / mx if mx > 0 else intensity
    return np.clip(rel, 0.0, 1.0)


def windows(mz: np.ndarray, intensity: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """(window members, peaks to score in this window), all as indices into the spectrum (sorted by m/z)."""
    n = mz.size
    if n <= MAX_PEAKS:
        idx = np.arange(n)
        return [(idx, idx)]
    order = np.argsort(-intensity, kind="stable")
    ctx, rest = order[:CONTEXT], order[CONTEXT:]
    step = MAX_PEAKS - CONTEXT
    out = []
    for w, start in enumerate(range(0, rest.size, step)):
        chunk = rest[start:start + step]
        members = np.sort(np.concatenate([ctx, chunk]))
        out.append((members, members if w == 0 else np.sort(chunk)))
    return out


def mask_groups(cand: list[int], mz: np.ndarray, mode: str, seed_text: str) -> list[list[int]]:
    """Which peaks are hidden together in one pass ("1", "iG" interleaved by m/z, "rG" random), as in DreaMS."""
    if mode == "1" or len(cand) <= 1:
        return [[i] for i in cand]
    g = int(mode[1:])
    if mode[0] == "i":
        order = sorted(cand, key=lambda i: (mz[i], i))
    elif mode[0] == "r":
        rng = np.random.default_rng(zlib.crc32(seed_text.encode()))
        order = [cand[j] for j in rng.permutation(len(cand))]
    else:
        raise ValueError(f"unknown mask mode {mode!r}")
    return [grp for grp in (order[k::g] for k in range(g)) if grp]


def passes(mz: np.ndarray, intensity: np.ndarray, precursor_mz: float, mode: str = DEFAULT_MODE,
           seed: str = "") -> list[Pass]:
    """All model calls for one spectrum. mz must be sorted ascending, intensities > 0."""
    mz = np.asarray(mz, dtype=np.float64)
    rel = normalise(np.asarray(intensity, dtype=np.float64))
    leaves = leaf_index(mz)
    out = []
    for w, (members, to_score) in enumerate(windows(mz, rel)):
        cand = [int(i) for i in to_score if leaves[i] >= 0]
        if not cand:
            continue
        groups = mask_groups(cand, mz, mode, f"{seed}/{w}")
        pos_of = {int(m): j for j, m in enumerate(members)}
        base = np.stack([mz[members], rel[members]], axis=1).astype(np.float32)
        b, m_ = len(groups), max(len(gr) for gr in groups)
        peaks = np.repeat(base[None], b, axis=0)
        qpos = np.zeros((b, m_), dtype=np.int64)
        leaf = np.zeros((b, m_), dtype=np.int64)
        slot = np.full((b, m_), -1, dtype=np.int64)
        for r, gr in enumerate(groups):
            for k in range(m_):
                i = gr[k] if k < len(gr) else gr[0]   # padding repeats the first hidden peak
                qpos[r, k] = pos_of[i]
                leaf[r, k] = leaves[i]
                if k < len(gr):
                    slot[r, k] = i
            peaks[r, [pos_of[i] for i in gr]] = 0.0
        out.append(Pass(w, members, peaks, np.ones((b, len(members)), dtype=np.int64),
                        np.full(b, precursor_mz, dtype=np.float32), qpos, leaf, slot))
    return out


def score_spectrum(run, mz, intensity, precursor_mz, mode: str = DEFAULT_MODE, seed: str = "") -> dict:
    """run(pass) -> (lp0 [B, M, 200], lp1 [B, M, 3, 10], lp2 [B, M, 3, 10]). Returns per-peak arrays (NaN = not
    scored): bits, bits_tol, rank0, top1, window, plus n_windows and n_calls."""
    n = len(mz)
    res = {"bits": np.full(n, np.nan), "bits_tol": np.full(n, np.nan), "rank0": np.full(n, -1, dtype=np.int64),
           "top1": np.zeros(n, dtype=bool), "window": np.full(n, -1, dtype=np.int64)}
    ps = passes(mz, intensity, precursor_mz, mode, seed)
    for p in ps:
        lp0, lp1, lp2 = run(p)
        keep = p.slot >= 0
        e, t, r0, t1 = bits_from_outputs(lp0[keep], lp1[keep], lp2[keep], p.leaf[keep])
        idx = p.slot[keep]
        res["bits"][idx], res["bits_tol"][idx], res["rank0"][idx], res["top1"][idx] = e, t, r0, t1
        res["window"][idx] = p.window
    res["n_windows"] = len({p.window for p in ps})
    res["n_calls"] = len(ps)
    return res


# --------------------------------------------------------------------------- PyTorch

def load_torch(path):
    """Load the released UltraMS checkpoint (model.pt) with the ultrams package classes. weights_only=True: the file
    only holds tensors and plain settings, so no code from the download is run."""
    import torch
    from ultrams._architecture import UltraMSBackbone, UltraMSWithHeads
    from ultrams.inference import _checkpoint_state
    payload = torch.load(path, map_location="cpu", weights_only=True)
    state, config, _, family, _ = _checkpoint_state(payload)
    if family != "base":
        raise ValueError(f"{path}: a {family} checkpoint has no masked-peak heads; use UltraMS-Unsupervised")
    unified = any(k.startswith("base.") for k in state)
    model = UltraMSWithHeads(config) if unified else UltraMSBackbone(config)
    model.load_state_dict(state, strict=True)
    backbone = model.base if unified else model
    backbone.eval()
    return backbone, config


def masked_peak_module(backbone):
    """torch.nn.Module with the ONNX signature (peaks, attention_mask, precursor_mz, query_pos, leaf) ->
    (lp0, lp1, lp2)."""
    import torch

    class MaskedPeakHeads(torch.nn.Module):
        def __init__(self, b):
            super().__init__()
            self.b = b
            self.register_buffer("shift", torch.tensor([-1.0, 0.0, 1.0]))

        def forward(self, peaks, attention_mask, precursor_mz, query_pos, leaf):
            hidden, _ = self.b.encode(peaks, attention_mask, precursor_mz)            # [B, S, D]
            idx = (query_pos + self.b.ms_start_idx).unsqueeze(-1).expand(-1, -1, hidden.shape[-1])
            hc = torch.gather(hidden, 1, idx)                                        # [B, M, D]
            lp0 = torch.log_softmax(self.b.mz_level0_head(hc), dim=-1)              # [B, M, 200]
            p = torch.div(leaf, 10, rounding_mode="floor").to(hc.dtype)              # 1-Da interval
            l0 = torch.div(leaf, 100, rounding_mode="floor").to(hc.dtype)            # 10-Da interval
            cond0 = (l0.unsqueeze(-1) + self.shift) * 10.0 + 5.0                     # [B, M, 3]
            cond1 = p.unsqueeze(-1) + self.shift + 0.5                               # [B, M, 3]
            cb0 = self.b.peak_encoder.mz_codebook(cond0)                             # [B, M, 3, C]
            cb1 = self.b.peak_encoder.mz_codebook(cond1)
            h3 = hc.unsqueeze(2).expand(-1, -1, 3, -1)
            lp1 = torch.log_softmax(self.b.mz_level1_head(torch.cat([h3, cb0], dim=-1)), dim=-1)
            lp2 = torch.log_softmax(self.b.mz_level2_head(torch.cat([h3, cb1], dim=-1)), dim=-1)
            return lp0, lp1, lp2

    return MaskedPeakHeads(backbone).eval()


def torch_runner(module):
    import torch

    def run(p: Pass):
        with torch.inference_mode():
            out = module(torch.from_numpy(p.peaks), torch.from_numpy(p.attention), torch.from_numpy(p.precursor),
                         torch.from_numpy(p.query_pos), torch.from_numpy(p.leaf))
        return tuple(o.numpy() for o in out)
    return run


# --------------------------------------------------------------------------- ONNX Runtime

def onnx_session(path, threads: int = 0):
    import onnxruntime as ort
    so = ort.SessionOptions()
    if threads:
        so.intra_op_num_threads = threads
    # same as PeakPerplexity.Net: keep the float32 activations (ORT >= 1.2x would otherwise fuse DequantizeLinear +
    # MatMul into MatMulNBits/QDQ kernels that round activations to 8 bit)
    so.add_session_config_entry("session.disable_quant_qdq", "1")
    return ort.InferenceSession(str(path), so, providers=["CPUExecutionProvider"])


def onnx_runner(session):
    def run(p: Pass):
        return tuple(session.run(None, {"peaks": p.peaks, "attention_mask": p.attention, "precursor_mz": p.precursor,
                                        "query_pos": p.query_pos, "leaf": p.leaf}))
    return run

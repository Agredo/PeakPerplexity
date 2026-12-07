"""Step 1: open the DreaMS self-supervised checkpoint and report what is inside.

Checks the training settings stored in the checkpoint (objective, focal loss, bin size),
whether optimizer states explain the file size, and that the masked-peak head (ff_out) exists.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import torch

KEYS_OF_INTEREST = [
    "train_objective", "focal_loss_gamma", "hot_mz_bin_size", "frac_masks", "mask_intens_strategy",
    "mask_val", "max_peaks_n", "n_layers", "n_heads", "d_fourier", "d_peak", "fourier_strategy",
    "graphormer_mz_diffs", "ret_order_loss_w", "mz_shift_aug_p", "mz_shift_aug_max", "prec_intens",
    "charge_feature", "lr", "batch_size", "dataset_pth", "dformat",
]


def numel_bytes(obj) -> tuple[int, int]:
    """Total number of tensor elements and bytes in a nested structure."""
    if torch.is_tensor(obj):
        return obj.numel(), obj.numel() * obj.element_size()
    n = b = 0
    if isinstance(obj, dict):
        it = obj.values()
    elif isinstance(obj, (list, tuple)):
        it = obj
    else:
        return 0, 0
    for v in it:
        dn, db = numel_bytes(v)
        n += dn
        b += db
    return n, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True, type=Path)
    ap.add_argument("--out", default=Path("results"), type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    file_bytes = a.ckpt.stat().st_size
    ckpt = torch.load(a.ckpt, map_location="cpu")  # trusted: official DreaMS release

    report: dict = {"file_size_mb": round(file_bytes / 1e6, 1), "top_level_keys": sorted(ckpt.keys())}
    report["epoch"] = ckpt.get("epoch")
    report["global_step"] = ckpt.get("global_step")

    hp = ckpt.get("hyper_parameters", {})
    args = hp.get("args")
    args_dict = vars(args) if args is not None and hasattr(args, "__dict__") else dict(args or {})
    report["hyper_parameters"] = {k: repr(args_dict.get(k)) for k in KEYS_OF_INTEREST if k in args_dict}

    sd = ckpt["state_dict"]
    total_n, total_b = numel_bytes(sd)
    per_module: dict[str, int] = defaultdict(int)
    for k, v in sd.items():
        per_module[k.split(".")[0]] += v.numel()
    report["parameters_total"] = total_n
    report["parameters_mb"] = round(total_b / 1e6, 1)
    report["parameters_per_module"] = dict(sorted(per_module.items(), key=lambda kv: -kv[1]))
    head = {k: list(v.shape) for k, v in sd.items() if k.startswith("ff_out")}
    report["ff_out_present"] = bool(head)
    report["ff_out_shapes"] = head

    opt = ckpt.get("optimizer_states")
    opt_n, opt_b = numel_bytes(opt) if opt is not None else (0, 0)
    report["optimizer_states_present"] = opt is not None and opt_n > 0
    report["optimizer_states_mb"] = round(opt_b / 1e6, 1)

    (a.out / "checkpoint.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    hpr = report["hyper_parameters"]
    lines = [
        "## Checkpoint `ssl_model.ckpt`",
        "",
        "| Frage | Ergebnis |",
        "|---|---|",
        f"| Dateigröße | {report['file_size_mb']} MB |",
        f"| Parameter (state_dict) | {total_n / 1e6:.1f} Mio. ({report['parameters_mb']} MB) |",
        f"| davon Vorhersagekopf `ff_out` | {per_module.get('ff_out', 0) / 1e6:.1f} Mio. |",
        f"| Kopf `ff_out` vorhanden | {'ja' if report['ff_out_present'] else 'NEIN'} |",
        f"| Optimizer-Zustände enthalten | {'ja' if report['optimizer_states_present'] else 'nein'} ({report['optimizer_states_mb']} MB) |",
        f"| Trainingsschritte | Epoche {report['epoch']}, Schritt {report['global_step']} |",
        f"| `train_objective` | {hpr.get('train_objective')} |",
        f"| `focal_loss_gamma` | {hpr.get('focal_loss_gamma')} |",
        f"| `hot_mz_bin_size` | {hpr.get('hot_mz_bin_size')} |",
        f"| `frac_masks` | {hpr.get('frac_masks')} |",
        f"| `mask_intens_strategy` | {hpr.get('mask_intens_strategy')} |",
        f"| `max_peaks_n` | {hpr.get('max_peaks_n')} |",
        "",
        "<details><summary>Parameter je Modul</summary>",
        "",
        "| Modul | Parameter |",
        "|---|---|",
        *[f"| `{m}` | {n:,} |" for m, n in report["parameters_per_module"].items()],
        "",
        "</details>",
        "",
    ]
    (a.out / "checkpoint.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

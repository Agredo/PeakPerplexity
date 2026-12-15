# ONNX export of UltraMS search (embedding model)

- Checkpoint: Hugging Face `dsadd4/UltraMS-Search` `model.pt`, revision `669ac09d77c10bc3971928f26b144bf2a2fbb024`, sha256 `b5975a2431a0a29e…`; 209M parameters; embedding 512 dimensions (unit length); at most 150 peaks.
- Reference: PyTorch, 125 spectra (DreaMS examples, 30 positive and 30 negative MassBank spectra, the same with added noise peaks).

| Variant | Size | Time per spectrum (CPU) | Cosine to PyTorch (mean / min) | Max abs. diff. | Same nearest neighbour | Padding check |
|---|---|---|---|---|---|---|
| pytorch | – | 0.181 s | 1 | 0 | 100 % | 8.2e-08 |
| fp32 (not kept) | 821.3 MB | 0.191 s | 1.000000 / 1.000000 | 1.42e-07 | 100.0 % | 0.0e+00 |
| fp16 | 411.2 MB | 0.192 s | 1.000000 / 1.000000 | 4.93e-05 | 100.0 % | 0.0e+00 |
| int8 | 210.1 MB | 0.193 s | 0.999961 / 0.999857 | 2.68e-03 | 100.0 % | 0.0e+00 |
| int4 | 137.2 MB | 0.197 s | 0.995638 / 0.984495 | 2.63e-02 | 99.2 % | 1.5e-07 |

## Masked-peak heads after the fine-tuning (PyTorch, mode i7)

| Ion mode | Peaks | Mean bits | Median bits | True leaf is top-1 |
|---|---|---|---|---|
| positive | 1225 | 2.92 | 1.94 | 48.1 % |
| negative | 1018 | 4.14 | 3.28 | 40.2 % |

Noise detection AUC (added vs. original peaks): 0.927. Unsupervised model for comparison: 2.49 / 3.74 mean bits (positive / negative), AUC 0.944. Blind guessing: 14.29 bits.

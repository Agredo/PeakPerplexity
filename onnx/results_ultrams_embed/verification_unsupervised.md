# ONNX export of UltraMS unsupervised (embedding model)

- Checkpoint: Hugging Face `dsadd4/UltraMS-Unsupervised` `model.pt`, revision `ecf8d5280f63cf068f8bd938761ab45d860b4e99`, sha256 `33fee6cde5e9847b…`; 209M parameters; embedding 1024 dimensions (unit length); at most 150 peaks.
- Reference: PyTorch, 125 spectra (DreaMS examples, 30 positive and 30 negative MassBank spectra, the same with added noise peaks).

| Variant | Size | Time per spectrum (CPU) | Cosine to PyTorch (mean / min) | Max abs. diff. | Same nearest neighbour | Padding check |
|---|---|---|---|---|---|---|
| pytorch | – | 0.192 s | 1 | 0 | 100 % | 9.7e-08 |
| fp32 (not kept) | 815.0 MB | 0.201 s | 1.000000 / 1.000000 | 1.38e-07 | 100.0 % | 0.0e+00 |
| fp16 | 408.0 MB | 0.199 s | 1.000000 / 1.000000 | 4.78e-05 | 100.0 % | 0.0e+00 |
| int8 | 208.5 MB | 0.202 s | 0.999919 / 0.999862 | 1.83e-03 | 99.2 % | 0.0e+00 |
| int4 | 136.2 MB | 0.209 s | 0.991185 / 0.986139 | 2.28e-02 | 94.4 % | 0.0e+00 |

## Masked-peak heads after the fine-tuning (PyTorch, mode i7)

| Ion mode | Peaks | Mean bits | Median bits | True leaf is top-1 |
|---|---|---|---|---|
| positive | 1225 | 2.49 | 1.67 | 53.1 % |
| negative | 1018 | 3.74 | 3.13 | 40.7 % |

Noise detection AUC (added vs. original peaks): 0.944. Unsupervised model for comparison: 2.49 / 3.74 mean bits (positive / negative), AUC 0.944. Blind guessing: 14.29 bits.

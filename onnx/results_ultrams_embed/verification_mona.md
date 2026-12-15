# ONNX export of UltraMS mona (embedding model)

- Checkpoint: Hugging Face `dsadd4/UltraMS-MoNA-Contrastive` `model.pt`, revision `a545b340baf4f28580be903547045ac4efb0007d`, sha256 `ed9cdc6856f93542…`; 209M parameters; embedding 1024 dimensions (not normalized); at most 100 peaks.
- Reference: PyTorch, 125 spectra (DreaMS examples, 30 positive and 30 negative MassBank spectra, the same with added noise peaks).

| Variant | Size | Time per spectrum (CPU) | Cosine to PyTorch (mean / min) | Max abs. diff. | Same nearest neighbour | Padding check |
|---|---|---|---|---|---|---|
| pytorch | – | 0.271 s | 1 | 0 | 100 % | 2.0e-06 |
| fp32 (not kept) | 819.2 MB | 0.240 s | 1.000000 / 1.000000 | 4.32e-06 | 100.0 % | 0.0e+00 |
| fp16 | 410.1 MB | 0.247 s | 1.000000 / 1.000000 | 1.69e-03 | 100.0 % | 0.0e+00 |
| int8 | 209.5 MB | 0.242 s | 0.999894 / 0.999777 | 5.73e-02 | 100.0 % | 0.0e+00 |
| int4 | 136.9 MB | 0.253 s | 0.987436 / 0.980275 | 5.66e-01 | 97.6 % | 3.1e-06 |

## Masked-peak heads after the fine-tuning (PyTorch, mode i7)

| Ion mode | Peaks | Mean bits | Median bits | True leaf is top-1 |
|---|---|---|---|---|
| positive | 1225 | 2.77 | 1.76 | 51.2 % |
| negative | 1018 | 3.98 | 3.21 | 39.5 % |

Noise detection AUC (added vs. original peaks): 0.935. Unsupervised model for comparison: 2.49 / 3.74 mean bits (positive / negative), AUC 0.944. Blind guessing: 14.29 bits.

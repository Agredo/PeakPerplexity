# ONNX export of UltraMS + masked-peak heads

- Checkpoint: Hugging Face `dsadd4/UltraMS-Unsupervised` `model.pt`, revision `ecf8d5280f63cf068f8bd938761ab45d860b4e99`, sha256 `33fee6cde5e9847b…`, 208M parameters in the exported part.
- Reference: PyTorch, 125 spectra (5 DreaMS examples, 60 MassBank (30 positive, 30 negative mode), 60 copies with added noise peaks), 4828 scored peaks, mode i7 (7 interleaved groups, each pass hides about 14 % of the peaks).
- Kept: FP16, INT8 and INT4 (weights only; the computation runs in float32). float32 was exported temporarily for comparison. In INT8 and INT4 the m/z codebooks stay float32.

| Variant | Size | Time per spectrum (CPU) | Mean abs. diff. (bits) | 99th pct. diff. | Max diff. | Pearson r | Noise detection AUC | Padding check (max diff.) | Mean abs. diff., one peak per pass |
|---|---|---|---|---|---|---|---|---|---|
| pytorch | – | 0.43 s | 0.000 | 0.000 | 0.000 | 1.0000 | 0.944 | 7.6e-06 | – |
| fp32 (not kept) | 822.2 MB | 0.41 s | 0.000 | 0.000 | 0.000 | 1.0000 | 0.944 | 0.0e+00 | – |
| fp16 | 411.6 MB | 0.41 s | 0.001 | 0.003 | 0.007 | 1.0000 | 0.944 | 0.0e+00 | 0.001 |
| int8 | 210.3 MB | 0.42 s | 0.044 | 0.214 | 0.520 | 0.9998 | 0.945 | 0.0e+00 | 0.056 |
| int4 | 137.3 MB | 0.43 s | 0.260 | 1.226 | 3.401 | 0.9941 | 0.945 | 0.0e+00 | 0.280 |

*Noise detection AUC: exact bits of added noise peaks vs. original peaks (m/z ≥ 50) in the noisy copies.*

## Prediction quality (PyTorch, unmodified spectra, peaks with m/z ≥ 50)

| Ion mode | Spectra | Peaks | Mean bits | Median bits | Mean bits (± 1 leaf) | True leaf is top-1 (teacher-forced) | True 10-Da interval is top-1 |
|---|---|---|---|---|---|---|---|
| positive | 35 | 1225 | 2.49 | 1.67 | 2.00 | 53.1 % | 83.2 % |
| negative | 30 | 1018 | 3.74 | 3.13 | 3.03 | 40.7 % | 73.0 % |

Blind guessing: 14.29 bits (20,000 leaves).

## One hidden peak per pass vs. the scoring mode

14 spectra, 375 peaks: mean bits 3.78 (one per pass) vs. 3.79 (i7), Pearson r 0.993.

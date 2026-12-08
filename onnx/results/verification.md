# ONNX export of DreaMS + masked-peak head

- Reference: PyTorch, 165 spectra (5 DreaMS examples, 80 MassBank, 80 MassBank copies with added noise peaks), 5496 scored peaks.
- Only the quantized variants are kept; float32 was exported temporarily for comparison.

| Variant | Size | Time per spectrum (CPU) | Mean abs. diff. (bits) | 99th pct. diff. | Max diff. | Pearson r | Noise detection AUC |
|---|---|---|---|---|---|---|---|
| pytorch | – | 3.26 s | 0.000 | 0.000 | 0.000 | 1.0000 | 0.953 |
| fp32 (not kept) | 464.4 MB | 2.79 s | 0.003 | 0.018 | 0.045 | 1.0000 | 0.953 |
| int8 | 116.8 MB | 3.30 s | 0.044 | 0.181 | 0.353 | 0.9999 | 0.953 |
| fp8 | 116.8 MB | 3.37 s | 0.120 | 0.473 | 1.021 | 0.9995 | 0.954 |
| int4 | 73.0 MB | 2.78 s | 0.492 | 2.034 | 3.937 | 0.9909 | 0.953 |
| int8 dynamic (not kept) | 117.0 MB | 1.48 s | 4.279 | 12.489 | 18.002 | 0.5578 | 0.613 |

*Noise detection AUC: exact bits of added noise peaks vs. original peaks (m/z ≥ 50) in the noisy copies.*

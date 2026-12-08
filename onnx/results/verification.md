# ONNX export of DreaMS + masked-peak head

- Reference: PyTorch, 165 spectra (5 DreaMS examples, 80 MassBank, 80 MassBank copies with added noise peaks), 5496 scored peaks.
- Only the quantized variants are kept; float32 was exported temporarily for comparison.

| Variant | Size | Time per spectrum (CPU) | Mean abs. diff. (bits) | 99th pct. diff. | Max diff. | Pearson r | Noise detection AUC |
|---|---|---|---|---|---|---|---|
| pytorch | – | 1.32 s | 0.000 | 0.000 | 0.000 | 1.0000 | 0.953 |
| fp32 (not kept) | 464.4 MB | 1.29 s | 0.003 | 0.018 | 0.045 | 1.0000 | 0.953 |
| int8 | 117.0 MB | 0.34 s | 4.288 | 12.505 | 18.039 | 0.5572 | 0.616 |
| fp8 | 178.2 MB | 1.68 s | 0.115 | 0.454 | 0.993 | 0.9995 | 0.954 |
| int4 | 142.1 MB | 1.41 s | 0.475 | 2.027 | 3.937 | 0.9913 | 0.954 |

*Noise detection AUC: exact bits of added noise peaks vs. original peaks (m/z ≥ 50) in the noisy copies.*

# ONNX export of DreaMS + masked-peak head

- Reference: PyTorch, 165 spectra (5 DreaMS examples, 80 MassBank, 80 MassBank copies with added noise peaks), 5496 scored peaks.
- Only the quantized variants are kept; float32 was exported temporarily for comparison.
- Models v2: several hidden peaks per row. *One peak per pass* = reference mode; *i3* = three groups per window (every third peak by m/z), compared with PyTorch in the same mode.

| Variant | Size | Time per spectrum (CPU) | Mean abs. diff. (bits) | 99th pct. diff. | Max diff. | Pearson r | Noise detection AUC | Time per spectrum, i3 | Mean abs. diff., i3 | Noise detection AUC, i3 |
|---|---|---|---|---|---|---|---|---|---|---|
| pytorch | – | 2.73 s | 0.000 | 0.000 | 0.000 | 1.0000 | 0.953 | 0.39 s | 0.000 | 0.954 |
| fp32 (not kept) | 464.4 MB | 2.86 s | 0.003 | 0.018 | 0.045 | 1.0000 | 0.953 | 0.37 s | 0.003 | 0.954 |
| int8 | 116.8 MB | 3.29 s | 0.044 | 0.181 | 0.353 | 0.9999 | 0.953 | 0.66 s | 0.042 | 0.954 |
| fp8 | 116.8 MB | 3.34 s | 0.120 | 0.473 | 1.021 | 0.9995 | 0.954 | 0.73 s | 0.106 | 0.954 |
| int4 | 73.0 MB | 2.62 s | 0.492 | 2.046 | 3.937 | 0.9909 | 0.953 | 0.35 s | 0.452 | 0.955 |
| int8 dynamic (not kept) | 117.0 MB | 0.72 s | 4.288 | 12.505 | 18.039 | 0.5572 | 0.616 | 0.09 s | 4.199 | 0.614 |

*Noise detection AUC: exact bits of added noise peaks vs. original peaks (m/z ≥ 50) in the noisy copies.*

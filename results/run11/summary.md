# Run 11: UltraMS bits vs. DreaMS bits

- Paired spectra (scored by both models): 7913; negative-mode spectra (UltraMS only): 3139.
- DreaMS: runs 4 and 5 (one hidden peak per pass, 0.05-Da bins up to m/z 1000). UltraMS: INT8 ONNX model, mode i7 (each pass hides about 1/7 of the peaks), leaves of 0.1 Da up to m/z 2000.
- Paired numbers use the peaks both models scored (m/z ≥ 50; DreaMS never scores the base peak). Tolerant bits (± 0.1 Da) for the spectrum level, exact bits for the peak level and the replicates, as in earlier runs.
- UltraMS CPU time per spectrum (INT8, GitHub runner, 4 cores): 1.02 s.

## 1. Added noise (synthetic), spectrum level

ROC-AUC clean vs. corrupted spectrum; score = most surprising peak (max) or mean over peaks.

| Data set | Corruption | n | DreaMS max | UltraMS max | DreaMS mean | UltraMS mean | Spectral entropy |
|---|---|---|---|---|---|---|---|
| MassBank | + noise peaks | 500 | 0.91 | 0.84 | 0.80 | 0.68 | 0.59 |
| MassBank | + weak noise peaks (0.5–3 %) | 500 | 0.88 | 0.85 | 0.76 | 0.67 | 0.55 |
| MassBank | chimeric (2 molecules) | 500 | 0.70 | 0.58 | 0.56 | 0.40 | 0.71 |
| MassBank | wrong precursor m/z | 500 | 0.56 | 0.51 | 0.58 | 0.51 | 0.50 |
| MassBank | random m/z (extreme) | 500 | 0.84 | 0.76 | 0.97 | 0.91 | 0.50 |
| GNPS | + noise peaks | 250 | 0.75 | 0.59 | 0.63 | 0.58 | 0.55 |
| GNPS | + weak noise peaks (0.5–3 %) | 250 | 0.65 | 0.59 | 0.61 | 0.58 | 0.57 |
| GNPS | chimeric (2 molecules) | 250 | 0.62 | 0.57 | 0.56 | 0.44 | 0.64 |
| GNPS | wrong precursor m/z | 245 | 0.44 | 0.49 | 0.53 | 0.50 | 0.50 |
| GNPS | random m/z (extreme) | 250 | 0.36 | 0.49 | 0.83 | 0.83 | 0.50 |
| GNPS gold | + noise peaks | 200 | 0.68 | 0.54 | 0.59 | 0.54 | 0.54 |
| GNPS gold | + weak noise peaks (0.5–3 %) | 200 | 0.63 | 0.52 | 0.54 | 0.54 | 0.59 |
| GNPS gold | chimeric (2 molecules) | 200 | 0.63 | 0.54 | 0.55 | 0.43 | 0.67 |
| GNPS gold | wrong precursor m/z | 199 | 0.43 | 0.49 | 0.54 | 0.50 | 0.50 |
| GNPS gold | random m/z (extreme) | 200 | 0.34 | 0.53 | 0.70 | 0.69 | 0.50 |

## 2. Added noise, peak level

Exact bits of added peaks vs. original peaks in the same spectra (pooled ROC-AUC; median AUC within single spectra in brackets).

| Data set | Corruption | Added peaks | DreaMS | UltraMS |
|---|---|---|---|---|
| MassBank | + noise peaks | 3595 | 0.95 (0.98) | 0.94 (0.97) |
| MassBank | + weak noise peaks (0.5–3 %) | 3601 | 0.94 (0.97) | 0.94 (0.96) |
| MassBank | chimeric (2 molecules) | 11687 | 0.51 (0.59) | 0.51 (0.55) |
| GNPS | + noise peaks | 3432 | 0.85 (0.88) | 0.86 (0.86) |
| GNPS | + weak noise peaks (0.5–3 %) | 3397 | 0.88 (0.92) | 0.86 (0.87) |
| GNPS | chimeric (2 molecules) | 18004 | 0.53 (0.55) | 0.52 (0.52) |
| GNPS gold | + noise peaks | 2480 | 0.78 (0.77) | 0.78 (0.74) |
| GNPS gold | + weak noise peaks (0.5–3 %) | 2463 | 0.86 (0.89) | 0.78 (0.74) |
| GNPS gold | chimeric (2 molecules) | 14136 | 0.53 (0.55) | 0.52 (0.53) |

## 3. Real noise: replicate groups

Singleton = peak found in no other replicate; real = found in at least half of the others (run 4/5 labels). Intensity + bits: logistic regression, 5-fold cross-validation by group.

| Replicates | Singletons / real | Intensity alone | DreaMS bits | UltraMS bits | Intensity + DreaMS | Intensity + UltraMS | Intensity + both | r(DreaMS, UltraMS) |
|---|---|---|---|---|---|---|---|---|
| MassBank replicates (run 4) | 8107 / 24541 | 0.81 | 0.74 | 0.71 | 0.85 | 0.84 | 0.86 | 0.48 |
| MassBank replicates, new groups (run 5) | 6849 / 24288 | 0.79 | 0.73 | 0.72 | 0.83 | 0.82 | 0.84 | 0.47 |
| GNPS replicates (run 5) | 3729 / 9398 | 0.78 | 0.79 | 0.83 | 0.83 | 0.86 | 0.87 | 0.49 |

At the same intensity (bits alone, ROC-AUC):

| Replicates | DreaMS, < 1 % | UltraMS, < 1 % | DreaMS, 1–5 % | UltraMS, 1–5 % |
|---|---|---|---|---|
| MassBank replicates (run 4) | 0.70 | 0.63 | 0.71 | 0.70 |
| MassBank replicates, new groups (run 5) | 0.70 | 0.66 | 0.69 | 0.70 |
| GNPS replicates (run 5) | 0.78 | 0.82 | 0.70 | 0.74 |

## 4. Negative mode (UltraMS only; DreaMS was trained on positive mode)

Same tests on MassBank spectra in negative mode; UltraMS with all its peaks (m/z ≥ 50, incl. the base peak). For comparison the positive MassBank spectra scored the same way.

| Test | Positive mode (MassBank) | Negative mode (MassBank) |
|---|---|---|
| Spectrum level, + noise peaks (max) | 0.84 | 0.80 (n = 300) |
| Spectrum level, + weak noise peaks (0.5–3 %) (max) | 0.84 | 0.78 (n = 300) |
| Spectrum level, chimeric (2 molecules) (max) | 0.57 | 0.60 (n = 300) |
| Spectrum level, wrong precursor m/z (max) | 0.52 | 0.54 (n = 300) |
| Spectrum level, random m/z (extreme) (max) | 0.78 | 0.78 (n = 300) |
| Peak level, + noise peaks | 0.94 | 0.90 |
| Replicates: intensity alone | 0.81 | 0.81 |
| Replicates: UltraMS bits alone | 0.71 | 0.76 |
| Replicates: intensity + UltraMS bits | 0.84 | 0.86 (8327 singletons / 18237 real) |

## 5. How well UltraMS predicts hidden peaks (unmodified spectra, m/z ≥ 50)

| Spectra | Peaks | Mean bits | Median bits | True leaf is top-1 |
|---|---|---|---|---|
| MassBank | 15671 | 3.13 | 2.40 | 43.8 % |
| GNPS | 27236 | 3.54 | 3.09 | 38.8 % |
| GNPS gold | 22164 | 3.91 | 3.78 | 30.2 % |
| MassBank negative | 6871 | 4.30 | 3.75 | 32.3 % |
| MassBank replicates | 76620 | 2.99 | 2.11 | 46.6 % |
| MassBank negative replicates | 32543 | 4.07 | 3.35 | 35.8 % |

Blind guessing: 14.29 bits (20,000 leaves of 0.1 Da up to m/z 2000). DreaMS also has 20,000 classes (0.05 Da up to m/z 1000), so the mean bits are on a similar scale but not the same.

## 6. ONNX models

- fp16: 411.6 MB, mean abs. difference to PyTorch 0.001 bits (99th percentile 0.003), noise detection AUC 0.944 (PyTorch 0.944).
- int8: 210.3 MB, mean abs. difference to PyTorch 0.044 bits (99th percentile 0.214), noise detection AUC 0.945 (PyTorch 0.944).
- int4: 137.3 MB, mean abs. difference to PyTorch 0.260 bits (99th percentile 1.226), noise detection AUC 0.945 (PyTorch 0.944).

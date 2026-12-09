# Cleaning rule v1 (fitted on `results/run4`)

- MassBank replicate groups: 268 groups, 24541 reproducible and 8107 singleton peaks (m/z ≥ 50).
- Rule: p(noise) = 1 / (1 + exp(−(-9.0270 -2.7158 · log10(rel. intensity) +0.2815 · exact bits))); relative intensities below 0.1 % count as 0.1 % (lowest value in the MassBank data).
- New clean default: remove a peak (m/z ≥ 50, not the base peak) if p(noise) > 0.5 **or** exact bits > 14.3.
- Replicate numbers are out-of-fold (5-fold cross-validation by replicate group).

## Model variants

| Features | ROC-AUC | Log loss | Singletons caught at 1 % / 2 % / 5 % / 10 % reproducible peaks lost |
|---|---|---|---|
| intensity | 0.805 | 0.4382 | 12.6 % / 20.3 % / 30.5 % / 43.4 % |
| bits | 0.736 | 0.4818 | 13.5 % / 18.8 % / 28.2 % / 38.8 % |
| intensity + bits | 0.852 | 0.3904 | 22.6 % / 32.8 % / 46.7 % / 58.4 % |
| intensity + bits + interaction | 0.852 | 0.3903 | 22.0 % / 32.5 % / 46.6 % / 58.2 % |
| intensity + bits + intensity² | 0.852 | 0.3907 | 22.2 % / 32.7 % / 46.7 % / 58.4 % |
| intensity + exact + tolerant bits | 0.852 | 0.3904 | 22.6 % / 32.9 % / 46.5 % / 58.3 % |

## Clean criteria on real noise (replicates)

| Criterion | Singletons removed | Reproducible peaks removed | Removed peaks that are singletons |
|---|---|---|---|
| bits > 14.3 (old clean default) | 17.6 % | 1.7 % | 77.5 % |
| relative intensity < 1 % | 68.8 % | 24.3 % | 48.3 % |
| relative intensity < 0.5 % | 22.7 % | 2.5 % | 74.9 % |
| p(noise) > 0.5 | 48.3 % | 5.6 % | 74.0 % |
| p(noise) > 0.7 | 28.5 % | 1.5 % | 86.5 % |
| p(noise) > 0.5 or bits > 14.3 (new clean default) | 48.9 % | 6.5 % | 71.4 % |
| p(noise) > 0.7 or bits > 14.3 | 31.7 % | 2.8 % | 79.0 % |
| v1.1: p(noise) > 0.5 or bits > 14.3, peaks ≥ 5 % only flagged | 48.8 % | 5.9 % | 73.0 % |

| p(noise) > | Singletons removed | Reproducible peaks removed | Removed peaks that are singletons |
|---|---|---|---|
| 0.3 | 71.8 % | 19.0 % | 55.6 % |
| 0.4 | 59.6 % | 10.7 % | 64.9 % |
| 0.5 | 48.3 % | 5.6 % | 74.0 % |
| 0.6 | 38.6 % | 2.9 % | 81.6 % |
| 0.7 | 28.5 % | 1.5 % | 86.5 % |
| 0.8 | 17.6 % | 0.7 % | 88.7 % |

## Calibration

| Predicted p(noise) | Peaks | Mean predicted | Observed share of singletons |
|---|---|---|---|
| 0.0–0.1 | 12404 | 0.04 | 0.04 |
| 0.1–0.2 | 5639 | 0.15 | 0.15 |
| 0.2–0.3 | 4125 | 0.25 | 0.22 |
| 0.3–0.4 | 3037 | 0.35 | 0.33 |
| 0.4–0.5 | 2155 | 0.45 | 0.42 |
| 0.5–0.6 | 1453 | 0.55 | 0.54 |
| 0.6–0.7 | 1161 | 0.65 | 0.70 |
| 0.7–0.8 | 1065 | 0.75 | 0.83 |
| 0.8–0.9 | 924 | 0.85 | 0.85 |
| 0.9–1.0 | 685 | 0.95 | 0.94 |

## By instrument class

| Instrument class | Groups | Reproducible | Singletons | AUC intensity | AUC bits | AUC rule | New clean: singletons / reproducible removed | With p(noise) > 0.7: singletons / reproducible removed |
|---|---|---|---|---|---|---|---|---|
| QTOF/TOF | 200 | 22185 | 7754 | 0.81 | 0.74 | 0.86 | 48.9 % / 5.4 % | 31.6 % / 2.0 % |
| Orbitrap/FT | 57 | 2081 | 320 | 0.78 | 0.64 | 0.77 | 54.4 % / 16.8 % | 35.9 % / 9.8 % |
| Triple quad | 11 | 275 | 33 | 0.79 | 0.50 | 0.72 | 3.0 % / 14.5 % | 3.0 % / 14.5 % |

## Synthetic noise peaks (rule fitted on the replicates only)

| Data set | Condition | Added | Original | AUC intensity | AUC bits | AUC rule | Old clean: added / original removed | New clean: added / original removed |
|---|---|---|---|---|---|---|---|---|
| MassBank | noise | 3595 | 15183 | 0.46 | 0.95 | 0.73 | 72.8 % / 4.5 % | 82.6 % / 22.1 % |
| MassBank | noise_weak | 3601 | 15183 | 0.57 | 0.94 | 0.80 | 67.8 % / 4.3 % | 75.1 % / 23.0 % |
| GNPS | noise | 3432 | 26986 | 0.47 | 0.85 | 0.64 | 73.7 % / 22.0 % | 90.2 % / 53.5 % |
| GNPS | noise_weak | 3397 | 26986 | 0.36 | 0.88 | 0.54 | 73.1 % / 14.3 % | 80.0 % / 54.0 % |
| GNPS gold | noise | 2480 | 21964 | 0.45 | 0.78 | 0.59 | 65.0 % / 28.2 % | 90.9 % / 69.7 % |
| GNPS gold | noise_weak | 2463 | 21964 | 0.19 | 0.86 | 0.36 | 68.5 % / 13.9 % | 76.2 % / 70.3 % |

## Clean spectra: how much would be removed?

| Data set | Peaks (m/z ≥ 50, scored) | Below 0.1 % intensity | Below 1 % | Old clean | New clean | New clean with p(noise) > 0.7 |
|---|---|---|---|---|---|---|
| MassBank | 15183 | 0.0 % | 31.0 % | 5.6 % | 22.4 % | 16.2 % |
| GNPS | 26986 | 26.2 % | 56.7 % | 23.6 % | 53.9 % | 46.0 % |
| GNPS gold | 21964 | 40.2 % | 74.3 % | 30.4 % | 69.8 % | 61.9 % |
| MassBank replicates | 32648 | 0.0 % | 35.3 % | – | – | – |

![Cleaning rule](figures/cleaning_rule.png)

Example: `MassBank_NISTformat:MSBNK-RIKEN-PR303484#rep` (7-Methylsulfenylheptyl isothiocyanate): 6 of 46 peaks removed, 5 of 10 singletons and 1 of 27 reproducible peaks.

![Example](figures/cleaning_example.png)

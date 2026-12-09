# Check of cleaning rule v1 on `results/run5`

- Rule fitted on `results/run4`, applied unchanged. *Old clean*: bits > 14.3. *v1*: p(noise) > 0.5 or bits > 14.3. *v1.1 (t)*: p(noise) > t or bits > 14.3, but peaks with ≥ 5 % relative intensity are never removed, only flagged for review.
- *Intensity removed* = share of the summed relative intensity of the reproducible (or singleton) peaks.
- Singletons = peaks found in no other replicate; reproducible = found in at least half of the others; peaks with m/z ≥ 50. *Refit (CV)* = the same kind of rule fitted on these data, 5-fold cross-validation by group: how much better could a rule for these data be?

## MassBank replicates

| Instrument class | Groups | Reproducible | Singletons | AUC intensity | AUC bits | AUC rule v1 | AUC refit (CV) | Singletons caught at 5 % loss: rule v1 / refit |
|---|---|---|---|---|---|---|---|---|
| all | 243 | 24288 | 6849 | 0.79 | 0.73 | 0.83 | 0.83 | 39.1 % / 38.7 % |
| QTOF/TOF | 173 | 21484 | 6387 | 0.79 | 0.73 | 0.84 | 0.84 | 41.0 % / 39.9 % |
| Orbitrap/FT | 61 | 2576 | 433 | 0.81 | 0.72 | 0.82 | 0.81 | 35.3 % / 36.7 % |
| Triple quad | 9 | 228 | 29 | 0.81 | 0.44 | 0.71 | – | 17.2 % / – |

| Clean variant | Instrument class | Singletons removed | Reproducible removed | Reproducible intensity removed | Singleton intensity removed | Flagged for review (of them singletons) |
|---|---|---|---|---|---|---|
| old | all | 19.2 % | 2.1 % | 2.4 % | 16.6 % | 0 (0) |
| old | QTOF/TOF | 19.7 % | 1.9 % | 2.0 % | 17.3 % | 0 (0) |
| old | Orbitrap/FT | 13.2 % | 2.7 % | 1.6 % | 13.0 % | 0 (0) |
| old | Triple quad | 10.3 % | 12.3 % | 15.5 % | 5.5 % | 0 (0) |
| v1 | all | 47.0 % | 8.9 % | 2.8 % | 27.8 % | 0 (0) |
| v1 | QTOF/TOF | 46.0 % | 7.7 % | 2.5 % | 29.0 % | 0 (0) |
| v1 | Orbitrap/FT | 64.7 % | 19.0 % | 2.0 % | 22.0 % | 0 (0) |
| v1 | Triple quad | 10.3 % | 12.3 % | 15.5 % | 5.5 % | 0 (0) |
| v1.1 (0.5) | all | 46.9 % | 8.3 % | 0.9 % | 26.2 % | 167 (11) |
| v1.1 (0.5) | QTOF/TOF | 45.9 % | 7.2 % | 1.0 % | 28.1 % | 121 (8) |
| v1.1 (0.5) | Orbitrap/FT | 64.2 % | 18.3 % | 0.7 % | 11.9 % | 19 (2) |
| v1.1 (0.5) | Triple quad | 6.9 % | 0.9 % | 0.2 % | 2.9 % | 27 (1) |
| v1.1 (0.7) | all | 30.0 % | 3.4 % | 0.5 % | 17.2 % | 167 (11) |
| v1.1 (0.7) | QTOF/TOF | 29.0 % | 2.7 % | 0.5 % | 18.5 % | 121 (8) |
| v1.1 (0.7) | Orbitrap/FT | 46.9 % | 9.2 % | 0.4 % | 7.2 % | 19 (2) |
| v1.1 (0.7) | Triple quad | 6.9 % | 0.9 % | 0.2 % | 2.9 % | 27 (1) |
| v1.1 (0.9) | all | 21.0 % | 1.6 % | 0.4 % | 15.3 % | 167 (11) |
| v1.1 (0.9) | QTOF/TOF | 21.0 % | 1.5 % | 0.4 % | 16.6 % | 121 (8) |
| v1.1 (0.9) | Orbitrap/FT | 21.2 % | 2.6 % | 0.3 % | 3.7 % | 19 (2) |
| v1.1 (0.9) | Triple quad | 6.9 % | 0.9 % | 0.2 % | 2.9 % | 27 (1) |

| Relative intensity | Reproducible | Singletons | Share of singletons | Mean p(noise) | AUC bits | v1.1 (0.5): singletons / reproducible removed |
|---|---|---|---|---|---|---|
| 0.1–0.3 % | 564 | 1003 | 64.0 % | 80.3 % | 0.67 | 97.9 % / 95.2 % |
| 0.3–1 % | 5692 | 3593 | 38.7 % | 43.2 % | 0.71 | 50.0 % / 20.7 % |
| 1–5 % | 11564 | 2151 | 15.7 % | 17.2 % | 0.69 | 20.0 % / 2.6 % |
| 5–100 % | 6468 | 102 | 1.6 % | 2.2 % | 0.63 | 0.0 % / 0.0 % |

| p(noise) | Peaks | Mean p(noise) | Observed share of singletons |
|---|---|---|---|
| 0.0–0.1 | 11702 | 0.04 | 0.03 |
| 0.1–0.2 | 5339 | 0.15 | 0.13 |
| 0.2–0.3 | 3926 | 0.25 | 0.24 |
| 0.3–0.4 | 3014 | 0.35 | 0.28 |
| 0.4–0.5 | 2095 | 0.45 | 0.39 |
| 0.5–0.6 | 1473 | 0.55 | 0.44 |
| 0.6–0.7 | 1131 | 0.65 | 0.58 |
| 0.7–0.8 | 928 | 0.75 | 0.67 |
| 0.8–0.9 | 790 | 0.85 | 0.74 |
| 0.9–1.0 | 739 | 0.95 | 0.89 |

Refit on these data (all classes): intercept -8.204, log10 intensity -2.259, bits 0.268 (rule v1: -9.027, -2.716, 0.281).

![MassBank replicates](figures/rule_check_massbank_replicates.png)

## GNPS replicates

| Instrument class | Groups | Reproducible | Singletons | AUC intensity | AUC bits | AUC rule v1 | AUC refit (CV) | Singletons caught at 5 % loss: rule v1 / refit |
|---|---|---|---|---|---|---|---|---|
| all | 31 | 9398 | 3729 | 0.78 | 0.79 | 0.83 | 0.83 | 34.4 % / 34.5 % |
| QTOF/TOF | 27 | 9223 | 3632 | 0.78 | 0.79 | 0.84 | 0.82 | 34.8 % / 32.1 % |
| Orbitrap/FT | 4 | 175 | 97 | 0.61 | 0.73 | 0.68 | – | 36.1 % / – |

| Clean variant | Instrument class | Singletons removed | Reproducible removed | Reproducible intensity removed | Singleton intensity removed | Flagged for review (of them singletons) |
|---|---|---|---|---|---|---|
| old | all | 43.7 % | 8.7 % | 3.9 % | 17.0 % | 0 (0) |
| old | QTOF/TOF | 44.5 % | 8.7 % | 3.9 % | 16.0 % | 0 (0) |
| old | Orbitrap/FT | 14.4 % | 4.6 % | 1.1 % | 32.4 % | 0 (0) |
| v1 | all | 88.4 % | 42.6 % | 5.3 % | 31.8 % | 0 (0) |
| v1 | QTOF/TOF | 88.3 % | 41.9 % | 5.3 % | 30.9 % | 0 (0) |
| v1 | Orbitrap/FT | 92.8 % | 74.3 % | 11.7 % | 44.7 % | 0 (0) |
| v1.1 (0.5) | all | 88.3 % | 41.8 % | 2.6 % | 29.1 % | 75 (4) |
| v1.1 (0.5) | QTOF/TOF | 88.2 % | 41.2 % | 2.5 % | 30.2 % | 72 (1) |
| v1.1 (0.5) | Orbitrap/FT | 89.7 % | 74.3 % | 11.7 % | 13.6 % | 3 (3) |
| v1.1 (0.7) | all | 82.4 % | 32.7 % | 1.9 % | 24.2 % | 75 (4) |
| v1.1 (0.7) | QTOF/TOF | 82.3 % | 32.1 % | 1.9 % | 25.0 % | 72 (1) |
| v1.1 (0.7) | Orbitrap/FT | 85.6 % | 63.4 % | 8.4 % | 12.5 % | 3 (3) |
| v1.1 (0.9) | all | 60.8 % | 14.1 % | 1.3 % | 17.1 % | 75 (4) |
| v1.1 (0.9) | QTOF/TOF | 61.3 % | 14.1 % | 1.3 % | 18.1 % | 72 (1) |
| v1.1 (0.9) | Orbitrap/FT | 42.3 % | 13.7 % | 2.0 % | 2.6 % | 3 (3) |

| Relative intensity | Reproducible | Singletons | Share of singletons | Mean p(noise) | AUC bits | v1.1 (0.5): singletons / reproducible removed |
|---|---|---|---|---|---|---|
| 0–0.1 % | 1594 | 1924 | 54.7 % | 91.8 % | 0.72 | 100.0 % / 100.0 % |
| 0.1–0.3 % | 1897 | 1080 | 36.3 % | 79.3 % | 0.75 | 99.2 % / 92.2 % |
| 0.3–1 % | 1655 | 386 | 18.9 % | 45.1 % | 0.79 | 69.4 % / 28.6 % |
| 1–5 % | 2521 | 305 | 10.8 % | 15.3 % | 0.70 | 9.5 % / 4.4 % |
| 5–100 % | 1731 | 34 | 1.9 % | 3.3 % | 0.64 | 0.0 % / 0.0 % |

| p(noise) | Peaks | Mean p(noise) | Observed share of singletons |
|---|---|---|---|
| 0.0–0.1 | 2851 | 0.04 | 0.03 |
| 0.1–0.2 | 1244 | 0.14 | 0.09 |
| 0.2–0.3 | 775 | 0.24 | 0.14 |
| 0.3–0.4 | 598 | 0.35 | 0.14 |
| 0.4–0.5 | 522 | 0.45 | 0.14 |
| 0.5–0.6 | 488 | 0.55 | 0.19 |
| 0.6–0.7 | 629 | 0.65 | 0.22 |
| 0.7–0.8 | 997 | 0.76 | 0.26 |
| 0.8–0.9 | 1689 | 0.86 | 0.36 |
| 0.9–1.0 | 3334 | 0.96 | 0.65 |

Refit on these data (all classes): intercept -6.739, log10 intensity -1.292, bits 0.229 (rule v1: -9.027, -2.716, 0.281).

![GNPS replicates](figures/rule_check_gnps_replicates.png)

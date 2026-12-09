# Check of cleaning rule v1 on `results/run5`

- Rule fitted on `results/run4`, applied unchanged: p(noise) > 0.5 or exact bits > 14.3 (*new clean*); *cautious* = p(noise) > 0.7 or bits > 14.3; *old clean* = bits > 14.3.
- Singletons = peaks found in no other replicate; reproducible = found in at least half of the others; peaks with m/z ≥ 50. *Refit (CV)* = the same kind of rule fitted on these data, 5-fold cross-validation by group: how much better could a rule for these data be?

## MassBank replicates

| Instrument class | Groups | Reproducible | Singletons | AUC intensity | AUC bits | AUC rule v1 | AUC refit (CV) | Singletons caught at 5 % loss: rule v1 / refit | Old clean: singletons / reproducible removed | New clean | Cautious |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 243 | 24288 | 6849 | 0.79 | 0.73 | 0.83 | 0.83 | 39.1 % / 38.7 % | 19.2 % / 2.1 % | 47.0 % / 8.9 % | 30.2 % / 4.0 % |
| QTOF/TOF | 173 | 21484 | 6387 | 0.79 | 0.73 | 0.84 | 0.84 | 41.0 % / 39.9 % | 19.7 % / 1.9 % | 46.0 % / 7.7 % | 29.1 % / 3.3 % |
| Orbitrap/FT | 61 | 2576 | 433 | 0.81 | 0.72 | 0.82 | 0.81 | 35.3 % / 36.7 % | 13.2 % / 2.7 % | 64.7 % / 19.0 % | 47.3 % / 9.9 % |
| Triple quad | 9 | 228 | 29 | 0.81 | 0.44 | 0.71 | – | 17.2 % / – | 10.3 % / 12.3 % | 10.3 % / 12.3 % | 10.3 % / 12.3 % |

| Relative intensity | Reproducible | Singletons | Share of singletons | Mean p(noise) | AUC bits | New clean: singletons / reproducible removed |
|---|---|---|---|---|---|---|
| 0.1–0.3 % | 564 | 1003 | 64.0 % | 80.3 % | 0.67 | 97.9 % / 95.2 % |
| 0.3–1 % | 5692 | 3593 | 38.7 % | 43.2 % | 0.71 | 50.0 % / 20.7 % |
| 1–5 % | 11564 | 2151 | 15.7 % | 17.2 % | 0.69 | 20.0 % / 2.6 % |
| 5–100 % | 6468 | 102 | 1.6 % | 2.2 % | 0.63 | 10.8 % / 2.4 % |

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

| Instrument class | Groups | Reproducible | Singletons | AUC intensity | AUC bits | AUC rule v1 | AUC refit (CV) | Singletons caught at 5 % loss: rule v1 / refit | Old clean: singletons / reproducible removed | New clean | Cautious |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 95 | 21300 | 33604 | 0.81 | 0.90 | 0.91 | 0.92 | 58.8 % / 60.6 % | 49.7 % / 4.6 % | 95.7 % / 41.5 % | 91.8 % / 29.5 % |
| QTOF/TOF | 29 | 10345 | 3781 | 0.79 | 0.79 | 0.84 | 0.84 | 36.2 % / 32.3 % | 43.2 % / 8.1 % | 87.4 % / 39.9 % | 81.2 % / 31.1 % |
| Orbitrap/FT | 66 | 10955 | 29823 | 0.77 | 0.96 | 0.93 | 0.96 | 71.4 % / 80.0 % | 50.5 % / 1.3 % | 96.8 % / 43.0 % | 93.1 % / 28.0 % |

| Relative intensity | Reproducible | Singletons | Share of singletons | Mean p(noise) | AUC bits | New clean: singletons / reproducible removed |
|---|---|---|---|---|---|---|
| 0–0.1 % | 4675 | 21389 | 82.1 % | 92.6 % | 0.87 | 100.0 % / 99.6 % |
| 0.1–0.3 % | 3727 | 6952 | 65.1 % | 81.2 % | 0.87 | 99.5 % / 84.1 % |
| 0.3–1 % | 3508 | 3983 | 53.2 % | 57.0 % | 0.90 | 90.6 % / 23.4 % |
| 1–5 % | 4973 | 1248 | 20.1 % | 16.1 % | 0.83 | 20.5 % / 2.6 % |
| 5–100 % | 4417 | 32 | 0.7 % | 2.1 % | 0.67 | 3.1 % / 2.2 % |

| p(noise) | Peaks | Mean p(noise) | Observed share of singletons |
|---|---|---|---|
| 0.0–0.1 | 7261 | 0.03 | 0.02 |
| 0.1–0.2 | 2346 | 0.15 | 0.10 |
| 0.2–0.3 | 1660 | 0.25 | 0.19 |
| 0.3–0.4 | 1461 | 0.35 | 0.26 |
| 0.4–0.5 | 1393 | 0.45 | 0.31 |
| 0.5–0.6 | 1643 | 0.55 | 0.33 |
| 0.6–0.7 | 2427 | 0.65 | 0.39 |
| 0.7–0.8 | 4071 | 0.75 | 0.50 |
| 0.8–0.9 | 7407 | 0.86 | 0.69 |
| 0.9–1.0 | 25235 | 0.96 | 0.93 |

Refit on these data (all classes): intercept -9.326, log10 intensity -1.641, bits 0.494 (rule v1: -9.027, -2.716, 0.281).

![GNPS replicates](figures/rule_check_gnps_replicates.png)

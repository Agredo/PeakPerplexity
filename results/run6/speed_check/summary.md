# Faster scoring: several hidden peaks per pass (`results/run6`)

- Mode **1** = one hidden peak per pass (reference). **iG** = peaks split into G groups by m/z order (every G-th peak), one pass per group. **rG** = G random groups.
- A mode counts as equivalent if no ROC-AUC below drops by more than 0.01 against mode 1.
- 1969 spectra; peaks with m/z ≥ 50; exact bits.

| Mode | Seconds per spectrum | Speed-up | Mean deviation of the bits | Mean shift | 99th percentile | Pearson r | Largest AUC loss | Equivalent |
|---|---|---|---|---|---|---|---|---|
| 1 | 4.21 | 1.0× | 0.00 | +0.00 | 0.00 | 1.000 | – | reference |
| i2 | 0.38 | 11.1× | 1.09 | -0.28 | 5.00 | 0.925 | +0.002 | yes |
| i3 | 0.53 | 8.0× | 0.87 | -0.31 | 4.24 | 0.953 | +0.001 | yes |
| i4 | 0.67 | 6.3× | 0.75 | -0.30 | 3.86 | 0.965 | +0.003 | yes |
| r3 | 0.53 | 8.0× | 0.90 | -0.25 | 4.34 | 0.949 | +0.003 | yes |

| ROC-AUC | 1 | i2 | i3 | i4 | r3 |
|---|---|---|---|---|---|
| GNPS noise, peaks | 0.836 | 0.837 | 0.835 | 0.833 | 0.833 |
| GNPS noise_weak, peaks | 0.858 | 0.865 | 0.865 | 0.864 | 0.866 |
| GNPS noise, spectra (max bits) | 0.735 | 0.838 | 0.831 | 0.821 | 0.830 |
| MassBank noise, peaks | 0.950 | 0.953 | 0.955 | 0.954 | 0.952 |
| MassBank noise_weak, peaks | 0.944 | 0.943 | 0.944 | 0.945 | 0.944 |
| MassBank noise, spectra (max bits) | 0.935 | 0.939 | 0.942 | 0.941 | 0.944 |
| GNPS replicates, bits | 0.794 | 0.795 | 0.803 | 0.802 | 0.799 |
| GNPS replicates, rule v1 | 0.832 | 0.831 | 0.834 | 0.834 | 0.833 |
| MassBank replicates, bits | 0.722 | 0.719 | 0.722 | 0.724 | 0.720 |
| MassBank replicates, rule v1 | 0.829 | 0.828 | 0.829 | 0.830 | 0.828 |

| clean (default) | 1 | i2 | i3 | i4 | r3 |
|---|---|---|---|---|---|
| GNPS replicates: singletons removed | 88.3 % | 88.2 % | 88.2 % | 88.2 % | 88.2 % |
| GNPS replicates: reproducible removed | 41.8 % | 41.4 % | 41.4 % | 41.2 % | 41.5 % |
| GNPS replicates: same decision as mode 1 | 100.0 % | 97.1 % | 97.7 % | 98.0 % | 97.6 % |
| MassBank replicates: singletons removed | 44.6 % | 43.2 % | 42.7 % | 42.9 % | 43.2 % |
| MassBank replicates: reproducible removed | 8.5 % | 8.1 % | 7.9 % | 8.0 % | 8.1 % |
| MassBank replicates: same decision as mode 1 | 100.0 % | 96.6 % | 97.1 % | 97.6 % | 97.1 % |

Fastest equivalent mode: **i2** (11.1× faster).

![Speed and quality](figures/speed_check.png)

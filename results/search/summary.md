# Does cleaning help library search?

Candidates within 0.02 Da of the query's precursor m/z, ranked by cosine similarity (square-root intensities) or entropy similarity (Li et al. 2021), peaks matched within 0.02 Da; identified if the right compound (first block of the InChIKey) ranks first. Only queries whose compound is among the candidates; high-resolution spectra only (QTOF/TOF, Orbitrap/FT).

Peaks removed by clean: MassBank 258,203 of 1,830,217 (14.1 %); GNPS 246,022 of 959,835 (25.6 %).

## MassBank across labs: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.40 % | – | 0 | 0 | 0.860 / 0.209 |
| clean (model) | clean (model) | 6,000 | 88.30 % | -0.10 points (-0.28 to +0.12) | 15 | 21 | 0.861 / 0.208 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.30 % | -0.10 points (-0.29 to +0.08) | 14 | 20 | 0.861 / 0.207 |
| random peaks removed | random peaks removed | 6,000 | 87.92 % | -0.48 points (-0.78 to -0.20) | 29 | 58 | 0.855 / 0.205 |
| clean (model) | raw | 6,000 | 88.23 % | -0.17 points (-0.28 to -0.05) | 1 | 11 | 0.860 / 0.208 |
| raw | clean (model) | 6,000 | 88.40 % | +0.00 points (-0.16 to +0.15) | 13 | 13 | 0.861 / 0.209 |

## MassBank across labs: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 89.35 % | – | 0 | 0 | 0.799 / 0.205 |
| clean (model) | clean (model) | 6,000 | 89.15 % | -0.20 points (-0.47 to +0.07) | 34 | 46 | 0.804 / 0.205 |
| weakest peaks removed | weakest peaks removed | 6,000 | 89.08 % | -0.27 points (-0.53 to +0.01) | 23 | 39 | 0.804 / 0.203 |
| random peaks removed | random peaks removed | 6,000 | 88.87 % | -0.48 points (-0.83 to -0.12) | 45 | 74 | 0.782 / 0.204 |
| clean (model) | raw | 6,000 | 89.08 % | -0.27 points (-0.42 to -0.12) | 5 | 21 | 0.798 / 0.205 |
| raw | clean (model) | 6,000 | 89.43 % | +0.08 points (-0.18 to +0.32) | 33 | 28 | 0.802 / 0.206 |

## GNPS against MassBank: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 84.08 % | – | 0 | 0 | 0.850 / 0.366 |
| clean (model) | clean (model) | 3,210 | 83.99 % | -0.09 points (-0.37 to +0.22) | 13 | 16 | 0.858 / 0.366 |
| weakest peaks removed | weakest peaks removed | 3,210 | 83.89 % | -0.19 points (-0.47 to +0.06) | 7 | 13 | 0.855 / 0.365 |
| random peaks removed | random peaks removed | 3,210 | 83.21 % | -0.87 points (-1.51 to -0.26) | 38 | 66 | 0.849 / 0.361 |
| clean (model) | raw | 3,210 | 84.05 % | -0.03 points (-0.09 to +0.00) | 0 | 1 | 0.857 / 0.368 |
| raw | clean (model) | 3,210 | 83.99 % | -0.09 points (-0.40 to +0.22) | 13 | 16 | 0.851 / 0.365 |

## GNPS against MassBank: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 86.39 % | – | 0 | 0 | 0.681 / 0.304 |
| clean (model) | clean (model) | 3,210 | 86.82 % | +0.44 points (-0.03 to +1.08) | 46 | 32 | 0.723 / 0.322 |
| weakest peaks removed | weakest peaks removed | 3,210 | 86.88 % | +0.50 points (+0.00 to +1.08) | 43 | 27 | 0.715 / 0.317 |
| random peaks removed | random peaks removed | 3,210 | 84.92 % | -1.46 points (-2.12 to -0.75) | 56 | 103 | 0.679 / 0.311 |
| clean (model) | raw | 3,210 | 86.51 % | +0.12 points (-0.22 to +0.47) | 17 | 13 | 0.714 / 0.317 |
| raw | clean (model) | 3,210 | 86.79 % | +0.40 points (-0.09 to +1.00) | 44 | 31 | 0.690 / 0.311 |

## MassBank against GNPS: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 86.70 % | – | 0 | 0 | 0.640 / 0.084 |
| clean (model) | clean (model) | 6,000 | 86.52 % | -0.18 points (-0.39 to +0.02) | 14 | 25 | 0.644 / 0.084 |
| weakest peaks removed | weakest peaks removed | 6,000 | 86.47 % | -0.23 points (-0.42 to -0.04) | 9 | 23 | 0.641 / 0.083 |
| random peaks removed | random peaks removed | 6,000 | 85.93 % | -0.77 points (-1.15 to -0.40) | 38 | 84 | 0.633 / 0.079 |
| clean (model) | raw | 6,000 | 86.58 % | -0.12 points (-0.25 to +0.02) | 4 | 11 | 0.640 / 0.084 |
| raw | clean (model) | 6,000 | 86.67 % | -0.03 points (-0.23 to +0.13) | 14 | 16 | 0.644 / 0.084 |

## MassBank against GNPS: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.52 % | – | 0 | 0 | 0.574 / 0.082 |
| clean (model) | clean (model) | 6,000 | 88.27 % | -0.25 points (-0.55 to +0.03) | 35 | 50 | 0.588 / 0.081 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.20 % | -0.32 points (-0.62 to -0.03) | 29 | 48 | 0.582 / 0.080 |
| random peaks removed | random peaks removed | 6,000 | 87.72 % | -0.80 points (-1.13 to -0.47) | 49 | 97 | 0.559 / 0.075 |
| clean (model) | raw | 6,000 | 88.22 % | -0.30 points (-0.47 to -0.13) | 5 | 23 | 0.576 / 0.080 |
| raw | clean (model) | 6,000 | 88.63 % | +0.12 points (-0.15 to +0.37) | 36 | 29 | 0.587 / 0.083 |

![Change in queries identified against raw spectra, per variant, with 95 % bootstrap intervals](figures/search.png)

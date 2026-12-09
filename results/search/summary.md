# Does cleaning help library search?

- **Search with precursor filter:** candidates within 0.02 Da of the query's precursor m/z, ranked by cosine similarity (square-root intensities), entropy similarity (Li et al. 2021) or binary cosine (every peak counts the same); peaks matched within 0.02 Da.
- **Open search:** every library spectrum is a candidate, spectra binned to 0.02 Da (cosine and binary cosine).
- Identified if the right compound (first block of the InChIKey) ranks first. Only queries whose compound is among the candidates; high-resolution spectra only (QTOF/TOF, Orbitrap/FT).

Peaks removed by clean: MassBank 258,203 of 1,830,217 (14.1 %); GNPS 246,022 of 959,835 (25.6 %).

## MassBank across labs: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.40 % | – | 0 | 0 | 0.860 / 0.209 |
| clean (model) | clean (model) | 6,000 | 88.30 % | -0.10 points (-0.28 to +0.12) | 15 | 21 | 0.861 / 0.208 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.30 % | -0.10 points (-0.29 to +0.08) | 14 | 20 | 0.861 / 0.207 |
| random peaks removed | random peaks removed | 6,000 | 87.80 % | -0.60 points (-0.90 to -0.34) | 25 | 61 | 0.856 / 0.204 |
| clean (model) | raw | 6,000 | 88.23 % | -0.17 points (-0.28 to -0.05) | 1 | 11 | 0.860 / 0.208 |
| raw | clean (model) | 6,000 | 88.40 % | +0.00 points (-0.16 to +0.15) | 13 | 13 | 0.861 / 0.209 |

## MassBank across labs: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 89.35 % | – | 0 | 0 | 0.799 / 0.205 |
| clean (model) | clean (model) | 6,000 | 89.15 % | -0.20 points (-0.47 to +0.07) | 34 | 46 | 0.804 / 0.205 |
| weakest peaks removed | weakest peaks removed | 6,000 | 89.08 % | -0.27 points (-0.53 to +0.01) | 23 | 39 | 0.804 / 0.203 |
| random peaks removed | random peaks removed | 6,000 | 88.67 % | -0.68 points (-0.99 to -0.37) | 33 | 74 | 0.784 / 0.201 |
| clean (model) | raw | 6,000 | 89.08 % | -0.27 points (-0.42 to -0.12) | 5 | 21 | 0.798 / 0.205 |
| raw | clean (model) | 6,000 | 89.43 % | +0.08 points (-0.18 to +0.32) | 33 | 28 | 0.802 / 0.206 |

## MassBank across labs: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.55 % | – | 0 | 0 | 0.626 / 0.195 |
| clean (model) | clean (model) | 6,000 | 88.30 % | -0.25 points (-0.73 to +0.18) | 78 | 93 | 0.660 / 0.208 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.48 % | -0.07 points (-0.49 to +0.38) | 81 | 85 | 0.658 / 0.202 |
| random peaks removed | random peaks removed | 6,000 | 87.58 % | -0.97 points (-1.42 to -0.55) | 69 | 127 | 0.596 / 0.200 |
| clean (model) | raw | 6,000 | 88.18 % | -0.37 points (-0.65 to -0.08) | 26 | 48 | 0.635 / 0.200 |
| raw | clean (model) | 6,000 | 88.53 % | -0.02 points (-0.40 to +0.33) | 62 | 63 | 0.641 / 0.202 |

## GNPS against MassBank: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 84.08 % | – | 0 | 0 | 0.850 / 0.366 |
| clean (model) | clean (model) | 3,210 | 83.99 % | -0.09 points (-0.37 to +0.22) | 13 | 16 | 0.858 / 0.366 |
| weakest peaks removed | weakest peaks removed | 3,210 | 83.89 % | -0.19 points (-0.47 to +0.06) | 7 | 13 | 0.855 / 0.365 |
| random peaks removed | random peaks removed | 3,210 | 83.18 % | -0.90 points (-1.51 to -0.28) | 41 | 70 | 0.849 / 0.365 |
| clean (model) | raw | 3,210 | 84.05 % | -0.03 points (-0.09 to +0.00) | 0 | 1 | 0.857 / 0.368 |
| raw | clean (model) | 3,210 | 83.99 % | -0.09 points (-0.40 to +0.22) | 13 | 16 | 0.851 / 0.365 |

## GNPS against MassBank: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 86.39 % | – | 0 | 0 | 0.681 / 0.304 |
| clean (model) | clean (model) | 3,210 | 86.82 % | +0.44 points (-0.03 to +1.08) | 46 | 32 | 0.723 / 0.322 |
| weakest peaks removed | weakest peaks removed | 3,210 | 86.88 % | +0.50 points (+0.00 to +1.08) | 43 | 27 | 0.715 / 0.317 |
| random peaks removed | random peaks removed | 3,210 | 84.49 % | -1.90 points (-2.62 to -1.09) | 52 | 113 | 0.680 / 0.311 |
| clean (model) | raw | 3,210 | 86.51 % | +0.12 points (-0.22 to +0.47) | 17 | 13 | 0.714 / 0.317 |
| raw | clean (model) | 3,210 | 86.79 % | +0.40 points (-0.09 to +1.00) | 44 | 31 | 0.690 / 0.311 |

## GNPS against MassBank: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 80.37 % | – | 0 | 0 | 0.267 / 0.158 |
| clean (model) | clean (model) | 3,210 | 81.62 % | +1.25 points (+0.40 to +1.99) | 120 | 80 | 0.384 / 0.207 |
| weakest peaks removed | weakest peaks removed | 3,210 | 82.46 % | +2.09 points (+1.12 to +3.04) | 148 | 81 | 0.371 / 0.193 |
| random peaks removed | random peaks removed | 3,210 | 79.72 % | -0.65 points (-1.82 to +0.37) | 159 | 180 | 0.267 / 0.158 |
| clean (model) | raw | 3,210 | 79.97 % | -0.40 points (-0.84 to +0.00) | 19 | 32 | 0.358 / 0.202 |
| raw | clean (model) | 3,210 | 81.84 % | +1.46 points (+0.64 to +2.29) | 122 | 75 | 0.284 / 0.160 |

## MassBank against GNPS: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 86.70 % | – | 0 | 0 | 0.640 / 0.084 |
| clean (model) | clean (model) | 6,000 | 86.52 % | -0.18 points (-0.39 to +0.02) | 14 | 25 | 0.644 / 0.084 |
| weakest peaks removed | weakest peaks removed | 6,000 | 86.47 % | -0.23 points (-0.42 to -0.04) | 9 | 23 | 0.641 / 0.083 |
| random peaks removed | random peaks removed | 6,000 | 85.82 % | -0.88 points (-1.27 to -0.48) | 42 | 95 | 0.633 / 0.080 |
| clean (model) | raw | 6,000 | 86.58 % | -0.12 points (-0.25 to +0.02) | 4 | 11 | 0.640 / 0.084 |
| raw | clean (model) | 6,000 | 86.67 % | -0.03 points (-0.23 to +0.13) | 14 | 16 | 0.644 / 0.084 |

## MassBank against GNPS: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.52 % | – | 0 | 0 | 0.574 / 0.082 |
| clean (model) | clean (model) | 6,000 | 88.27 % | -0.25 points (-0.55 to +0.03) | 35 | 50 | 0.588 / 0.081 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.20 % | -0.32 points (-0.62 to -0.03) | 29 | 48 | 0.582 / 0.080 |
| random peaks removed | random peaks removed | 6,000 | 87.67 % | -0.85 points (-1.22 to -0.52) | 44 | 95 | 0.558 / 0.076 |
| clean (model) | raw | 6,000 | 88.22 % | -0.30 points (-0.47 to -0.13) | 5 | 23 | 0.576 / 0.080 |
| raw | clean (model) | 6,000 | 88.63 % | +0.12 points (-0.15 to +0.37) | 36 | 29 | 0.587 / 0.083 |

## MassBank against GNPS: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 85.23 % | – | 0 | 0 | 0.319 / 0.098 |
| clean (model) | clean (model) | 6,000 | 85.93 % | +0.70 points (+0.22 to +1.23) | 137 | 95 | 0.364 / 0.103 |
| weakest peaks removed | weakest peaks removed | 6,000 | 85.98 % | +0.75 points (+0.23 to +1.25) | 145 | 100 | 0.358 / 0.100 |
| random peaks removed | random peaks removed | 6,000 | 84.70 % | -0.53 points (-0.98 to -0.05) | 105 | 137 | 0.304 / 0.094 |
| clean (model) | raw | 6,000 | 84.78 % | -0.45 points (-0.77 to -0.13) | 28 | 55 | 0.319 / 0.098 |
| raw | clean (model) | 6,000 | 86.17 % | +0.93 points (+0.53 to +1.43) | 125 | 69 | 0.362 / 0.103 |

## MassBank across labs, open search: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 59.37 % | – | 0 | 0 | 0.822 / 0.720 |
| clean (model) | clean (model) | 3,000 | 58.97 % | -0.40 points (-0.77 to -0.07) | 9 | 21 | 0.824 / 0.722 |
| weakest peaks removed | weakest peaks removed | 3,000 | 59.07 % | -0.30 points (-0.63 to +0.00) | 8 | 17 | 0.824 / 0.721 |
| random peaks removed | random peaks removed | 3,000 | 57.87 % | -1.50 points (-2.13 to -0.97) | 20 | 65 | 0.819 / 0.726 |
| clean (model) | raw | 3,000 | 59.10 % | -0.27 points (-0.53 to +0.00) | 5 | 13 | 0.823 / 0.721 |
| raw | clean (model) | 3,000 | 59.30 % | -0.07 points (-0.35 to +0.23) | 8 | 10 | 0.823 / 0.721 |

## MassBank across labs, open search: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 58.37 % | – | 0 | 0 | 0.585 / 0.522 |
| clean (model) | clean (model) | 3,000 | 58.00 % | -0.37 points (-1.27 to +0.50) | 101 | 112 | 0.624 / 0.548 |
| weakest peaks removed | weakest peaks removed | 3,000 | 58.87 % | +0.50 points (-0.43 to +1.43) | 116 | 101 | 0.623 / 0.542 |
| random peaks removed | random peaks removed | 3,000 | 55.27 % | -3.10 points (-4.19 to -2.10) | 73 | 166 | 0.560 / 0.516 |
| clean (model) | raw | 3,000 | 58.00 % | -0.37 points (-1.00 to +0.27) | 48 | 59 | 0.598 / 0.535 |
| raw | clean (model) | 3,000 | 58.27 % | -0.10 points (-1.00 to +0.83) | 87 | 90 | 0.602 / 0.535 |

## GNPS against MassBank, open search: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 53.07 % | – | 0 | 0 | 0.793 / 0.727 |
| clean (model) | clean (model) | 3,000 | 53.17 % | +0.10 points (-0.33 to +0.55) | 28 | 25 | 0.801 / 0.737 |
| weakest peaks removed | weakest peaks removed | 3,000 | 53.30 % | +0.23 points (-0.20 to +0.67) | 26 | 19 | 0.797 / 0.733 |
| random peaks removed | random peaks removed | 3,000 | 51.20 % | -1.87 points (-2.63 to -1.08) | 53 | 109 | 0.796 / 0.740 |
| clean (model) | raw | 3,000 | 52.93 % | -0.13 points (-0.30 to +0.00) | 1 | 5 | 0.799 / 0.733 |
| raw | clean (model) | 3,000 | 53.33 % | +0.27 points (-0.17 to +0.72) | 28 | 20 | 0.794 / 0.729 |

## GNPS against MassBank, open search: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 46.07 % | – | 0 | 0 | 0.270 / 0.277 |
| clean (model) | clean (model) | 3,000 | 50.43 % | +4.37 points (+3.12 to +5.58) | 253 | 122 | 0.379 / 0.367 |
| weakest peaks removed | weakest peaks removed | 3,000 | 51.10 % | +5.03 points (+3.82 to +6.27) | 275 | 124 | 0.368 / 0.352 |
| random peaks removed | random peaks removed | 3,000 | 41.83 % | -4.23 points (-5.50 to -3.00) | 166 | 293 | 0.262 / 0.278 |
| clean (model) | raw | 3,000 | 45.77 % | -0.30 points (-0.70 to +0.15) | 17 | 26 | 0.353 / 0.352 |
| raw | clean (model) | 3,000 | 50.37 % | +4.30 points (+3.10 to +5.43) | 246 | 117 | 0.288 / 0.287 |

## MassBank against GNPS, open search: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 46.50 % | – | 0 | 0 | 0.581 / 0.553 |
| clean (model) | clean (model) | 3,000 | 46.23 % | -0.27 points (-0.68 to +0.10) | 15 | 23 | 0.579 / 0.559 |
| weakest peaks removed | weakest peaks removed | 3,000 | 46.43 % | -0.07 points (-0.40 to +0.23) | 12 | 14 | 0.580 / 0.555 |
| random peaks removed | random peaks removed | 3,000 | 45.03 % | -1.47 points (-2.10 to -0.77) | 32 | 76 | 0.569 / 0.556 |
| clean (model) | raw | 3,000 | 46.30 % | -0.20 points (-0.40 to -0.03) | 1 | 7 | 0.578 / 0.554 |
| raw | clean (model) | 3,000 | 46.50 % | +0.00 points (-0.40 to +0.35) | 16 | 16 | 0.581 / 0.558 |

## MassBank against GNPS, open search: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 40.17 % | – | 0 | 0 | 0.301 / 0.346 |
| clean (model) | clean (model) | 3,000 | 42.07 % | +1.90 points (+0.88 to +2.82) | 153 | 96 | 0.345 / 0.371 |
| weakest peaks removed | weakest peaks removed | 3,000 | 42.27 % | +2.10 points (+1.00 to +3.10) | 167 | 104 | 0.336 / 0.361 |
| random peaks removed | random peaks removed | 3,000 | 38.47 % | -1.70 points (-2.77 to -0.77) | 88 | 139 | 0.287 / 0.340 |
| clean (model) | raw | 3,000 | 39.17 % | -1.00 points (-1.77 to -0.37) | 46 | 76 | 0.301 / 0.353 |
| raw | clean (model) | 3,000 | 42.70 % | +2.53 points (+1.58 to +3.43) | 132 | 56 | 0.341 / 0.365 |

![Change in queries identified against raw spectra, per variant, with 95 % bootstrap intervals](figures/search.png)

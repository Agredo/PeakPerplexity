# Run 14: does clean v2 (no model) help library search?

- **Search with precursor filter:** candidates within 0.02 Da of the query's precursor m/z, ranked by cosine similarity (square-root intensities), entropy similarity (Li et al. 2021) or binary cosine (every peak counts the same); peaks matched within 0.02 Da.
- **Open search:** every library spectrum is a candidate, spectra binned to 0.02 Da (cosine and binary cosine).
- Identified if the right compound (first block of the InChIKey) ranks first. Only queries whose compound is among the candidates; high-resolution spectra only (QTOF/TOF, Orbitrap/FT).

Peaks removed by clean: MassBank 258,203 of 1,830,217 (14.1 %); GNPS 246,022 of 959,835 (25.6 %).
Peaks removed by clean v2 (no model; threshold 0.5 for MassBank, 0.9 for GNPS, strong peaks kept): MassBank 215,102 of 1,830,217 (11.8 %); GNPS 300,474 of 959,835 (31.3 %). Removed by both rules: MassBank 161,866 (v1 only 96,337, v2 only 53,236); GNPS 181,882 (v1 only 64,140, v2 only 118,592).


## MassBank across labs: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.40 % | – | 0 | 0 | 0.860 / 0.209 |
| clean (model) | clean (model) | 6,000 | 88.30 % | -0.10 points (-0.28 to +0.12) | 15 | 21 | 0.861 / 0.208 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.30 % | -0.10 points (-0.29 to +0.08) | 14 | 20 | 0.861 / 0.207 |
| random peaks removed | random peaks removed | 6,000 | 87.80 % | -0.60 points (-0.90 to -0.34) | 25 | 61 | 0.856 / 0.204 |
| clean (model) | raw | 6,000 | 88.23 % | -0.17 points (-0.28 to -0.05) | 1 | 11 | 0.860 / 0.208 |
| raw | clean (model) | 6,000 | 88.40 % | +0.00 points (-0.16 to +0.15) | 13 | 13 | 0.861 / 0.209 |
| clean v2 (no model) | clean v2 (no model) | 6,000 | 88.42 % | +0.02 points (-0.10 to +0.13) | 6 | 5 | 0.862 / 0.208 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 6,000 | 88.33 % | -0.07 points (-0.18 to +0.05) | 4 | 8 | 0.861 / 0.208 |
| random removed, as many as v2 | random removed, as many as v2 | 6,000 | 88.12 % | -0.28 points (-0.52 to -0.03) | 20 | 37 | 0.857 / 0.205 |
| raw | clean v2 (no model) | 6,000 | 88.45 % | +0.05 points (-0.05 to +0.15) | 6 | 3 | 0.861 / 0.208 |

## MassBank across labs: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 89.35 % | – | 0 | 0 | 0.799 / 0.205 |
| clean (model) | clean (model) | 6,000 | 89.15 % | -0.20 points (-0.47 to +0.07) | 34 | 46 | 0.804 / 0.205 |
| weakest peaks removed | weakest peaks removed | 6,000 | 89.08 % | -0.27 points (-0.53 to +0.01) | 23 | 39 | 0.804 / 0.203 |
| random peaks removed | random peaks removed | 6,000 | 88.67 % | -0.68 points (-0.99 to -0.37) | 33 | 74 | 0.784 / 0.201 |
| clean (model) | raw | 6,000 | 89.08 % | -0.27 points (-0.42 to -0.12) | 5 | 21 | 0.798 / 0.205 |
| raw | clean (model) | 6,000 | 89.43 % | +0.08 points (-0.18 to +0.32) | 33 | 28 | 0.802 / 0.206 |
| clean v2 (no model) | clean v2 (no model) | 6,000 | 89.40 % | +0.05 points (-0.18 to +0.28) | 25 | 22 | 0.807 / 0.205 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 6,000 | 89.33 % | -0.02 points (-0.22 to +0.22) | 20 | 21 | 0.805 / 0.205 |
| random removed, as many as v2 | random removed, as many as v2 | 6,000 | 89.07 % | -0.28 points (-0.58 to -0.02) | 28 | 45 | 0.793 / 0.205 |
| raw | clean v2 (no model) | 6,000 | 89.45 % | +0.10 points (-0.10 to +0.32) | 23 | 17 | 0.803 / 0.206 |

## MassBank across labs: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.55 % | – | 0 | 0 | 0.626 / 0.195 |
| clean (model) | clean (model) | 6,000 | 88.30 % | -0.25 points (-0.73 to +0.18) | 78 | 93 | 0.660 / 0.208 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.48 % | -0.07 points (-0.49 to +0.38) | 81 | 85 | 0.658 / 0.202 |
| random peaks removed | random peaks removed | 6,000 | 87.58 % | -0.97 points (-1.42 to -0.55) | 69 | 127 | 0.596 / 0.200 |
| clean (model) | raw | 6,000 | 88.18 % | -0.37 points (-0.65 to -0.08) | 26 | 48 | 0.635 / 0.200 |
| raw | clean (model) | 6,000 | 88.53 % | -0.02 points (-0.40 to +0.33) | 62 | 63 | 0.641 / 0.202 |
| clean v2 (no model) | clean v2 (no model) | 6,000 | 88.78 % | +0.23 points (-0.12 to +0.58) | 65 | 51 | 0.655 / 0.200 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 6,000 | 88.82 % | +0.27 points (-0.09 to +0.60) | 64 | 48 | 0.651 / 0.198 |
| random removed, as many as v2 | random removed, as many as v2 | 6,000 | 87.92 % | -0.63 points (-1.02 to -0.26) | 47 | 85 | 0.608 / 0.193 |
| raw | clean v2 (no model) | 6,000 | 88.58 % | +0.03 points (-0.30 to +0.33) | 52 | 50 | 0.641 / 0.200 |

## GNPS against MassBank: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 84.08 % | – | 0 | 0 | 0.850 / 0.366 |
| clean (model) | clean (model) | 3,210 | 83.99 % | -0.09 points (-0.37 to +0.22) | 13 | 16 | 0.858 / 0.366 |
| weakest peaks removed | weakest peaks removed | 3,210 | 83.89 % | -0.19 points (-0.47 to +0.06) | 7 | 13 | 0.855 / 0.365 |
| random peaks removed | random peaks removed | 3,210 | 83.18 % | -0.90 points (-1.51 to -0.28) | 41 | 70 | 0.849 / 0.365 |
| clean (model) | raw | 3,210 | 84.05 % | -0.03 points (-0.09 to +0.00) | 0 | 1 | 0.857 / 0.368 |
| raw | clean (model) | 3,210 | 83.99 % | -0.09 points (-0.40 to +0.22) | 13 | 16 | 0.851 / 0.365 |
| clean v2 (no model) | clean v2 (no model) | 3,210 | 84.17 % | +0.09 points (-0.22 to +0.37) | 15 | 12 | 0.862 / 0.376 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,210 | 84.17 % | +0.09 points (-0.28 to +0.40) | 15 | 12 | 0.860 / 0.372 |
| random removed, as many as v2 | random removed, as many as v2 | 3,210 | 83.27 % | -0.81 points (-1.50 to -0.19) | 43 | 69 | 0.857 / 0.365 |
| raw | clean v2 (no model) | 3,210 | 84.14 % | +0.06 points (-0.22 to +0.34) | 14 | 12 | 0.851 / 0.366 |

## GNPS against MassBank: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 86.39 % | – | 0 | 0 | 0.681 / 0.304 |
| clean (model) | clean (model) | 3,210 | 86.82 % | +0.44 points (-0.03 to +1.08) | 46 | 32 | 0.723 / 0.322 |
| weakest peaks removed | weakest peaks removed | 3,210 | 86.88 % | +0.50 points (+0.00 to +1.08) | 43 | 27 | 0.715 / 0.317 |
| random peaks removed | random peaks removed | 3,210 | 84.49 % | -1.90 points (-2.62 to -1.09) | 52 | 113 | 0.680 / 0.311 |
| clean (model) | raw | 3,210 | 86.51 % | +0.12 points (-0.22 to +0.47) | 17 | 13 | 0.714 / 0.317 |
| raw | clean (model) | 3,210 | 86.79 % | +0.40 points (-0.09 to +1.00) | 44 | 31 | 0.690 / 0.311 |
| clean v2 (no model) | clean v2 (no model) | 3,210 | 87.13 % | +0.75 points (+0.17 to +1.34) | 56 | 32 | 0.727 / 0.321 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,210 | 86.39 % | +0.00 points (-0.59 to +0.69) | 49 | 49 | 0.721 / 0.320 |
| random removed, as many as v2 | random removed, as many as v2 | 3,210 | 85.26 % | -1.12 points (-1.81 to -0.34) | 57 | 93 | 0.686 / 0.312 |
| raw | clean v2 (no model) | 3,210 | 87.17 % | +0.78 points (+0.28 to +1.34) | 51 | 26 | 0.690 / 0.307 |

## GNPS against MassBank: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,210 | 80.37 % | – | 0 | 0 | 0.267 / 0.158 |
| clean (model) | clean (model) | 3,210 | 81.62 % | +1.25 points (+0.40 to +1.99) | 120 | 80 | 0.384 / 0.207 |
| weakest peaks removed | weakest peaks removed | 3,210 | 82.46 % | +2.09 points (+1.12 to +3.04) | 148 | 81 | 0.371 / 0.193 |
| random peaks removed | random peaks removed | 3,210 | 79.72 % | -0.65 points (-1.82 to +0.37) | 159 | 180 | 0.267 / 0.158 |
| clean (model) | raw | 3,210 | 79.97 % | -0.40 points (-0.84 to +0.00) | 19 | 32 | 0.358 / 0.202 |
| raw | clean (model) | 3,210 | 81.84 % | +1.46 points (+0.64 to +2.29) | 122 | 75 | 0.284 / 0.160 |
| clean v2 (no model) | clean v2 (no model) | 3,210 | 83.21 % | +2.83 points (+1.99 to +3.71) | 152 | 61 | 0.426 / 0.231 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,210 | 83.68 % | +3.30 points (+2.38 to +4.19) | 185 | 79 | 0.408 / 0.214 |
| random removed, as many as v2 | random removed, as many as v2 | 3,210 | 79.44 % | -0.93 points (-2.09 to +0.17) | 173 | 203 | 0.283 / 0.163 |
| raw | clean v2 (no model) | 3,210 | 82.71 % | +2.34 points (+1.51 to +3.24) | 133 | 58 | 0.289 / 0.162 |

## MassBank against GNPS: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 86.70 % | – | 0 | 0 | 0.640 / 0.084 |
| clean (model) | clean (model) | 6,000 | 86.52 % | -0.18 points (-0.39 to +0.02) | 14 | 25 | 0.644 / 0.084 |
| weakest peaks removed | weakest peaks removed | 6,000 | 86.47 % | -0.23 points (-0.42 to -0.04) | 9 | 23 | 0.641 / 0.083 |
| random peaks removed | random peaks removed | 6,000 | 85.82 % | -0.88 points (-1.27 to -0.48) | 42 | 95 | 0.633 / 0.080 |
| clean (model) | raw | 6,000 | 86.58 % | -0.12 points (-0.25 to +0.02) | 4 | 11 | 0.640 / 0.084 |
| raw | clean (model) | 6,000 | 86.67 % | -0.03 points (-0.23 to +0.13) | 14 | 16 | 0.644 / 0.084 |
| clean v2 (no model) | clean v2 (no model) | 6,000 | 86.68 % | -0.02 points (-0.21 to +0.18) | 19 | 20 | 0.651 / 0.085 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 6,000 | 86.62 % | -0.08 points (-0.30 to +0.13) | 23 | 28 | 0.648 / 0.084 |
| random removed, as many as v2 | random removed, as many as v2 | 6,000 | 86.03 % | -0.67 points (-1.06 to -0.25) | 57 | 97 | 0.636 / 0.078 |
| raw | clean v2 (no model) | 6,000 | 86.68 % | -0.02 points (-0.18 to +0.15) | 14 | 15 | 0.648 / 0.085 |

## MassBank against GNPS: entropy

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 88.52 % | – | 0 | 0 | 0.574 / 0.082 |
| clean (model) | clean (model) | 6,000 | 88.27 % | -0.25 points (-0.55 to +0.03) | 35 | 50 | 0.588 / 0.081 |
| weakest peaks removed | weakest peaks removed | 6,000 | 88.20 % | -0.32 points (-0.62 to -0.03) | 29 | 48 | 0.582 / 0.080 |
| random peaks removed | random peaks removed | 6,000 | 87.67 % | -0.85 points (-1.22 to -0.52) | 44 | 95 | 0.558 / 0.076 |
| clean (model) | raw | 6,000 | 88.22 % | -0.30 points (-0.47 to -0.13) | 5 | 23 | 0.576 / 0.080 |
| raw | clean (model) | 6,000 | 88.63 % | +0.12 points (-0.15 to +0.37) | 36 | 29 | 0.587 / 0.083 |
| clean v2 (no model) | clean v2 (no model) | 6,000 | 88.63 % | +0.12 points (-0.15 to +0.39) | 40 | 33 | 0.592 / 0.082 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 6,000 | 88.60 % | +0.08 points (-0.20 to +0.35) | 39 | 34 | 0.588 / 0.081 |
| random removed, as many as v2 | random removed, as many as v2 | 6,000 | 87.75 % | -0.77 points (-1.15 to -0.40) | 52 | 98 | 0.567 / 0.077 |
| raw | clean v2 (no model) | 6,000 | 88.67 % | +0.15 points (-0.12 to +0.42) | 35 | 26 | 0.588 / 0.084 |

## MassBank against GNPS: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 6,000 | 85.23 % | – | 0 | 0 | 0.319 / 0.098 |
| clean (model) | clean (model) | 6,000 | 85.93 % | +0.70 points (+0.22 to +1.23) | 137 | 95 | 0.364 / 0.103 |
| weakest peaks removed | weakest peaks removed | 6,000 | 85.98 % | +0.75 points (+0.23 to +1.25) | 145 | 100 | 0.358 / 0.100 |
| random peaks removed | random peaks removed | 6,000 | 84.70 % | -0.53 points (-0.98 to -0.05) | 105 | 137 | 0.304 / 0.094 |
| clean (model) | raw | 6,000 | 84.78 % | -0.45 points (-0.77 to -0.13) | 28 | 55 | 0.319 / 0.098 |
| raw | clean (model) | 6,000 | 86.17 % | +0.93 points (+0.53 to +1.43) | 125 | 69 | 0.362 / 0.103 |
| clean v2 (no model) | clean v2 (no model) | 6,000 | 86.95 % | +1.72 points (+1.17 to +2.23) | 173 | 70 | 0.381 / 0.107 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 6,000 | 86.82 % | +1.58 points (+1.03 to +2.11) | 172 | 77 | 0.371 / 0.102 |
| random removed, as many as v2 | random removed, as many as v2 | 6,000 | 85.42 % | +0.18 points (-0.36 to +0.70) | 128 | 117 | 0.316 / 0.096 |
| raw | clean v2 (no model) | 6,000 | 86.65 % | +1.42 points (+0.93 to +1.88) | 143 | 58 | 0.372 / 0.105 |

## MassBank across labs, open search: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 59.37 % | – | 0 | 0 | 0.822 / 0.720 |
| clean (model) | clean (model) | 3,000 | 58.97 % | -0.40 points (-0.77 to -0.07) | 9 | 21 | 0.824 / 0.722 |
| weakest peaks removed | weakest peaks removed | 3,000 | 59.07 % | -0.30 points (-0.63 to +0.00) | 8 | 17 | 0.824 / 0.721 |
| random peaks removed | random peaks removed | 3,000 | 57.87 % | -1.50 points (-2.13 to -0.97) | 20 | 65 | 0.819 / 0.726 |
| clean (model) | raw | 3,000 | 59.10 % | -0.27 points (-0.53 to +0.00) | 5 | 13 | 0.823 / 0.721 |
| raw | clean (model) | 3,000 | 59.30 % | -0.07 points (-0.35 to +0.23) | 8 | 10 | 0.823 / 0.721 |
| clean v2 (no model) | clean v2 (no model) | 3,000 | 59.30 % | -0.07 points (-0.27 to +0.17) | 5 | 7 | 0.825 / 0.723 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,000 | 59.37 % | +0.00 points (-0.23 to +0.27) | 7 | 7 | 0.825 / 0.722 |
| random removed, as many as v2 | random removed, as many as v2 | 3,000 | 58.10 % | -1.27 points (-1.80 to -0.73) | 14 | 52 | 0.820 / 0.724 |
| raw | clean v2 (no model) | 3,000 | 59.37 % | +0.00 points (-0.20 to +0.23) | 5 | 5 | 0.824 / 0.721 |

## MassBank across labs, open search: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 58.37 % | – | 0 | 0 | 0.585 / 0.522 |
| clean (model) | clean (model) | 3,000 | 58.00 % | -0.37 points (-1.27 to +0.50) | 101 | 112 | 0.624 / 0.548 |
| weakest peaks removed | weakest peaks removed | 3,000 | 58.87 % | +0.50 points (-0.43 to +1.43) | 116 | 101 | 0.623 / 0.542 |
| random peaks removed | random peaks removed | 3,000 | 55.27 % | -3.10 points (-4.19 to -2.10) | 73 | 166 | 0.560 / 0.516 |
| clean (model) | raw | 3,000 | 58.00 % | -0.37 points (-1.00 to +0.27) | 48 | 59 | 0.598 / 0.535 |
| raw | clean (model) | 3,000 | 58.27 % | -0.10 points (-1.00 to +0.83) | 87 | 90 | 0.602 / 0.535 |
| clean v2 (no model) | clean v2 (no model) | 3,000 | 59.80 % | +1.43 points (+0.67 to +2.22) | 92 | 49 | 0.617 / 0.539 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,000 | 59.60 % | +1.23 points (+0.47 to +2.03) | 90 | 53 | 0.609 / 0.538 |
| random removed, as many as v2 | random removed, as many as v2 | 3,000 | 57.03 % | -1.33 points (-2.15 to -0.48) | 56 | 96 | 0.571 / 0.516 |
| raw | clean v2 (no model) | 3,000 | 58.93 % | +0.57 points (-0.18 to +1.25) | 70 | 53 | 0.600 / 0.528 |

## GNPS against MassBank, open search: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 53.07 % | – | 0 | 0 | 0.793 / 0.727 |
| clean (model) | clean (model) | 3,000 | 53.17 % | +0.10 points (-0.33 to +0.55) | 28 | 25 | 0.801 / 0.737 |
| weakest peaks removed | weakest peaks removed | 3,000 | 53.30 % | +0.23 points (-0.20 to +0.67) | 26 | 19 | 0.797 / 0.733 |
| random peaks removed | random peaks removed | 3,000 | 51.20 % | -1.87 points (-2.63 to -1.08) | 53 | 109 | 0.796 / 0.740 |
| clean (model) | raw | 3,000 | 52.93 % | -0.13 points (-0.30 to +0.00) | 1 | 5 | 0.799 / 0.733 |
| raw | clean (model) | 3,000 | 53.33 % | +0.27 points (-0.17 to +0.72) | 28 | 20 | 0.794 / 0.729 |
| clean v2 (no model) | clean v2 (no model) | 3,000 | 53.50 % | +0.43 points (+0.03 to +0.87) | 27 | 14 | 0.805 / 0.740 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,000 | 53.23 % | +0.17 points (-0.23 to +0.57) | 20 | 15 | 0.804 / 0.739 |
| random removed, as many as v2 | random removed, as many as v2 | 3,000 | 51.00 % | -2.07 points (-2.85 to -1.13) | 61 | 123 | 0.803 / 0.750 |
| raw | clean v2 (no model) | 3,000 | 53.47 % | +0.40 points (+0.00 to +0.83) | 26 | 14 | 0.796 / 0.728 |

## GNPS against MassBank, open search: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 46.07 % | – | 0 | 0 | 0.270 / 0.277 |
| clean (model) | clean (model) | 3,000 | 50.43 % | +4.37 points (+3.12 to +5.58) | 253 | 122 | 0.379 / 0.367 |
| weakest peaks removed | weakest peaks removed | 3,000 | 51.10 % | +5.03 points (+3.82 to +6.27) | 275 | 124 | 0.368 / 0.352 |
| random peaks removed | random peaks removed | 3,000 | 41.83 % | -4.23 points (-5.50 to -3.00) | 166 | 293 | 0.262 / 0.278 |
| clean (model) | raw | 3,000 | 45.77 % | -0.30 points (-0.70 to +0.15) | 17 | 26 | 0.353 / 0.352 |
| raw | clean (model) | 3,000 | 50.37 % | +4.30 points (+3.10 to +5.43) | 246 | 117 | 0.288 / 0.287 |
| clean v2 (no model) | clean v2 (no model) | 3,000 | 52.23 % | +6.17 points (+4.95 to +7.30) | 259 | 74 | 0.416 / 0.395 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,000 | 52.83 % | +6.77 points (+5.53 to +7.93) | 293 | 90 | 0.399 / 0.373 |
| random removed, as many as v2 | random removed, as many as v2 | 3,000 | 42.90 % | -3.17 points (-4.57 to -1.70) | 211 | 306 | 0.272 / 0.290 |
| raw | clean v2 (no model) | 3,000 | 52.13 % | +6.07 points (+4.83 to +7.20) | 255 | 73 | 0.294 / 0.285 |

## MassBank against GNPS, open search: cosine

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 46.50 % | – | 0 | 0 | 0.581 / 0.553 |
| clean (model) | clean (model) | 3,000 | 46.23 % | -0.27 points (-0.68 to +0.10) | 15 | 23 | 0.579 / 0.559 |
| weakest peaks removed | weakest peaks removed | 3,000 | 46.43 % | -0.07 points (-0.40 to +0.23) | 12 | 14 | 0.580 / 0.555 |
| random peaks removed | random peaks removed | 3,000 | 45.03 % | -1.47 points (-2.10 to -0.77) | 32 | 76 | 0.569 / 0.556 |
| clean (model) | raw | 3,000 | 46.30 % | -0.20 points (-0.40 to -0.03) | 1 | 7 | 0.578 / 0.554 |
| raw | clean (model) | 3,000 | 46.50 % | +0.00 points (-0.40 to +0.35) | 16 | 16 | 0.581 / 0.558 |
| clean v2 (no model) | clean v2 (no model) | 3,000 | 46.63 % | +0.13 points (-0.28 to +0.53) | 23 | 19 | 0.585 / 0.558 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,000 | 46.57 % | +0.07 points (-0.32 to +0.45) | 21 | 19 | 0.584 / 0.556 |
| random removed, as many as v2 | random removed, as many as v2 | 3,000 | 45.17 % | -1.33 points (-1.90 to -0.73) | 28 | 68 | 0.575 / 0.558 |
| raw | clean v2 (no model) | 3,000 | 46.70 % | +0.20 points (-0.22 to +0.60) | 22 | 16 | 0.585 / 0.557 |

## MassBank against GNPS, open search: binary

| Query | Library | Queries | Right compound first | Change vs. raw (95 % CI) | Fixed | Broken | Median score, right / best wrong |
|---|---|---|---|---|---|---|---|
| raw | raw | 3,000 | 40.17 % | – | 0 | 0 | 0.301 / 0.346 |
| clean (model) | clean (model) | 3,000 | 42.07 % | +1.90 points (+0.88 to +2.82) | 153 | 96 | 0.345 / 0.371 |
| weakest peaks removed | weakest peaks removed | 3,000 | 42.27 % | +2.10 points (+1.00 to +3.10) | 167 | 104 | 0.336 / 0.361 |
| random peaks removed | random peaks removed | 3,000 | 38.47 % | -1.70 points (-2.77 to -0.77) | 88 | 139 | 0.287 / 0.340 |
| clean (model) | raw | 3,000 | 39.17 % | -1.00 points (-1.77 to -0.37) | 46 | 76 | 0.301 / 0.353 |
| raw | clean (model) | 3,000 | 42.70 % | +2.53 points (+1.58 to +3.43) | 132 | 56 | 0.341 / 0.365 |
| clean v2 (no model) | clean v2 (no model) | 3,000 | 43.23 % | +3.07 points (+2.20 to +4.03) | 168 | 76 | 0.358 / 0.376 |
| weakest removed, as many as v2 | weakest removed, as many as v2 | 3,000 | 43.53 % | +3.37 points (+2.40 to +4.33) | 183 | 82 | 0.353 / 0.367 |
| random removed, as many as v2 | random removed, as many as v2 | 3,000 | 38.57 % | -1.60 points (-2.57 to -0.75) | 78 | 126 | 0.296 / 0.343 |
| raw | clean v2 (no model) | 3,000 | 43.43 % | +3.27 points (+2.37 to +4.25) | 159 | 61 | 0.351 / 0.369 |

## Does the rule pick better peaks than removing as many of the weakest?

Difference in queries identified on the same queries (percentage points, 95 % bootstrap interval); *a* / *b*: queries identified only with the first / only with the second variant.

| Experiment | Measure | Comparison | Difference | a / b |
|---|---|---|---|---|
| MassBank across labs | cosine | v1 vs. weakest (as many as v1) | +0.00 (-0.11 to +0.10) | 5 / 5 |
| MassBank across labs | cosine | v1 library only vs. weakest (as many as v1) | +0.10 (-0.03 to +0.23) | 10 / 4 |
| MassBank across labs | cosine | **v2 vs. weakest (as many as v2)** | +0.08 (+0.01 to +0.18) | 6 / 1 |
| MassBank across labs | cosine | v2 library only vs. weakest (as many as v2) | +0.12 (+0.03 to +0.23) | 8 / 1 |
| MassBank across labs | cosine | v2 vs. v1 | +0.12 (-0.05 to +0.27) | 18 / 11 |
| MassBank across labs | entropy | v1 vs. weakest (as many as v1) | +0.07 (-0.13 to +0.27) | 18 / 14 |
| MassBank across labs | entropy | v1 library only vs. weakest (as many as v1) | +0.35 (+0.12 to +0.57) | 33 / 12 |
| MassBank across labs | entropy | **v2 vs. weakest (as many as v2)** | +0.07 (-0.05 to +0.20) | 11 / 7 |
| MassBank across labs | entropy | v2 library only vs. weakest (as many as v2) | +0.12 (-0.05 to +0.27) | 17 / 10 |
| MassBank across labs | entropy | v2 vs. v1 | +0.25 (+0.02 to +0.51) | 39 / 24 |
| MassBank across labs | binary | v1 vs. weakest (as many as v1) | -0.18 (-0.42 to +0.05) | 22 / 33 |
| MassBank across labs | binary | v1 library only vs. weakest (as many as v1) | +0.05 (-0.25 to +0.39) | 51 / 48 |
| MassBank across labs | binary | **v2 vs. weakest (as many as v2)** | -0.03 (-0.23 to +0.17) | 19 / 21 |
| MassBank across labs | binary | v2 library only vs. weakest (as many as v2) | -0.23 (-0.47 to +0.03) | 20 / 34 |
| MassBank across labs | binary | v2 vs. v1 | +0.48 (+0.07 to +0.84) | 84 / 55 |
| GNPS against MassBank | cosine | v1 vs. weakest (as many as v1) | +0.09 (-0.22 to +0.37) | 12 / 9 |
| GNPS against MassBank | cosine | v1 library only vs. weakest (as many as v1) | +0.09 (-0.19 to +0.34) | 11 / 8 |
| GNPS against MassBank | cosine | **v2 vs. weakest (as many as v2)** | +0.00 (-0.27 to +0.25) | 9 / 9 |
| GNPS against MassBank | cosine | v2 library only vs. weakest (as many as v2) | -0.03 (-0.28 to +0.22) | 8 / 9 |
| GNPS against MassBank | cosine | v2 vs. v1 | +0.19 (-0.16 to +0.53) | 18 / 12 |
| GNPS against MassBank | entropy | v1 vs. weakest (as many as v1) | -0.06 (-0.40 to +0.31) | 17 / 19 |
| GNPS against MassBank | entropy | v1 library only vs. weakest (as many as v1) | -0.09 (-0.47 to +0.25) | 16 / 19 |
| GNPS against MassBank | entropy | **v2 vs. weakest (as many as v2)** | +0.75 (+0.33 to +1.23) | 39 / 15 |
| GNPS against MassBank | entropy | v2 library only vs. weakest (as many as v2) | +0.78 (+0.31 to +1.26) | 41 / 16 |
| GNPS against MassBank | entropy | v2 vs. v1 | +0.31 (-0.19 to +0.83) | 42 / 32 |
| GNPS against MassBank | binary | v1 vs. weakest (as many as v1) | -0.84 (-1.68 to -0.12) | 61 / 88 |
| GNPS against MassBank | binary | v1 library only vs. weakest (as many as v1) | -0.62 (-1.46 to +0.16) | 64 / 84 |
| GNPS against MassBank | binary | **v2 vs. weakest (as many as v2)** | -0.47 (-1.18 to +0.31) | 66 / 81 |
| GNPS against MassBank | binary | v2 library only vs. weakest (as many as v2) | -0.97 (-1.71 to -0.25) | 66 / 97 |
| GNPS against MassBank | binary | v2 vs. v1 | +1.59 (+0.75 to +2.46) | 120 / 69 |
| MassBank against GNPS | cosine | v1 vs. weakest (as many as v1) | +0.05 (-0.11 to +0.20) | 13 / 10 |
| MassBank against GNPS | cosine | v1 library only vs. weakest (as many as v1) | +0.20 (+0.00 to +0.38) | 23 / 11 |
| MassBank against GNPS | cosine | **v2 vs. weakest (as many as v2)** | +0.07 (-0.07 to +0.22) | 12 / 8 |
| MassBank against GNPS | cosine | v2 library only vs. weakest (as many as v2) | +0.07 (-0.10 to +0.23) | 16 / 12 |
| MassBank against GNPS | cosine | v2 vs. v1 | +0.17 (-0.02 to +0.38) | 23 / 13 |
| MassBank against GNPS | entropy | v1 vs. weakest (as many as v1) | +0.07 (-0.15 to +0.33) | 29 / 25 |
| MassBank against GNPS | entropy | v1 library only vs. weakest (as many as v1) | +0.43 (+0.17 to +0.73) | 48 / 22 |
| MassBank against GNPS | entropy | **v2 vs. weakest (as many as v2)** | +0.03 (-0.16 to +0.23) | 21 / 19 |
| MassBank against GNPS | entropy | v2 library only vs. weakest (as many as v2) | +0.07 (-0.14 to +0.30) | 25 / 21 |
| MassBank against GNPS | entropy | v2 vs. v1 | +0.37 (+0.10 to +0.67) | 49 / 27 |
| MassBank against GNPS | binary | v1 vs. weakest (as many as v1) | -0.05 (-0.38 to +0.23) | 45 / 48 |
| MassBank against GNPS | binary | v1 library only vs. weakest (as many as v1) | +0.18 (-0.21 to +0.53) | 72 / 61 |
| MassBank against GNPS | binary | **v2 vs. weakest (as many as v2)** | +0.13 (-0.18 to +0.42) | 51 / 43 |
| MassBank against GNPS | binary | v2 library only vs. weakest (as many as v2) | -0.17 (-0.56 to +0.17) | 57 / 67 |
| MassBank against GNPS | binary | v2 vs. v1 | +1.02 (+0.58 to +1.48) | 132 / 71 |
| MassBank across labs, open search | cosine | v1 vs. weakest (as many as v1) | -0.10 (-0.37 to +0.17) | 6 / 9 |
| MassBank across labs, open search | cosine | v1 library only vs. weakest (as many as v1) | +0.23 (-0.03 to +0.52) | 13 / 6 |
| MassBank across labs, open search | cosine | **v2 vs. weakest (as many as v2)** | -0.07 (-0.23 to +0.08) | 2 / 4 |
| MassBank across labs, open search | cosine | v2 library only vs. weakest (as many as v2) | +0.00 (-0.18 to +0.17) | 4 / 4 |
| MassBank across labs, open search | cosine | v2 vs. v1 | +0.33 (+0.00 to +0.67) | 18 / 8 |
| MassBank across labs, open search | binary | v1 vs. weakest (as many as v1) | -0.87 (-1.45 to -0.30) | 27 / 53 |
| MassBank across labs, open search | binary | v1 library only vs. weakest (as many as v1) | -0.60 (-1.43 to +0.13) | 64 / 82 |
| MassBank across labs, open search | binary | **v2 vs. weakest (as many as v2)** | +0.20 (-0.23 to +0.60) | 23 / 17 |
| MassBank across labs, open search | binary | v2 library only vs. weakest (as many as v2) | -0.67 (-1.20 to -0.10) | 30 / 50 |
| MassBank across labs, open search | binary | v2 vs. v1 | +1.80 (+0.97 to +2.63) | 110 / 56 |
| GNPS against MassBank, open search | cosine | v1 vs. weakest (as many as v1) | -0.13 (-0.53 to +0.28) | 17 / 21 |
| GNPS against MassBank, open search | cosine | v1 library only vs. weakest (as many as v1) | +0.03 (-0.33 to +0.38) | 17 / 16 |
| GNPS against MassBank, open search | cosine | **v2 vs. weakest (as many as v2)** | +0.27 (-0.07 to +0.58) | 16 / 8 |
| GNPS against MassBank, open search | cosine | v2 library only vs. weakest (as many as v2) | +0.23 (-0.10 to +0.53) | 16 / 9 |
| GNPS against MassBank, open search | cosine | v2 vs. v1 | +0.33 (-0.17 to +0.78) | 32 / 22 |
| GNPS against MassBank, open search | binary | v1 vs. weakest (as many as v1) | -0.67 (-1.58 to +0.30) | 89 / 109 |
| GNPS against MassBank, open search | binary | v1 library only vs. weakest (as many as v1) | -0.73 (-1.68 to +0.17) | 92 / 114 |
| GNPS against MassBank, open search | binary | **v2 vs. weakest (as many as v2)** | -0.60 (-1.53 to +0.39) | 99 / 117 |
| GNPS against MassBank, open search | binary | v2 library only vs. weakest (as many as v2) | -0.70 (-1.75 to +0.32) | 100 / 121 |
| GNPS against MassBank, open search | binary | v2 vs. v1 | +1.80 (+0.87 to +2.93) | 152 / 98 |
| MassBank against GNPS, open search | cosine | v1 vs. weakest (as many as v1) | -0.20 (-0.53 to +0.10) | 10 / 16 |
| MassBank against GNPS, open search | cosine | v1 library only vs. weakest (as many as v1) | +0.07 (-0.23 to +0.40) | 14 / 12 |
| MassBank against GNPS, open search | cosine | **v2 vs. weakest (as many as v2)** | +0.07 (-0.17 to +0.30) | 9 / 7 |
| MassBank against GNPS, open search | cosine | v2 library only vs. weakest (as many as v2) | +0.13 (-0.10 to +0.40) | 10 / 6 |
| MassBank against GNPS, open search | cosine | v2 vs. v1 | +0.40 (+0.00 to +0.83) | 26 / 14 |
| MassBank against GNPS, open search | binary | v1 vs. weakest (as many as v1) | -0.20 (-0.87 to +0.52) | 51 / 57 |
| MassBank against GNPS, open search | binary | v1 library only vs. weakest (as many as v1) | +0.43 (-0.37 to +1.40) | 98 / 85 |
| MassBank against GNPS, open search | binary | **v2 vs. weakest (as many as v2)** | -0.30 (-0.90 to +0.37) | 45 / 54 |
| MassBank against GNPS, open search | binary | v2 library only vs. weakest (as many as v2) | -0.10 (-0.82 to +0.72) | 64 / 67 |
| MassBank against GNPS, open search | binary | v2 vs. v1 | +1.17 (+0.30 to +2.12) | 117 / 82 |

![Change in queries identified against raw spectra, per variant, with 95 % bootstrap intervals](figures/search.png)

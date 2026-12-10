# Run 10b: stage 2 on whole libraries

High-resolution positive-mode spectra whose precursor fits the stated formula and adduct (within 0.01 Da + 10 ppm). FLARE percentile: rank of the stated structure among MassSpecGym's candidates with the same formula (at most 128, other skeletons only). Thresholds from the MassSpecGym test fold (run 10a), each flagging 5 % of correct, unseen spectra: FLARE percentile < 0.37, explained intensity < 83.3 %.

Run time: 12 minutes.

## Spectra

| Step | Spectra |
|---|---|
| read | 134,871 |
| high-res positive MS2 with metadata | 70,151 |
| eligible | 61,266 |
| precursor does not fit formula and adduct | 1,156 |
| adduct not supported by FLARE | 1,854 |
| no formula or structure | 5,875 |
| formula among MassSpecGym candidates | 55,935 |

| Library | Eligible | Scored by FLARE | Median candidates | Stated structure ranked first | Flagged by FLARE | Flagged by explained intensity |
|---|---|---|---|---|---|---|
| MassBank | 56,726 | 51,663 | 127 | 49.1 % | 1.4 % | 7.7 % |
| GNPS | 4,540 | 4,038 | 127 | 42.4 % | 4.1 % | 25.8 % |

## Independent evidence: spectra of the same compound from other contributors

Only spectra of the same compound and adduct from other contributors at a similar collision energy (within a factor of 2; normalized energies converted with eV = NCE · m/z / 500) are compared. Agrees: best cosine ≥ 0.7 to at least one of ≥ 2 such spectra. Disagrees: best cosine < 0.3. Disagreeing spectra include wrong annotations and chimeric or contaminated spectra, but also other instruments and energy scales.

| Compounds | Agree | Disagree | Signal | AUC disagree vs. agree | Flagged, agree | Flagged, disagree |
|---|---|---|---|---|---|---|
| all | 19,960 | 847 | FLARE percentile | 0.65 | 0.7 % | 3.3 % |
| all | 19,960 | 847 | explained intensity | 0.68 | 2.8 % | 29.6 % |
| all | 19,960 | 847 | stage 1 (flagged strong peaks) | 0.56 | 20.2 % | 31.5 % |
| all | 19,960 | 847 | intensity at impossible masses (≥ 10 %, no model) | 0.64 | 0.1 % | 17.6 % |
| outside MassSpecGym training fold | 1,926 | 43 | FLARE percentile | 0.64 | 2.4 % | 2.3 % |
| outside MassSpecGym training fold | 1,926 | 43 | explained intensity | 0.56 | 1.6 % | 11.6 % |
| outside MassSpecGym training fold | 1,926 | 43 | stage 1 (flagged strong peaks) | 0.52 | 26.9 % | 30.2 % |
| outside MassSpecGym training fold | 1,926 | 43 | intensity at impossible masses (≥ 10 %, no model) | 0.56 | 0.0 % | 9.3 % |
| in MassSpecGym training fold | 18,034 | 804 | FLARE percentile | 0.67 | 0.5 % | 3.4 % |
| in MassSpecGym training fold | 18,034 | 804 | explained intensity | 0.68 | 3.0 % | 30.6 % |
| in MassSpecGym training fold | 18,034 | 804 | stage 1 (flagged strong peaks) | 0.57 | 19.5 % | 31.6 % |
| in MassSpecGym training fold | 18,034 | 804 | intensity at impossible masses (≥ 10 %, no model) | 0.64 | 0.1 % | 18.0 % |

## Four fields: stage 1 × stage 2

Stage 1: at least one strong peak flagged (runs 7 and 8). Stage 2: FLARE percentile below the threshold. Disagree: share of the spectra with independent evidence that match no other-contributor spectrum.

| Stage 1 | Stage 2 | Spectra | With independent evidence | Of these, disagree |
|---|---|---|---|---|
| plausible | fits | 41,762 | 18,692 | 3.0 % |
| plausible | does not fit | 570 | 144 | 13.2 % |
| implausible | fits | 13,036 | 5,029 | 5.1 % |
| implausible | does not fit | 333 | 72 | 12.5 % |

## Spectra to look at first

Stated structure ranked low by FLARE (at least 10 candidates) and no match among other contributors' spectra of the same compound.

| Library | ID | Name | Contributor | Energy | FLARE percentile | Explained intensity | Intensity at impossible masses | Best cosine, other contributors | Flagged strong peaks |
|---|---|---|---|---|---|---|---|---|---|
| MassBank | `MSBNK-Athens_Univ-AU115804` | Phenylbutazone | MassBank/Athens_Univ | 40ev | 0.05 | 83.5 % | 0.0 % | 0.02 | 0 |
| MassBank | `MSBNK-BAFG-CSL2311108920` | Ciclopirox | MassBank/BAFG | 40 | 0.08 | 62.3 % | 37.7 % | 0.00 | 2 |
| MassBank | `MSBNK-mFam-MC23_000679` | SEROTONIN | MassBank/mFam | 20 | 0.08 | 21.7 % | 49.2 % | 0.08 | 6 |
| MassBank | `MSBNK-mFam-MC20_001818` | N-Butyryl-L-homoserine lactone | MassBank/mFam | 60 | 0.09 | 48.2 % | 51.8 % | 0.00 | 9 |
| MassBank | `MSBNK-Athens_Univ-AU314105` | Simazine | MassBank/Athens_Univ | 50ev | 0.09 | 100.0 % | 0.0 % | 0.00 | 0 |
| MassBank | `MSBNK-Athens_Univ-AU314101` | Simazine | MassBank/Athens_Univ | 40ev | 0.10 | 100.0 % | 0.0 % | 0.00 | 0 |
| MassBank | `MSBNK-LCSB-LU119504` | Dodecylamine | MassBank/LCSB | 60 | 0.12 | 100.0 % | 0.0 % | 0.26 | 0 |
| MassBank | `MSBNK-LCSB-LU119505` | Dodecylamine | MassBank/LCSB | 75 | 0.12 | 100.0 % | 0.0 % | 0.10 | 0 |
| MassBank | `MSBNK-mFam-MC22_000414` | CORTISONE | MassBank/mFam | 30ev | 0.13 | 94.1 % | 0.0 % | 0.07 | 0 |
| MassBank | `MSBNK-mFam-MC20_001906` | Ornithine | MassBank/mFam | 100 | 0.14 | 14.3 % | 66.1 % | 0.00 | 3 |
| MassBank | `MSBNK-mFam-MC20_001590` | L-Arginine | MassBank/mFam | 100 | 0.14 | 18.5 % | 71.8 % | 0.00 | 2 |
| MassBank | `MSBNK-LCSB-LU119506` | Dodecylamine | MassBank/LCSB | 90 | 0.14 | 100.0 % | 0.0 % | 0.03 | 0 |
| MassBank | `MSBNK-mFam-MC20_001814` | N-Butyryl-L-homoserine lactone | MassBank/mFam | 100 | 0.15 | 33.3 % | 44.8 % | 0.00 | 4 |
| MassBank | `MSBNK-Athens_Univ-AU115805` | Phenylbutazone | MassBank/Athens_Univ | 50ev | 0.16 | 87.4 % | 0.0 % | 0.06 | 1 |
| MassBank | `MSBNK-MPI_for_Chemical_Ecology-CE000018` | Tyramine | MassBank/MPI_for_Chemical_Ecology | 70ev | 0.20 | 89.8 % | 9.8 % | 0.00 | 0 |
| MassBank | `MSBNK-MPI_for_Chemical_Ecology-CE000015` | Tyramine | MassBank/MPI_for_Chemical_Ecology | 35ev | 0.20 | 85.8 % | 12.7 % | 0.00 | 0 |
| MassBank | `MSBNK-MPI_for_Chemical_Ecology-CE000016` | Tyramine | MassBank/MPI_for_Chemical_Ecology | 45ev | 0.20 | 90.2 % | 8.7 % | 0.00 | 0 |
| MassBank | `MSBNK-MPI_for_Chemical_Ecology-CE000017` | Tyramine | MassBank/MPI_for_Chemical_Ecology | 55ev | 0.20 | 90.1 % | 8.3 % | 0.00 | 0 |
| MassBank | `MSBNK-HBM4EU-HB002807` | Amiloride | MassBank/HBM4EU | ce75 | 0.20 | 100.0 % | 0.0 % | 0.25 | 0 |
| MassBank | `MSBNK-Eawag-EQ01098709` | Isotretinoine | MassBank/Eawag | 80%(nominal) | 0.22 | 100.0 % | 0.0 % | 0.22 | 0 |
| MassBank | `MSBNK-KWR-KW107501` | Valsartan | MassBank/KWR | 35evit-ms | 0.25 | 100.0 % | 0.0 % | 0.01 | 0 |
| MassBank | `MSBNK-mFam-MC07_000108` | Thiamethoxam | MassBank/mFam | 20-40ev | 0.26 | 100.0 % | 0.0 % | 0.06 | 0 |
| MassBank | `MSBNK-mFam-MC23_000647` | METHYL 4-AMINOBUTYRATE | MassBank/mFam | 20 | 0.29 | 44.2 % | 11.4 % | 0.26 | 2 |
| MassBank | `MSBNK-mFam-MC23_000609` | HIPPURATE | MassBank/mFam | 10 | 0.30 | 46.9 % | 3.7 % | 0.11 | 0 |
| MassBank | `MSBNK-BAFG-CSL2311095885` | Tramadol | MassBank/BAFG | 60 | 0.33 | 98.7 % | 0.0 % | 0.00 | 0 |
| MassBank | `MSBNK-ACES_SU-AS000405` | Nitrofurantoin | MassBank/ACES_SU | ramp20%-70%(nominal) | 0.33 | 90.6 % | 0.6 % | 0.13 | 0 |
| MassBank | `MSBNK-LCSB-LU129802` | 4-Chlorophenylurea | MassBank/LCSB | 30 | 0.35 | 99.1 % | 0.0 % | 0.00 | 0 |
| MassBank | `MSBNK-mFam-MC20_001041` | Citrulline | MassBank/mFam | 100 | 0.35 | 82.6 % | 0.0 % | 0.09 | 2 |

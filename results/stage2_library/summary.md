# Run 10b: stage 2 on whole libraries

High-resolution positive-mode spectra whose precursor fits the stated formula and adduct (within 0.01 Da + 10 ppm). FLARE percentile: rank of the stated structure among MassSpecGym's candidates with the same formula (at most 128, other skeletons only). Thresholds from the MassSpecGym test fold (run 10a), each flagging 5 % of correct, unseen spectra: FLARE percentile < 0.37, explained intensity < 83.3 %.

Run time: 19 minutes.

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

Agrees: best cosine ≥ 0.7 to at least one of ≥ 2 other-contributor spectra of the same compound and adduct. Disagrees: best cosine < 0.3. Disagreeing spectra include wrong annotations and chimeric or contaminated spectra, but also very different collision energies.

| Compounds | Agree | Disagree | Signal | AUC disagree vs. agree | Flagged, agree | Flagged, disagree |
|---|---|---|---|---|---|---|
| all | 23,750 | 2,302 | FLARE percentile | 0.66 | 0.7 % | 3.5 % |
| all | 23,750 | 2,302 | explained intensity | 0.60 | 3.3 % | 23.6 % |
| all | 23,750 | 2,302 | stage 1 (flagged strong peaks) | 0.59 | 18.8 % | 35.9 % |
| outside MassSpecGym training fold | 2,233 | 137 | FLARE percentile | 0.66 | 2.5 % | 13.1 % |
| outside MassSpecGym training fold | 2,233 | 137 | explained intensity | 0.57 | 1.9 % | 8.0 % |
| outside MassSpecGym training fold | 2,233 | 137 | stage 1 (flagged strong peaks) | 0.55 | 26.8 % | 36.5 % |
| in MassSpecGym training fold | 21,517 | 2,165 | FLARE percentile | 0.68 | 0.5 % | 2.9 % |
| in MassSpecGym training fold | 21,517 | 2,165 | explained intensity | 0.61 | 3.4 % | 24.6 % |
| in MassSpecGym training fold | 21,517 | 2,165 | stage 1 (flagged strong peaks) | 0.60 | 18.0 % | 35.8 % |

## Four fields: stage 1 × stage 2

Stage 1: at least one strong peak flagged (runs 7 and 8). Stage 2: FLARE percentile below the threshold. Disagree: share of the spectra with independent evidence that match no other-contributor spectrum.

| Stage 1 | Stage 2 | Spectra | With independent evidence | Of these, disagree |
|---|---|---|---|---|
| plausible | fits | 41,762 | 24,155 | 5.9 % |
| plausible | does not fit | 570 | 215 | 20.9 % |
| implausible | fits | 13,036 | 6,698 | 11.8 % |
| implausible | does not fit | 333 | 114 | 30.7 % |

## Spectra to look at first

Stated structure ranked low by FLARE (at least 10 candidates) and no match among other contributors' spectra of the same compound.

| Library | ID | Name | Contributor | FLARE percentile | Explained intensity | Best cosine, other contributors | Flagged strong peaks |
|---|---|---|---|---|---|---|---|
| MassBank | `MSBNK-mFam-MC02_001092` | Trehalose | MassBank/mFam | 0.00 | 66.7 % | 0.07 | 4 |
| MassBank | `MSBNK-mFam-MC02_001091` | Trehalose | MassBank/mFam | 0.00 | 88.7 % | 0.19 | 4 |
| MassBank | `MSBNK-Athens_Univ-AU115804` | Phenylbutazone | MassBank/Athens_Univ | 0.05 | 83.5 % | 0.02 | 0 |
| MassBank | `MSBNK-mFam-MC20_001858` | N-Octanoyl-L-homoserine lactone | MassBank/mFam | 0.07 | 43.8 % | 0.00 | 5 |
| MassBank | `MSBNK-BAFG-CSL2311108920` | Ciclopirox | MassBank/BAFG | 0.08 | 62.3 % | 0.00 | 2 |
| MassBank | `MSBNK-BAFG-CSL2311109881` | Pindolol | MassBank/BAFG | 0.08 | 100.0 % | 0.01 | 0 |
| MassBank | `MSBNK-mFam-MC23_000679` | SEROTONIN | MassBank/mFam | 0.08 | 21.7 % | 0.08 | 6 |
| MassBank | `MSBNK-mFam-MC21_000508` | Maltose | MassBank/mFam | 0.08 | 51.3 % | 0.03 | 0 |
| MassBank | `MSBNK-mFam-MC20_001818` | N-Butyryl-L-homoserine lactone | MassBank/mFam | 0.09 | 48.2 % | 0.04 | 9 |
| MassBank | `MSBNK-Athens_Univ-AU314105` | Simazine | MassBank/Athens_Univ | 0.09 | 100.0 % | 0.00 | 0 |
| MassBank | `MSBNK-Athens_Univ-AU314101` | Simazine | MassBank/Athens_Univ | 0.10 | 100.0 % | 0.00 | 0 |
| MassBank | `MSBNK-RIKEN-PR304322` | Soyasaponin Bb | MassBank/RIKEN | 0.10 | 98.0 % | 0.08 | 0 |
| MassBank | `MSBNK-LCSB-LU119504` | Dodecylamine | MassBank/LCSB | 0.12 | 100.0 % | 0.28 | 0 |
| MassBank | `MSBNK-LCSB-LU119505` | Dodecylamine | MassBank/LCSB | 0.12 | 100.0 % | 0.11 | 0 |
| GNPS | `CCMSLIB00011428638` | chaetoglobosin A M+H | GNPS/MXX1993 | 0.13 | 100.0 % | 0.00 | 0 |
| MassBank | `MSBNK-mFam-MC22_000414` | CORTISONE | MassBank/mFam | 0.13 | 94.1 % | 0.06 | 0 |
| MassBank | `MSBNK-mFam-MC20_001906` | Ornithine | MassBank/mFam | 0.14 | 14.3 % | 0.00 | 3 |
| MassBank | `MSBNK-mFam-MC20_001590` | L-Arginine | MassBank/mFam | 0.14 | 18.5 % | 0.00 | 2 |
| MassBank | `MSBNK-LCSB-LU119506` | Dodecylamine | MassBank/LCSB | 0.14 | 100.0 % | 0.04 | 0 |
| MassBank | `MSBNK-BAFG-CSL2311095781` | Baclofen | MassBank/BAFG | 0.14 | 100.0 % | 0.00 | 1 |
| MassBank | `MSBNK-Eawag-EQ358508` | Letrozole | MassBank/Eawag | 0.14 | 98.7 % | 0.26 | 0 |
| MassBank | `MSBNK-mFam-MC20_001841` | N-Hexanoyl-L-homoserine lactone | MassBank/mFam | 0.15 | 40.3 % | 0.00 | 7 |
| GNPS | `CCMSLIB00006709940` | Octinoxate M+H | GNPS/awcooper | 0.15 | 95.6 % | 0.07 | 0 |
| MassBank | `MSBNK-mFam-MC20_001814` | N-Butyryl-L-homoserine lactone | MassBank/mFam | 0.15 | 33.3 % | 0.00 | 4 |
| MassBank | `MSBNK-RIKEN-PR100127` | D-(+)-Trehalose | MassBank/RIKEN | 0.15 | 25.9 % | 0.00 | 1 |
| MassBank | `MSBNK-Athens_Univ-AU115805` | Phenylbutazone | MassBank/Athens_Univ | 0.16 | 87.4 % | 0.06 | 1 |
| MassBank | `MSBNK-RIKEN-PR304311` | Soyasaponin Bb | MassBank/RIKEN | 0.16 | 99.0 % | 0.08 | 0 |
| MassBank | `MSBNK-BAFG-CSL2311094116` | Doxorubicin | MassBank/BAFG | 0.18 | 100.0 % | 0.06 | 1 |
| MassBank | `MSBNK-BGC_Munich-RP014901` | Trehalose | MassBank/BGC_Munich | 0.18 | 85.0 % | 0.19 | 3 |
| MassBank | `MSBNK-BAFG-CSL2311094121` | Doxorubicin | MassBank/BAFG | 0.18 | 100.0 % | 0.05 | 1 |

# PeakPerplexity run4

- Scored spectra: 6791; CPU time per spectrum: 4.42 s
- Main score: tolerant bits (± 0.1 Da) over peaks with m/z ≥ 50; blind guessing = 11.97 bits. *Calibrated* = robust z-score against the clean spectra of the same data set and instrument class.

## MassBank: synthetic benchmark (500 clean spectra, each also corrupted)

| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |
|---|---|---|---|---|---|---|
| Clean | 500 | 7.53 | 10.62 | 11.38 | 22 % | 4 % |
| + noise peaks | 500 | 9.10 | 15.50 | 17.84 | 16 % | 3 % |
| + weak noise peaks (0.5-3 %) | 500 | 8.88 | 14.59 | 16.24 | 16 % | 3 % |
| Chimeric (2 molecules) | 500 | 7.85 | 12.39 | 13.27 | 17 % | 4 % |
| Wrong precursor m/z | 500 | 8.00 | 11.03 | 12.03 | 18 % | 4 % |
| Random m/z (extreme) | 500 | 11.08 | 13.62 | 14.68 | 0 % | 0 % |

**MassBank: separation clean vs. corrupted (ROC-AUC)**

| Corruption | Mean | Mean, calibrated | Top-3 | Top-3, calibrated | Max | Max, calibrated | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|---|---|
| + noise peaks | 0.80 | 0.81 | 0.91 | 0.91 | 0.91 | 0.91 | 0.59 | 0.60 |
| + weak noise peaks (0.5-3 %) | 0.76 | 0.77 | 0.88 | 0.88 | 0.88 | 0.87 | 0.55 | 0.60 |
| Chimeric (2 molecules) | 0.56 | 0.57 | 0.72 | 0.72 | 0.70 | 0.70 | 0.71 | 0.74 |
| Wrong precursor m/z | 0.58 | 0.58 | 0.56 | 0.56 | 0.56 | 0.57 | 0.50 | 0.50 |
| Random m/z (extreme) | 0.97 | 0.96 | 0.87 | 0.87 | 0.84 | 0.84 | 0.50 | 0.50 |

**MassBank: peak level, added vs. original peaks (m/z ≥ 50)**

| Corruption | AUC exact bits | AUC tolerant bits | Median AUC within a spectrum (exact) |
|---|---|---|---|
| + noise peaks | 0.95 | 0.93 | 0.98 |
| + weak noise peaks (0.5-3 %) | 0.94 | 0.91 | 0.97 |
| Chimeric (2 molecules) | 0.51 | 0.52 | 0.59 |

*Clean MassBank spectra: median 17 peaks, 8 % with a peak > 1 Da above the precursor.*

**MassBank: clean spectra by instrument class**

| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| QTOF/TOF | 246 | 7.50 | 7.41 |
| Orbitrap/FT | 204 | 7.24 | 7.36 |
| Triple quad | 48 | 8.90 | 8.93 |
| Ion trap | 1 | 8.90 | 8.90 |

**MassBank: most surprising clean spectra after calibration**

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |
|---|---|---|---|---|---|---|---|
| `MassBank_NISTformat:MSBNK-MSSJ-MSJ00204` | Pyraclonil | ESI-QTOF | 315.1119 | 8 | 11.57 | 3.41 | 16.28 |
| `MassBank_NISTformat:MSBNK-MSSJ-MSJ02332` | Silafluofen | LC-ESI-QTOF | 426.2259 | 8 | 11.46 | 3.32 | 13.50 |
| `MassBank_NISTformat:MSBNK-RIKEN_ReSpect-PS044001` | Glycyrrhizin | LC-ESI-QQ | 823.91 | 6 | 12.95 | 3.12 | 13.91 |
| `MassBank_NISTformat:MSBNK-RIKEN-PR304311` | Soyasaponin Bb | LC-ESI-QTOF | 943.5261 | 11 | 10.92 | 2.88 | 13.63 |
| `MassBank_NISTformat:MSBNK-BAFG-CSL231109201` | Benzyl-(1-hexyloxycarbonyl-undecyl)-dimethyl- | LC-ESI-QTOF | 418.368 | 6 | 10.81 | 2.79 | 11.42 |
| `MassBank_NISTformat:MSBNK-Athens_Univ-AU215111` | Acemetacin | LC-ESI-QTOF | 416.0895 | 5 | 10.71 | 2.71 | 12.72 |
| `MassBank_NISTformat:MSBNK-BAFG-CSL23111014221` | Butocarboxim | LC-ESI-QTOF | 213.0668 | 11 | 10.61 | 2.63 | 11.61 |
| `MassBank_NISTformat:MSBNK-BAFG-CSL23111014348` | Rifaximin | LC-ESI-QTOF | 786.3597 | 8 | 10.60 | 2.62 | 14.20 |
| `MassBank_NISTformat:MSBNK-Athens_Univ-AU273802` | Bosentan | LC-ESI-QTOF | 552.1911 | 7 | 10.54 | 2.57 | 12.29 |
| `MassBank_NISTformat:MSBNK-mFam-MC02_000745` | Phloroglucinol | ESI-TOF | 127.0397 | 26 | 10.40 | 2.45 | 17.49 |

## GNPS: synthetic benchmark (250 clean spectra, each also corrupted)

| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |
|---|---|---|---|---|---|---|
| Clean | 250 | 8.93 | 15.28 | 16.32 | 14 % | 0 % |
| + noise peaks | 250 | 9.64 | 17.90 | 19.77 | 11 % | 0 % |
| + weak noise peaks (0.5-3 %) | 250 | 9.51 | 16.99 | 17.90 | 11 % | 0 % |
| Chimeric (2 molecules) | 250 | 9.27 | 16.63 | 17.29 | 10 % | 0 % |
| Wrong precursor m/z | 245 | 9.11 | 14.72 | 15.73 | 12 % | 0 % |
| Random m/z (extreme) | 250 | 10.79 | 13.85 | 14.43 | 0 % | 0 % |

**GNPS: separation clean vs. corrupted (ROC-AUC)**

| Corruption | Mean | Mean, calibrated | Top-3 | Top-3, calibrated | Max | Max, calibrated | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|---|---|
| + noise peaks | 0.63 | 0.63 | 0.73 | 0.73 | 0.75 | 0.75 | 0.54 | 0.58 |
| + weak noise peaks (0.5-3 %) | 0.61 | 0.61 | 0.67 | 0.66 | 0.65 | 0.64 | 0.57 | 0.58 |
| Chimeric (2 molecules) | 0.56 | 0.56 | 0.63 | 0.63 | 0.62 | 0.62 | 0.64 | 0.73 |
| Wrong precursor m/z | 0.53 | 0.53 | 0.45 | 0.45 | 0.44 | 0.44 | 0.50 | 0.50 |
| Random m/z (extreme) | 0.83 | 0.83 | 0.36 | 0.35 | 0.36 | 0.35 | 0.50 | 0.50 |

**GNPS: peak level, added vs. original peaks (m/z ≥ 50)**

| Corruption | AUC exact bits | AUC tolerant bits | Median AUC within a spectrum (exact) |
|---|---|---|---|
| + noise peaks | 0.85 | 0.83 | 0.88 |
| + weak noise peaks (0.5-3 %) | 0.88 | 0.86 | 0.92 |
| Chimeric (2 molecules) | 0.53 | 0.52 | 0.55 |

*Clean GNPS spectra: median 96 peaks, 60 % with a peak > 1 Da above the precursor.*

**GNPS: clean spectra by instrument class**

| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| Orbitrap/FT | 134 | 8.87 | 8.93 |
| QTOF/TOF | 104 | 8.91 | 8.90 |
| Ion trap | 10 | 9.63 | 9.97 |
| Triple quad | 2 | 10.47 | 10.47 |

**GNPS: most surprising clean spectra after calibration**

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |
|---|---|---|---|---|---|---|---|
| `GNPS:CCMSLIB00006112530` | DG(14:0_14:0) M+Na | LC-ESI-qTof | 535.434 | 200 | 12.75 | 2.29 | 20.93 |
| `GNPS:CCMSLIB00005724562` | [(1S,9S,13R,14R)-14-hydroxy-9-(hydroxymethyl) | ESI-Orbitrap | 991.554 | 11 | 11.97 | 2.03 | 18.51 |
| `GNPS:CCMSLIB00004681474` | Carbamoyl-Albicidn M+H | LC-ESI-Orbitrap | 886.271 | 200 | 11.82 | 1.93 | 17.05 |
| `GNPS:CCMSLIB00005883823` | GUANOSINE - 50.0 eV M+H | ESI-Orbitrap | 284.099 | 200 | 11.74 | 1.88 | 19.57 |
| `GNPS:CCMSLIB00005884415` | 5-AMINOIMIDAZOLE-4-CARBOXAMIDE-1-BETA-D-RIBOF | ESI-Orbitrap | 339.07 | 200 | 11.74 | 1.88 | 18.27 |
| `GNPS:CCMSLIB00005884519` | RIBOFLAVIN - 60.0 eV M+H | ESI-Orbitrap | 377.146 | 200 | 11.61 | 1.79 | 18.87 |
| `GNPS:CCMSLIB00000840323` | euphodendroidin M M+Na | LC-ESI-qTof | 793.346 | 116 | 11.83 | 1.74 | 20.54 |
| `GNPS:CCMSLIB00003739959` | Tuni-01 18:1 M+H | LC-ESI-qTof | 873.47 | 200 | 11.82 | 1.74 | 19.22 |
| `GNPS:CCMSLIB00006112529` | N-[3-hydroxy-1-{[3,4,5-trihydroxy-6-(hydroxym | LC-ESI-qTof | 710.594 | 200 | 11.72 | 1.68 | 19.95 |
| `GNPS:CCMSLIB00005725233` | 1-(furan-3-yl)-2-(4,5,6-trihydroxy-1,2,4a,5-t | ESI-Orbitrap | 389.172 | 13 | 11.44 | 1.67 | 21.40 |

## GNPS gold: synthetic benchmark (200 clean spectra, each also corrupted)

| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |
|---|---|---|---|---|---|---|
| Clean | 200 | 9.26 | 14.93 | 15.98 | 12 % | 0 % |
| + noise peaks | 200 | 9.76 | 16.58 | 17.41 | 10 % | 0 % |
| + weak noise peaks (0.5-3 %) | 200 | 9.59 | 16.27 | 16.86 | 10 % | 0 % |
| Chimeric (2 molecules) | 200 | 9.56 | 16.29 | 16.87 | 8 % | 0 % |
| Wrong precursor m/z | 199 | 9.50 | 14.41 | 15.24 | 9 % | 0 % |
| Random m/z (extreme) | 200 | 10.39 | 13.51 | 14.07 | 0 % | 1 % |

**GNPS gold: separation clean vs. corrupted (ROC-AUC)**

| Corruption | Mean | Mean, calibrated | Top-3 | Top-3, calibrated | Max | Max, calibrated | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|---|---|
| + noise peaks | 0.59 | 0.59 | 0.66 | 0.66 | 0.68 | 0.68 | 0.54 | 0.57 |
| + weak noise peaks (0.5-3 %) | 0.54 | 0.54 | 0.63 | 0.63 | 0.63 | 0.63 | 0.59 | 0.57 |
| Chimeric (2 molecules) | 0.55 | 0.55 | 0.65 | 0.65 | 0.63 | 0.63 | 0.67 | 0.73 |
| Wrong precursor m/z | 0.54 | 0.54 | 0.44 | 0.43 | 0.43 | 0.42 | 0.50 | 0.50 |
| Random m/z (extreme) | 0.70 | 0.71 | 0.31 | 0.30 | 0.34 | 0.33 | 0.50 | 0.50 |

**GNPS gold: peak level, added vs. original peaks (m/z ≥ 50)**

| Corruption | AUC exact bits | AUC tolerant bits | Median AUC within a spectrum (exact) |
|---|---|---|---|
| + noise peaks | 0.78 | 0.76 | 0.77 |
| + weak noise peaks (0.5-3 %) | 0.86 | 0.83 | 0.89 |
| Chimeric (2 molecules) | 0.53 | 0.53 | 0.55 |

*Clean GNPS gold spectra: median 109 peaks, 66 % with a peak > 1 Da above the precursor.*

**GNPS gold: clean spectra by instrument class**

| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| Orbitrap/FT | 164 | 9.05 | 9.13 |
| QTOF/TOF | 30 | 10.05 | 10.12 |
| Ion trap | 5 | 10.82 | 10.79 |
| other | 1 | 11.15 | 11.15 |

**GNPS gold: most surprising clean spectra after calibration**

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |
|---|---|---|---|---|---|---|---|
| `GNPS:CCMSLIB00005725496` | 5,7-dihydroxy-4-(1-hydroxypropyl)-6-(3-methyl | ESI-Orbitrap | 427.152 | 7 | 14.29 | 3.78 | 18.92 |
| `GNPS:CCMSLIB00005884440` | S-(5'-ADENOSYL)-L-HOMOCYSTEINE - 50.0 eV M+H | ESI-Orbitrap | 385.129 | 200 | 12.12 | 2.20 | 18.17 |
| `GNPS:CCMSLIB00005724950` | 1-[2-hydroxy-5-(2-methylprop-1-en-1-yl)oxolan | ESI-Orbitrap | 955.606 | 11 | 12.12 | 2.19 | 18.34 |
| `GNPS:CCMSLIB00005884438` | S-(5'-ADENOSYL)-L-HOMOCYSTEINE - 30.0 eV M+H | ESI-Orbitrap | 385.129 | 200 | 12.05 | 2.15 | 17.37 |
| `GNPS:CCMSLIB00013583282` | PYRIDOXAL_PHOSPHATE 2M+H | ESI-Orbitrap | 495.056 | 13 | 11.87 | 2.01 | 14.36 |
| `GNPS:CCMSLIB00013583323` | S_HEXYL_GLUTATHIONE M+K | ESI-Orbitrap | 430.141 | 16 | 11.79 | 1.95 | 14.81 |
| `GNPS:CCMSLIB00005883190` | 3,5-DIIODO-L-TYROSINE - 20.0 eV M+H | ESI-Orbitrap | 433.874 | 200 | 11.72 | 1.90 | 18.88 |
| `GNPS:CCMSLIB00013583269` | ADENOSINE 2_3_CYCLIC PHOSPHATE 2M+Na | ESI-Orbitrap | 725.058 | 14 | 11.58 | 1.80 | 16.88 |
| `GNPS:CCMSLIB00005724882` | (1R,2R,3aS,3bS,8S,9aR,9bR,11aR)-1-[(2R,4E)-2, | ESI-Orbitrap | 539.298 | 11 | 11.41 | 1.67 | 13.72 |
| `GNPS:CCMSLIB00005884526` | CMP - 70.0 eV M+H | ESI-Orbitrap | 324.059 | 151 | 11.29 | 1.59 | 18.29 |

## Real ground truth: MassBank replicate groups

- 268 groups of technical replicates (same compound, adduct, instrument type, collision energy and contributor; since run 4 the replicates must also resemble each other, cosine ≥ 0.7), 1092 spectra; peaks with m/z ≥ 50.
- **Singleton** = peak found in no other replicate (8107 peaks); **real** = found in at least half of the other replicates (24541 peaks). Peaks in between are left out.
- Tolerance: 0.01 Da + 10 ppm (high resolution), 0.3 Da (low resolution).

| Score | ROC-AUC singleton vs. real |
|---|---|
| PeakPerplexity bits (exact, primary) | 0.74 |
| PeakPerplexity bits (tolerant) | 0.70 |
| Intensity alone (weaker = more suspicious) | 0.81 |
| Logistic model: intensity only (5-fold CV by group) | 0.80 |
| Logistic model: intensity + bits (5-fold CV by group) | 0.85 |
| Bits within a single spectrum (median over 496 spectra) | 0.75 |

**At the same intensity** (is the score more than an intensity detector?) – exact bits

| Rel. intensity | Real peaks | Singletons | Bits real | Bits singleton | ROC-AUC (bits) |
|---|---|---|---|---|---|
| 0–0.01 | 5962 | 5574 | 8.71 | 11.22 | 0.70 |
| 0.01–0.05 | 11894 | 2385 | 8.27 | 10.93 | 0.71 |
| 0.05–0.2 | 4781 | 137 | 7.30 | 8.10 | 0.55 |
| 0.2–1 | 1904 | 11 | 6.07 | 8.03 | 0.64 |

| Instrument class | Real peaks | Singletons | ROC-AUC (bits) |
|---|---|---|---|
| Orbitrap/FT | 2081 | 320 | 0.64 |
| QTOF/TOF | 22185 | 7754 | 0.74 |
| Triple quad | 275 | 33 | 0.50 |

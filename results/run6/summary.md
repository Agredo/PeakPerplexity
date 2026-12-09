# PeakPerplexity run6

- Scored spectra: 1969; CPU time per spectrum: 4.21 s
- Main score: tolerant bits (± 0.1 Da) over peaks with m/z ≥ 50; blind guessing = 11.97 bits. *Calibrated* = robust z-score against the clean spectra of the same data set and instrument class.

## MassBank: synthetic benchmark (150 clean spectra, each also corrupted)

| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |
|---|---|---|---|---|---|---|
| Clean | 150 | 7.40 | 10.38 | 11.19 | 24 % | 6 % |
| + noise peaks | 150 | 9.04 | 15.48 | 18.07 | 16 % | 5 % |
| + weak noise peaks (0.5-3 %) | 150 | 8.80 | 14.52 | 16.12 | 17 % | 5 % |
| Chimeric (2 molecules) | 150 | 7.95 | 12.51 | 13.43 | 16 % | 4 % |
| Wrong precursor m/z | 150 | 8.04 | 10.94 | 11.54 | 19 % | 6 % |
| Random m/z (extreme) | 150 | 11.01 | 13.56 | 14.77 | 0 % | 0 % |

**MassBank: separation clean vs. corrupted (ROC-AUC)**

| Corruption | Mean | Mean, calibrated | Top-3 | Top-3, calibrated | Max | Max, calibrated | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|---|---|
| + noise peaks | 0.82 | 0.82 | 0.92 | 0.92 | 0.93 | 0.93 | 0.59 | 0.61 |
| + weak noise peaks (0.5-3 %) | 0.77 | 0.77 | 0.89 | 0.88 | 0.88 | 0.88 | 0.56 | 0.60 |
| Chimeric (2 molecules) | 0.61 | 0.62 | 0.77 | 0.76 | 0.76 | 0.75 | 0.73 | 0.73 |
| Wrong precursor m/z | 0.61 | 0.61 | 0.57 | 0.57 | 0.58 | 0.58 | 0.50 | 0.50 |
| Random m/z (extreme) | 0.98 | 0.97 | 0.88 | 0.88 | 0.86 | 0.86 | 0.50 | 0.50 |

**MassBank: peak level, added vs. original peaks (m/z ≥ 50)**

| Corruption | AUC exact bits | AUC tolerant bits | Median AUC within a spectrum (exact) |
|---|---|---|---|
| + noise peaks | 0.95 | 0.93 | 0.99 |
| + weak noise peaks (0.5-3 %) | 0.94 | 0.92 | 0.99 |
| Chimeric (2 molecules) | 0.52 | 0.52 | 0.64 |

*Clean MassBank spectra: median 16 peaks, 8 % with a peak > 1 Da above the precursor.*

**MassBank: clean spectra by instrument class**

| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| Orbitrap/FT | 72 | 7.34 | 7.28 |
| QTOF/TOF | 63 | 7.19 | 7.23 |
| Triple quad | 13 | 8.65 | 8.87 |
| Ion trap | 1 | 8.90 | 8.90 |

**MassBank: most surprising clean spectra after calibration**

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |
|---|---|---|---|---|---|---|---|
| `MassBank_NISTformat:MSBNK-BAFG-CSL23111014348` | Rifaximin | LC-ESI-QTOF | 786.3597 | 8 | 10.60 | 3.61 | 14.20 |
| `MassBank_NISTformat:MSBNK-Keio_Univ-KO003261` | Kanamycin | LC-ESI-QQ | 485.0 | 14 | 11.00 | 2.73 | 16.09 |
| `MassBank_NISTformat:MSBNK-RIKEN-PR302903` | Kaempferol-3-O-glucoside-6''-p-coumaroyl | LC-ESI-QTOF | 595.1446 | 67 | 9.75 | 2.70 | 17.80 |
| `MassBank_NISTformat:MSBNK-mFam-MC02_000878` | L-Alloisoleucine | ESI-TOF | 132.1026 | 12 | 9.66 | 2.60 | 23.36 |
| `MassBank_NISTformat:MSBNK-mFam-MC20_001692` | L-Serine | LC-ESI-ITFT | 106.0499 | 10 | 10.79 | 2.25 | 15.05 |
| `MassBank_NISTformat:MSBNK-EPA-ENTACT_AGILENT001428` | 1-(2,6-Dichlorophenyl)-2-indolinone | ESI-QTOF | 278.0134 | 10 | 9.20 | 2.12 | 11.55 |
| `MassBank_NISTformat:MSBNK-BAFG-CSL23111016014` | 3-Methyl-4-(methylthio)phenol | LC-ESI-QTOF | 155.0525 | 8 | 9.13 | 2.03 | 9.13 |
| `MassBank_NISTformat:MSBNK-Keio_Univ-KO002475` | Berberine | LC-ESI-QQ | 337.0 | 35 | 9.96 | 1.96 | 12.53 |
| `MassBank_NISTformat:MSBNK-EAWAG-EC123004` | Spumigin L (and isomers) | LC-ESI-QFT | 611.3188 | 9 | 10.34 | 1.96 | 12.13 |
| `MassBank_NISTformat:MSBNK-LCSB-LU072002` | Trilostane | LC-ESI-QFT | 330.2064 | 5 | 10.08 | 1.79 | 13.19 |

## GNPS: synthetic benchmark (60 clean spectra, each also corrupted)

| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |
|---|---|---|---|---|---|---|
| Clean | 60 | 9.11 | 15.99 | 16.50 | 13 % | 0 % |
| + noise peaks | 60 | 9.74 | 18.31 | 19.80 | 10 % | 0 % |
| + weak noise peaks (0.5-3 %) | 60 | 9.58 | 17.33 | 18.40 | 10 % | 0 % |
| Chimeric (2 molecules) | 60 | 9.47 | 17.03 | 17.25 | 9 % | 0 % |
| Wrong precursor m/z | 59 | 9.23 | 15.30 | 16.23 | 11 % | 0 % |
| Random m/z (extreme) | 60 | 10.64 | 13.81 | 14.37 | 0 % | 0 % |

**GNPS: separation clean vs. corrupted (ROC-AUC)**

| Corruption | Mean | Mean, calibrated | Top-3 | Top-3, calibrated | Max | Max, calibrated | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|---|---|
| + noise peaks | 0.62 | 0.64 | 0.72 | 0.73 | 0.74 | 0.74 | 0.55 | 0.59 |
| + weak noise peaks (0.5-3 %) | 0.58 | 0.59 | 0.64 | 0.63 | 0.63 | 0.63 | 0.58 | 0.59 |
| Chimeric (2 molecules) | 0.57 | 0.57 | 0.60 | 0.60 | 0.58 | 0.59 | 0.64 | 0.74 |
| Wrong precursor m/z | 0.52 | 0.52 | 0.44 | 0.43 | 0.45 | 0.43 | 0.49 | 0.49 |
| Random m/z (extreme) | 0.80 | 0.79 | 0.28 | 0.27 | 0.26 | 0.26 | 0.50 | 0.50 |

**GNPS: peak level, added vs. original peaks (m/z ≥ 50)**

| Corruption | AUC exact bits | AUC tolerant bits | Median AUC within a spectrum (exact) |
|---|---|---|---|
| + noise peaks | 0.84 | 0.82 | 0.88 |
| + weak noise peaks (0.5-3 %) | 0.86 | 0.83 | 0.90 |
| Chimeric (2 molecules) | 0.50 | 0.50 | 0.58 |

*Clean GNPS spectra: median 111 peaks, 63 % with a peak > 1 Da above the precursor.*

**GNPS: clean spectra by instrument class**

| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| Orbitrap/FT | 37 | 9.00 | 9.21 |
| QTOF/TOF | 23 | 9.30 | 9.77 |

**GNPS: most surprising clean spectra after calibration**

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |
|---|---|---|---|---|---|---|---|
| `GNPS:CCMSLIB00000072045` | Acyl desferrioxamine C10 M+Na | DI-ESI-LTQ-FT-ICR | 709.49 | 200 | 11.21 | 1.97 | 19.83 |
| `GNPS:CCMSLIB00005725443` | 11'-methyl-3',5'-dioxa-11'-azaspiro[cyclohexa | ESI-Orbitrap | 334.084 | 9 | 11.11 | 1.87 | 13.96 |
| `GNPS:CCMSLIB00006678053` | Ceramide (d18:0/17:0) M+H | LC-ESI-Orbitrap | 554.551 | 200 | 10.82 | 1.59 | 22.34 |
| `GNPS:CCMSLIB00000840538` | euphodendroidin K M+Na | LC-ESI-Orbitrap | 793.347 | 143 | 10.80 | 1.57 | 18.38 |
| `GNPS:CCMSLIB00005884193` | L-CYSTEIC ACID - 40.0 eV M+H | ESI-Orbitrap | 170.012 | 200 | 10.67 | 1.44 | 17.00 |
| `GNPS:CCMSLIB00006678175` | TAG (14:0/16:0/16:1)/ TAG (14:0/14:0/18:1) M+ | LC-ESI-Orbitrap | 794.723 | 193 | 10.59 | 1.36 | 18.47 |
| `GNPS:CCMSLIB00003739959` | Tuni-01 18:1 M+H | LC-ESI-qTof | 873.47 | 200 | 11.82 | 1.00 | 19.22 |
| `GNPS:CCMSLIB00006112529` | N-[3-hydroxy-1-{[3,4,5-trihydroxy-6-(hydroxym | LC-ESI-qTof | 710.594 | 200 | 11.76 | 0.97 | 19.95 |
| `GNPS:CCMSLIB00005884285` | D-MANNOSE 6-PHOSPHATE - 60.0 eV M+H | ESI-Orbitrap | 261.037 | 155 | 10.13 | 0.91 | 15.18 |
| `GNPS:CCMSLIB00005723999` | N_glucuronide_stanozolol2 M+H | LC-ESI-qTof | 505.29 | 200 | 11.20 | 0.70 | 19.15 |

## Real ground truth: MassBank replicates

- 149 groups of technical replicates (same compound, adduct, instrument type, collision energy and contributor; since run 4 the replicates must also resemble each other, cosine ≥ 0.7), 584 spectra; peaks with m/z ≥ 50.
- **Singleton** = peak found in no other replicate (3943 peaks); **real** = found in at least half of the other replicates (13201 peaks). Peaks in between are left out.
- Tolerance: 0.01 Da + 10 ppm (high resolution), 0.3 Da (low resolution).

| Score | ROC-AUC singleton vs. real |
|---|---|
| PeakPerplexity bits (exact, primary) | 0.72 |
| PeakPerplexity bits (tolerant) | 0.69 |
| Intensity alone (weaker = more suspicious) | 0.78 |
| Logistic model: intensity only (5-fold CV by group) | 0.77 |
| Logistic model: intensity + bits (5-fold CV by group) | 0.82 |
| Bits within a single spectrum (median over 232 spectra) | 0.76 |

**At the same intensity** (is the score more than an intensity detector?) – exact bits

| Rel. intensity | Real peaks | Singletons | Bits real | Bits singleton | ROC-AUC (bits) |
|---|---|---|---|---|---|
| 0–0.001 | 0 | 0 | – | – | – |
| 0.001–0.01 | 3396 | 2595 | 8.87 | 11.39 | 0.69 |
| 0.01–0.05 | 6161 | 1295 | 8.50 | 11.27 | 0.69 |
| 0.05–0.2 | 2579 | 45 | 7.26 | 8.34 | 0.59 |
| 0.2–1.01 | 1065 | 8 | 5.81 | 8.27 | 0.63 |

| Instrument class | Real peaks | Singletons | ROC-AUC (bits) |
|---|---|---|---|
| Orbitrap/FT | 2576 | 433 | 0.72 |
| QTOF/TOF | 10397 | 3481 | 0.72 |
| Triple quad | 228 | 29 | 0.44 |

## Real ground truth: GNPS replicates

- 31 groups of technical replicates (same compound (InChIKey from InChI/SMILES), adduct, instrument, principal investigator and precursor m/z; GNPS records no collision energy, so the replicates must resemble each other (cosine ≥ 0.7)), 121 spectra; peaks with m/z ≥ 50.
- **Singleton** = peak found in no other replicate (3729 peaks); **real** = found in at least half of the other replicates (9398 peaks). Peaks in between are left out.
- Tolerance: 0.01 Da + 10 ppm (high resolution), 0.3 Da (low resolution).

| Score | ROC-AUC singleton vs. real |
|---|---|
| PeakPerplexity bits (exact, primary) | 0.79 |
| PeakPerplexity bits (tolerant) | 0.76 |
| Intensity alone (weaker = more suspicious) | 0.78 |
| Logistic model: intensity only (5-fold CV by group) | 0.77 |
| Logistic model: intensity + bits (5-fold CV by group) | 0.83 |
| Bits within a single spectrum (median over 103 spectra) | 0.80 |

**At the same intensity** (is the score more than an intensity detector?) – exact bits

| Rel. intensity | Real peaks | Singletons | Bits real | Bits singleton | ROC-AUC (bits) |
|---|---|---|---|---|---|
| 0–0.001 | 1594 | 1924 | 11.74 | 14.76 | 0.72 |
| 0.001–0.01 | 3552 | 1466 | 9.42 | 13.22 | 0.77 |
| 0.01–0.05 | 2521 | 305 | 8.98 | 10.87 | 0.70 |
| 0.05–0.2 | 1354 | 27 | 8.70 | 10.68 | 0.67 |
| 0.2–1.01 | 377 | 7 | 7.09 | 7.73 | 0.57 |

| Instrument class | Real peaks | Singletons | ROC-AUC (bits) |
|---|---|---|---|
| Orbitrap/FT | 175 | 97 | 0.73 |
| QTOF/TOF | 9223 | 3632 | 0.79 |

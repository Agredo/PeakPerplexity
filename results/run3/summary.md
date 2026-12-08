# PeakPerplexity run3

- Scored spectra: 4750; CPU time per spectrum: 12.63 s
- Main score: tolerant bits (± 0.1 Da) over peaks with m/z ≥ 50; blind guessing = 11.97 bits. *Calibrated* = robust z-score against the clean spectra of the same data set and instrument class.

## MassBank: synthetic benchmark (400 clean spectra, each also corrupted)

| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |
|---|---|---|---|---|---|---|
| Clean | 400 | 7.53 | 10.64 | 11.37 | 22 % | 4 % |
| + noise peaks | 500 | 9.10 | 15.52 | 17.84 | 16 % | 3 % |
| + weak noise peaks (0.5-3 %) | 400 | 8.90 | 14.63 | 16.29 | 16 % | 4 % |
| Chimeric (2 molecules) | 500 | 7.85 | 12.44 | 13.30 | 17 % | 4 % |
| Wrong precursor m/z | 400 | 7.97 | 10.99 | 12.06 | 19 % | 5 % |
| Random m/z (extreme) | 500 | 11.08 | 13.62 | 14.64 | 0 % | 0 % |

**MassBank: separation clean vs. corrupted (ROC-AUC)**

| Corruption | Mean | Mean, calibrated | Top-3 | Top-3, calibrated | Max | Max, calibrated | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|---|---|
| + noise peaks | 0.80 | 0.81 | 0.91 | 0.91 | 0.91 | 0.91 | 0.59 | 0.59 |
| + weak noise peaks (0.5-3 %) | 0.77 | 0.77 | 0.89 | 0.88 | 0.88 | 0.88 | 0.56 | 0.60 |
| Chimeric (2 molecules) | 0.57 | 0.57 | 0.72 | 0.72 | 0.71 | 0.71 | 0.71 | 0.74 |
| Wrong precursor m/z | 0.58 | 0.58 | 0.55 | 0.55 | 0.57 | 0.57 | 0.49 | 0.49 |
| Random m/z (extreme) | 0.97 | 0.96 | 0.87 | 0.87 | 0.84 | 0.84 | 0.50 | 0.50 |

**MassBank: clean spectra by instrument class**

| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| QTOF/TOF | 195 | 7.47 | 7.38 |
| Orbitrap/FT | 164 | 7.30 | 7.42 |
| Triple quad | 39 | 8.77 | 8.91 |
| Ion trap | 1 | 8.90 | 8.90 |

**MassBank: most surprising clean spectra after calibration**

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |
|---|---|---|---|---|---|---|---|
| `MassBank_NISTformat:MSBNK-MSSJ-MSJ02332` | Silafluofen | LC-ESI-QTOF | 426.2259 | 8 | 11.46 | 3.34 | 13.50 |
| `MassBank_NISTformat:MSBNK-RIKEN_ReSpect-PS044001` | Glycyrrhizin | LC-ESI-QQ | 823.91 | 6 | 12.95 | 2.95 | 13.91 |
| `MassBank_NISTformat:MSBNK-RIKEN-PR304311` | Soyasaponin Bb | LC-ESI-QTOF | 943.5261 | 11 | 10.92 | 2.90 | 13.63 |
| `MassBank_NISTformat:MSBNK-BAFG-CSL231109201` | Benzyl-(1-hexyloxycarbonyl-undecyl)-dimethyl- | LC-ESI-QTOF | 418.368 | 6 | 10.81 | 2.81 | 11.42 |
| `MassBank_NISTformat:MSBNK-Athens_Univ-AU215111` | Acemetacin | LC-ESI-QTOF | 416.0895 | 5 | 10.71 | 2.73 | 12.72 |
| `MassBank_NISTformat:MSBNK-BAFG-CSL23111014348` | Rifaximin | LC-ESI-QTOF | 786.3597 | 8 | 10.60 | 2.64 | 14.20 |
| `MassBank_NISTformat:MSBNK-Athens_Univ-AU273802` | Bosentan | LC-ESI-QTOF | 552.1911 | 7 | 10.54 | 2.59 | 12.29 |
| `MassBank_NISTformat:MSBNK-mFam-MC20_001692` | L-Serine | LC-ESI-ITFT | 106.0499 | 10 | 10.79 | 2.55 | 15.05 |
| `MassBank_NISTformat:MSBNK-mFam-MC02_000745` | Phloroglucinol | ESI-TOF | 127.0397 | 26 | 10.40 | 2.47 | 17.49 |
| `MassBank_NISTformat:MSBNK-EPA-ENTACT_AGILENT000202` | SR146131 trifluoroacetate (1:1) | ESI-QTOF | 610.2137 | 7 | 10.37 | 2.45 | 12.91 |

## GNPS: synthetic benchmark (227 clean spectra, each also corrupted)

| Condition | n | Bits/peak | Top-3 bits | Max bits (median) | Top-10 hits | Peaks < m/z 50 |
|---|---|---|---|---|---|---|
| Clean | 227 | 9.23 | 15.97 | 17.00 | 13 % | 0 % |
| + noise peaks | 222 | 9.79 | 18.06 | 19.77 | 11 % | 0 % |
| + weak noise peaks (0.5-3 %) | 227 | 9.69 | 17.22 | 17.94 | 10 % | 0 % |
| Chimeric (2 molecules) | 223 | 9.58 | 17.28 | 17.81 | 8 % | 0 % |
| Wrong precursor m/z | 213 | 9.23 | 15.01 | 15.79 | 12 % | 0 % |
| Random m/z (extreme) | 222 | 10.73 | 14.06 | 14.52 | 0 % | 0 % |

**GNPS: separation clean vs. corrupted (ROC-AUC)**

| Corruption | Mean | Mean, calibrated | Top-3 | Top-3, calibrated | Max | Max, calibrated | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|---|---|
| + noise peaks | 0.59 | 0.59 | 0.67 | 0.67 | 0.69 | 0.70 | 0.55 | 0.53 |
| + weak noise peaks (0.5-3 %) | 0.57 | 0.57 | 0.61 | 0.61 | 0.60 | 0.60 | 0.56 | 0.53 |
| Chimeric (2 molecules) | 0.55 | 0.55 | 0.61 | 0.62 | 0.60 | 0.60 | 0.64 | 0.68 |
| Wrong precursor m/z | 0.49 | 0.50 | 0.43 | 0.43 | 0.42 | 0.42 | 0.49 | 0.48 |
| Random m/z (extreme) | 0.76 | 0.76 | 0.34 | 0.32 | 0.34 | 0.33 | 0.51 | 0.51 |

**GNPS: clean spectra by instrument class**

| Instrument class | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| Orbitrap/FT | 119 | 8.99 | 9.14 |
| QTOF/TOF | 96 | 9.46 | 9.62 |
| Ion trap | 10 | 9.65 | 9.97 |
| Triple quad | 2 | 10.47 | 10.47 |

**GNPS: most surprising clean spectra after calibration**

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Calibrated | Max bits |
|---|---|---|---|---|---|---|---|
| `GNPS:CCMSLIB00005724562` | [(1S,9S,13R,14R)-14-hydroxy-9-(hydroxymethyl) | ESI-Orbitrap | 991.554 | 11 | 11.97 | 1.85 | 18.51 |
| `GNPS:CCMSLIB00004681474` | Carbamoyl-Albicidn M+H | LC-ESI-Orbitrap | 886.271 | 291 | 11.91 | 1.81 | 17.05 |
| `GNPS:CCMSLIB00005884415` | 5-AMINOIMIDAZOLE-4-CARBOXAMIDE-1-BETA-D-RIBOF | ESI-Orbitrap | 339.07 | 232 | 11.83 | 1.75 | 18.27 |
| `GNPS:CCMSLIB00005884519` | RIBOFLAVIN - 60.0 eV M+H | ESI-Orbitrap | 377.146 | 237 | 11.78 | 1.73 | 18.87 |
| `GNPS:CCMSLIB00006112530` | DG(14:0_14:0) M+Na | LC-ESI-qTof | 535.434 | 207 | 12.71 | 1.71 | 21.30 |
| `GNPS:CCMSLIB00005883823` | GUANOSINE - 50.0 eV M+H | ESI-Orbitrap | 284.099 | 217 | 11.74 | 1.70 | 19.57 |
| `GNPS:CCMSLIB00006126960` | Ginkgolide A M+NH4 | LC-ESI-qTof | 426.176 | 6000 | 12.64 | 1.66 | 23.71 |
| `GNPS:CCMSLIB00000072046` | Acyl desferrioxamine C11 M+H | DI-ESI-LTQ-FT-ICR | 701.523 | 500 | 11.56 | 1.58 | 17.20 |
| `GNPS:CCMSLIB00005725233` | 1-(furan-3-yl)-2-(4,5,6-trihydroxy-1,2,4a,5-t | ESI-Orbitrap | 389.172 | 13 | 11.44 | 1.50 | 21.40 |
| `GNPS:CCMSLIB00005884214` | ADENOSINE 2',3'-CYCLIC MONOPHOSPHATE - 70.0 e | ESI-Orbitrap | 330.06 | 242 | 11.35 | 1.44 | 17.40 |

## Real ground truth: MassBank replicate groups

- 183 groups of technical replicates (same compound, adduct, instrument type, collision energy and contributor), 710 spectra; peaks with m/z ≥ 50.
- **Singleton** = peak found in no other replicate (7054 peaks); **real** = found in at least half of the other replicates (14272 peaks). Peaks in between are left out.
- Tolerance: 0.01 Da + 10 ppm (high resolution), 0.3 Da (low resolution).

| Score | ROC-AUC singleton vs. real |
|---|---|
| PeakPerplexity bits (tolerant) | 0.75 |
| PeakPerplexity bits (exact) | 0.80 |
| Intensity alone (weaker = more suspicious) | 0.73 |
| Logistic model: intensity only (5-fold CV by group) | 0.73 |
| Logistic model: intensity + bits (5-fold CV by group) | 0.80 |
| Bits within a single spectrum (median over 314 spectra) | 0.77 |

**At the same intensity** (is the score more than an intensity detector?)

| Rel. intensity | Real peaks | Singletons | Bits real | Bits singleton | ROC-AUC (bits) |
|---|---|---|---|---|---|
| 0–0.01 | 2639 | 3407 | 7.74 | 10.01 | 0.72 |
| 0.01–0.05 | 6318 | 2947 | 7.47 | 10.07 | 0.74 |
| 0.05–0.2 | 3783 | 500 | 6.88 | 9.15 | 0.71 |
| 0.2–1 | 1532 | 200 | 5.94 | 9.07 | 0.79 |

| Instrument class | Real peaks | Singletons | ROC-AUC (bits) |
|---|---|---|---|
| Orbitrap/FT | 1660 | 843 | 0.72 |
| QTOF/TOF | 12422 | 6118 | 0.76 |
| Triple quad | 190 | 93 | 0.49 |

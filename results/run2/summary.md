# PeakPerplexity run2

- Clean MassBank spectra: 500, each also as corrupted copies; 5 DreaMS examples
- Scored spectra in total: 3005; CPU time per spectrum: 2.62 s
- Main score: mean tolerant bits per peak (± 0.1 Da) over peaks with m/z ≥ 50; uniform reference: 14.29 bits (exact bin) / 11.97 bits (± 2 bins)

## Bits per peak by condition

| Condition | n | Bits/peak (tolerant) | Bits/peak (exact) | Median max bits | Top-1 | Top-10 | Share of peaks < m/z 50 | Bits of peaks < m/z 50 |
|---|---|---|---|---|---|---|---|---|
| Clean | 500 | 7.53 | 8.77 | 11.38 | 6 % | 22 % | 4 % | 23.04 |
| DreaMS examples | 5 | 7.98 | 9.16 | 12.92 | 7 % | 21 % | 7 % | 24.21 |
| + noise peaks | 500 | 9.10 | 10.86 | 17.84 | 4 % | 16 % | 3 % | 22.81 |
| + weak noise peaks (0.5-3 %) | 500 | 8.88 | 10.55 | 16.24 | 4 % | 16 % | 3 % | 23.25 |
| Chimeric (2 molecules) | 500 | 7.85 | 9.18 | 13.30 | 4 % | 17 % | 4 % | 24.00 |
| Wrong precursor m/z | 500 | 8.01 | 9.31 | 12.03 | 5 % | 18 % | 4 % | 23.44 |
| Random m/z (extreme) | 500 | 11.08 | 13.74 | 14.64 | 0 % | 0 % | 0 % | 26.46 |

## Separation clean vs. corrupted (ROC-AUC)

1.0 = perfectly separated, 0.5 = chance. Spectral entropy and peak count are the simple baselines.

| Corruption | Bits/peak (tolerant, m/z ≥ 50) | Bits/peak (exact bin) | Bits/peak (incl. m/z < 50) | Max bits | Spectral entropy | Number of peaks |
|---|---|---|---|---|---|---|
| + noise peaks | 0.80 | 0.79 | 0.74 | 0.91 | 0.59 | 0.60 |
| + weak noise peaks (0.5-3 %) | 0.76 | 0.75 | 0.72 | 0.88 | 0.55 | 0.60 |
| Chimeric (2 molecules) | 0.56 | 0.56 | 0.57 | 0.70 | 0.71 | 0.74 |
| Wrong precursor m/z | 0.58 | 0.57 | 0.57 | 0.56 | 0.50 | 0.50 |
| Random m/z (extreme) | 0.97 | 0.97 | 0.91 | 0.84 | 0.50 | 0.50 |

## Peak level: are added peaks more surprising than original ones? (m/z ≥ 50)

| Corruption | Original peaks (bits, mean) | Added peaks (bits, mean) | AUC over all peaks | Median AUC within a spectrum | Spectra with AUC > 0.8 |
|---|---|---|---|---|---|
| + noise peaks | 7.85 (15919) | 13.67 (3592) | 0.92 | 0.96 | 88 % |
| + weak noise peaks (0.5-3 %) | 7.85 (15919) | 12.97 (3599) | 0.91 | 0.94 | 84 % |
| Chimeric (2 molecules) | 7.99 (15919) | 8.15 (12570) | 0.52 | 0.59 | 21 % |

## Clean spectra: where is the model unsure? (all scored peaks)

| m/z range | Peaks | Bits (tolerant) | Bits (exact) | Top-1 | Top-10 |
|---|---|---|---|---|---|
| 0–50 | 312 | 24.06 | 25.92 | 0 % | 0 % |
| 50–100 | 3471 | 7.29 | 8.41 | 9 % | 26 % |
| 100–200 | 7280 | 7.49 | 8.62 | 4 % | 18 % |
| 200–400 | 4569 | 8.49 | 9.95 | 2 % | 8 % |
| 400–1000 | 599 | 9.73 | 11.57 | 2 % | 7 % |

| Rel. intensity | Peaks | Bits (tolerant) |
|---|---|---|
| 0–0.01 | 5184 | 8.53 |
| 0.01–0.05 | 5841 | 7.78 |
| 0.05–0.2 | 3281 | 7.28 |
| 0.2–0.999 | 1612 | 6.78 |

## Clean spectra by instrument type (novelty vs. error)

| Instrument type | Spectra | Bits/peak (mean) | Bits/peak (median) |
|---|---|---|---|
| LC-ESI-QTOF | 217 | 7.47 | 7.43 |
| LC-ESI-QFT | 119 | 7.30 | 7.45 |
| LC-ESI-ITFT | 82 | 7.19 | 7.28 |
| LC-ESI-QQ | 42 | 8.77 | 8.89 |
| ESI-QTOF | 21 | 7.42 | 7.06 |
| ESI-TOF | 6 | 9.14 | 9.12 |

## Most surprising clean library spectra (candidates for a closer look)

| Spectrum | Name | Instrument | Precursor | Peaks | Bits/peak | Max bits | Peak above precursor |
|---|---|---|---|---|---|---|---|
| `MassBank_NISTformat:MSBNK-RIKEN_ReSpect-PS044001` | Glycyrrhizin | LC-ESI-QQ | 823.91 | 6 | 12.95 | 13.91 | yes |
| `MassBank_NISTformat:MSBNK-MSSJ-MSJ00204` | Pyraclonil | ESI-QTOF | 315.1119 | 8 | 11.57 | 16.28 |  |
| `MassBank_NISTformat:MSBNK-Fukuyama_Univ-FU000290` | GalNAcFucGlcNAcGA-II | LC-ESI-QQ | 762.0 | 67 | 11.46 | 15.10 |  |
| `MassBank_NISTformat:MSBNK-MSSJ-MSJ02332` | Silafluofen | LC-ESI-QTOF | 426.2259 | 8 | 11.46 | 13.50 |  |
| `MassBank_NISTformat:MSBNK-RIKEN_ReSpect-PS087202` | Tribuloside | LC-ESI-QQ | 595.47 | 6 | 11.27 | 11.64 |  |
| `MassBank_NISTformat:MSBNK-Keio_Univ-KO003261` | Kanamycin | LC-ESI-QQ | 485.0 | 14 | 11.00 | 16.09 |  |
| `MassBank_NISTformat:MSBNK-RIKEN-PR304311` | Soyasaponin Bb | LC-ESI-QTOF | 943.5261 | 11 | 10.92 | 13.63 |  |
| `MassBank_NISTformat:MSBNK-BAFG-CSL231109201` | Benzyl-(1-hexyloxycarbonyl-undecyl)-dimethyl-ammon | LC-ESI-QTOF | 418.368 | 6 | 10.81 | 11.42 |  |
| `MassBank_NISTformat:MSBNK-mFam-MC20_001692` | L-Serine | LC-ESI-ITFT | 106.0499 | 10 | 10.79 | 15.05 | yes |
| `MassBank_NISTformat:MSBNK-Athens_Univ-AU215111` | Acemetacin | LC-ESI-QTOF | 416.0895 | 5 | 10.71 | 12.72 |  |
| `MassBank_NISTformat:MSBNK-PFOS_research_group-FFF00034` | Coprostanone | LC-APPI-QQ | 369.431 | 242 | 10.69 | 16.13 |  |
| `MassBank_NISTformat:MSBNK-Eawag-EQ00016004` | Linuron | LC-ESI-QFT | 249.0192 | 14 | 10.62 | 16.65 |  |

## Success criterion

- Target: spectrum-level AUC > 0.9 for noisy spectra, clearly above spectral entropy.
- This run: 0.80 (PeakPerplexity) vs. 0.59 (spectral entropy) for added noise peaks; 0.76 vs. 0.55 for weak noise peaks.

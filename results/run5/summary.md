# PeakPerplexity run5

- Scored spectra: 1127; CPU time per spectrum: 3.13 s
- Main score: tolerant bits (± 0.1 Da) over peaks with m/z ≥ 50; blind guessing = 11.97 bits. *Calibrated* = robust z-score against the clean spectra of the same data set and instrument class.

## Real ground truth: MassBank replicates

- 243 groups of technical replicates (same compound, adduct, instrument type, collision energy and contributor; since run 4 the replicates must also resemble each other, cosine ≥ 0.7), 1001 spectra; peaks with m/z ≥ 50.
- **Singleton** = peak found in no other replicate (6849 peaks); **real** = found in at least half of the other replicates (24288 peaks). Peaks in between are left out.
- Tolerance: 0.01 Da + 10 ppm (high resolution), 0.3 Da (low resolution).

| Score | ROC-AUC singleton vs. real |
|---|---|
| PeakPerplexity bits (exact, primary) | 0.73 |
| PeakPerplexity bits (tolerant) | 0.70 |
| Intensity alone (weaker = more suspicious) | 0.79 |
| Logistic model: intensity only (5-fold CV by group) | 0.78 |
| Logistic model: intensity + bits (5-fold CV by group) | 0.83 |
| Bits within a single spectrum (median over 429 spectra) | 0.76 |

**At the same intensity** (is the score more than an intensity detector?) – exact bits

| Rel. intensity | Real peaks | Singletons | Bits real | Bits singleton | ROC-AUC (bits) |
|---|---|---|---|---|---|
| 0–0.001 | 0 | 0 | – | – | – |
| 0.001–0.01 | 6256 | 4596 | 8.87 | 11.44 | 0.70 |
| 0.01–0.05 | 11564 | 2151 | 8.49 | 11.13 | 0.69 |
| 0.05–0.2 | 4761 | 94 | 7.49 | 9.29 | 0.62 |
| 0.2–1.01 | 1707 | 8 | 6.17 | 8.27 | 0.60 |

| Instrument class | Real peaks | Singletons | ROC-AUC (bits) |
|---|---|---|---|
| Orbitrap/FT | 2576 | 433 | 0.72 |
| QTOF/TOF | 21484 | 6387 | 0.73 |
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

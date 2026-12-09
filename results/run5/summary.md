# PeakPerplexity run5

- Scored spectra: 1433; CPU time per spectrum: 5.31 s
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

- 95 groups of technical replicates (same compound (InChIKey from InChI/SMILES), adduct, instrument, principal investigator and precursor m/z; GNPS records no collision energy, so the replicates must resemble each other (cosine ≥ 0.7)), 427 spectra; peaks with m/z ≥ 50.
- **Singleton** = peak found in no other replicate (33604 peaks); **real** = found in at least half of the other replicates (21300 peaks). Peaks in between are left out.
- Tolerance: 0.01 Da + 10 ppm (high resolution), 0.3 Da (low resolution).

| Score | ROC-AUC singleton vs. real |
|---|---|
| PeakPerplexity bits (exact, primary) | 0.90 |
| PeakPerplexity bits (tolerant) | 0.87 |
| Intensity alone (weaker = more suspicious) | 0.81 |
| Logistic model: intensity only (5-fold CV by group) | 0.80 |
| Logistic model: intensity + bits (5-fold CV by group) | 0.92 |
| Bits within a single spectrum (median over 409 spectra) | 0.95 |

**At the same intensity** (is the score more than an intensity detector?) – exact bits

| Rel. intensity | Real peaks | Singletons | Bits real | Bits singleton | ROC-AUC (bits) |
|---|---|---|---|---|---|
| 0–0.001 | 4675 | 21389 | 9.44 | 14.59 | 0.87 |
| 0.001–0.01 | 7235 | 10935 | 8.45 | 13.51 | 0.89 |
| 0.01–0.05 | 4973 | 1248 | 7.97 | 11.89 | 0.83 |
| 0.05–0.2 | 3182 | 25 | 7.17 | 8.82 | 0.65 |
| 0.2–1.01 | 1235 | 7 | 5.66 | 7.73 | 0.71 |

| Instrument class | Real peaks | Singletons | ROC-AUC (bits) |
|---|---|---|---|
| Orbitrap/FT | 10955 | 29823 | 0.96 |
| QTOF/TOF | 10345 | 3781 | 0.79 |

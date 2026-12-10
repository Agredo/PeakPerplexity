# Library check: example_5_spectra.mgf

Written by `peakperplexity check` on 2026-12-10. Every finding below means *look here*, not *wrong*: it says that two pieces of information in a record do not fit together, or that peaks cannot come from the stated precursor. How the checks work: end of this report.

## Summary

| | Spectra | Share of the checked spectra |
|---|---|---|
| Read | 5 | |
| Checked (positive mode, MS2) | 5 | |
| Precursor m/z checkable (compound and adduct readable) | 5 | 100.0 % |
| Strong peaks (≥ 5 %) more than 10 Da above the precursor | 0 | 0.00 % |
| ≥ 10 % of the intensity at masses no fragment of the compound can have (of 5 high-resolution spectra that could be judged) | 0 | 0.00 % |
| Strong peaks flagged by the model (clean v1.1 with --max-noise 0.9) | 2 | 40.0 % |
| On the review list (two agreeing signals, or ten or more flagged peaks) | 0 | 0.00 % |

## Review list (0)

Spectra where the model flags strong peaks as implausible and at least one more signal agrees, or where it flags ten or more. In the runs of this project, such spectra failed the checks without the model far more often than others (run 8).

## How the checks work

- **Precursor m/z:** the m/z expected from the compound (formula, else InChI or SMILES) and the adduct (precursor type, else the last word of the name). Tolerance 0.03 Da + 30 ppm; 0.6 Da for ion traps, triple quadrupoles and precursors given with at most one decimal. The charge follows from the adduct.
- **What would fit instead:** a common adduct, the M+1 isotope, [M]+ for a permanent cation, or a missing isotope label. The M+2/M+4 peak of Cl/Br compounds counts as fitting.
- **What the peaks show:** whether the spectrum has an ion at the stated precursor or at the expected m/z (≥ 1 % relative intensity).
- **Strong peaks far above the precursor:** relative intensity ≥ 5 %, more than 10 Da above the precursor.
- **Intensity at impossible masses:** every element shifts the mass away from a whole number by a fixed amount (H +0.0078, N +0.0031, O −0.0051, Cl −0.031 …). A fragment keeps some of the compound's atoms, so its mass defect lies between the sum of all negative and the sum of all positive shifts, plus the adduct ion or a proton; ± 0.012 for one hydrogen more or less and an isotope, and 20 ppm (at least 0.005) for the measurement. Peaks up to 2.5 Da above the precursor are counted. Only high-resolution spectra with peak m/z to more than two decimals, singly charged.
- **Flagged strong peaks:** peaks of at least 5 % that the PeakPerplexity cleaning rule (intensity + surprisal under the DreaMS model) finds implausible. Only for spectra in the model's domain (positive mode, singly charged, m/z ≤ 1,000, at least 5 peaks).
- Hand-checked results for MassBank and GNPS, and why model-only flags are weaker evidence: https://github.com/Agredo/PeakPerplexity

# Run 10a: does stage 2 find wrong structures and chimeric spectra?

FLARE (INT8) rates how well a structure explains a spectrum. Its scores are only comparable within one spectrum, so the signal is the percentile of the stated structure among MassSpecGym's candidates with the same formula (other skeletons only; stereoisomers of the same skeleton are not counted). Explained intensity needs no model. FLARE was trained on the MassSpecGym training fold; the test fold is at least 10 MCES edits away from every training molecule.

Run time: 15 minutes.

## Wrong structure

Each spectrum keeps its formula, adduct and precursor; the stated structure is either the true one, a random candidate with the same formula, or the candidate most similar to the true one. Detection: AUC of 1 − percentile (and of the raw FLARE score), and the share of wrong structures caught when 5 % of correct ones are flagged.

| Fold | Spectra | Median candidates | True structure ranked first | Median percentile, true | Wrong structure | Median Tanimoto to true | AUC percentile (95 % CI) | Caught at 5 % false alarms | AUC raw score |
|---|---|---|---|---|---|---|---|---|---|
| test | 2,999 | 255 | 22.8 % | 0.96 | random | 0.15 | 0.85 (0.84–0.86) | 37.3 % | 0.77 |
| test | 2,999 | 255 | 22.8 % | 0.96 | most similar | 0.62 | 0.65 (0.64–0.66) | 10.9 % | 0.60 |
| train | 1,487 | 255 | 48.9 % | 1.00 | random | 0.16 | 0.97 (0.96–0.97) | 82.0 % | 0.90 |
| train | 1,487 | 255 | 48.9 % | 1.00 | most similar | 0.59 | 0.77 (0.75–0.78) | 21.3 % | 0.67 |

## Chimeric spectrum

A second compound's peaks mixed in (precursor at most 1 Da away, other formula); its base peak at the given share of the first compound's. Detection: AUC clean vs. chimeric, and the share of chimeric spectra caught when 5 % of clean spectra are flagged.

| Second compound | Pairs | Signal | Median, clean | Median, chimeric | AUC (95 % CI) | Caught at 5 % false alarms |
|---|---|---|---|---|---|---|
| 25 % | 1,966 | explained intensity (10 ppm, fragments ± H) | 99.3 % | 94.1 % | 0.73 (0.72–0.74) | 8.0 % |
| 25 % | 1,966 | explained intensity (10 ppm, fragments ± H, 13C isotope peaks) (best) | 99.8 % | 96.7 % | 0.73 (0.72–0.74) | 10.0 % |
| 25 % | 1,966 | share of FLARE's input peaks with a subformula (MIST, √ intensity) | 98.8 % | 94.1 % | 0.65 (0.64–0.67) | 7.5 % |
| 25 % | 1,966 | FLARE percentile of the true structure | – | – | 0.57 (0.56–0.58) | 8.4 % |
| 50 % | 1,966 | explained intensity (10 ppm, fragments ± H) | 99.3 % | 91.8 % | 0.75 (0.74–0.77) | 15.6 % |
| 50 % | 1,966 | explained intensity (10 ppm, fragments ± H, 13C isotope peaks) (best) | 99.8 % | 95.6 % | 0.74 (0.73–0.76) | 19.4 % |
| 50 % | 1,966 | share of FLARE's input peaks with a subformula (MIST, √ intensity) | 98.8 % | 93.6 % | 0.66 (0.65–0.67) | 9.0 % |
| 50 % | 1,966 | FLARE percentile of the true structure | – | – | 0.58 (0.57–0.59) | 9.0 % |
| 100 % | 1,966 | explained intensity (10 ppm, fragments ± H) | 99.3 % | 89.3 % | 0.77 (0.76–0.78) | 27.4 % |
| 100 % | 1,966 | explained intensity (10 ppm, fragments ± H, 13C isotope peaks) (best) | 99.8 % | 94.4 % | 0.76 (0.74–0.77) | 28.6 % |
| 100 % | 1,966 | share of FLARE's input peaks with a subformula (MIST, √ intensity) | 98.8 % | 93.2 % | 0.67 (0.66–0.69) | 10.8 % |
| 100 % | 1,966 | FLARE percentile of the true structure | – | – | 0.59 (0.58–0.60) | 9.7 % |

**Best setting:** explained intensity (10 ppm, fragments ± H, 13C isotope peaks), chosen on half of the hosts (caught at 5 % false alarms, mean over the three shares: 15.4 %); on the other half: 25 %: AUC 0.74, caught 12.1 %, 50 %: AUC 0.76, caught 23.6 %, 100 %: AUC 0.77, caught 33.1 %.

All settings (whole test sample; AUC and share caught at 5 % false alarms):

| Setting | AUC 25 % | AUC 50 % | AUC 100 % | Caught 25 % | Caught 50 % | Caught 100 % |
|---|---|---|---|---|---|---|
| explained intensity (3 ppm) | 0.70 | 0.72 | 0.74 | 3.0 % | 3.0 % | 2.8 % |
| explained intensity (3 ppm, peaks ≥ 1 %) | 0.70 | 0.73 | 0.75 | 3.1 % | 2.8 % | 2.5 % |
| explained intensity (3 ppm, 13C isotope peaks) | 0.70 | 0.72 | 0.74 | 4.0 % | 3.6 % | 3.9 % |
| explained intensity (3 ppm, 13C isotope peaks, peaks ≥ 1 %) | 0.70 | 0.72 | 0.75 | 3.9 % | 3.7 % | 3.9 % |
| explained intensity (3 ppm, fragments ± H) | 0.70 | 0.72 | 0.74 | 3.2 % | 3.1 % | 2.9 % |
| explained intensity (3 ppm, fragments ± H, peaks ≥ 1 %) | 0.70 | 0.73 | 0.75 | 3.1 % | 2.9 % | 2.7 % |
| explained intensity (3 ppm, fragments ± H, 13C isotope peaks) | 0.69 | 0.72 | 0.73 | 4.0 % | 3.8 % | 3.9 % |
| explained intensity (3 ppm, fragments ± H, 13C isotope peaks, peaks ≥ 1 %) | 0.69 | 0.72 | 0.74 | 3.9 % | 3.7 % | 3.8 % |
| explained intensity (5 ppm) | 0.72 | 0.74 | 0.77 | 4.6 % | 4.4 % | 5.6 % |
| explained intensity (5 ppm, peaks ≥ 1 %) | 0.72 | 0.75 | 0.78 | 4.7 % | 4.6 % | 5.7 % |
| explained intensity (5 ppm, 13C isotope peaks) | 0.71 | 0.73 | 0.75 | 5.4 % | 5.7 % | 8.8 % |
| explained intensity (5 ppm, 13C isotope peaks, peaks ≥ 1 %) | 0.71 | 0.74 | 0.76 | 5.3 % | 5.7 % | 8.9 % |
| explained intensity (5 ppm, fragments ± H) | 0.72 | 0.74 | 0.76 | 4.5 % | 4.3 % | 5.5 % |
| explained intensity (5 ppm, fragments ± H, peaks ≥ 1 %) | 0.72 | 0.75 | 0.77 | 4.7 % | 4.5 % | 5.6 % |
| explained intensity (5 ppm, fragments ± H, 13C isotope peaks) | 0.71 | 0.73 | 0.75 | 5.3 % | 5.6 % | 8.6 % |
| explained intensity (5 ppm, fragments ± H, 13C isotope peaks, peaks ≥ 1 %) | 0.71 | 0.73 | 0.76 | 5.2 % | 5.5 % | 8.8 % |
| explained intensity (10 ppm) | 0.73 | 0.76 | 0.77 | 7.8 % | 15.1 % | 27.2 % |
| explained intensity (10 ppm, peaks ≥ 1 %) | 0.73 | 0.76 | 0.78 | 7.3 % | 14.9 % | 27.3 % |
| explained intensity (10 ppm, 13C isotope peaks) | 0.73 | 0.75 | 0.76 | 9.8 % | 19.2 % | 28.9 % |
| explained intensity (10 ppm, 13C isotope peaks, peaks ≥ 1 %) | 0.72 | 0.75 | 0.77 | 9.2 % | 19.0 % | 29.0 % |
| explained intensity (10 ppm, fragments ± H) | 0.73 | 0.75 | 0.77 | 8.0 % | 15.6 % | 27.4 % |
| explained intensity (10 ppm, fragments ± H, peaks ≥ 1 %) | 0.73 | 0.76 | 0.78 | 7.8 % | 15.5 % | 27.4 % |
| explained intensity (10 ppm, fragments ± H, 13C isotope peaks) | 0.73 | 0.74 | 0.76 | 10.0 % | 19.4 % | 28.6 % |
| explained intensity (10 ppm, fragments ± H, 13C isotope peaks, peaks ≥ 1 %) | 0.72 | 0.74 | 0.76 | 9.8 % | 19.5 % | 28.8 % |
| share of FLARE's input peaks with a subformula (MIST, √ intensity) | 0.65 | 0.66 | 0.67 | 7.5 % | 9.0 % | 10.8 % |

By precursor m/z, second compound at 50 %:

| Setting | Precursor m/z | Pairs | Median, clean | AUC | Caught at 5 % false alarms |
|---|---|---|---|---|---|
| explained intensity (10 ppm, fragments ± H) | 0-300 | 15 | 98.3 % | 0.82 | 33.3 % |
| explained intensity (10 ppm, fragments ± H) | 300-500 | 1,225 | 99.4 % | 0.78 | 33.3 % |
| explained intensity (10 ppm, fragments ± H) | 500-2000 | 726 | 99.1 % | 0.71 | 5.0 % |
| explained intensity (10 ppm, fragments ± H, 13C isotope peaks) | 0-300 | 15 | 99.8 % | 0.84 | 40.0 % |
| explained intensity (10 ppm, fragments ± H, 13C isotope peaks) | 300-500 | 1,225 | 99.8 % | 0.76 | 33.6 % |
| explained intensity (10 ppm, fragments ± H, 13C isotope peaks) | 500-2000 | 726 | 99.9 % | 0.71 | 4.5 % |

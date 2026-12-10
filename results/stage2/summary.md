# Run 10a: does stage 2 find wrong structures and chimeric spectra?

FLARE (INT8) rates how well a structure explains a spectrum. Its scores are only comparable within one spectrum, so the signal is the percentile of the stated structure among MassSpecGym's candidates with the same formula (other skeletons only; stereoisomers of the same skeleton are not counted). Explained intensity needs no model. FLARE was trained on the MassSpecGym training fold; the test fold is at least 10 MCES edits away from every training molecule.

Run time: 8 minutes.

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
| 25 % | 1,966 | explained intensity (10 ppm, fragments ± H allowed) | 99.3 % | 94.1 % | 0.73 (0.72–0.74) | 8.0 % |
| 25 % | 1,966 | explained intensity (10 ppm, no ± H) | 99.3 % | 93.7 % | 0.73 (0.72–0.74) | 7.8 % |
| 25 % | 1,966 | share of FLARE's input peaks with a subformula (MIST, √ intensity) | 98.8 % | 94.1 % | 0.65 (0.64–0.67) | 7.5 % |
| 25 % | 1,966 | FLARE percentile of the true structure | – | – | 0.57 (0.56–0.58) | 8.4 % |
| 50 % | 1,966 | explained intensity (10 ppm, fragments ± H allowed) | 99.3 % | 91.8 % | 0.75 (0.74–0.76) | 15.6 % |
| 50 % | 1,966 | explained intensity (10 ppm, no ± H) | 99.3 % | 91.3 % | 0.76 (0.75–0.77) | 15.1 % |
| 50 % | 1,966 | share of FLARE's input peaks with a subformula (MIST, √ intensity) | 98.8 % | 93.6 % | 0.66 (0.65–0.67) | 9.0 % |
| 50 % | 1,966 | FLARE percentile of the true structure | – | – | 0.58 (0.57–0.59) | 9.0 % |
| 100 % | 1,966 | explained intensity (10 ppm, fragments ± H allowed) | 99.3 % | 89.3 % | 0.77 (0.76–0.78) | 27.4 % |
| 100 % | 1,966 | explained intensity (10 ppm, no ± H) | 99.3 % | 88.3 % | 0.77 (0.76–0.78) | 27.2 % |
| 100 % | 1,966 | share of FLARE's input peaks with a subformula (MIST, √ intensity) | 98.8 % | 93.2 % | 0.67 (0.66–0.68) | 10.8 % |
| 100 % | 1,966 | FLARE percentile of the true structure | – | – | 0.59 (0.58–0.60) | 9.7 % |

Explained intensity (± H) by precursor m/z, second compound at 50 %:

| Precursor m/z | Pairs | Median, clean | AUC |
|---|---|---|---|
| 0-300 | 15 | 98.3 % | 0.82 |
| 300-500 | 1,225 | 99.4 % | 0.78 |
| 500-2000 | 726 | 99.1 % | 0.71 |

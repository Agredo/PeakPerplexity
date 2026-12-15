# Run 12: library search with UltraMS embeddings

- Same queries and libraries as run 9 (`results/search`): high-resolution spectra with a known compound, MassBank (run 8) and GNPS (run 7), raw peaks. Identified if the right compound ranks first.
- **With precursor filter:** candidates within 0.02 Da; **open search:** every library spectrum is a candidate. Peak-based scores as in run 9; embedding score = cosine of the UltraMS embeddings (INT8 ONNX).
- **Right vs. wrong (AUC):** how well the score of the stated compound's best spectrum separates from the best spectrum of another compound, i.e. how well a low score could flag a spectrum stored under the wrong compound.
- Caveat: the MoNA model was trained on MoNA, which contains MassBank; the Search model on public libraries (SpectraVerse, which includes MassBank and GNPS spectra). They may have seen many of these spectra with their compound labels, so their numbers are optimistic. The Unsupervised model saw spectra without labels.

- CPU time per spectrum for one embedding (INT8, GitHub runner): unsupervised 0.090 s, mona 0.078 s, search 0.090 s.

## MassBank across labs

| Score | Queries | Right compound first | Change vs. cosine (peaks) (95 % CI) | Mean reciprocal rank | Median score right / best wrong | Right vs. wrong (AUC) |
|---|---|---|---|---|---|---|
| cosine (peaks) | 6,000 | 88.9 % | – | 0.934 | 0.870 / 0.288 | 0.845 |
| entropy similarity (peaks) | 6,000 | 90.0 % | – | 0.940 | 0.812 / 0.269 | 0.866 |
| UltraMS Unsupervised (embedding) | 6,000 | 74.2 % | -14.6 points (-15.7 to -13.6) | 0.835 | 0.852 / 0.782 | 0.650 |
| UltraMS MoNA contrastive (embedding) | 6,000 | 88.3 % | -0.6 points (-1.3 to +0.2) | 0.931 | 0.844 / 0.567 | 0.856 |
| UltraMS Search (embedding) | 6,000 | 85.3 % | -3.6 points (-4.5 to -2.8) | 0.913 | 0.971 / 0.923 | 0.797 |

## GNPS against MassBank

| Score | Queries | Right compound first | Change vs. cosine (peaks) (95 % CI) | Mean reciprocal rank | Median score right / best wrong | Right vs. wrong (AUC) |
|---|---|---|---|---|---|---|
| cosine (peaks) | 228 | 65.4 % | – | 0.794 | 0.854 / 0.756 | 0.641 |
| entropy similarity (peaks) | 228 | 63.6 % | – | 0.794 | 0.722 / 0.583 | 0.648 |
| UltraMS Unsupervised (embedding) | 228 | 55.3 % | -10.1 points (-18.0 to -1.8) | 0.726 | 0.725 / 0.703 | 0.531 |
| UltraMS MoNA contrastive (embedding) | 228 | 74.1 % | +8.8 points (+2.6 to +14.9) | 0.857 | 0.780 / 0.717 | 0.633 |
| UltraMS Search (embedding) | 228 | 65.8 % | +0.4 points (-7.5 to +8.3) | 0.803 | 0.969 / 0.955 | 0.603 |

## MassBank against GNPS

| Score | Queries | Right compound first | Change vs. cosine (peaks) (95 % CI) | Mean reciprocal rank | Median score right / best wrong | Right vs. wrong (AUC) |
|---|---|---|---|---|---|---|
| cosine (peaks) | 1,392 | 90.3 % | – | 0.952 | 0.694 / 0.469 | 0.643 |
| entropy similarity (peaks) | 1,392 | 91.5 % | – | 0.957 | 0.558 / 0.395 | 0.657 |
| UltraMS Unsupervised (embedding) | 1,392 | 84.7 % | -5.6 points (-7.0 to -4.2) | 0.918 | 0.628 / 0.652 | 0.483 |
| UltraMS MoNA contrastive (embedding) | 1,392 | 93.9 % | +3.6 points (+2.2 to +5.0) | 0.969 | 0.712 / 0.566 | 0.725 |
| UltraMS Search (embedding) | 1,392 | 88.6 % | -1.7 points (-3.3 to +0.0) | 0.942 | 0.950 / 0.940 | 0.583 |

## MassBank across labs, open search

| Score | Queries | Right compound first | Change vs. cosine (0.02-Da bins) (95 % CI) | Mean reciprocal rank | Median score right / best wrong | Right vs. wrong (AUC) |
|---|---|---|---|---|---|---|
| cosine (0.02-Da bins) | 3,000 | 60.5 % | – | 0.668 | 0.832 / 0.731 | 0.596 |
| UltraMS Unsupervised (embedding) | 3,000 | 36.1 % | -24.4 points (-26.3 to -22.6) | 0.411 | 0.845 / 0.893 | 0.386 |
| UltraMS MoNA contrastive (embedding) | 3,000 | 55.4 % | -5.1 points (-6.7 to -3.5) | 0.618 | 0.839 / 0.817 | 0.533 |
| UltraMS Search (embedding) | 3,000 | 78.1 % | +17.6 points (+15.8 to +19.3) | 0.848 | 0.970 / 0.936 | 0.756 |

## GNPS against MassBank, open search

| Score | Queries | Right compound first | Change vs. cosine (0.02-Da bins) (95 % CI) | Mean reciprocal rank | Median score right / best wrong | Right vs. wrong (AUC) |
|---|---|---|---|---|---|---|
| cosine (0.02-Da bins) | 267 | 34.1 % | – | 0.490 | 0.811 / 0.810 | 0.462 |
| UltraMS Unsupervised (embedding) | 267 | 8.6 % | -25.5 points (-31.8 to -19.1) | 0.152 | 0.712 / 0.814 | 0.147 |
| UltraMS MoNA contrastive (embedding) | 267 | 39.3 % | +5.2 points (-1.1 to +12.0) | 0.497 | 0.765 / 0.779 | 0.436 |
| UltraMS Search (embedding) | 267 | 50.9 % | +16.9 points (+9.7 to +24.0) | 0.636 | 0.964 / 0.955 | 0.503 |

## MassBank against GNPS, open search

| Score | Queries | Right compound first | Change vs. cosine (0.02-Da bins) (95 % CI) | Mean reciprocal rank | Median score right / best wrong | Right vs. wrong (AUC) |
|---|---|---|---|---|---|---|
| cosine (0.02-Da bins) | 1,483 | 67.6 % | – | 0.761 | 0.664 / 0.417 | 0.652 |
| UltraMS Unsupervised (embedding) | 1,483 | 16.7 % | -50.9 points (-53.9 to -48.2) | 0.250 | 0.638 / 0.765 | 0.197 |
| UltraMS MoNA contrastive (embedding) | 1,483 | 62.9 % | -4.7 points (-7.2 to -2.4) | 0.725 | 0.725 / 0.675 | 0.618 |
| UltraMS Search (embedding) | 1,483 | 82.1 % | +14.4 points (+11.9 to +16.9) | 0.889 | 0.954 / 0.859 | 0.810 |

## ONNX models

| Model | Variant | Size | Cosine to PyTorch (min) | Same nearest neighbour |
|---|---|---|---|---|
| mona | fp16 | 410.1 MB | 1.00000 | 100.0 % |
| mona | int8 | 209.5 MB | 0.99978 | 100.0 % |
| mona | int4 | 136.9 MB | 0.98028 | 97.6 % |
| search | fp16 | 411.2 MB | 1.00000 | 100.0 % |
| search | int8 | 210.1 MB | 0.99986 | 100.0 % |
| search | int4 | 137.2 MB | 0.98450 | 99.2 % |
| unsupervised | fp16 | 408.0 MB | 1.00000 | 100.0 % |
| unsupervised | int8 | 208.5 MB | 0.99986 | 99.2 % |
| unsupervised | int4 | 136.2 MB | 0.98614 | 94.4 % |

Masked-peak heads after the fine-tuning (mean bits on unmodified spectra; Unsupervised: 2.5 positive, 3.7 negative; blind guessing 14.3):

- mona: positive 2.8 bits, negative 4.0 bits; noise detection AUC 0.935
- search: positive 2.9 bits, negative 4.1 bits; noise detection AUC 0.927
- unsupervised: positive 2.5 bits, negative 3.7 bits; noise detection AUC 0.944

![Share of queries with the right compound first, per experiment and score](figures/search_embeddings.png)

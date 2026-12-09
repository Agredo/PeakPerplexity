# What PeakPerplexity finds in MassBank library (`results/run8`)

- 63,117 spectra, 1,992,415 peaks, of which 1,891,859 scored with m/z ≥ 50 (the base peak is never scored). Scoring: three passes per window (mode i3).
- Cleaning rule v1 as `clean` v1.1: removed if p(noise) > threshold or bits > 14.3; peaks with ≥ 5 % intensity only flagged for review.

| | Default (0.5) | `--max-noise 0.9` |
|---|---|---|
| Peaks removed | 17.9 % | 5.5 % |
| Their share of the intensity | 0.8 % | 0.4 % |
| Strong peaks flagged for review | 26,870 | 26,870 |

- Median share of peaks removed per spectrum (0.9): 0.0 %.
- Spectra with at least one strong peak flagged for review: 16,556.
- Spectra with a peak more than 1 Da above the precursor: 5,466.

| Relative intensity | Peaks | Removed (0.5) | Removed (0.9) | Flagged for review |
|---|---|---|---|---|
| < 0.1 % | 0 | 0.0 % | 0.0 % | 0.0 % |
| 0.1–1 % | 515,670 | 61.2 % | 16.3 % | 0.0 % |
| 1–5 % | 711,199 | 3.3 % | 2.8 % | 0.0 % |
| ≥ 5 % | 664,990 | 0.0 % | 0.0 % | 4.0 % |

| Instrument class | Spectra | Median peaks | Peaks removed (0.5) | Peaks removed (0.9) | Median per spectrum (0.9) | Spectra with review peaks |
|---|---|---|---|---|---|---|
| Ion trap | 217 | 49 | 76.1 % | 33.5 % | 31.7 % | 45 |
| Orbitrap/FT | 27,800 | 17 | 18.9 % | 2.4 % | 0.0 % | 6,346 |
| QTOF/TOF | 30,498 | 19 | 11.7 % | 4.0 % | 0.0 % | 7,974 |
| Triple quad | 4,433 | 16 | 53.4 % | 31.7 % | 0.0 % | 2,180 |

## Most noise (share of peaks removed, --max-noise 0.9; spectra with ≥ 20 scored peaks)

| Spectrum | Name | Instrument | Peaks | Removed | Below 0.1 % |
|---|---|---|---|---|---|
| `MSBNK-Keio_Univ-KO004162` | Tetrahydropalmatine | LC-ESI-QQ | 37 | 36 (100.0 %) | 0 |
| `MSBNK-Keio_Univ-KO002223` | Atropine | LC-ESI-QQ | 22 | 21 (100.0 %) | 0 |
| `MSBNK-Keio_Univ-KO002318` | Allocryptopine | LC-ESI-QQ | 42 | 40 (97.6 %) | 0 |
| `MSBNK-Keio_Univ-KO004191` | Thiamine monophosphate | LC-ESI-QQ | 21 | 19 (95.0 %) | 0 |
| `MSBNK-Keio_Univ-KO002721` | 5'-Deoxy-5'-Methylthioadenosine | LC-ESI-QQ | 51 | 47 (94.0 %) | 0 |
| `MSBNK-Keio_Univ-KO004163` | Tetrahydropalmatine | LC-ESI-QQ | 50 | 46 (93.9 %) | 0 |
| `MSBNK-Keio_Univ-KO004231` | Trifluoperazine | LC-ESI-QQ | 29 | 26 (92.9 %) | 0 |
| `MSBNK-Keio_Univ-KO003418` | Methylene blue | LC-ESI-QQ | 25 | 22 (91.7 %) | 0 |
| `MSBNK-PFOS_research_group-FFF00082` | Stigmastanol | LC-APPI-QQ | 200 | 182 (91.5 %) | 0 |
| `MSBNK-Keio_Univ-KO003808` | Protopine | LC-ESI-QQ | 33 | 29 (90.6 %) | 0 |
| `MSBNK-Keio_Univ-KO003108` | Hyoscyamine | LC-ESI-QQ | 31 | 27 (90.0 %) | 0 |
| `MSBNK-Keio_Univ-KO004022` | Sanguinarine | LC-ESI-QQ | 31 | 27 (90.0 %) | 0 |
| `MSBNK-Keio_Univ-KO003417` | Methylene blue | LC-ESI-QQ | 30 | 26 (89.7 %) | 0 |
| `MSBNK-Keio_Univ-KO002038` | Adenosine | LC-ESI-QQ | 30 | 25 (89.3 %) | 0 |
| `MSBNK-PFOS_research_group-FFF00075` | Daidzein | LC-APPI-QQ | 170 | 149 (89.2 %) | 0 |

## Strong but implausible peaks (flagged for review)

| Spectrum | Name | Instrument | Peaks | Flagged | Highest bits among them | Peak above precursor |
|---|---|---|---|---|---|---|
| `MSBNK-MSSJ-MSJ00130` | Lycopene | LC-ESI-QTOF | 188 | 26 | 22.7 | yes |
| `MSBNK-RIKEN-PR301892` | Madecassoside | LC-ESI-QTOF | 100 | 26 | 20.9 | no |
| `MSBNK-RIKEN-PR310406` | Madecassoside | LC-ESI-QTOF | 100 | 25 | 21.7 | no |
| `MSBNK-RIKEN-PR301884` | Madecassoside | LC-ESI-QTOF | 100 | 25 | 21.7 | no |
| `MSBNK-mFam-MC21_000750` | L-Aspartic acid | LC-ESI-QTOF | 44 | 25 | 20.9 | yes |
| `MSBNK-MSSJ-MSJ00142` | gamma,gamma-Carotene | LC-ESI-QTOF | 123 | 23 | 22.4 | yes |
| `MSBNK-MPI_for_Chemical_Ecology-CE000542` | Trans-Zeatin-riboside | LC-ESI-ITFT | 85 | 23 | 21.5 | yes |
| `MSBNK-RIKEN-PR300712` | Thalsimine | LC-ESI-QTOF | 200 | 22 | 23.3 | no |
| `MSBNK-RIKEN-PR301087` | Thalsimidine | LC-ESI-QTOF | 200 | 21 | 23.7 | no |
| `MSBNK-RIKEN-PR300692` | Thalsimine | LC-ESI-QTOF | 200 | 21 | 22.0 | no |
| `MSBNK-MSSJ-MSJ00129` | Diatoxanthin | LC-ESI-QTOF | 103 | 21 | 21.3 | yes |
| `MSBNK-RIKEN-PR310673` | Soyasapogenol B base + O-HexA+HexA+dHex | LC-ESI-QTOF | 51 | 21 | 20.6 | no |
| `MSBNK-MSSJ-MSJ00145` | zeta-Carotene | LC-ESI-QTOF | 103 | 20 | 20.0 | no |
| `MSBNK-RIKEN-PR301067` | Thalsimidine | LC-ESI-QTOF | 200 | 19 | 23.8 | no |
| `MSBNK-RIKEN-PR301047` | Thalsimidine | LC-ESI-QTOF | 200 | 18 | 25.9 | no |

![Overview](figures/library_overview.png)

![Examples](figures/library_examples.png)

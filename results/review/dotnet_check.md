# `peakperplexity check` (.NET) against the Python reference

Same spectra as the library runs; Python uses RDKit for structures, .NET its own formula, InChI and SMILES reader.

| Library | Spectra compared | Identical | Different | Precursor checkable | With a finding |
|---|---|---|---|---|---|
| MassBank | 63,117 | 63,117 (100.00 %) | 0 | 60,299 | 125 |
| GNPS | 12,194 | 12,182 (99.90 %) | 12 | 8,998 | 824 |

Share of the intensity at impossible masses (since run 10):

| Library | Spectra compared | Identical | Different | Could be judged | With a finding (≥ 10 %) |
|---|---|---|---|---|---|
| MassBank | 63,117 | 63,117 (100.00 %) | 0 | 57,013 | 928 |
| GNPS | 12,194 | 12,186 (99.93 %) | 8 | 8,670 | 1,586 |

First differences (Python / .NET, % of the intensity):

| Library | Spectrum | Adduct | Compound | Share |
|---|---|---|---|---|
| GNPS | `CCMSLIB00000424977` | M+H | N/C3=[NH+]/C(=C2\CCNC(=O)c1nc(Br)c(Br)c1 | – / 5.785 |
| GNPS | `CCMSLIB00000424981` | M+H | N/C3=[NH+]/C(=C2\CCNC(=O)c1nc(Br)c(Br)c1 | – / 7.095 |
| GNPS | `CCMSLIB00001059090` | M+H | CC(=O)NC1CCCN2O[Al]345(ON(CCCC6NC(=O)C(C | – / 0.000 |
| GNPS | `CCMSLIB00001059091` | M+H | CC(=O)NC1CCCN2O[Al]345(ON(CCCC6NC(=O)C(C | – / 5.725 |
| GNPS | `CCMSLIB00005436051` | M+H | OC1=C(OC)C=C2C([C@@](CC3=CC=C(O)C=C3)([H | – / 0.000 |
| GNPS | `CCMSLIB00006672947` | M+H | COC(=O)C1=CCCC2C3(C)CC(OC(=O)C3CC(OC3OC( | – / 4.060 |
| GNPS | `CCMSLIB00006718088` | M+H | [O-][N@@+](C1([H])CC2=C(NC3=C2C=CC=C3)C( | 6.384 / 6.283 |
| GNPS | `CCMSLIB00010007570` | M+H | O=C1C=2C(O)=CC=C(O)C2OC3=C1C(O)=CC(O)=C3 | – / 0.000 |

First differences (Python / .NET):

| Library | Spectrum | Adduct | Precursor | Expected m/z | Finding | Mass from |
|---|---|---|---|---|---|---|
| GNPS | `CCMSLIB00000006854` | M+H | 853.0 | 856.4424 / 853.4189 | precursor m/z does not fit compound and adduct / – | structure / structure |
| GNPS | `CCMSLIB00000006855` | M+Na | 875.0 | 878.4244 / 875.4009 | precursor m/z does not fit compound and adduct / – | structure / structure |
| GNPS | `CCMSLIB00000006856` | M+K | 891.0 | 894.3983 / 891.3748 | precursor m/z does not fit compound and adduct / – | structure / structure |
| GNPS | `CCMSLIB00000424977` | M+H | 403.922 | nan / 401.9196 | – / – |  / structure |
| GNPS | `CCMSLIB00000424981` | M+H | 251.018 | nan / 401.9196 | – / precursor m/z does not fit compound and adduct |  / structure |
| GNPS | `CCMSLIB00001059090` | M+H | 793.36 | nan / 793.3559 | – / – |  / structure |
| GNPS | `CCMSLIB00001059091` | M+H | 723.31 | nan / 723.3140 | – / – |  / structure |
| GNPS | `CCMSLIB00005436051` | M+H | 316.155 | nan / 316.1543 | – / – |  / structure |
| GNPS | `CCMSLIB00005725504` | M+H | 470.363 | 470.3629 / 471.3707 | – / precursor m/z fits another adduct | structure / structure |
| GNPS | `CCMSLIB00006672947` | M+H | 537.23 | nan / 537.2330 | – / – |  / structure |
| GNPS | `CCMSLIB00006718088` | M+H | 723.365 | 723.3575 / 724.3653 | – / precursor m/z fits another adduct | structure / structure |
| GNPS | `CCMSLIB00010007570` | M+H | 519.056 | nan / 1036.0965 | – / precursor m/z does not fit compound and adduct |  / structure |

Output of `peakperplexity check` on the whole libraries (all positive-mode MS2 spectra):

```
/home/runner/work/PeakPerplexity/PeakPerplexity/dotnet/src/PeakPerplexity/UltraMsEmbedder.cs(19,71): warning CS1573: Parameter 'intraOpThreads' has no matching param tag in the XML comment for 'UltraMsEmbedder.UltraMsEmbedder(string, int?, int)' (but other parameters do) [/home/runner/work/PeakPerplexity/PeakPerplexity/dotnet/src/PeakPerplexity/PeakPerplexity.csproj]
118839 spectra read, 79649 checked (positive mode, MS2), 39190 skipped; precursor m/z checkable for 74906 (94.0 %).
      10  labelled compound, label missing from formula or structure
      10  permanent cation labelled with an adduct (fits [M]+)
     321  precursor m/z does not fit compound and adduct
      17  precursor m/z fits another adduct
      24  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
      10  exact mass field does not fit the formula
    8033  exact mass field holds the average molecular weight
     600  spectra with strong peaks more than 10 Da above the precursor
    1084  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (71057 could be judged)
79649 rows, 3.6 s -> check_massbank.csv
report -> results/review/check_massbank.md
16032 spectra read, 13681 checked (positive mode, MS2), 2351 skipped; precursor m/z checkable for 9831 (71.9 %).
      18  M+1 isotope peak as precursor
     400  permanent cation labelled with an adduct (fits [M]+)
     681  precursor m/z does not fit compound and adduct
     103  precursor m/z fits another adduct
      53  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
     780  spectra with strong peaks more than 10 Da above the precursor
    1631  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (9269 could be judged)
13681 rows, 3.7 s -> check_gnps.csv
report -> results/review/check_gnps.md
```

# `peakperplexity check` (.NET) against the Python reference

Same spectra as the library runs; Python uses RDKit for structures, .NET its own formula, InChI and SMILES reader.

| Library | Spectra compared | Identical | Different | Precursor checkable | With a finding |
|---|---|---|---|---|---|
| MassBank | 63,117 | 63,117 (100.00 %) | 0 | 60,299 | 125 |
| GNPS | 12,194 | 12,172 (99.82 %) | 22 | 8,998 | 824 |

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
| GNPS | `CCMSLIB00006112491` | M+H | 659.27 | 1259.6085 / 1260.6163 | precursor m/z does not fit compound and adduct / precursor m/z does not fit compound and adduct | structure / structure |
| GNPS | `CCMSLIB00006672947` | M+H | 537.23 | nan / 537.2330 | – / – |  / structure |
| GNPS | `CCMSLIB00006718027` | M+H | 613.204 | 613.2392 / – | – / – | structure /  |
| GNPS | `CCMSLIB00006718088` | M+H | 723.365 | 723.3575 / 724.3653 | – / precursor m/z fits another adduct | structure / structure |
| GNPS | `CCMSLIB00010007570` | M+H | 519.056 | nan / 1036.0965 | – / precursor m/z does not fit compound and adduct |  / structure |
| GNPS | `CCMSLIB00011428615` | M+H | 317.118 | 317.1185 / 311.0809 | – / labelled compound, label missing from formula or structure | structure / structure |
| GNPS | `CCMSLIB00011428616` | M+H | 681.653 | 171.1690 / 162.1125 | precursor m/z does not fit compound and adduct / precursor m/z does not fit compound and adduct | structure / structure |
| GNPS | `CCMSLIB00011428617` | M+Na | 681.653 | 193.1509 / 184.0944 | precursor m/z does not fit compound and adduct / precursor m/z does not fit compound and adduct | structure / structure |
| GNPS | `CCMSLIB00011428618` | M+H | 317.118 | 317.1185 / 311.0809 | – / labelled compound, label missing from formula or structure | structure / structure |
| GNPS | `CCMSLIB00013583283` | M-H2O+H | 305.0 | 241.0108 / 242.0186 | precursor m/z does not fit compound and adduct / precursor m/z does not fit compound and adduct | structure / structure |
| GNPS | `CCMSLIB00013583324` | M-H2O+H | 408.029 | 344.0391 / 345.0469 | precursor m/z does not fit compound and adduct / precursor m/z does not fit compound and adduct | structure / structure |
| GNPS | `CCMSLIB00013583432` | M+H | 272.996 | 204.0265 / 206.0421 | precursor m/z does not fit compound and adduct / precursor m/z does not fit compound and adduct | structure / structure |
| GNPS | `CCMSLIB00013583433` | M+Na | 294.978 | 226.0084 / 228.0240 | precursor m/z does not fit compound and adduct / precursor m/z does not fit compound and adduct | structure / structure |

Output of `peakperplexity check` on the whole libraries (all positive-mode MS2 spectra):

```
118839 spectra read, 79649 checked (positive mode, MS2), 39190 skipped; precursor m/z checkable for 74906 (94.0 %).
      10  labelled compound, label missing from formula or structure
      10  permanent cation labelled with an adduct (fits [M]+)
     321  precursor m/z does not fit compound and adduct
      17  precursor m/z fits another adduct
      24  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
      10  exact mass field does not fit the formula
    8033  exact mass field holds the average molecular weight
     600  spectra with strong peaks more than 10 Da above the precursor
79649 rows, 3.2 s -> check_massbank.csv
16032 spectra read, 13681 checked (positive mode, MS2), 2351 skipped; precursor m/z checkable for 9830 (71.9 %).
       2  labelled compound, label missing from formula or structure
      18  M+1 isotope peak as precursor
     400  permanent cation labelled with an adduct (fits [M]+)
     681  precursor m/z does not fit compound and adduct
     103  precursor m/z fits another adduct
      53  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
     780  spectra with strong peaks more than 10 Da above the precursor
13681 rows, 3.1 s -> check_gnps.csv
```

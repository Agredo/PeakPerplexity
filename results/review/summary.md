# Spectra for a curator to look at

- **Model:** strong peaks (≥ 5 %) that `clean` v1.1 flags for review (`--max-noise 0.9`).
- **Checks without the model:** (1) the precursor m/z does not fit the stated compound and adduct (0.02 Da + 20 ppm; 0.6 Da for low-resolution instruments); (2) a peak with ≥ 5 % intensity more than 10 Da above the precursor, which cannot be a fragment of it.
- The review list holds spectra with at least one flagged peak and at least two agreeing signals, or with ≥ 10 flagged peaks. *On the list* means *look here*, not *wrong*.

## GNPS library

| Flagged strong peaks | Spectra | Mass check possible | Precursor m/z does not fit | Strong peak > 10 Da above precursor |
|---|---|---|---|---|
| none | 8,203 | 6,373 | 8.6 % | 1.3 % |
| 1–9 | 3,693 | 2,511 | 15.1 % | 8.4 % |
| ≥ 10 | 298 | 143 | 20.3 % | 46.3 % |

Metadata findings for all spectra, flagged or not (`metadata_issues.csv`): isotope peak as precursor: 13; precursor m/z does not fit compound and adduct: 942; 413 of the precursor mismatches fit another common adduct.

Review list: 343 spectra, 197 with two or more signals, 15 with three. The first 25:

| Spectrum | Name | Instrument | Adduct | Precursor m/z | Expected | Peaks | Flagged | Signals |
|---|---|---|---|---|---|---|---|---|
| `CCMSLIB00000424861` | Scytophycin B M+H | LC-ESI-qTof | M+H | 770.4860 | 820.5206 | 200 | 45 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00000007084` | dehydrohaliclocyclin F dial M+H | DI-ESI-qTof | M+H | 304.2260 | 305.2349 | 61 | 31 | many flagged peaks; precursor m/z does not fit (fits [M]+); strong peaks > 10 Da above precursor |
| `CCMSLIB00000007085` | dehydrohaliclocyclin F dial M+H | DI-ESI-qTof | M+H | 304.2260 | 305.2349 | 62 | 31 | many flagged peaks; precursor m/z does not fit (fits [M]+); strong peaks > 10 Da above precursor |
| `CCMSLIB00000007083` | dehydrohaliclocyclin F dial M+H | DI-ESI-qTof | M+H | 304.2260 | 305.2349 | 75 | 28 | many flagged peaks; precursor m/z does not fit (fits [M]+); strong peaks > 10 Da above precursor |
| `CCMSLIB00004752909` | makaluvamine C M+H | LC-ESI-qTof | M+H | 202.1000 | 203.1053 | 114 | 25 | many flagged peaks; precursor m/z does not fit (fits [M]+); strong peaks > 10 Da above precursor |
| `CCMSLIB00004752954` | Methoxylated and dihydrogenated discorhabdin  | LC-ESI-qTof | M+H | 496.0000 | 494.9788 | 91 | 22 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00005723702` | 2-Isocyanotrachyopsane [C16H25N] M+H | LC-ESI-qTof | M+H | 232.1500 | 232.2060 | 200 | 15 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00000007071` | dehydrohaliclocyclin F dial M+H | DI-ESI-qTof | M+H | 304.2260 | 305.2349 | 38 | 13 | many flagged peaks; precursor m/z does not fit (fits [M]+); strong peaks > 10 Da above precursor |
| `CCMSLIB00005723606` | 1-isothiocyanato [C16H25NS] M+H | LC-ESI-qTof | M+H | 264.2470 | 264.1780 | 200 | 13 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00000007072` | dehydrohaliclocyclin F dial M+H | DI-ESI-qTof | M+H | 304.2260 | 305.2349 | 23 | 12 | many flagged peaks; precursor m/z does not fit (fits [M]+); strong peaks > 10 Da above precursor |
| `CCMSLIB00000424894` | Ambiguine_E_isonitrile M+H | LC-ESI-qTof | M+H | 410.1890 | 437.1990 | 89 | 12 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00005723580` | 3-isocyanobisabolane-8,10-diene [C16H25N] M+H | LC-ESI-qTof | M+H | 232.1500 | 232.2060 | 200 | 12 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00005723978` | 10-isocyano-4-amorphene [C16H25N] M+H | LC-ESI-qTof | M+H | 232.1500 | 232.2060 | 200 | 12 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00000007073` | dehydrohaliclocyclin F dial M+H | DI-ESI-qTof | M+H | 304.2260 | 305.2349 | 22 | 11 | many flagged peaks; precursor m/z does not fit (fits [M]+); strong peaks > 10 Da above precursor |
| `CCMSLIB00005723614` | Axisonitrile 3 [C16H25N] M+H | LC-ESI-qTof | M+H | 232.1500 | 232.2060 | 200 | 10 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `CCMSLIB00010012058` | linarin M+H | LC-ESI-qTof | M+H | 593.1870 | 593.1865 | 200 | 101 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00010012057` | Vanillic acid M+H | LC-ESI-qTof | M+H | 169.0500 | 169.0495 | 200 | 85 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00000223918` | PSM2_GIIKFIKGLIEKFTGK M+H | LC-ESI-Ion Trap | M+H | 897.8200 | – | 200 | 73 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00000223919` | PSM2_GIIKFIKGLIEKFTGK M+H | LC-ESI-Ion Trap | M+H | 897.8200 | – | 200 | 73 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00000478560` | Azithromycin M+Na | LC-ESI-qTof | M+Na | 771.5290 | – | 200 | 71 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00003134485` | test1 M+H | LC-ESI-qTof | M+H | 636.2650 | – | 200 | 70 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00018115840` | Subtortin B M+H | LC-ESI-qTof | M+H | 651.1870 | – | 200 | 69 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00000424869` | Cholesterol M+H | LC-ESI-qTof | M+H | 387.3000 | – | 200 | 67 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00018115836` | Subtortin A M+H-H2O | LC-ESI-qTof | M+H-H2O | 557.6490 | – | 200 | 65 | many flagged peaks; strong peaks > 10 Da above precursor |
| `CCMSLIB00004679231` | Dehydrosoyasaponin M+H | LC-ESI-qTof | M+H | 941.5030 | – | 200 | 63 | many flagged peaks; strong peaks > 10 Da above precursor |

![Examples from the review list (GNPS library)](figures/review_examples_gnps_library.png)

## MassBank library

| Flagged strong peaks | Spectra | Mass check possible | Precursor m/z does not fit | Strong peak > 10 Da above precursor |
|---|---|---|---|---|
| none | 46,561 | 44,498 | 0.1 % | 0.2 % |
| 1–9 | 16,474 | 15,732 | 0.5 % | 2.7 % |
| ≥ 10 | 82 | 75 | 10.7 % | 11.0 % |

Metadata findings for all spectra, flagged or not (`metadata_issues.csv`): exact mass field does not fit the formula: 6,176; precursor m/z does not fit compound and adduct: 147; 31 of the precursor mismatches fit another common adduct.

Review list: 82 spectra, 16 with two or more signals, 1 with three. The first 25:

| Spectrum | Name | Instrument | Adduct | Precursor m/z | Expected | Peaks | Flagged | Signals |
|---|---|---|---|---|---|---|---|---|
| `MSBNK-MPI_for_Chemical_Ecology-CE000233` | Cis-Zeatin-riboside-[d5] | LC-ESI-ITFT | M+H | 357.0000 | 352.1615 | 111 | 10 | many flagged peaks; precursor m/z does not fit; strong peaks > 10 Da above precursor |
| `MSBNK-mFam-MC21_000750` | L-Aspartic acid | LC-ESI-QTOF |  | 309.0320 | – | 44 | 25 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-MPI_for_Chemical_Ecology-CE000542` | Trans-Zeatin-riboside | LC-ESI-ITFT | M+H | 352.1610 | 352.1615 | 85 | 23 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-Fukuyama_Univ-FU000275` | GalNAcFucGlcNAcThrNAc-II | LC-ESI-QQ | M+H | 863.0000 | 714.2927 | 52 | 16 | many flagged peaks; precursor m/z does not fit |
| `MSBNK-MSSJ-MSJ00287` | Okaramine A | ESI-ITTOF | M+H | 521.2550 | 521.2547 | 115 | 14 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-NILU-NL0363` | Bisphenol A dimethacrylate | ESI-QTOF |  | 365.1750 | – | 29 | 14 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-Fukuyama_Univ-FU000272` | GalNAcFucGlcNAcThrNAc-I | LC-ESI-QQ | M+H | 863.0000 | 714.2927 | 39 | 13 | many flagged peaks; precursor m/z does not fit |
| `MSBNK-Fukuyama_Univ-FU000293` | GalNAc2FucGlcNAcGA | LC-ESI-QQ | M+H | 965.0000 | 816.3244 | 74 | 13 | many flagged peaks; precursor m/z does not fit |
| `MSBNK-Fukuyama_Univ-FU000289` | GalNAcFucGlcNAcGA-II | LC-ESI-QQ | M+H | 762.0000 | 613.2451 | 64 | 12 | many flagged peaks; precursor m/z does not fit |
| `MSBNK-Fukuyama_Univ-FU000273` | GalNAcFucGlcNAcThrNAc-I | LC-ESI-QQ | M+H | 863.0000 | 714.2927 | 39 | 11 | many flagged peaks; precursor m/z does not fit |
| `MSBNK-MPI_for_Chemical_Ecology-CE000606` | DP5 | LC-ESI-ITFT | M+Na | 851.2640 | 851.2639 | 67 | 11 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-Fukuyama_Univ-FU000271` | GalNAcFucGlcNAcThrNAc-I | LC-ESI-QQ | M+H | 863.0000 | 714.2927 | 29 | 10 | many flagged peaks; precursor m/z does not fit |
| `MSBNK-Fukuyama_Univ-FU000294` | GalNAc2FucGlcNAcGA | LC-ESI-QQ | M+H | 965.0000 | 816.3244 | 60 | 10 | many flagged peaks; precursor m/z does not fit |
| `MSBNK-mFam-MC02_000063` | 1,2-dilignoceroyl-sn-glycero-3-phosphocholine | ESI-TOF | M+H | 958.8210 | 958.8198 | 38 | 10 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-mFam-MC02_000064` | 1,2-dilignoceroyl-sn-glycero-3-phosphocholine | ESI-TOF | M+H | 958.8210 | 958.8198 | 27 | 10 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-mFam-MC02_000175` | 1-oleoyl-N-heptadecanoyl-D-erythro-sphingosin | ESI-TOF | M+H | 816.7810 | 816.7803 | 39 | 10 | many flagged peaks; strong peaks > 10 Da above precursor |
| `MSBNK-MSSJ-MSJ00130` | Lycopene | LC-ESI-QTOF | M+H | 537.4460 | 537.4455 | 188 | 26 | many flagged peaks |
| `MSBNK-RIKEN-PR301892` | Madecassoside | LC-ESI-QTOF | M+H | 975.5160 | 975.5159 | 100 | 26 | many flagged peaks |
| `MSBNK-RIKEN-PR301884` | Madecassoside | LC-ESI-QTOF | M+H | 975.5160 | 975.5159 | 100 | 25 | many flagged peaks |
| `MSBNK-RIKEN-PR310406` | Madecassoside | LC-ESI-QTOF | M+H | 975.5160 | 975.5159 | 100 | 25 | many flagged peaks |
| `MSBNK-MSSJ-MSJ00142` | gamma,gamma-Carotene | LC-ESI-QTOF |  | 536.4380 | – | 123 | 23 | many flagged peaks |
| `MSBNK-RIKEN-PR300712` | Thalsimine | LC-ESI-QTOF | M+H | 637.2910 | 637.2908 | 200 | 22 | many flagged peaks |
| `MSBNK-MSSJ-MSJ00129` | Diatoxanthin | LC-ESI-QTOF | M+H | 567.4200 | 567.4197 | 103 | 21 | many flagged peaks |
| `MSBNK-RIKEN-PR300692` | Thalsimine | LC-ESI-QTOF | M+H | 637.2910 | 637.2908 | 200 | 21 | many flagged peaks |
| `MSBNK-RIKEN-PR301087` | Thalsimidine | LC-ESI-QTOF | M+H | 623.2750 | 623.2752 | 200 | 21 | many flagged peaks |

![Examples from the review list (MassBank library)](figures/review_examples_massbank_library.png)

![Checks without the model, by number of flagged peaks](figures/review_checks.png)

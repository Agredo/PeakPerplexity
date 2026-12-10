# Library check: MassBank_NISTformat.msp

Written by `peakperplexity check` on 2026-12-10. Every finding below means *look here*, not *wrong*: it says that two pieces of information in a record do not fit together, or that peaks cannot come from the stated precursor. How the checks work: end of this report.

## Summary

| | Spectra | Share of the checked spectra |
|---|---|---|
| Read | 118,839 | |
| Checked (positive mode, MS2) | 79,649 | |
| Precursor m/z checkable (compound and adduct readable) | 74,906 | 94.0 % |
| Precursor m/z does not fit compound and adduct | 321 | 0.40 % |
| Precursor m/z fits another adduct | 17 | 0.02 % |
| Permanent cation labelled with an adduct (fits [M]+) | 10 | 0.01 % |
| Labelled compound, label missing from formula or structure | 10 | 0.01 % |
| *Not counted:* M+2/M+4 isotope peak of a Cl/Br compound as precursor (common practice) | 24 | 0.03 % |
| Exact mass field holds the average molecular weight | 8,033 | 10.1 % |
| Exact mass field does not fit the formula | 10 | 0.01 % |
| Strong peaks (≥ 5 %) more than 10 Da above the precursor | 600 | 0.75 % |
| ≥ 10 % of the intensity at masses no fragment of the compound can have (of 71,057 high-resolution spectra that could be judged) | 1,084 | 1.4 % |

## By source

Source: the contributor of a MassBank accession, otherwise the submitter or PI of the record.

| Source | Checked | Precursor findings | Exact-mass findings | Strong peaks far above precursor | Intensity at impossible masses |
|---|---|---|---|---|---|
| RIKEN | 5,783 | 1 | 5,083 | 2 | 69 |
| RIKEN_ReSpect | 2,936 | 0 | 2,936 | 2 | 0 |
| mFam | 4,646 | 0 | 0 | 428 | 873 |
| Fukuyama_Univ | 285 | 285 | 0 | 1 | 0 |
| Keio_Univ | 2,398 | 25 | 0 | 62 | 0 |
| MPI_for_Chemical_Ecology | 356 | 10 | 0 | 38 | 35 |
| AAFC | 874 | 0 | 0 | 0 | 47 |
| Eawag | 14,010 | 9 | 18 | 3 | 13 |
| MSSJ | 1,722 | 2 | 0 | 16 | 7 |
| ACES_SU | 1,031 | 1 | 0 | 0 | 23 |
| NAIST | 246 | 0 | 0 | 14 | 0 |
| NILU | 95 | 0 | 4 | 7 | 1 |
| Literature_Specs | 14 | 0 | 0 | 11 | 0 |
| Washington_State_Univ | 704 | 0 | 0 | 4 | 4 |
| Waters | 205 | 8 | 0 | 0 | 0 |
| IPB_Halle | 117 | 7 | 0 | 0 | 0 |
| BAFG | 16,430 | 1 | 0 | 3 | 2 |
| PFOS_research_group | 254 | 6 | 0 | 0 | 0 |
| Eawag_Additional_Specs | 855 | 1 | 1 | 0 | 3 |
| Metabolon | 69 | 0 | 0 | 5 | 0 |
| UFZ | 3,045 | 0 | 0 | 3 | 1 |
| CPU | 7 | 1 | 1 | 0 | 0 |
| HBM4EU | 2,629 | 0 | 0 | 0 | 2 |
| JEOL_Ltd | 42 | 0 | 0 | 1 | 1 |
| Univ_Connecticut | 510 | 0 | 0 | 0 | 2 |
| CASMI_2012 | 21 | 0 | 0 | 0 | 1 |
| UoB | 56 | 1 | 0 | 0 | 0 |

## Precursor m/z does not fit compound and adduct (321)

The stated precursor m/z fits neither the compound with the stated adduct nor a common alternative. If the spectrum has an ion at the stated precursor, the compound, its structure or the adduct may be wrong; if it has one at the expected m/z, the stated precursor value may be wrong.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `MSBNK-BAFG-CSL23111018939` | Sucralose | [M+Na]+ | 191.0823 | 419.0038 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `MSBNK-Eawag-EQ01190701` | Desoxyguanosine | [M+H]+ | 186.0913 | 268.1040 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Eawag-EQ01190702` | Desoxyguanosine | [M+H]+ | 186.0913 | 268.1040 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Eawag-EQ01190703` | Desoxyguanosine | [M+H]+ | 186.0913 | 268.1040 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Eawag-EQ01190704` | Desoxyguanosine | [M+H]+ | 186.0913 | 268.1040 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Eawag-EQ01190705` | Desoxyguanosine | [M+H]+ | 186.0913 | 268.1040 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000001` | 3-Man2GlcNAc | [M+H]+ | 695 | 546.2029 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000002` | 3-Man2GlcNAc | [M+H]+ | 695 | 546.2029 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000003` | 3-Man2GlcNAc | [M+H]+ | 695 | 546.2029 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000004` | 3-Man2GlcNAc | [M+H]+ | 695 | 546.2029 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000005` | 3-Man2GlcNAc | [M+H]+ | 695 | 546.2029 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000006` | 3-Man2GlcNAc | [M+H]+ | 695 | 546.2029 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000007` | Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000008` | Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000009` | Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000010` | Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000011` | Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000012` | Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000013` | 3-Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000014` | 3-Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000015` | 3-Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000016` | 3-Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000017` | 3-Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000018` | 3-Man3GlcNAc | [M+H]+ | 857.3 | 708.2557 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Fukuyama_Univ-FU000019` | 6-Man4GlcNAc-II | [M+H]+ | 1019.3 | 870.3085 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |

*296 more in the CSV.*

## Precursor m/z fits another adduct (17)

The precursor m/z fits another common adduct than the stated one.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `MSBNK-IPB_Halle-PN000049` | Chrysoeriol 8-C-glucoside malonylated | [M+H]+ | 549.127 | 550.1317 | [M]+ | ions at both m/z (two precursors isolated together?) |
| `MSBNK-PFOS_research_group-FFF00252` | Androsterone | [M-H2O+H]+ | 255.3 | 273.2213 | [M+H-2H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-PFOS_research_group-FFF00253` | Androsterone | [M-H2O+H]+ | 255.3 | 273.2213 | [M+H-2H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-PFOS_research_group-FFF00254` | Androsterone | [M-H2O+H]+ | 255.3 | 273.2213 | [M+H-2H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-PFOS_research_group-FFF00255` | Androsterone | [M-H2O+H]+ | 255.3 | 273.2213 | [M+H-2H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-PFOS_research_group-FFF00256` | Androsterone | [M-H2O+H]+ | 255.3 | 273.2213 | [M+H-2H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `MSBNK-Waters-WA000133` | Phenmedipham | [M+H]+ | 318.2 | 301.1183 | [M+NH4]+ | ions at both m/z (two precursors isolated together?) |
| `MSBNK-MSSJ-MSJ02996` | Spinosyn A | [M+H]+ | 731.4603 | 732.4681 | [M]+ |  |
| `MSBNK-PFOS_research_group-FFF00251` | Androsterone | [M-H2O+H]+ | 255.3 | 273.2213 | [M+H-2H2O]+ |  |
| `MSBNK-UoB-XB000203` | KU60648_BTP_M11 | [M+Na]+ | 524.2086 | 546.1906 | [M+H]+ |  |
| `MSBNK-Waters-WA000134` | Phenmedipham | [M+H]+ | 318.2 | 301.1183 | [M+NH4]+ |  |
| `MSBNK-Waters-WA000135` | Phenmedipham | [M+H]+ | 318.2 | 301.1183 | [M+NH4]+ |  |
| `MSBNK-Waters-WA000136` | Phenmedipham | [M+H]+ | 318.2 | 301.1183 | [M+NH4]+ |  |
| `MSBNK-Waters-WA000137` | Butafenacil | [M+H]+ | 492.27 | 475.0878 | [M+NH4]+ |  |
| `MSBNK-Waters-WA000138` | Butafenacil | [M+H]+ | 492.27 | 475.0878 | [M+NH4]+ |  |
| `MSBNK-Waters-WA000139` | Butafenacil | [M+H]+ | 492.27 | 475.0878 | [M+NH4]+ |  |
| `MSBNK-Waters-WA000140` | Butafenacil | [M+H]+ | 492.27 | 475.0878 | [M+NH4]+ |  |

## Permanent cation labelled with an adduct (fits [M]+) (10)

A permanently charged compound (charged structure) is labelled with an adduct such as [M+H]+; the precursor is [M]+. A labelling slip; the spectrum is probably fine.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `MSBNK-Keio_Univ-KO008827` | S-Adenosylmethionine | [M+H]+ | 399 | 400.1523 | [M]+ |  |
| `MSBNK-Keio_Univ-KO008886` | Berberine | [M+H]+ | 336 | 337.1309 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009087` | O-Acetylcarnitine | [M+H]+ | 204 | 205.1309 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009112` | Glycerophosphorylcholine | [M+H]+ | 258 | 259.1179 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009117` | Methylene blue | [M+H]+ | 284 | 285.1294 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009126` | Neostigmine | [M+H]+ | 223 | 224.1519 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009210` | Palmatine | [M+H]+ | 352 | 353.1622 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009237` | Sanguinarine | [M+H]+ | 332 | 333.0996 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009294` | Thiamine | [M+H]+ | 265 | 266.1196 | [M]+ |  |
| `MSBNK-Keio_Univ-KO009297` | Thiamine monophosphate | [M+H]+ | 345 | 346.0859 | [M]+ |  |

## Labelled compound, label missing from formula or structure (10)

The name says the compound is isotope-labelled (e.g. d5), but formula and structure are not; the precursor fits the labelled compound.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `MSBNK-MPI_for_Chemical_Ecology-CE000233` | Cis-Zeatin-riboside-[d5] | [M+H]+ | 357 | 352.1615 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000260` | isopentenyl-Adenosine-[d6] | [M+H]+ | 342 | 336.1666 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000307` | Trans-Zeatin-[d5] | [M+H]+ | 225 | 220.1193 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000316` | Trans-Zeatin-9-glucoside-[d5] | [M+H]+ | 387 | 382.1721 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000439` | isopentenyl-Adenine-[d6] | [M+H]+ | 210 | 204.1244 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000440` | Trans-Zeatin-riboside-o-glucoside-[d5] | [M+H]+ | 519 | 514.2144 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000523` | Trans-Zeatin-7-glucoside-[d5] | [M+H]+ | 387 | 382.1721 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000594` | isopentenyl-Adenine-7-glucoside-[d6] | [M+H]+ | 372 | 366.1772 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000604` | isopentenyl-Adenine-9-glucoside-[d6] | [M+H]+ | 372 | 366.1772 |  |  |
| `MSBNK-MPI_for_Chemical_Ecology-CE000621` | Trans-Zeatin-riboside-[d5] | [M+H]+ | 357 | 352.1615 |  |  |

## Exact-mass field (8,043)

The exact-mass field does not fit the monoisotopic mass of the formula. Often it holds the average molecular weight; the spectra are not affected, but tools that compute m/z values from this field are.

| Source | Average molecular weight | Other | Example |
|---|---|---|---|
| RIKEN | 5,083 | 0 | `MSBNK-RIKEN-PR310538` (12-Cytisineacetamide: 247.298 for C13H17N3O2) |
| RIKEN_ReSpect | 2,936 | 0 | `MSBNK-RIKEN_ReSpect-PS053605` (Glc(beta1-4)Glc(beta1-4)Glc: 504.438 for C18H32O16) |
| Eawag | 9 | 9 | `MSBNK-Eawag-EQ279404` (Losartan: 421.15436 for C22H23ClN6O) |
| NILU | 4 | 0 | `MSBNK-NILU-NL0285` (1,3 Cyclohexanedione: 112.13 for C6H8O2) |
| CPU | 0 | 1 | `MSBNK-CPU-ACYL_PAS_000002` (Trimethoxybenzoic_acid_acylat…: 339.2158 for C15H34N4O) |
| Eawag_Additional_Specs | 1 | 0 | `MSBNK-Eawag_Additional_Specs-ETS00116` (1-Methoxymethylbenzotriazole: 163.1766 for C8H9N3O) |

## Strong peaks far above the precursor (600)

Peaks of at least 5 % more than 10 Da above the precursor cannot be fragments of a singly charged precursor: another ion was isolated as well, the spectrum belongs to another precursor, or the precursor is multiply charged (check this first for peptides and other large molecules).

| Spectrum | Name | Precursor | Peaks far above | Strongest |
|---|---|---|---|---|
| `MSBNK-MPI_for_Chemical_Ecology-CE000606` | DP5 | 851.2639 | 74 | 83 % |
| `MSBNK-mFam-MC02_000670` | Guaiacol | 125.0604 | 48 | 100 % |
| `MSBNK-mFam-MC02_000786` | Salicyluric acid | 196.0612 | 48 | 77 % |
| `MSBNK-mFam-MC02_000780` | Hippuric acid | 180.0662 | 35 | 66 % |
| `MSBNK-mFam-MC02_000682` | Scyllitol | 181.0714 | 33 | 100 % |
| `MSBNK-mFam-MC02_000743` | Pyrogallol | 127.0397 | 31 | 100 % |
| `MSBNK-mFam-MC02_000669` | Guaiacol | 125.0604 | 30 | 100 % |
| `MSBNK-mFam-MC02_000680` | Ribitol | 153.0765 | 29 | 100 % |
| `MSBNK-mFam-MC02_000652` | 4-Methylcatechol | 125.0604 | 28 | 100 % |
| `MSBNK-mFam-MC02_000673` | Isoeugenol | 165.0917 | 27 | 90 % |
| `MSBNK-mFam-MC21_000750` | L-Aspartic acid | 309.0316 | 26 | 16 % |
| `MSBNK-mFam-MC02_000661` | Erythritol | 123.0659 | 25 | 100 % |
| `MSBNK-mFam-MC02_000697` | Homovanillic acid | 183.0659 | 25 | 87 % |
| `MSBNK-mFam-MC02_000698` | Homovanillic acid | 183.0659 | 24 | 100 % |
| `MSBNK-mFam-MC02_000674` | Isoeugenol | 165.0917 | 24 | 63 % |
| `MSBNK-mFam-MC02_000012` | Adipic acid | 147.0659 | 23 | 100 % |
| `MSBNK-mFam-MC02_000744` | Pyrogallol | 127.0397 | 21 | 100 % |
| `MSBNK-mFam-MC02_000532` | 11-deoxy Prostaglandin F2-alpha | 339.2537 | 21 | 100 % |
| `MSBNK-mFam-MC02_000664` | Galactitol | 183.087 | 21 | 100 % |
| `MSBNK-mFam-MC02_000872` | Hypotaurine | 110.0278 | 21 | 100 % |
| `MSBNK-mFam-MC02_000676` | L-Arabitol | 153.0765 | 21 | 100 % |
| `MSBNK-mFam-MC02_000792` | 2,4-Diaminobutyric acid | 119.0822 | 21 | 55 % |
| `MSBNK-Metabolon-MT000043` | ADSGEGDFXAEGGGVR | 769 | 21 | 46 % |
| `MSBNK-mFam-MC02_000854` | D-Lysine | 147.1135 | 21 | 20 % |
| `MSBNK-mFam-MC02_000684` | Sorbitol | 183.087 | 20 | 97 % |

*575 more in the CSV.*

## Intensity at impossible masses (1,084)

At least 10 % of the intensity lies at masses that no fragment of the stated compound can have: their mass defect (the part after the decimal point) is outside the range its atoms allow. Such peaks are electronic noise, ions of another compound isolated together with the precursor, or m/z values that are off (poor calibration); if the strongest peaks or the precursor itself are among them, the spectrum may belong to another compound.

| Spectrum | Name | Source | Precursor | Share of the intensity |
|---|---|---|---|---|
| `MSBNK-RIKEN-PR100416` | DL-3,4-Dihydroxymandelic acid | RIKEN | 185.045 | 100 % |
| `MSBNK-RIKEN-PR300396` | Cyclo-prolylglycine | RIKEN | 155.0815 | 100 % |
| `MSBNK-RIKEN-PR301654` | 4-Aminoantipyrin | RIKEN | 204.1131 | 100 % |
| `MSBNK-RIKEN-PR303024` | cis-Cinnamic acid | RIKEN | 149.0597 | 100 % |
| `MSBNK-RIKEN-PR303494` | 7-Methylsulfenylheptyl isothiocyanate | RIKEN | 204.0875 | 100 % |
| `MSBNK-mFam-MC09_000203` | Sageone | mFam | 319.1296 | 100 % |
| `MSBNK-mFam-MC09_000204` | Sageone | mFam | 335.1045 | 100 % |
| `MSBNK-mFam-MC10_000006` | Acetyl CoA | mFam | 810.1333 | 100 % |
| `MSBNK-mFam-MC10_000007` | Acetyl CoA | mFam | 810.1332 | 100 % |
| `MSBNK-mFam-MC10_000008` | Acetyl CoA | mFam | 810.1331 | 100 % |
| `MSBNK-mFam-MC10_000009` | Acetyl CoA | mFam | 810.1331 | 100 % |
| `MSBNK-mFam-MC10_000012` | Biotin | mFam | 245.0949 | 100 % |
| `MSBNK-mFam-MC10_000076` | ATP | mFam | 508.0029 | 100 % |
| `MSBNK-mFam-MC10_000093` | FAD | mFam | 786.1652 | 100 % |
| `MSBNK-mFam-MC10_000123` | Phenol Red | mFam | 355.0635 | 100 % |
| `MSBNK-mFam-MC10_000124` | Phenol Red | mFam | 355.0636 | 100 % |
| `MSBNK-mFam-MC10_000133` | CoenzymeA | mFam | 768.122 | 100 % |
| `MSBNK-mFam-MC10_000134` | CoenzymeA | mFam | 768.1221 | 100 % |
| `MSBNK-mFam-MC10_000136` | CoenzymeA | mFam | 768.1231 | 100 % |
| `MSBNK-mFam-MC10_000160` | Argininosuccinic acid | mFam | 291.13 | 100 % |
| `MSBNK-mFam-MC10_000162` | Folic acid | mFam | 442.1477 | 100 % |
| `MSBNK-mFam-MC10_000163` | Folic acid | mFam | 442.1472 | 100 % |
| `MSBNK-mFam-MC10_000165` | Folic acid | mFam | 442.1469 | 100 % |
| `MSBNK-mFam-MC10_000180` | GSSG | mFam | 613.1602 | 100 % |
| `MSBNK-mFam-MC10_000181` | GSSG | mFam | 613.1599 | 100 % |

*1,059 more in the CSV.*

## How the checks work

- **Precursor m/z:** the m/z expected from the compound (formula, else InChI or SMILES) and the adduct (precursor type, else the last word of the name). Tolerance 0.03 Da + 30 ppm; 0.6 Da for ion traps, triple quadrupoles and precursors given with at most one decimal. The charge follows from the adduct.
- **What would fit instead:** a common adduct, the M+1 isotope, [M]+ for a permanent cation, or a missing isotope label. The M+2/M+4 peak of Cl/Br compounds counts as fitting.
- **What the peaks show:** whether the spectrum has an ion at the stated precursor or at the expected m/z (≥ 1 % relative intensity).
- **Strong peaks far above the precursor:** relative intensity ≥ 5 %, more than 10 Da above the precursor.
- **Intensity at impossible masses:** every element shifts the mass away from a whole number by a fixed amount (H +0.0078, N +0.0031, O −0.0051, Cl −0.031 …). A fragment keeps some of the compound's atoms, so its mass defect lies between the sum of all negative and the sum of all positive shifts, plus the adduct ion or a proton; ± 0.012 for one hydrogen more or less and an isotope, and 20 ppm (at least 0.005) for the measurement. Peaks up to 2.5 Da above the precursor are counted. Only high-resolution spectra with peak m/z to more than two decimals, singly charged.
- Hand-checked results for MassBank and GNPS, and why model-only flags are weaker evidence: https://github.com/Agredo/PeakPerplexity

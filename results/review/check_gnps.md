# Library check: gnps.mgf

Written by `peakperplexity check` on 2026-12-10. Every finding below means *look here*, not *wrong*: it says that two pieces of information in a record do not fit together, or that peaks cannot come from the stated precursor. How the checks work: end of this report.

## Summary

| | Spectra | Share of the checked spectra |
|---|---|---|
| Read | 16,032 | |
| Checked (positive mode, MS2) | 13,681 | |
| Precursor m/z checkable (compound and adduct readable) | 9,831 | 71.9 % |
| Precursor m/z does not fit compound and adduct | 681 | 5.0 % |
| Precursor m/z fits another adduct | 103 | 0.75 % |
| M+1 isotope peak as precursor | 18 | 0.13 % |
| Permanent cation labelled with an adduct (fits [M]+) | 400 | 2.9 % |
| *Not counted:* M+2/M+4 isotope peak of a Cl/Br compound as precursor (common practice) | 53 | 0.39 % |
| Strong peaks (≥ 5 %) more than 10 Da above the precursor | 780 | 5.7 % |
| ≥ 10 % of the intensity at masses no fragment of the compound can have (of 9,269 high-resolution spectra that could be judged) | 1,631 | 11.9 % |

## By source

Source: the contributor of a MassBank accession, otherwise the submitter or PI of the record.

| Source | Checked | Precursor findings | Exact-mass findings | Strong peaks far above precursor | Intensity at impossible masses |
|---|---|---|---|---|---|
| mwang87 | 2,507 | 132 | 0 | 81 | 594 |
| sed14011 | 482 | 449 | 0 | 0 | 12 |
| mpanitchpakdi | 1,858 | 9 | 0 | 112 | 316 |
| jzemlin | 642 | 12 | 0 | 25 | 94 |
| philipwi | 135 | 52 | 0 | 33 | 33 |
| loi032 | 160 | 4 | 0 | 33 | 46 |
| Stephane | 210 | 0 | 0 | 16 | 58 |
| lfnothias | 484 | 33 | 0 | 21 | 12 |
| jdwatrou | 270 | 44 | 0 | 9 | 11 |
| GDOUMZY | 51 | 27 | 0 | 0 | 34 |
| shaq | 59 | 42 | 0 | 9 | 5 |
| mcruesemann | 80 | 10 | 0 | 28 | 9 |
| tal_lk | 272 | 2 | 0 | 17 | 23 |
| rsilva | 242 | 33 | 0 | 1 | 7 |
| trl1 | 23 | 18 | 0 | 18 | 5 |
| djgonzalez | 37 | 0 | 0 | 35 | 0 |
| viqqikurnianda | 25 | 11 | 0 | 8 | 14 |
| pdorrestein | 39 | 0 | 0 | 29 | 0 |
| wangkang | 167 | 0 | 0 | 4 | 20 |
| negarg | 49 | 7 | 0 | 4 | 10 |
| 10mauriz | 51 | 2 | 0 | 15 | 3 |
| quinnr | 87 | 0 | 0 | 15 | 5 |
| simonremy | 20 | 20 | 0 | 0 | 0 |
| OrlaneL | 70 | 1 | 0 | 12 | 6 |
| cib619 | 176 | 6 | 0 | 11 | 2 |
| evgenia_glukhov | 50 | 12 | 0 | 2 | 5 |
| kirchhoo | 103 | 12 | 0 | 3 | 3 |
| PeterMichael | 10 | 5 | 0 | 4 | 8 |
| jhonantony | 7 | 7 | 0 | 3 | 7 |
| RReher | 140 | 14 | 0 | 0 | 2 |

*210 more sources with findings in the CSV.*

## Precursor m/z does not fit compound and adduct (681)

The stated precursor m/z fits neither the compound with the stated adduct nor a common alternative. If the spectrum has an ion at the stated precursor, the compound, its structure or the adduct may be wrong; if it has one at the expected m/z, the stated precursor value may be wrong.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `CCMSLIB00000424790` | Emodin M+H | [M+H]+ | 271.006 | 271.0601 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00006126981` | Austinol M+H | [M+H]+ | 443.206 | 459.2013 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00006126982` | Dehydroaustin M+H | [M+H]+ | 458.194 | 499.1963 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00005724025` | Dereplicator Identification - Antibiotic_CDA… | [M+2H]+ | 740.27 | 748.2679 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00005724028` | Dereplicator Identification - E'CDA3b' M+2H | [M+2H]+ | 788.25 | 743.2757 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00004680103` | euphodendroidin J M+H | [M+H]+ | 695.264 | 693.2906 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00004680116` | 12-O-[deca-2Z,4E-dienoyl]-13-isobutyroyloxy-… | [M+Na]+ | 589.31 | 591.3292 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00004680121` | euphodendroidin W M+Na | [M+Na]+ | 637.262 | 587.2827 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00005467638` | 2-[7-acetyloxy-5-chloro-3-[(1E,3E)-3,5-dimet… | [M+H]+ | 462.304 | 462.1678 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00004678664` | N,N-Dimethyltryptamine M+H | [M+H]+ | 189.206 | 189.1386 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00004678666` | Bufotenine M+H | [M+H]+ | 205.213 | 205.1335 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00004722155` | 4-Bromo-2,5-dimethoxyphenethylamine M+H | [M+H]+ | 256.136 | 260.0281 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00004722181` | Methamphetamine M+H | [M+H]+ | 150.277 | 150.1277 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00012183965` | epi-aszonalenin A(10-30V+20V) M+H | [M+H]+ | 416.405 | 416.1969 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00012183966` | Territrem C(10-30V+20V) M+H | [M+H]+ | 513.101 | 513.2119 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00012183967` | Territrem B(10-30V) M+H | [M+H]+ | 527.468 | 527.2276 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00012183968` | Territrem B(10-30V+20V) M+H | [M+H]+ | 527.087 | 527.2276 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00012183970` | benzaldehyde, 4-hydroxy-3-(3-methyl-2-buten-… | [M+H]+ | 191.253 | 191.1067 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00012183971` | benzaldehyde, 4-hydroxy-3-(3-methyl-2-buten-… | [M+H]+ | 191.253 | 191.1067 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00012183973` | epi-aszonalenin A(10-30V+20V) M+H | [M+H]+ | 416.405 | 416.1969 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00012183974` | epi-aszonalenin A(10-30V) M+H | [M+H]+ | 416.436 | 416.1969 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00012183975` | Territrem C(10-30V+15V) M+H | [M+H]+ | 513.875 | 513.2119 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00012183976` | Territrem C(10-30V+20V) M+H | [M+H]+ | 513.101 | 513.2119 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00012183980` | Questin(10-30V+20V) M+H | [M+H]+ | 285.254 | 285.0757 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00012183984` | 4'-hydroxy-6,7-dimethoxyisoflavone(10-30V+20… | [M+H]+ | 299.426 | 299.0914 |  | ions at both m/z (two precursors isolated together?) |

*656 more in the CSV.*

## Precursor m/z fits another adduct (103)

The precursor m/z fits another common adduct than the stated one.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `CCMSLIB00000424776` | Ginkgolide B M+H | [M+H]+ | 447.126 | 425.1442 | [M+Na]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00013582697` | Nicotianamine (NA) M+H | [M+H]+ | 303 | 304.1503 | [M]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00004679271` | 12-deoxy-5beta-hydroxy-phorbol-13-hexadecano… | [M+Na]+ | 625.408 | 609.4126 | [M+K]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00005721068` | Sydonic acid M+H | [M+H]+ | 266.16 | 267.1591 | [M]+ | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00000839969` | Monactin M+Na | [M+Na]+ | 751 | 773.4446 | [M+H]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00000839970` | Nonactin M+Na | [M+Na]+ | 736.9 | 759.4290 | [M+H]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00000839971` | Dinactin M+Na | [M+Na]+ | 765 | 787.4603 | [M+H]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00001059692` | medermycin M+H | [M+H]+ | 457.174 | 458.1809 | [M]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00000579932` | Massetolide E M+H | [M+H]+ | 1112 | 1112.6813 | [M]+ | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00000579933` | Massetolide H M+H | [M+H]+ | 1154 | 1154.7283 | [M]+ | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00000579934` | Viscosin M+H | [M+H]+ | 1126 | 1126.6970 | [M]+ | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00000577873` | Strombine M+H | [M+H]+ | 147.06 | 148.0604 | [M]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00005723378` | Okadaic acid (+Na) M+H | [M+H]+ | 827.454 | 805.4733 | [M+Na]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00010011955` | 3-heptanone-EI-GC-Au M+H | [M+H]+ | 114 | 115.1117 | [M]+ | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00013558436` | 4-methoxydalbergione M+NH4 | [M+NH4]+ | 255.102 | 272.1281 | [M+H]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00012060267` | Canangalia H M+H | [M+H]+ | 249.185 | 285.2060 | [M+H-2H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00012475060` | Khookerianic acid C M+H | [M+H]+ | 309.185 | 327.1955 | [M+H-H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00016382065` | Arjunolic acid M+H | [M+H]+ | 511.339 | 489.3575 | [M+Na]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00005467948` | Tyrosine conjugated deoxycholic acid putativ… | [M+H-H2O]+ | 556.364 | 538.3527 | [M+H]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00005725504` | 1-{1,4-dimethyl-2,8-dioxabicyclo[3.2.1]octan… | [M+H]+ | 470.363 | 471.3707 | [M]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00000001604` | Thalassospiramide B M+H | [M+H]+ | 1084.59 | 1062.6122 | [M+Na]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00000001609` | Cyanosporaside B M+H | [M+H]+ | 440.088 | 418.1052 | [M+Na]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00000001613` | Cyclomarin D M+H | [M+H]+ | 995.598 | 1013.6070 | [M+H-H2O]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00000001614` | Cyclomarin D M+H | [M+H]+ | 1035.59 | 1013.6070 | [M+Na]+ | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00000001703` | Denticulatin_B M+H | [M+H]+ | 396 | 397.2949 | [M]+ | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |

*78 more in the CSV.*

## M+1 isotope peak as precursor (18)

The precursor m/z is about 1.003 above the expected one: the M+1 isotope peak was taken as precursor.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `CCMSLIB00005720205` | FR900359 M+Na | [M+Na]+ | 1025.52 | 1024.5213 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00005720211` | FR3 M+Na | [M+Na]+ | 1039.54 | 1038.5370 |  | spectrum has an ion at the expected m/z, none at the stated precursor: the stated precurs… |
| `CCMSLIB00012176225` | Aphrocallistin A/B M+H | [M+H]+ | 541.038 | 540.0478 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00012176226` | Aphrocallistin C M+H | [M+H]+ | 527.022 | 526.0322 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00005716851` | Siomycin_A/Sporangiomycin M+H | [M+H]+ | 1649.45 | 1648.4683 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00010012766` | Dereplicator Identification - BK_10_!BK_101A… | [M+H]+ | 1022.69 | 1021.6907 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00000425007` | Microviridin M M+H | [M+H]+ | 1778.83 | 1777.8220 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00004679183` | Discorhabdin M+H | [M+H]+ | 541.85 | 540.8631 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00004679184` | 3-Dihydrodiscorhabdin C M+H | [M+H]+ | 465.96 | 464.9682 |  | spectrum has an ion at the stated precursor, none at the expected m/z: compound, structur… |
| `CCMSLIB00004752915` | 14-bromo-7,8-dehydrodiscorhabdin C (+2 isoto… | [M+H]+ | 539.84 | 538.8474 |  | ions at both m/z (two precursors isolated together?) |
| `CCMSLIB00005716857` | Sphaericin M+H | [M+H]+ | 2157.12 | 2156.1116 |  |  |
| `CCMSLIB00000839294` | Lomaiviticin E M+2H | [M+2H]+ | 684.29 | 683.2685 |  |  |
| `CCMSLIB00000072180` | Plipastatin-C17-Val M+H | [M+H]+ | 1505.86 | 1504.8549 |  |  |
| `CCMSLIB00000072184` | Plipastatin-C17-Val M+K | [M+K]+ | 1543.81 | 1542.8108 |  |  |
| `CCMSLIB00000072187` | Plipastatin-C17-Val M+Na | [M+Na]+ | 1527.83 | 1526.8369 |  |  |
| `CCMSLIB00000006887` | Surfactin C13 M+H+Na | [M+H+Na]+ | 516.87 | 515.8242 |  |  |
| `CCMSLIB00000006892` | Surfactin C14 M+H+Na | [M+H+Na]+ | 523.87 | 522.8320 |  |  |
| `CCMSLIB00000006903` | Valinomycin M+Na | [M+Na]+ | 1134.64 | 1133.6204 |  |  |

## Permanent cation labelled with an adduct (fits [M]+) (400)

A permanently charged compound (charged structure) is labelled with an adduct such as [M+H]+; the precursor is [M]+. A labelling slip; the spectrum is probably fine.

| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |
|---|---|---|---|---|---|---|
| `CCMSLIB00012183954` | Lichenysin C13 M+H | [M+H]+ | 1007.68 | 1008.6829 | [M]+ |  |
| `CCMSLIB00005788056` | discorhabdin L M+H | [M+H]+ | 352.053 | 353.0829 | [M]+ |  |
| `CCMSLIB00012183952` | 6[(Z)-2-carboxyvinyl]-hydroxyhexanoic acid-a… | [M+H]+ | 542.273 | 543.2463 | [M]+ |  |
| `CCMSLIB00012183953` | 6[(E)-2-carboxyvinyl]-hydroxyhexanoic acid-a… | [M+H]+ | 542.261 | 543.2463 | [M]+ |  |
| `CCMSLIB00012184007` | 6[(E)-2-carboxyvinyl]-hydroxyhexanoic acid-a… | [M+H]+ | 542.262 | 543.2463 | [M]+ |  |
| `CCMSLIB00012194285` | 6[(Z)-2-carboxyvinyl]-hydroxyhexanoic acid-a… | [M+H]+ | 542.203 | 543.2463 | [M]+ |  |
| `CCMSLIB00012194286` | 6[(E)-2-carboxyvinyl]-hydroxyhexanoic acid-a… | [M+H]+ | 542.203 | 543.2463 | [M]+ |  |
| `CCMSLIB00004679361` | 2-Ethyl-1,5-dimethyl-3,3-diphenylpyrrolinium… | [M+H]+ | 278.19 | 279.1982 | [M]+ |  |
| `CCMSLIB00015631049` | Lact-2-TBD M+H | [M+H]+ | 386.05 | 387.0577 | [M]+ |  |
| `CCMSLIB00004680092` | Diphenhydramine-N-glucuronide M+H | [M+H]+ | 432.201 | 433.2095 | [M]+ |  |
| `CCMSLIB00000531504` | Koranimine M+H | [M+H]+ | 804.502 | 805.5096 | [M]+ |  |
| `CCMSLIB00005489303` | tetra(methoxymethyl)melamine (putative) M+H | [M+H]+ | 303.173 | 304.1854 | [M]+ |  |
| `CCMSLIB00005489305` | hexamethylolmelamine pentamethyl ether (puta… | [M+H]+ | 377.213 | 378.2221 | [M]+ |  |
| `CCMSLIB00008851523` | N,N-dimethyl-proline-proline betaine M+H | [M+H]+ | 241.155 | 242.1625 | [M]+ |  |
| `CCMSLIB00000072175` | Phosphocholine M+H | [M+H]+ | 184.078 | 185.0811 | [M]+ |  |
| `CCMSLIB00014205779` | Benzoyl-carnitine M+H | [M+H]+ | 266.138 | 267.1465 | [M]+ |  |
| `CCMSLIB00014205780` | Phenylacetyl-carnitine M+H | [M+H]+ | 280.154 | 281.1622 | [M]+ |  |
| `CCMSLIB00014205781` | Phenylpropionyl-carnitine M+H | [M+H]+ | 294.17 | 295.1778 | [M]+ |  |
| `CCMSLIB00009919257` | Berberine M+H | [M+H]+ | 336.123 | 337.1309 | [M]+ |  |
| `CCMSLIB00013579925` | N-Methylcorydine M+H | [M+H]+ | 356.186 | 357.1935 | [M]+ |  |
| `CCMSLIB00004684233` | Anandamide O phosphorylcholine from Mulder B… | [M+H]+ | 513.345 | 514.3530 | [M]+ |  |
| `CCMSLIB00008851521` | Choline M+H | [M+H]+ | 104.107 | 105.1148 | [M]+ |  |
| `CCMSLIB00005436461` | Sarasinoside N M+H | [M+H]+ | 965.553 | 966.5659 | [M]+ |  |
| `CCMSLIB00005436467` | Sarasinoside C1 M+H | [M+H]+ | 1097.6 | 1098.6081 | [M]+ |  |
| `CCMSLIB00005691897` | 7'-hydroxy-N-geranyl-L-glutamic acid  M+H | [M+H]+ | 300.184 | 301.1884 | [M]+ |  |

*375 more in the CSV.*

## Strong peaks far above the precursor (780)

Peaks of at least 5 % more than 10 Da above the precursor cannot be fragments of a singly charged precursor: another ion was isolated as well, the spectrum belongs to another precursor, or the precursor is multiply charged (check this first for peptides and other large molecules).

| Spectrum | Name | Precursor | Peaks far above | Strongest |
|---|---|---|---|---|
| `CCMSLIB00011430297` | isoquercetin M+H | 465.104 | 342 | 57 % |
| `CCMSLIB00011430287` | isoquercetin M+H | 465.104 | 335 | 21 % |
| `CCMSLIB00011430296` | isoquercetin M+H | 465.104 | 333 | 32 % |
| `CCMSLIB00011430295` | isoquercetin M+H | 465.104 | 325 | 12 % |
| `CCMSLIB00011430285` | isoquercetin M+H | 465.104 | 324 | 100 % |
| `CCMSLIB00011430292` | isoquercetin M+H | 465.104 | 311 | 27 % |
| `CCMSLIB00011430289` | isoquercetin M+H | 465.104 | 304 | 6 % |
| `CCMSLIB00011430294` | isoquercetin M+H | 465.104 | 287 | 13 % |
| `CCMSLIB00010012057` | Vanillic acid M+H | 169.05 | 256 | 70 % |
| `CCMSLIB00005723674` | 10-isothiocyanato-4-amorphene [C16H25NS] M+H | 264.147 | 205 | 7 % |
| `CCMSLIB00005723612` | Axisonitrile 3 [C16H25N] M+H | 232.15 | 189 | 8 % |
| `CCMSLIB00005723580` | 3-isocyanobisabolane-8,10-diene [C16H25N] M+H | 232.15 | 177 | 13 % |
| `CCMSLIB00005723978` | 10-isocyano-4-amorphene [C16H25N] M+H | 232.15 | 177 | 13 % |
| `CCMSLIB00000075343` | SLI-2138 M+H | 1072 | 172 | 37 % |
| `CCMSLIB00005723701` | acanthellin-1 [C16H25N] M+H | 232.15 | 171 | 6 % |
| `CCMSLIB00005723652` | 3-Isocyanobisabolane-8,10-diene [C16H25N] M+H | 232.15 | 154 | 6 % |
| `CCMSLIB00010012058` | linarin M+H | 593.187 | 149 | 70 % |
| `CCMSLIB00005723704` | 1-Isocyano-4-amorphene [C16H25N] M+H | 232.15 | 140 | 6 % |
| `CCMSLIB00005723705` | 11-Isothiocyano-7bH-eudesm-5-ene [C16H25NS] … | 264.147 | 122 | 6 % |
| `CCMSLIB00005720904` | 2-1 M+H | 1067 | 113 | 15 % |
| `CCMSLIB00018115840` | Subtortin B M+H | 651.187 | 110 | 19 % |
| `CCMSLIB00000007083` | dehydrohaliclocyclin F dial M+H | 304.226 | 106 | 25 % |
| `CCMSLIB00000007085` | dehydrohaliclocyclin F dial M+H | 304.226 | 105 | 35 % |
| `CCMSLIB00010011915` | Vanillic acid M+H | 169.069 | 103 | 100 % |
| `CCMSLIB00000424869` | Cholesterol M+H | 387.3 | 103 | 48 % |

*755 more in the CSV.*

## Intensity at impossible masses (1,631)

At least 10 % of the intensity lies at masses that no fragment of the stated compound can have: their mass defect (the part after the decimal point) is outside the range its atoms allow. Such peaks are electronic noise, ions of another compound isolated together with the precursor, or m/z values that are off (poor calibration); if the strongest peaks or the precursor itself are among them, the spectrum may belong to another compound.

| Spectrum | Name | Source | Precursor | Share of the intensity |
|---|---|---|---|---|
| `CCMSLIB00000001685` | Carmaphycin A_enone M+H | mwang87 | 501 | 100 % |
| `CCMSLIB00000081285` | Genistein M+Na | rsilva | 293.167 | 100 % |
| `CCMSLIB00000424982` | Spongiacidin C M+H | philipwi | 244.959 | 100 % |
| `CCMSLIB00000424984` | Spongiacidin C M+Na | philipwi | 269.004 | 100 % |
| `CCMSLIB00005720275` | Daidzin M+H | tsmoe | 417.731 | 100 % |
| `CCMSLIB00005879264` | Rauwolscine M+H | caroline | 355.195 | 100 % |
| `CCMSLIB00009919026` | berbine M+H | liuyaxiong | 337.131 | 100 % |
| `CCMSLIB00013583148` | TYROSINE M+Na | jzemlin | 204.063 | 100 % |
| `CCMSLIB00013583301` | N_ALPHA_ACETYLLYSINE M+K | jzemlin | 227.079 | 100 % |
| `CCMSLIB00000477995` | Scutellarein M+H | evgenia_glukhov | 287.14 | 100 % |
| `CCMSLIB00000477991` | Apigenin M+H | evgenia_glukhov | 271.24 | 99 % |
| `CCMSLIB00005720274` | Acarbose M+H | tsmoe | 646.921 | 99 % |
| `CCMSLIB00000006877` | Citrinin M+H | mwang87 | 251.09 | 99 % |
| `CCMSLIB00000001717` | Neodysidenin M+H | mwang87 | 544 | 97 % |
| `CCMSLIB00000424838` | Tjipanazole A1 M+H | philipwi | 327.238 | 96 % |
| `CCMSLIB00000001723` | Cryptomaldamide M+H | mwang87 | 399.5 | 96 % |
| `CCMSLIB00000001662` | Palmyrolide_A M+H | mwang87 | 338 | 95 % |
| `CCMSLIB00005723914` | h_14_19_norandrosterone M+Na | mpanitchpakdi | 299.198 | 94 % |
| `CCMSLIB00000001716` | Neodysidenin M+H | mwang87 | 548 | 94 % |
| `CCMSLIB00000001703` | Denticulatin_B M+H | mwang87 | 396 | 92 % |
| `CCMSLIB00000001585` | Tumonoic Acid I M+H | mwang87 | 498.1 | 92 % |
| `CCMSLIB00000579202` | Etamycin M+Na | dfloros | 901.467 | 92 % |
| `CCMSLIB00000001549` | Malyngamide C M+H | mwang87 | 456.1 | 91 % |
| `CCMSLIB00000001583` | Tumonoic Acid I M+H | mwang87 | 497.9 | 91 % |
| `CCMSLIB00000425003` | Smenospongiarine M+H | philipwi | 410.434 | 91 % |

*1,606 more in the CSV.*

## How the checks work

- **Precursor m/z:** the m/z expected from the compound (formula, else InChI or SMILES) and the adduct (precursor type, else the last word of the name). Tolerance 0.03 Da + 30 ppm; 0.6 Da for ion traps, triple quadrupoles and precursors given with at most one decimal. The charge follows from the adduct.
- **What would fit instead:** a common adduct, the M+1 isotope, [M]+ for a permanent cation, or a missing isotope label. The M+2/M+4 peak of Cl/Br compounds counts as fitting.
- **What the peaks show:** whether the spectrum has an ion at the stated precursor or at the expected m/z (≥ 1 % relative intensity).
- **Strong peaks far above the precursor:** relative intensity ≥ 5 %, more than 10 Da above the precursor.
- **Intensity at impossible masses:** every element shifts the mass away from a whole number by a fixed amount (H +0.0078, N +0.0031, O −0.0051, Cl −0.031 …). A fragment keeps some of the compound's atoms, so its mass defect lies between the sum of all negative and the sum of all positive shifts, plus the adduct ion or a proton; ± 0.012 for one hydrogen more or less and an isotope, and 20 ppm (at least 0.005) for the measurement. Peaks up to 2.5 Da above the precursor are counted. Only high-resolution spectra with peak m/z to more than two decimals, singly charged.
- Hand-checked results for MassBank and GNPS, and why model-only flags are weaker evidence: https://github.com/Agredo/PeakPerplexity

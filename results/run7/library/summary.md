# What PeakPerplexity finds in GNPS library (`results/run7`)

- 12,194 spectra, 1,306,703 peaks, of which 1,293,136 scored with m/z ≥ 50 (the base peak is never scored). Scoring: three passes per window (mode i3).
- Cleaning rule v1 as `clean` v1.1: removed if p(noise) > threshold or bits > 14.3; peaks with ≥ 5 % intensity only flagged for review.

| | Default (0.5) | `--max-noise 0.9` |
|---|---|---|
| Peaks removed | 54.1 % | 25.6 % |
| Their share of the intensity | 4.5 % | 2.4 % |
| Strong peaks flagged for review | 15,445 | 15,445 |

- Median share of peaks removed per spectrum (0.9): 10.7 %.
- Spectra with at least one strong peak flagged for review: 3,991.
- Spectra with a peak more than 1 Da above the precursor: 7,093.

| Relative intensity | Peaks | Removed (0.5) | Removed (0.9) | Flagged for review |
|---|---|---|---|---|
| < 0.1 % | 293,903 | 100.0 % | 68.6 % | 0.0 % |
| 0.1–1 % | 490,112 | 75.3 % | 20.0 % | 0.0 % |
| 1–5 % | 312,296 | 11.5 % | 10.1 % | 0.0 % |
| ≥ 5 % | 196,825 | 0.0 % | 0.0 % | 7.8 % |

| Instrument class | Spectra | Median peaks | Peaks removed (0.5) | Peaks removed (0.9) | Median per spectrum (0.9) | Spectra with review peaks |
|---|---|---|---|---|---|---|
| Ion trap | 373 | 51 | 61.5 % | 36.8 % | 27.4 % | 197 |
| Orbitrap/FT | 5,999 | 77 | 60.1 % | 29.7 % | 11.0 % | 1,597 |
| QTOF/TOF | 5,705 | 139 | 48.9 % | 21.7 % | 9.5 % | 2,126 |
| Triple quad | 76 | 28 | 44.0 % | 22.5 % | 12.4 % | 47 |
| other | 41 | 49 | 58.9 % | 36.6 % | 35.7 % | 24 |

## Most noise (share of peaks removed, --max-noise 0.9; spectra with ≥ 20 scored peaks)

| Spectrum | Name | Instrument | Peaks | Removed | Below 0.1 % |
|---|---|---|---|---|---|
| `CCMSLIB00005720289` | Rhoifolin M+H | LC-ESI-Ion Trap | 28 | 26 (96.3 %) | 20 |
| `CCMSLIB00004681475` | Propionyl-Albicidin M+H | LC-ESI-Orbitrap | 200 | 191 (96.0 %) | 184 |
| `CCMSLIB00006112505` | 2,3-bis[octadec-9-enoyloxy]propyl octadec-11-enoat | LC-ESI-qTof | 200 | 189 (95.0 %) | 187 |
| `CCMSLIB00005884264` | GUANOSINE 5'-DIPHOSPHOGLUCOSE - 30.0 eV M+H | ESI-Orbitrap | 200 | 189 (95.0 %) | 158 |
| `CCMSLIB00005884265` | GUANOSINE 5'-DIPHOSPHOGLUCOSE - 40.0 eV M+H | ESI-Orbitrap | 200 | 188 (94.5 %) | 131 |
| `CCMSLIB00000071747` | L-a-phosphatidylinositol (18:2/16:0) M+NH4 | DI-ESI-Hybrid Ft | 200 | 188 (94.5 %) | 186 |
| `CCMSLIB00000078672` | 16:0 PE (1,2-dipalmitoyl-sn-glycero-3-phosphoethan | LC-ESI-Ion Trap | 200 | 187 (94.0 %) | 194 |
| `CCMSLIB00006112520` | 3-hydroxy-2-stearamidooctadec-4-en-1-yl (2-(trimet | LC-ESI-qTof | 200 | 186 (93.5 %) | 188 |
| `CCMSLIB00000078670` | 16:0 PS (1,2-dihexadecanoyl-sn-glycero-3-phospho-L | LC-ESI-Ion Trap | 200 | 186 (93.5 %) | 188 |
| `CCMSLIB00005884745` | ADENOSINE 5'-DIPHOSPHORIBOSE - 60.0 eV M+H | ESI-Orbitrap | 200 | 186 (93.5 %) | 190 |
| `CCMSLIB00005884529` | GUANOSINE 5'-DIPHOSPHO-D-MANNOSE - 40.0 eV M+H | ESI-Orbitrap | 200 | 186 (93.5 %) | 30 |
| `CCMSLIB00005884528` | GUANOSINE 5'-DIPHOSPHO-D-MANNOSE - 30.0 eV M+H | ESI-Orbitrap | 200 | 185 (93.0 %) | 40 |
| `CCMSLIB00005884198` | 2'-DEOXYGUANOSINE 5'-MONOPHOSPHATE - 20.00 eV M+H | ESI-Orbitrap | 170 | 157 (92.9 %) | 156 |
| `CCMSLIB00005884266` | GUANOSINE 5'-DIPHOSPHOGLUCOSE - 50.0 eV M+H | ESI-Orbitrap | 200 | 184 (92.5 %) | 130 |
| `CCMSLIB00005884491` | GUANOSINE 5'-MONOPHOSPHATE - 20.0 eV M+H | ESI-Orbitrap | 200 | 184 (92.5 %) | 191 |

## Strong but implausible peaks (flagged for review)

| Spectrum | Name | Instrument | Peaks | Flagged | Highest bits among them | Peak above precursor |
|---|---|---|---|---|---|---|
| `CCMSLIB00010012058` | linarin M+H | LC-ESI-qTof | 200 | 101 | 22.5 | yes |
| `CCMSLIB00010012057` | Vanillic acid M+H | LC-ESI-qTof | 200 | 85 | 24.7 | yes |
| `CCMSLIB00000223918` | PSM2_GIIKFIKGLIEKFTGK M+H | LC-ESI-Ion Trap | 200 | 73 | 21.0 | yes |
| `CCMSLIB00000223919` | PSM2_GIIKFIKGLIEKFTGK M+H | LC-ESI-Ion Trap | 200 | 73 | 21.0 | yes |
| `CCMSLIB00000478560` | Azithromycin M+Na | LC-ESI-qTof | 200 | 71 | 23.3 | yes |
| `CCMSLIB00003134485` | test1 M+H | LC-ESI-qTof | 200 | 70 | 21.7 | yes |
| `CCMSLIB00018115840` | Subtortin B M+H | LC-ESI-qTof | 200 | 69 | 23.4 | yes |
| `CCMSLIB00000424869` | Cholesterol M+H | LC-ESI-qTof | 200 | 67 | 25.1 | yes |
| `CCMSLIB00018115836` | Subtortin A M+H-H2O | LC-ESI-qTof | 200 | 65 | 24.7 | yes |
| `CCMSLIB00004679231` | Dehydrosoyasaponin M+H | LC-ESI-qTof | 200 | 63 | 21.2 | yes |
| `CCMSLIB00018115839` | Subtortin B M+H-H2O | LC-ESI-qTof | 189 | 62 | 23.5 | yes |
| `CCMSLIB00010129208` | Stigmene L M+H | LC-ESI-qTof | 189 | 60 | 18.2 | yes |
| `CCMSLIB00010129234` | Stigmene J  M+H | LC-ESI-qTof | 200 | 58 | 21.0 | yes |
| `CCMSLIB00000070281` | Aerothionin (2Br79/2Br81) M+Na | LC-ESI-qToF | 149 | 55 | 22.5 | yes |
| `CCMSLIB00005721043` | Salinosporamide A M+H | LC-ESI-qTof | 200 | 54 | 27.3 | yes |

![Overview](figures/library_overview.png)

![Examples](figures/library_examples.png)

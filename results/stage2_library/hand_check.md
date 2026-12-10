# Run 10b: hand check of the spectra to look at first

The 30 spectra listed at the end of [`summary.md`](summary.md): stated structure ranked low by FLARE (percentile below
0.37, at least 10 candidates) and no match among other contributors' spectra of the same compound and adduct (best
cosine < 0.3). Each MassBank spectrum was compared by eye with the three most similar spectra of the same compound from
other contributors, and screened for two things that need no model: the share of the intensity at masses that no
organic ion can have (mass defect above 0.00115 · m/z + 0.06 and below −0.15), and the share above the precursor. The
two GNPS spectra were not checked (the GNPS file was not available locally).

**Result: 19 of 28 MassBank spectra show a real problem or very likely one, 7 are explained by an extreme collision
energy, 2 are unclear.**

| Verdict | Spectra | What it is |
|---|---|---|
| Problem: noise spectrum | 7 | mFam: N-octanoyl-, N-hexanoyl- and two N-butyryl-L-homoserine lactone, serotonin, ornithine, L-arginine (`MSBNK-mFam-MC20_001858`, `MC20_001841`, `MC20_001818`, `MC20_001814`, `MC23_000679`, `MC20_001906`, `MC20_001590`). 32–48 % of the intensity at chemically impossible masses (e.g. 59.6033, 92.5225, 134.8280 in the L-arginine spectrum); explained intensity 14–48 %. |
| Problem: wrong adduct or precursor | 2 | mFam trehalose (`MSBNK-mFam-MC02_001092`, `MC02_001091`), stated [M+H]+ at 343.124: the strongest peak is [M+Na]+ at 365.106, 22 Da above the precursor (32–49 % of the intensity above the precursor). |
| Problem: artifacts around the precursor | 1 | RIKEN D-(+)-trehalose (`MSBNK-RIKEN-PR100127`): base peak 343.0549 with satellites at 342.9413, 343.1771 and 343.6185 next to the true precursor 343.1240; explained intensity 26 %. |
| Very likely wrong compound or spectrum | 9 | Simazine, Athens Univ (`MSBNK-Athens_Univ-AU314101`, `AU314105`, 40/50 eV): base peak 145.0635 without chlorine pattern, none of the simazine fragments that 47 other spectra share (68.024, 96.056, 104.001, 124.087, 132.033). Phenylbutazone, Athens Univ (`AU115804`, `AU115805`): 266.131 and 279.125, none of the fragments of 26 other spectra (77.04, 92.05, 120.04, 188.11, 211.09) at the same energy. Cortisone, mFam (`MSBNK-mFam-MC22_000414`): base peak 285.167, none of the fragments of 77 other spectra (121.067, 163.116, 343.20). Ciclopirox, BAFG (`MSBNK-BAFG-CSL2311108920`): 120.956 and 166.960, mass defects that a C12H17NO2 compound cannot give, no precursor. Dodecylamine, LCSB (`MSBNK-LCSB-LU119504`–`506`): an iminium ion series (58.065, 72.081, 86.096, 100.112, 114.128 = CnH2n+2N+) as from a secondary or tertiary amine, where 17 other spectra of this primary amine show alkyl cations (43.054, 57.070, 71.086). |
| Explained by the collision energy | 7 | Very high energy, 140–150 eV (BAFG pindolol, baclofen, two doxorubicin; Eawag letrozole): only small fragments, while the other contributors measured at 10–60 eV. Very low energy, 6 V (RIKEN soyasaponin Bb, two spectra): nearly only the precursor. |
| Unclear | 2 | mFam maltose [M+Na]+ (`MSBNK-mFam-MC21_000508`, explained intensity 51 %; the other spectra are at 10 eV and show only the precursor). BGC Munich trehalose (`MSBNK-BGC_Munich-RP014901`: 163.060 and 325.115 fit, 188.070, 191.991 and 203.150 do not; the other trehalose spectra are themselves faulty). |

What this shows:
- The combination finds real problems that no single check was built for: 9 spectra that very likely belong to another
  compound, which the checks without the model (run 8) cannot see because their precursor fits.
- Extreme collision energies are the main source of false alarms, for FLARE and for the comparison with other
  contributors alike. Comparing only spectra of similar energy, or leaving out spectra above 100 eV, would remove them.
- Many of the clear problems (noise spectra, [M+Na]+ above the precursor) would also be found by simple checks: the
  share of intensity at impossible masses (a possible new check without a model) and strong peaks above the precursor
  (already in `check`).

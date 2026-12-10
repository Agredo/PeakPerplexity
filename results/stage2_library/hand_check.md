# Run 10b: hand check of the spectra to look at first

The spectra listed at the end of [`summary.md`](summary.md): stated structure ranked low by FLARE (percentile below
0.37, at least 10 candidates) and no match among other contributors' spectra of the same compound and adduct at a
similar collision energy (best cosine < 0.3). All 26 are from MassBank. Each was compared by eye with the most similar
spectra of the same compound from other contributors, and screened for two things that need no model: the share of the
intensity at masses that no fragment of the compound can have, and peaks above the precursor.

**Result: 24 of 26 show a real problem or very likely one, 2 are unclear.** An earlier version of the list, before
spectra were compared only at similar energies, also contained 7 spectra whose differences came from extreme collision
energies (140–150 eV or 6 V) and 2 that came from ion-trap CID or from a random choice of comparison spectra; those
are gone.

| Verdict | Spectra | What it is |
|---|---|---|
| Very likely another compound | 13 | **Phenylbutazone**, Athens Univ (`MSBNK-Athens_Univ-AU115804`, `AU115805`, 40/50 eV): 266.131 and 279.125, none of the fragments that other contributors find at the same energy (77.05, 92.05, 120.05, 188.11, 211.09). **Simazine**, Athens Univ (`AU314101`, `AU314105`): base peak 145.064 without chlorine pattern, none of the simazine fragments (68.024, 96.056, 104.001, 124.087, 132.033). **Dodecylamine**, LCSB (`MSBNK-LCSB-LU119504`–`506`): iminium ions (58.065, 72.081, 86.096, 100.112, 114.128 = CnH2n+2N+) as from a secondary or tertiary amine; the primary amine gives alkyl cations (41.04, 43.05, 57.07). **Cortisone**, mFam (`MSBNK-mFam-MC22_000414`): base peak 285.167, none of the fragments of the other spectra (121.067, 163.116, 343.20). **Ciclopirox**, BAFG (`MSBNK-BAFG-CSL2311108920`): 120.956 and 166.960, masses a C12H17NO2 compound cannot give, no precursor. **Thiamethoxam**, mFam (`MSBNK-mFam-MC07_000108`): none of the chlorothiazole fragments (131.966, 133.962) of the other spectra. **Nitrofurantoin**, ACES_SU (`MSBNK-ACES_SU-AS000405`): no fragment in common with Eawag's spectra at a similar energy (95.037, 139.014, 168.041, 222.038). **4-Chlorophenylurea**, LCSB (`MSBNK-LCSB-LU129802`): base peak 157.018 and the dimethylcarbamoyl ion 72.044 (as from monuron); the other spectra show 93.057, 126.011, 128.026. **Citrulline**, mFam (`MSBNK-mFam-MC20_001041`): only aromatic fragments (50.016, 51.024, 53.003, 63.024), although citrulline has no ring; the same pattern as an mFam tyramine spectrum. |
| Precursor missing, one foreign ion | 4 | **Tyramine**, MPI for Chemical Ecology (`MSBNK-MPI_for_Chemical_Ecology-CE000015`–`018`, 35–70 eV): at every energy a single ion at 120.0442 and noise at impossible masses (52.9108, 54.2074, 83.5805 …); no precursor at 138.091 and none of the tyramine fragments (121.065, 103.054, 93.070). |
| Noise or shifted masses | 7 | mFam: serotonin, ornithine, L-arginine, two N-butyryl-L-homoserine lactone (`MC23_000679`, `MC20_001906`, `MC20_001590`, `MC20_001818`, `MC20_001814`): 45–72 % of the intensity at chemically impossible masses (e.g. 59.6033, 92.5225, 134.8280). Methyl 4-aminobutyrate and hippurate (`MC23_000647`, `MC23_000609`): peaks at impossible masses (59.6714, 77.4452, 105.4272) and the main ions 0.01–0.02 Da off (118.0958 for 118.0863, 180.0838 for 180.0655). |
| Unclear | 2 | Isotretinoine, Eawag (`MSBNK-Eawag-EQ01098709`, HCD 80 %): strongly fragmented (202.078, 115.054, 91.054), plausible for a polyene at high energy; the comparison spectra are QTOF. Tramadol, BAFG (`MSBNK-BAFG-CSL2311095885`, 60 eV): base peak 58.072, near the known dimethyliminium fragment 58.065; the other contributor shows larger fragments (121.06, 144.06). |

What this shows:
- FLARE together with spectra of other contributors at a similar energy points to real problems: 24 of 26.
- 13 spectra very likely belong to another compound although their precursor fits, which the checks of run 8 cannot see.
- 11 of the 26 have at least 8 % of their intensity at impossible masses, so the check without a model finds them too.

# Run 13: noise without the model? Intensity above the floor and chemistry

*Computed in 124 s, no model.*

- No model is run: the features come from the stored peaks of runs 4 and 5 (m/z, relative intensity, precursor m/z). The DreaMS bits are those of runs 4 and 5 (exact, one hidden peak per pass).
- *Intensity above the floor*: log10 of the intensity over the weakest peak of the same spectrum. *Chemistry*: mass defect against the precursor's, whether the loss to the precursor and the mass differences to heavier peaks are possible for a neutral CHNOPS formula, links by common neutral losses and 13C isotopes (tolerance 0.003 Da + 10 ppm). No formula or structure is used.
- *Rule v2 candidate*: logistic regression on ten such features (no bits), fitted on the run-4 groups, portable like rule v1. *Boosting*: gradient boosting on all features, to see how much they carry.

## 1. Real noise: replicate groups

Fitted on the run-4 MassBank groups (268 groups, 8107 singletons / 24541 reproducible peaks), tested unchanged on the run-5 groups. Singleton = found in no other replicate; reproducible = found in at least half of the others; scored peaks with m/z ≥ 50 (as in runs 4 and 5). *Caught at 5 %*: share of the singletons removed when 5 % of the reproducible peaks are removed.

| Features | Model | Run 4 (CV by group) | MassBank, new groups (run 5): AUC | GNPS (run 5): AUC | MassBank, new groups (run 5): caught at 5 % | GNPS (run 5): caught at 5 % |
|---|---|---|---|---|---|---|
| intensity alone | logistic | 0.805 | 0.786 | 0.771 | 20.3 % | 15.1 % |
| intensity + DreaMS bits (rule v1, refitted) | logistic | 0.852 | 0.835 | 0.832 | 39.1 % | 34.3 % |
| intensity + intensity above the floor | logistic | 0.839 | 0.831 | 0.851 | 23.8 % | 31.1 % |
| rule v2 candidate: intensity, floor, chemistry (logistic, no model) | logistic | 0.880 | 0.872 | 0.876 | 43.8 % | 37.8 % |
| rule v2 candidate + DreaMS bits (logistic) | logistic | 0.887 | 0.878 | 0.880 | 46.9 % | 39.2 % |
| gradient boosting: intensity context + chemistry (no model) | gb | 0.903 | 0.890 | 0.858 | 47.3 % | 35.2 % |
| gradient boosting: intensity context + DreaMS bits | gb | 0.894 | 0.879 | 0.850 | 45.7 % | 33.3 % |
| gradient boosting: intensity context + chemistry + DreaMS bits | gb | 0.908 | 0.893 | 0.861 | 49.1 % | 38.1 % |

Test groups: MassBank, new groups (run 5): 243 groups, 6849 singletons / 24288 reproducible; GNPS (run 5): 31 groups, 3729 singletons / 9398 reproducible.

| Difference in AUC (95 % interval, groups resampled) | MassBank, new groups (run 5) | GNPS (run 5) |
|---|---|---|
| rule_v2 - rule_v1 | +0.038 (+0.029 to +0.047) | +0.044 (+0.016 to +0.072) |
| gb_chem - gb_bits | +0.011 (+0.007 to +0.014) | +0.007 (-0.009 to +0.021) |
| gb_all - gb_chem | +0.003 (+0.001 to +0.004) | +0.003 (-0.002 to +0.009) |
| rule_v2_bits - rule_v2 | +0.006 (+0.003 to +0.008) | +0.004 (-0.001 to +0.011) |
| floor - rule_v1 | -0.004 (-0.015 to +0.008) | +0.019 (-0.005 to +0.048) |

**By intensity** (AUC within the range):

| Data | Range | Singletons / reproducible | Bits alone | Rule v1 (intensity + bits) | Rule v2 candidate (no model) | Boosting, no model | Boosting + bits |
|---|---|---|---|---|---|---|---|
| MassBank, new groups (run 5) | < 1 % | 4596 / 6256 | 0.705 | 0.728 | 0.781 | 0.799 | 0.807 |
| MassBank, new groups (run 5) | 1–5 % | 2151 / 11564 | 0.694 | 0.739 | 0.831 | 0.867 | 0.868 |
| MassBank, new groups (run 5) | ≥ 5 % | 102 / 6468 | 0.635 | 0.710 | 0.834 | 0.877 | 0.870 |
| GNPS (run 5) | < 1 % | 3390 / 5146 | 0.775 | 0.775 | 0.830 | 0.805 | 0.811 |
| GNPS (run 5) | 1–5 % | 305 / 2521 | 0.696 | 0.728 | 0.832 | 0.788 | 0.790 |
| GNPS (run 5) | ≥ 5 % | 34 / 1731 | 0.642 | 0.608 | 0.805 | 0.777 | 0.799 |

**By instrument class:**

| Data | Class | Singletons / reproducible | Intensity | Rule v1 | Rule v2 candidate | Boosting, no model | Boosting + bits |
|---|---|---|---|---|---|---|---|
| MassBank, new groups (run 5) | QTOF/TOF | 6387 / 21484 | 0.791 | 0.841 | 0.874 | 0.892 | 0.895 |
| MassBank, new groups (run 5) | Orbitrap/FT | 433 / 2576 | 0.807 | 0.815 | 0.846 | 0.858 | 0.858 |
| GNPS (run 5) | QTOF/TOF | 3632 / 9223 | 0.774 | 0.835 | 0.880 | 0.862 | 0.865 |
| GNPS (run 5) | Orbitrap/FT | 97 / 175 | 0.589 | 0.678 | 0.645 | 0.654 | 0.672 |

**Rule v2 candidate** (logistic, raw units; `rule_v2_candidate.json`): intercept -5.852; `li` -1.464; `li_floor` -3.034; `log_n_peaks` +1.638; `abs_md_dev` +1.453; `loss_out_capped` +55.042; `loss_impossible` -0.945; `bad_diff_share0` +0.479; `iso_parent` -0.711; `links` -0.198; `good_link_int` -0.194.

| Feature | Meaning |
|---|---|
| `li` | log10 relative intensity (floor 0.1 %) |
| `li_floor` | log10(intensity / weakest peak of the spectrum) |
| `log_n_peaks` | log10 number of peaks in the spectrum |
| `abs_md_dev` | |mass defect − precursor mass defect × m/z / precursor m/z| (Da) |
| `loss_out_capped` | distance of the loss to the precursor from the CHNOPS band (Da, capped at 0.05) |
| `loss_impossible` | loss to the precursor more than 0.002 Da outside the CHNOPS band (0/1) |
| `bad_diff_share0` | share of mass differences < 150 Da to heavier peaks outside the CHNOPS band (0 if none) |
| `iso_parent` | a stronger peak 1.00336 Da below (this peak is a 13C isotope) (0/1) |
| `links` | number of common neutral losses linking the peak to heavier and lighter peaks |
| `good_link_int` | log10(0.001 + summed relative intensity of heavier peaks linked by a possible loss < 150 Da) |

**Calibration of the rule v2 candidate** (predicted p(noise) vs. observed share of singletons):

| p(noise) | MassBank, new groups (run 5): peaks, predicted, observed | GNPS (run 5): peaks, predicted, observed |
|---|---|---|
| 0.0–0.1 | 13887, 0.03, 0.03 | 4266, 0.03, 0.02 |
| 0.1–0.2 | 3984, 0.15, 0.13 | 1048, 0.15, 0.07 |
| 0.2–0.3 | 3022, 0.25, 0.23 | 772, 0.25, 0.11 |
| 0.3–0.4 | 2549, 0.35, 0.31 | 620, 0.35, 0.18 |
| 0.4–0.5 | 2169, 0.45, 0.39 | 592, 0.45, 0.22 |
| 0.5–0.6 | 1714, 0.55, 0.48 | 541, 0.55, 0.29 |
| 0.6–0.7 | 1206, 0.65, 0.61 | 569, 0.65, 0.35 |
| 0.7–0.8 | 761, 0.75, 0.63 | 662, 0.75, 0.40 |
| 0.8–0.9 | 694, 0.85, 0.76 | 1015, 0.85, 0.50 |
| 0.9–1.0 | 1151, 0.96, 0.93 | 3042, 0.96, 0.70 |

**What carries the boosted model without bits** (permutation importance, drop in AUC on the run-5 MassBank groups):

| Feature | Drop in AUC |
|---|---|
| `li_floor` | 0.1392 |
| `li` | 0.0459 |
| `log_n_peaks` | 0.0250 |
| `md_dev` | 0.0156 |
| `li_median` | 0.0085 |
| `links_down` | 0.0070 |
| `links_up` | 0.0067 |
| `mz_share` | 0.0065 |
| `good_link_int` | 0.0049 |
| `rank_share` | 0.0041 |

![Real noise: singletons removed against reproducible peaks removed](figures/replicates.png)

## 2. Added peaks (synthetic, run 4)

Added vs. original peaks in the same spectra (scored peaks, m/z ≥ 50), pooled ROC-AUC. The chemistry features get **no intensity**: added noise peaks copy the spectrum's own intensities, weak noise peaks are weak by construction. *Chemistry*: gradient boosting on the chemistry features, 2-fold cross-validation by source spectrum; *without position*: the same without m/z relative to the precursor. *Position alone*: lower m/z relative to the precursor = more suspicious. Single features need no fitting.

| Data | Added | Added / original peaks | DreaMS bits | Position alone | Chemistry without position | Chemistry | Chemistry + bits | \|mass-defect deviation\| alone |
|---|---|---|---|---|---|---|---|---|
| MassBank | + noise peaks | 3595 / 15183 | 0.951 | 0.401 | 0.958 | 0.964 | 0.975 | 0.911 |
| MassBank | + weak noise peaks (0.5–3 %) | 3601 / 15183 | 0.941 | 0.406 | 0.959 | 0.962 | 0.971 | 0.907 |
| MassBank | chimeric (2 molecules) | 11687 / 15183 | 0.515 | 0.567 | 0.656 | 0.689 | 0.687 | 0.610 |
| GNPS | + noise peaks | 3436 / 27035 | 0.853 | 0.489 | 0.852 | 0.877 | 0.905 | 0.742 |
| GNPS | + weak noise peaks (0.5–3 %) | 3363 / 26839 | 0.878 | 0.489 | 0.859 | 0.876 | 0.924 | 0.741 |
| GNPS | chimeric (2 molecules) | 18004 / 26871 | 0.526 | 0.681 | 0.677 | 0.730 | 0.739 | 0.575 |
| GNPS gold | + noise peaks | 2476 / 21915 | 0.778 | 0.435 | 0.789 | 0.806 | 0.844 | 0.689 |
| GNPS gold | + weak noise peaks (0.5–3 %) | 2497 / 22111 | 0.856 | 0.447 | 0.791 | 0.807 | 0.899 | 0.693 |
| GNPS gold | chimeric (2 molecules) | 14136 / 22079 | 0.532 | 0.686 | 0.644 | 0.715 | 0.721 | 0.549 |

Caveats: the added noise peaks sit at uniformly random m/z, so their mass defect is random too. That is the easy case for a mass-defect check (as noted in runs 1 and 2), not a model of real noise. The chimeric peaks are real fragments of another library compound, but of a *random* one: its mass defect has nothing to do with the first precursor's, and its fragments all lie below that precursor (hence part of the signal from position alone). Co-isolated compounds lie within about 1 Da of the precursor and have similar mass defects; run 10a built such spectra on MassSpecGym and is the fairer test (not repeated here).

![Added peaks: DreaMS bits against the chemistry features](figures/added_peaks.png)


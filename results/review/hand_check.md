# Hand check of the review list and the metadata findings

See `scripts/hand_check.py` for how each finding was checked. Verdicts: *confirmed* (plain from the record or the peaks), *plausible*, *unclear*, *no independent evidence* (only the model's flags).

| Library | Verdict | Category | Spectra |
|---|---|---|---|
| GNPS | confirmed | adduct label | 420 |
| GNPS | confirmed | charge state | 22 |
| GNPS | confirmed | chimeric spectrum | 1 |
| GNPS | confirmed | peaks above precursor | 55 |
| GNPS | confirmed | placeholder or test entry | 4 |
| GNPS | confirmed | precursor value | 62 |
| GNPS | confirmed | precursor/compound | 165 |
| GNPS | no independent evidence | flagged peaks only | 149 |
| GNPS | plausible | charge state | 5 |
| GNPS | plausible | peaks above precursor | 89 |
| GNPS | plausible | precursor/compound | 176 |
| MassBank | confirmed | adduct label | 25 |
| MassBank | confirmed | exact-mass field | 6,176 |
| MassBank | confirmed | formula | 2 |
| MassBank | confirmed | formula/label | 10 |
| MassBank | confirmed | formula/structure | 1 |
| MassBank | confirmed | peaks above precursor | 6 |
| MassBank | confirmed | precursor value | 24 |
| MassBank | confirmed | precursor/compound | 7 |
| MassBank | confirmed | precursor/formula | 54 |
| MassBank | no independent evidence | flagged peaks only | 66 |
| MassBank | plausible | calibration | 1 |
| MassBank | plausible | peaks above precursor | 2 |
| MassBank | plausible | precursor value | 1 |
| MassBank | unclear | peaks above precursor | 1 |

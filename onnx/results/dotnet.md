# .NET port (PeakPerplexity.Net)

- Models: release `onnx-models-v2` (DreaMS INT8, INT4), release `ultrams-onnx-v1` (UltraMS FP16, INT8, INT4)
- Tests: success

```
12 leaf cases identical to Python
16 windows identical to Python (one and three passes)
6 UltraMS spectra: windows identical to Python
Passed PeakPerplexity.Tests.UltraMsTests.Domain_accepts_negative_mode_and_up_to_2000_for_UltraMS_only [6 ms]
Total tests: 62
UltraMS fp16: 369 peaks, max |.NET - Python ORT| = 1.16E-005 bits, mean |.NET - PyTorch| = 0.0005 bits
UltraMS int4: 369 peaks, max |.NET - Python ORT| = 1.92E-005 bits, mean |.NET - PyTorch| = 0.2436 bits
UltraMS int8: 369 peaks, max |.NET - Python ORT| = 1.58E-005 bits, mean |.NET - PyTorch| = 0.0447 bits
UltraMS mona fp16: 6 spectra, max |.NET - Python ORT| = 3.10E-006, min cosine 1.000000
UltraMS mona int4: 6 spectra, max |.NET - Python ORT| = 4.23E-006, min cosine 1.000000
UltraMS mona int8: 6 spectra, max |.NET - Python ORT| = 2.62E-006, min cosine 1.000000
UltraMS search fp16: 6 spectra, max |.NET - Python ORT| = 7.45E-008, min cosine 1.000000
UltraMS search int4: 6 spectra, max |.NET - Python ORT| = 1.64E-007, min cosine 1.000000
UltraMS search int8: 6 spectra, max |.NET - Python ORT| = 7.45E-008, min cosine 1.000000
UltraMS unsupervised fp16: 6 spectra, max |.NET - Python ORT| = 1.05E-007, min cosine 1.000000
UltraMS unsupervised int4: 6 spectra, max |.NET - Python ORT| = 1.26E-007, min cosine 1.000000
UltraMS unsupervised int8: 6 spectra, max |.NET - Python ORT| = 8.94E-008, min cosine 1.000000
checks: 769 of 769 records identical to Python (411 with a precursor finding; impossible masses judged for 362, 82 with a finding)
fp8: model or vectors missing, skipped
int4, three passes: 237 peaks, max |.NET - Python ORT| = 2.65E-005 bits
int4: 237 peaks, max |.NET - Python ORT| = 1.62E-005 bits, mean |.NET - PyTorch| = 0.4640 bits
int8, three passes: 237 peaks, max |.NET - Python ORT| = 2.20E-005 bits
int8: 237 peaks, max |.NET - Python ORT| = 1.58E-005 bits, mean |.NET - PyTorch| = 0.0396 bits
rule v2: 13 spectra, 1151 peaks identical to Python (features max |.NET - Python| 4.4E-016, p(noise) 2.2E-016, decisions all equal)
rule v2: mass-defect band identical to Python (1201 nominal masses)
structures: 875 of 876 identical to RDKit
```

Command-line tool on the DreaMS examples (DreaMS INT8; UltraMS FP16, INT8 and INT4; clean --rule v2 without a model):

```
5 spectra scored with DreaMS (1 pass per window), 0 skipped, 7.9 s -> onnx/results/cli_example_scores_1pass.csv
5 spectra scored with DreaMS (3 passes per window), 0 skipped, 1.5 s -> onnx/results/cli_example_scores.csv
5 spectra cleaned: 15 of 173 peaks removed (8.7 %; 15 with p(noise) > 0.5, 0 more with bits > 14.3), 6 strong peaks flagged for review, 0 left unchanged, 0.7 s -> onnx/results/cli_example_cleaned.mgf
5 spectra cleaned with rule v2 (no model): 18 of 173 peaks removed (10.4 %; 18 with p(noise) > 0.5, 0 beyond the 200 most intense), 0 strong peaks flagged for review, 0 left unchanged, 0.2 s -> onnx/results/cli_example_cleaned_v2.mgf
5 spectra read, 5 checked (positive mode, MS2), 0 skipped; precursor m/z checkable for 5 (100.0 %).
       0  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
       0  spectra with strong peaks more than 10 Da above the precursor
       0  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (5 could be judged)
       2  spectra with strong peaks flagged by the model (clean v1.1 with --max-noise 0.9); 0 outside the model's domain
       0  spectra on the review list
5 rows, 1.5 s -> onnx/results/cli_example_check.csv
report -> onnx/results/cli_example_check.md
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 1.8 s -> onnx/results/cli_example_scores_ultrams_fp16.csv
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 1.8 s -> onnx/results/cli_example_scores_ultrams_int8.csv
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 1.9 s -> onnx/results/cli_example_scores_ultrams_int4.csv
5 spectra read, 5 checked (positive mode, MS2), 0 skipped; precursor m/z checkable for 5 (100.0 %).
       0  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
       0  spectra with strong peaks more than 10 Da above the precursor
       0  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (5 could be judged)
0 rows, 0.1 s -> tool_check.csv
5 spectra cleaned with rule v2 (no model): 18 of 173 peaks removed (10.4 %; 18 with p(noise) > 0.5, 0 beyond the 200 most intense), 0 strong peaks flagged for review, 0 left unchanged, 0.2 s -> tool_clean_v2.mgf
```

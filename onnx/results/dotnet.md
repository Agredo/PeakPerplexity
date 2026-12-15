# .NET port (PeakPerplexity.Net)

- Models: release `onnx-models-v2` (DreaMS INT8, INT4), release `ultrams-onnx-v1` (UltraMS FP16, INT8, INT4)
- Tests: success

```
12 leaf cases identical to Python
16 windows identical to Python (one and three passes)
6 UltraMS spectra: windows identical to Python
Passed PeakPerplexity.Tests.UltraMsTests.Domain_accepts_negative_mode_and_up_to_2000_for_UltraMS_only [8 ms]
Total tests: 58
UltraMS fp16: 369 peaks, max |.NET - Python ORT| = 1.38E-005 bits, mean |.NET - PyTorch| = 0.0005 bits
UltraMS int4: 369 peaks, max |.NET - Python ORT| = 2.14E-005 bits, mean |.NET - PyTorch| = 0.2436 bits
UltraMS int8: 369 peaks, max |.NET - Python ORT| = 1.33E-005 bits, mean |.NET - PyTorch| = 0.0447 bits
UltraMS mona fp16: 6 spectra, max |.NET - Python ORT| = 3.10E-006, min cosine 1.000000
UltraMS mona int4: 6 spectra, max |.NET - Python ORT| = 5.25E-006, min cosine 1.000000
UltraMS mona int8: 6 spectra, max |.NET - Python ORT| = 2.62E-006, min cosine 1.000000
UltraMS search fp16: 6 spectra, max |.NET - Python ORT| = 8.38E-008, min cosine 1.000000
UltraMS search int4: 6 spectra, max |.NET - Python ORT| = 1.49E-007, min cosine 1.000000
UltraMS search int8: 6 spectra, max |.NET - Python ORT| = 7.45E-008, min cosine 1.000000
UltraMS unsupervised fp16: 6 spectra, max |.NET - Python ORT| = 8.01E-008, min cosine 1.000000
UltraMS unsupervised int4: 6 spectra, max |.NET - Python ORT| = 1.34E-007, min cosine 1.000000
UltraMS unsupervised int8: 6 spectra, max |.NET - Python ORT| = 1.15E-007, min cosine 1.000000
checks: 769 of 769 records identical to Python (411 with a precursor finding; impossible masses judged for 362, 82 with a finding)
fp8: model or vectors missing, skipped
int4, three passes: 237 peaks, max |.NET - Python ORT| = 2.89E-005 bits
int4: 237 peaks, max |.NET - Python ORT| = 2.68E-005 bits, mean |.NET - PyTorch| = 0.4640 bits
int8, three passes: 237 peaks, max |.NET - Python ORT| = 2.41E-005 bits
int8: 237 peaks, max |.NET - Python ORT| = 1.79E-005 bits, mean |.NET - PyTorch| = 0.0396 bits
structures: 875 of 876 identical to RDKit
```

Command-line tool on the DreaMS examples (DreaMS INT8; UltraMS FP16, INT8 and INT4):

```
5 spectra scored with DreaMS (1 pass per window), 0 skipped, 15.1 s -> onnx/results/cli_example_scores_1pass.csv
5 spectra scored with DreaMS (3 passes per window), 0 skipped, 1.4 s -> onnx/results/cli_example_scores.csv
5 spectra cleaned: 15 of 173 peaks removed (8.7 %; 15 with p(noise) > 0.5, 0 more with bits > 14.3), 6 strong peaks flagged for review, 0 left unchanged, 1.4 s -> onnx/results/cli_example_cleaned.mgf
5 spectra read, 5 checked (positive mode, MS2), 0 skipped; precursor m/z checkable for 5 (100.0 %).
       0  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
       0  spectra with strong peaks more than 10 Da above the precursor
       0  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (5 could be judged)
       2  spectra with strong peaks flagged by the model (clean v1.1 with --max-noise 0.9); 0 outside the model's domain
       0  spectra on the review list
5 rows, 1.5 s -> onnx/results/cli_example_check.csv
report -> onnx/results/cli_example_check.md
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 3.5 s -> onnx/results/cli_example_scores_ultrams_fp16.csv
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 3.6 s -> onnx/results/cli_example_scores_ultrams_int8.csv
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 4.0 s -> onnx/results/cli_example_scores_ultrams_int4.csv
5 spectra read, 5 checked (positive mode, MS2), 0 skipped; precursor m/z checkable for 5 (100.0 %).
       0  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
       0  spectra with strong peaks more than 10 Da above the precursor
       0  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (5 could be judged)
0 rows, 0.1 s -> tool_check.csv
```

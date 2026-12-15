# .NET port (PeakPerplexity.Net)

- Models: release `onnx-models-v2` (DreaMS INT8, INT4), release `ultrams-onnx-v1` (UltraMS FP16, INT8, INT4)
- Tests: success

```
12 leaf cases identical to Python
16 windows identical to Python (one and three passes)
6 UltraMS spectra: windows identical to Python
Passed PeakPerplexity.Tests.CheckTests.Adduct_not_understood(adduct: "M+Cl") [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_not_understood(adduct: "M+H-99") [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_not_understood(adduct: "M-H2O") [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_not_understood(adduct: "M-H2O-H") [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_shift(adduct: "M", mass: 100, mz: 99.999450999999993) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_shift(adduct: "M+2H", mass: 100, mz: 51.007275999999997) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_shift(adduct: "M+H", mass: 100, mz: 101.007276) [16 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_shift(adduct: "M+H-H20", mass: 100, mz: 82.996711000000005) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_shift(adduct: "M+H-H2O", mass: 100, mz: 82.996711000000005) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Adduct_shift(adduct: "M+Na", mass: 100, mz: 122.98921799999999) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Checks_match_python [117 ms]
Passed PeakPerplexity.Tests.CheckTests.Formula(formula: "C12H8Cl6", mass: 361.87571600000001, charge: 0, halogens: 6) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Formula(formula: "C5H14NO+", mass: 104.107539, charge: 1, halogens: 0) [28 ms]
Passed PeakPerplexity.Tests.CheckTests.Formula(formula: "C6H12O6", mass: 180.063388, charge: 0, halogens: 0) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Formula(formula: "[C15H23N6O5S]+", mass: 399.14506399999999, charge: 1, halogens: 0) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Formula_not_read(formula: "") [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Formula_not_read(formula: "C6H12O6D") [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Formula_not_read(formula: "glucose") [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Impossible_masses [5 ms]
Passed PeakPerplexity.Tests.CheckTests.Smiles(smiles: "C[N+](C)(C)CCO.[Cl-]", mass: 104.107539, charge: 1) [< 1 ms]
Passed PeakPerplexity.Tests.CheckTests.Smiles(smiles: "Cn1cnc2c1c(=O)n(C)c(=O)n2C", mass: 194.080376, charge: 0) [16 ms]
Passed PeakPerplexity.Tests.CheckTests.Smiles(smiles: "[2H]C([2H])([2H])N1C=NC2=C1C(=O)N(C)C(=O)N2C", mass: 197.09920600000001, charge: 0) [1 ms]
Passed PeakPerplexity.Tests.CheckTests.Smiles(smiles: "c1ccc2[nH]ccc2c1", mass: 117.057849, charge: 0) [29 ms]
Passed PeakPerplexity.Tests.CheckTests.Structures_match_rdkit [115 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Coefficients_match_python [6 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Probabilities_match_python [3 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Removal_reasons [5 ms]
Passed PeakPerplexity.Tests.UltraMsTests.Bits_match_python_onnxruntime(variant: "fp16") [23 s]
Passed PeakPerplexity.Tests.UltraMsTests.Bits_match_python_onnxruntime(variant: "int4") [18 s]
Passed PeakPerplexity.Tests.UltraMsTests.Bits_match_python_onnxruntime(variant: "int8") [26 s]
Passed PeakPerplexity.Tests.UltraMsTests.Domain_accepts_negative_mode_and_up_to_2000_for_UltraMS_only [13 ms]
Passed PeakPerplexity.Tests.UltraMsTests.Leaves_match_the_pretraining_targets [3 ms]
Passed PeakPerplexity.Tests.UltraMsTests.Neighbouring_leaves_across_interval_borders_use_the_neighbouring_conditions [< 1 ms]
Passed PeakPerplexity.Tests.UltraMsTests.Uniform_distribution_gives_reference_bits [< 1 ms]
Passed PeakPerplexity.Tests.UltraMsTests.Windows_and_passes_cover_every_peak_once [24 ms]
Passed PeakPerplexity.Tests.UltraMsTests.Windows_match_python [56 ms]
Passed PeakPerplexity.Tests.UnitTests.Classes_use_bankers_rounding_and_clamp [< 1 ms]
Passed PeakPerplexity.Tests.UnitTests.Groups_take_every_third_peak_by_mz [23 ms]
Passed PeakPerplexity.Tests.UnitTests.Large_spectra_are_split_into_windows_covering_every_peak_once [12 ms]
Passed PeakPerplexity.Tests.UnitTests.Reads_mgf_and_msp [14 ms]
Passed PeakPerplexity.Tests.UnitTests.Uniform_distribution_gives_reference_bits [3 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "fp8") [1 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int4") [30 s]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int8") [41 s]
Passed PeakPerplexity.Tests.VectorTests.Group_bits_match_python_onnxruntime(variant: "fp8") [1 ms]
Passed PeakPerplexity.Tests.VectorTests.Group_bits_match_python_onnxruntime(variant: "int4") [2 s]
Passed PeakPerplexity.Tests.VectorTests.Group_bits_match_python_onnxruntime(variant: "int8") [2 s]
Passed PeakPerplexity.Tests.VectorTests.Preprocessing_matches_python_exactly [15 ms]
Total tests: 48
UltraMS fp16: 369 peaks, max |.NET - Python ORT| = 1.16E-005 bits, mean |.NET - PyTorch| = 0.0005 bits
UltraMS int4: 369 peaks, max |.NET - Python ORT| = 1.92E-005 bits, mean |.NET - PyTorch| = 0.2436 bits
UltraMS int8: 369 peaks, max |.NET - Python ORT| = 1.58E-005 bits, mean |.NET - PyTorch| = 0.0447 bits
checks: 769 of 769 records identical to Python (411 with a precursor finding; impossible masses judged for 362, 82 with a finding)
fp8: model or vectors missing, skipped
int4, three passes: 237 peaks, max |.NET - Python ORT| = 2.65E-005 bits
int4: 237 peaks, max |.NET - Python ORT| = 1.62E-005 bits, mean |.NET - PyTorch| = 0.4640 bits
int8, three passes: 237 peaks, max |.NET - Python ORT| = 2.20E-005 bits
int8: 237 peaks, max |.NET - Python ORT| = 1.58E-005 bits, mean |.NET - PyTorch| = 0.0396 bits
structures: 875 of 876 identical to RDKit
```

Command-line tool on the DreaMS examples (DreaMS INT8; UltraMS FP16, INT8 and INT4):

```
5 spectra scored with DreaMS (1 pass per window), 0 skipped, 15.6 s -> onnx/results/cli_example_scores_1pass.csv
5 spectra scored with DreaMS (3 passes per window), 0 skipped, 1.6 s -> onnx/results/cli_example_scores.csv
5 spectra cleaned: 15 of 173 peaks removed (8.7 %; 15 with p(noise) > 0.5, 0 more with bits > 14.3), 6 strong peaks flagged for review, 0 left unchanged, 1.5 s -> onnx/results/cli_example_cleaned.mgf
5 spectra read, 5 checked (positive mode, MS2), 0 skipped; precursor m/z checkable for 5 (100.0 %).
       0  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
       0  spectra with strong peaks more than 10 Da above the precursor
       0  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (5 could be judged)
       2  spectra with strong peaks flagged by the model (clean v1.1 with --max-noise 0.9); 0 outside the model's domain
       0  spectra on the review list
5 rows, 1.6 s -> onnx/results/cli_example_check.csv
report -> onnx/results/cli_example_check.md
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 4.0 s -> onnx/results/cli_example_scores_ultrams_fp16.csv
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 3.9 s -> onnx/results/cli_example_scores_ultrams_int8.csv
5 spectra scored with UltraMS (7 passes per window), 0 skipped, 3.6 s -> onnx/results/cli_example_scores_ultrams_int4.csv
5 spectra read, 5 checked (positive mode, MS2), 0 skipped; precursor m/z checkable for 5 (100.0 %).
       0  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor
       0  spectra with strong peaks more than 10 Da above the precursor
       0  spectra with at least 10 % of the intensity at masses no fragment of the compound can have (5 could be judged)
0 rows, 0.1 s -> tool_check.csv
```

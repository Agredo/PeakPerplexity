# .NET port (PeakPerplexity.Net)

- Models: release `onnx-models-v1` (INT8, INT4)
- Tests: success

```
8 windows identical to Python (one and three passes)
Passed PeakPerplexity.Tests.NoiseRuleTests.Coefficients_match_python [< 1 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Probabilities_match_python [51 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Removal_reasons [107 ms]
Passed PeakPerplexity.Tests.UnitTests.Classes_use_bankers_rounding_and_clamp [< 1 ms]
Passed PeakPerplexity.Tests.UnitTests.Groups_take_every_third_peak_by_mz [126 ms]
Passed PeakPerplexity.Tests.UnitTests.Large_spectra_are_split_into_windows_covering_every_peak_once [9 ms]
Passed PeakPerplexity.Tests.UnitTests.Reads_mgf_and_msp [25 ms]
Passed PeakPerplexity.Tests.UnitTests.Uniform_distribution_gives_reference_bits [13 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "fp8") [2 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int4") [20 s]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int8") [25 s]
Passed PeakPerplexity.Tests.VectorTests.Group_bits_match_python_onnxruntime(variant: "fp8") [< 1 ms]
Passed PeakPerplexity.Tests.VectorTests.Group_bits_match_python_onnxruntime(variant: "int4") [164 ms]
Passed PeakPerplexity.Tests.VectorTests.Group_bits_match_python_onnxruntime(variant: "int8") [159 ms]
Passed PeakPerplexity.Tests.VectorTests.Preprocessing_matches_python_exactly [18 ms]
Total tests: 15
fp8: model or vectors missing, skipped
int4: 237 peaks, max |.NET - Python ORT| = 0.00E+000 bits, mean |.NET - PyTorch| = 0.4640 bits
int4: model v1 (one peak per pass), skipped
int8: 237 peaks, max |.NET - Python ORT| = 0.00E+000 bits, mean |.NET - PyTorch| = 0.0396 bits
int8: model v1 (one peak per pass), skipped
```

Command-line tool on the DreaMS examples (INT8 model):

```
5 spectra scored (1 pass per window), 0 skipped, 18.9 s -> onnx/results/cli_example_scores.csv
5 spectra cleaned: 19 of 173 peaks removed (11.0 %; 16 with p(noise) > 0.5, 3 more with bits > 14.3), 6 strong peaks flagged for review, 0 left unchanged, 17.8 s -> onnx/results/cli_example_cleaned.mgf
```

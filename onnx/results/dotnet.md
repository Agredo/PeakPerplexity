# .NET port (PeakPerplexity.Net)

- Models: release `onnx-models-v1` (INT8, INT4)
- Tests: success

```
8 windows identical to Python
Passed PeakPerplexity.Tests.NoiseRuleTests.Coefficients_match_python [< 1 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Probabilities_match_python [10 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Removal_reasons [37 ms]
Passed PeakPerplexity.Tests.UnitTests.Classes_use_bankers_rounding_and_clamp [38 ms]
Passed PeakPerplexity.Tests.UnitTests.Large_spectra_are_split_into_windows_covering_every_peak_once [10 ms]
Passed PeakPerplexity.Tests.UnitTests.Reads_mgf_and_msp [8 ms]
Passed PeakPerplexity.Tests.UnitTests.Uniform_distribution_gives_reference_bits [3 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "fp8") [1 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int4") [10 s]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int8") [12 s]
Passed PeakPerplexity.Tests.VectorTests.Preprocessing_matches_python_exactly [14 ms]
Total tests: 11
fp8: model or vectors missing, skipped
int4: 237 peaks, max |.NET - Python ORT| = 1.43E-005 bits, mean |.NET - PyTorch| = 0.4640 bits
int8: 237 peaks, max |.NET - Python ORT| = 1.10E-005 bits, mean |.NET - PyTorch| = 0.0396 bits
```

Command-line tool on the DreaMS examples (INT8 model):

```
5 spectra scored, 0 skipped, 9.6 s -> onnx/results/cli_example_scores.csv
5 spectra cleaned: 19 of 173 peaks removed (11.0 %; 16 with p(noise) > 0.5, 3 more with bits > 14.3), 6 strong peaks flagged for review, 0 left unchanged, 15.3 s -> onnx/results/cli_example_cleaned.mgf
```

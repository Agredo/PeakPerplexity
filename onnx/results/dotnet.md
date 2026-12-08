# .NET port (PeakPerplexity.Net)

- Models: release `onnx-models-v1` (INT8, INT4)
- Tests: success

```
8 windows identical to Python
Passed PeakPerplexity.Tests.NoiseRuleTests.Coefficients_match_python [< 1 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Probabilities_match_python [21 ms]
Passed PeakPerplexity.Tests.NoiseRuleTests.Removal_reasons [26 ms]
Passed PeakPerplexity.Tests.UnitTests.Classes_use_bankers_rounding_and_clamp [27 ms]
Passed PeakPerplexity.Tests.UnitTests.Large_spectra_are_split_into_windows_covering_every_peak_once [8 ms]
Passed PeakPerplexity.Tests.UnitTests.Reads_mgf_and_msp [9 ms]
Passed PeakPerplexity.Tests.UnitTests.Uniform_distribution_gives_reference_bits [11 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "fp8") [1 ms]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int4") [9 s]
Passed PeakPerplexity.Tests.VectorTests.Bits_match_python_onnxruntime(variant: "int8") [10 s]
Passed PeakPerplexity.Tests.VectorTests.Preprocessing_matches_python_exactly [15 ms]
Total tests: 11
fp8: model or vectors missing, skipped
int4: 237 peaks, max |.NET - Python ORT| = 1.43E-005 bits, mean |.NET - PyTorch| = 0.4640 bits
int8: 237 peaks, max |.NET - Python ORT| = 1.10E-005 bits, mean |.NET - PyTorch| = 0.0396 bits
```

Command-line tool on the DreaMS examples (INT8 model):

```
5 spectra scored, 0 skipped, 11.8 s -> onnx/results/cli_example_scores.csv
5 spectra cleaned: 25 of 173 peaks removed (14.5 %; 16 with p(noise) > 0.5, 9 more with bits > 14.3), 0 left unchanged, 7.1 s -> onnx/results/cli_example_cleaned.mgf
```

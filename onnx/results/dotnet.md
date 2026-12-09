# .NET port (PeakPerplexity.Net)

- Tests: success

```
16 windows identical to Python (one and three passes)
Total tests: 15
fp8, three passes: 237 peaks, max |.NET - Python ORT| = 1.78E-015 bits
fp8: 237 peaks, max |.NET - Python ORT| = 1.78E-015 bits, mean |.NET - PyTorch| = 0.1152 bits
int4, three passes: 237 peaks, max |.NET - Python ORT| = 1.78E-015 bits
int4: 237 peaks, max |.NET - Python ORT| = 7.11E-015 bits, mean |.NET - PyTorch| = 0.4640 bits
int8, three passes: 237 peaks, max |.NET - Python ORT| = 1.78E-015 bits
int8: 237 peaks, max |.NET - Python ORT| = 1.78E-015 bits, mean |.NET - PyTorch| = 0.0396 bits
```

Command-line tool on the DreaMS examples (INT8 model):

```
5 spectra scored (1 pass per window), 0 skipped, 6.2 s -> onnx/results/cli_example_scores_1pass.csv
5 spectra scored (3 passes per window), 0 skipped, 1.2 s -> onnx/results/cli_example_scores.csv
```

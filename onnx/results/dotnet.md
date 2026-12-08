# .NET port (PeakPerplexity.Net)

- Tests: success

```
8 windows identical to Python
Total tests: 8
fp8: 237 peaks, max |.NET - Python ORT| = 0.00E+000 bits, mean |.NET - PyTorch| = 0.1152 bits
int4: 237 peaks, max |.NET - Python ORT| = 0.00E+000 bits, mean |.NET - PyTorch| = 0.4640 bits
int8: 237 peaks, max |.NET - Python ORT| = 0.00E+000 bits, mean |.NET - PyTorch| = 0.0396 bits
```

Command-line tool on the DreaMS examples (INT8 model):

```
5 spectra scored, 0 skipped, 17.3 s -> onnx/results/cli_example_scores.csv
```

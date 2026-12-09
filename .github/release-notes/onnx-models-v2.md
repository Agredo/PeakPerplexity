ONNX models v2 for [PeakPerplexity](https://github.com/Agredo/PeakPerplexity): the DreaMS transformer **with its masked-peak head**, so that every peak of an MS/MS spectrum can be scored in bits ("how surprised is the model by this peak?").

**New in v2:** a row may hide several peaks at once (`mask_pos [batch, masks]`). With three passes per window (every third peak by m/z hidden together, `--passes 3`, the default of PeakPerplexity.Net) scoring is about 5 to 8 times faster at the same quality ([run 6](https://github.com/Agredo/PeakPerplexity#71-run-6-eight-times-faster-9-december-2026-latest)). With one hidden peak per row the models compute exactly what v1 did.

| File | Size | Mean deviation from PyTorch (bits), one / three passes | Noise detection AUC, one / three passes | Time per spectrum (Python ONNX Runtime), one / three passes | Use |
|---|---|---|---|---|---|
| `peakperplexity-dreams-int8.onnx` | 117 MB | 0.04 / 0.04 | 0.953 / 0.954 | 3.29 s / 0.66 s | **default** |
| `peakperplexity-dreams-int4.onnx` | 73 MB | 0.49 / 0.45 | 0.953 / 0.955 | 2.62 s / 0.35 s | when size matters |

*Reference: PyTorch in the same mode, 165 spectra, 5,496 peaks; PyTorch itself reaches AUC 0.953 / 0.954. Full report: [`onnx/results/verification.md`](https://github.com/Agredo/PeakPerplexity/blob/main/onnx/results/verification.md).*

**Inputs and outputs**
- `spec`: float32 `[batch, 61, 2]`: precursor token (m/z, intensity 1.1) followed by up to 60 peaks (m/z, intensity relative to the base peak), zero-padded; the masked peak has its m/z set to -1.
- `mask_pos`: int64 `[batch, masks]`: row indices of the masked peaks (pad with 0 and ignore those outputs).
- Output `log_probs`: float32 `[batch, masks, 20000]`: log-probabilities over m/z bins of 0.05 Da. Surprisal in bits = -logprob(bin of the true m/z) / ln 2.
- Only the weights are quantized; the computation runs in float32. The INT4 file uses the ONNX Runtime operator `MatMulNBits` (com.microsoft domain), so it needs ONNX Runtime ≥ 1.17.

**Usage in .NET** ([PeakPerplexity.Net](https://github.com/Agredo/PeakPerplexity/tree/main/dotnet)):

```bash
peakperplexity score library.mgf --model peakperplexity-dreams-int8.onnx --out scores.csv --peaks peaks.csv
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --review review.csv
```

**Attribution and license.** These files are derived from `ssl_model.ckpt` of **DreaMS** by Roman Bushuiev et al. (Pluskal lab), *Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS*, Nature Biotechnology 2025, downloaded from [Hugging Face `roman-bushuiev/DreaMS`](https://huggingface.co/roman-bushuiev/DreaMS) ([Zenodo record](https://zenodo.org/records/10997887)), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). **Changes:** the backbone and the masked-peak head `ff_out` were exported to ONNX (the optimizer states and the other heads were dropped), and the weights were quantized to INT8 and INT4. The models are therefore distributed under CC BY 4.0 as well. DreaMS code: [pluskal-lab/DreaMS](https://github.com/pluskal-lab/DreaMS), commit `dbec3a0`.

Built by the workflow run [`onnx-dotnet` #RUN_ID](https://github.com/Agredo/PeakPerplexity/actions/runs/RUN_ID) (commit `576bd13`).

ONNX models for [PeakPerplexity](https://github.com/Agredo/PeakPerplexity): the DreaMS transformer **with its masked-peak head**, so that every peak of an MS/MS spectrum can be scored in bits ("how surprised is the model by this peak?").

| File | Size | Mean deviation from PyTorch (bits) | Pearson r | Noise detection AUC | Use |
|---|---|---|---|---|---|
| `peakperplexity-dreams-int8.onnx` | 117 MB | 0.04 | 0.9999 | 0.953 | **default** |
| `peakperplexity-dreams-int4.onnx` | 73 MB | 0.49 | 0.991 | 0.953 | when size matters |

*Reference: PyTorch, 165 spectra, 5,496 peaks; PyTorch itself reaches AUC 0.953. Full report: [`onnx/results/verification.md`](https://github.com/Agredo/PeakPerplexity/blob/main/onnx/results/verification.md).*

**Inputs and outputs**
- `spec`: float32 `[batch, 61, 2]`: precursor token (m/z, intensity 1.1) followed by up to 60 peaks (m/z, intensity relative to the base peak), zero-padded; the masked peak has its m/z set to -1.
- `mask_pos`: int64 `[batch]`: row index of the masked peak.
- Output `log_probs`: float32 `[batch, 20000]`: log-probabilities over m/z bins of 0.05 Da. Surprisal in bits = -logprob(bin of the true m/z) / ln 2.
- Only the weights are quantized; the computation runs in float32. The INT4 file uses the ONNX Runtime operator `MatMulNBits` (com.microsoft domain), so it needs ONNX Runtime ≥ 1.17.

**Usage in .NET** ([PeakPerplexity.Net](https://github.com/Agredo/PeakPerplexity/tree/main/dotnet)):

```bash
peakperplexity score library.mgf --model peakperplexity-dreams-int8.onnx --out scores.csv --peaks peaks.csv
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-bits 14.3
```

**Attribution and license.** These files are derived from `ssl_model.ckpt` of **DreaMS** by Roman Bushuiev et al. (Pluskal lab), *Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS*, Nature Biotechnology 2025, downloaded from [Hugging Face `roman-bushuiev/DreaMS`](https://huggingface.co/roman-bushuiev/DreaMS) ([Zenodo record](https://zenodo.org/records/10997887)), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). **Changes:** the backbone and the masked-peak head `ff_out` were exported to ONNX (the optimizer states and the other heads were dropped), and the weights were quantized to INT8 and INT4. The models are therefore distributed under CC BY 4.0 as well. DreaMS code: [pluskal-lab/DreaMS](https://github.com/pluskal-lab/DreaMS), commit `dbec3a0`.

Built by the workflow run [`onnx-dotnet` #RUN_ID](https://github.com/Agredo/PeakPerplexity/actions/runs/RUN_ID) (commit `f1d5a22`).

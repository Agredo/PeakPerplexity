UltraMS ONNX models v1 for [PeakPerplexity](https://github.com/Agredo/PeakPerplexity): the **UltraMS** transformer encoder **with its masked-peak heads**, so that every peak of an MS/MS spectrum can be scored in bits ("how surprised is the model by this peak?"). Unlike the DreaMS models ([`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2)) they cover **both ion modes** and **m/z up to 2,000**, with up to 150 peaks per window.

| File | Size | Mean deviation from PyTorch (bits), 7 passes / one per pass | Noise detection AUC | Use |
|---|---|---|---|---|
| `peakperplexity-ultrams-fp16.onnx` | 412 MB | 0.001 / 0.001 | 0.944 | closest to PyTorch |
| `peakperplexity-ultrams-int8.onnx` | 210 MB | 0.044 / 0.056 | 0.945 | **default** |
| `peakperplexity-ultrams-int4.onnx` | 137 MB | 0.26 / 0.28 | 0.945 | when size matters |

*Reference: PyTorch, 125 spectra (5 DreaMS examples, 30 positive and 30 negative MassBank spectra, the same 60 with added noise peaks), 4,828 peaks; PyTorch itself reaches AUC 0.944. Full report: [`onnx/results_ultrams/verification.md`](https://github.com/Agredo/PeakPerplexity/blob/main/onnx/results_ultrams/verification.md). Benchmark against DreaMS on 7,913 spectra and on negative-mode spectra: [run 11](https://github.com/Agredo/PeakPerplexity#71-run-11-ultrams-instead-of-dreams-15-december-2026-latest). In short: UltraMS predicts real peaks far better than DreaMS (3.1 instead of 9.0 bits per peak), but finds noise no better; it also works in negative mode.*

**Inputs and outputs**
- `peaks`: float32 `[batch, peaks, 2]`: m/z and intensity relative to the largest peak (clipped to [0, 1]), sorted by m/z, at most 150 peaks; hidden peaks set to (0, 0).
- `attention_mask`: int64 `[batch, peaks]`: 1 for real peaks, 0 for padding.
- `precursor_mz`: float32 `[batch]`.
- `query_pos`: int64 `[batch, masks]`: positions of the hidden peaks in `peaks` (pad by repeating one and ignore those outputs).
- `leaf`: int64 `[batch, masks]`: the true leaf of each hidden peak, `floor(m) * 10 + round_half_even(fmod(m, 1) / 0.1)` clipped to 0..9 in the last digit, with m the float32 m/z (0 < m < 2000). It only conditions the finer levels on the true coarser intervals.
- Outputs (log-probabilities): `lp0` `[batch, masks, 200]` (10-Da interval), `lp1` `[batch, masks, 3, 10]` (1-Da interval, given the 10-Da interval below, at, and above the true one), `lp2` `[batch, masks, 3, 10]` (0.1-Da step, given the 1-Da interval below, at, and above the true one).
- Bits of the true leaf: −(lp0[l0] + lp1[1, l1] + lp2[1, l2]) / ln 2; tolerant bits add the two neighbouring leaves, which is why the neighbouring conditions are included. Reference code: [`scripts/ultrams_ref.py`](https://github.com/Agredo/PeakPerplexity/blob/main/scripts/ultrams_ref.py), .NET: [`UltraMs.cs`](https://github.com/Agredo/PeakPerplexity/blob/main/dotnet/src/PeakPerplexity/UltraMs.cs).
- Only the weights are reduced; the computation runs in float32. FP16 and INT8 turn their weights back into float32 (Cast, DequantizeLinear); with a recent ONNX Runtime set the session option `session.disable_quant_qdq = 1` for INT8, otherwise the runtime also rounds the activations to 8 bits. INT4 uses the ONNX Runtime operator `MatMulNBits` (com.microsoft domain). In INT8 and INT4 the m/z codebooks stay float32.

**Usage in .NET** ([PeakPerplexity.Net](https://github.com/Agredo/PeakPerplexity/tree/main/dotnet)): the tool recognizes the model by its inputs; 7 passes per window by default.

```bash
peakperplexity score library.msp --model peakperplexity-ultrams-int8.onnx --out scores.csv --peaks peaks.csv
```

`clean` and `check --model` still need the DreaMS model, because the cleaning rule is fitted on DreaMS bits.

**Attribution and license.** These files are derived from `model.pt` of **UltraMS** by Yifan Li, Yunhua Zhong, Pan Liu and Jun Xia, *Deciphering Molecular Language for Spectral Interpretation with a Foundation Model Pretrained on Repository-Wide Metabolomics Data* (bioRxiv 2026, [doi:10.64898/2026.11.14.766667](https://doi.org/10.64898/2026.11.14.766667)), downloaded from [Hugging Face `dsadd4/UltraMS-Unsupervised`](https://huggingface.co/dsadd4/UltraMS-Unsupervised) (revision `ecf8d5280f63cf068f8bd938761ab45d860b4e99`), code [Dsadd4/UltraMS](https://github.com/Dsadd4/UltraMS), licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) (copy attached as `LICENSE-UltraMS-Apache-2.0.txt`). **Changes:** the encoder and the masked-peak heads (levels 0, 1 and 2) were exported to ONNX with a wrapper that conditions the finer levels on given leaves; the intensity, retention-time and ion-mode heads were dropped; the weights were stored as FP16, INT8 and INT4. The models are distributed under the Apache License 2.0 as well. PeakPerplexity is not affiliated with or endorsed by the UltraMS authors.

Built by the workflow run [`UltraMS (run 11)` #RUN_ID](https://github.com/Agredo/PeakPerplexity/actions/runs/RUN_ID).

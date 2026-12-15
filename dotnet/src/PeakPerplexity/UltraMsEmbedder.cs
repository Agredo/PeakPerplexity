using Microsoft.ML.OnnxRuntime;
using Microsoft.ML.OnnxRuntime.Tensors;

namespace PeakPerplexity;

/// <summary>
/// UltraMS embedding models (MoNA contrastive, Search, or Unsupervised as an embedding), exported to ONNX by
/// onnx/export_ultrams_embed.py: one vector per spectrum for similarity search. Inputs peaks [B, L, 2],
/// attention_mask [B, L], precursor_mz [B]; output embedding [B, D]. <see cref="Embed(Spectrum)"/> returns unit-length
/// vectors, so the cosine of two spectra is their dot product.
/// </summary>
public sealed class UltraMsEmbedder : IDisposable
{
    private readonly InferenceSession _session;

    /// <param name="onnxPath">peakperplexity-ultrams-{mona|search|unsupervised}-{fp16|int8|int4}.onnx</param>
    /// <param name="maxPeaks">Peaks the model takes (MoNA 100, Search and Unsupervised 150). Default: from the model's
    /// metadata ("max_peaks"), else 100 if the file name contains "mona", else 150.</param>
    public UltraMsEmbedder(string onnxPath, int? maxPeaks = null, int intraOpThreads = 0)
    {
        _session = new InferenceSession(onnxPath, PeakModel.Options(intraOpThreads));
        if (!_session.OutputMetadata.ContainsKey("embedding"))
        {
            _session.Dispose();
            throw new ArgumentException($"{onnxPath} is not an UltraMS embedding model (no output 'embedding').");
        }
        var meta = _session.ModelMetadata.CustomMetadataMap;
        MaxPeaks = maxPeaks
                   ?? (meta.TryGetValue("max_peaks", out var mp) && int.TryParse(mp, out var m) ? m
                       : Path.GetFileName(onnxPath).Contains("mona", StringComparison.OrdinalIgnoreCase) ? 100 : 150);
        Dimension = _session.OutputMetadata["embedding"].Dimensions[^1];
    }

    /// <summary>True if the ONNX file is an embedding model (output "embedding").</summary>
    public static bool Fits(InferenceSession session) => session.OutputMetadata.ContainsKey("embedding");

    public int MaxPeaks { get; }

    /// <summary>Length of the embedding (Search 512, MoNA and Unsupervised 1,024); -1 if the model does not say.</summary>
    public int Dimension { get; }

    /// <summary>
    /// The input preparation of the ultrams package (float32): peaks with m/z &gt; 0, intensities divided by the largest
    /// and clipped to [0, 1], the <paramref name="maxPeaks"/> strongest peaks, sorted by m/z. Returns [n x 2] row-major
    /// and n, or null for fewer than three peaks. Peaks of equal intensity at the cut-off may be chosen differently from
    /// numpy, which does not sort stably.
    /// </summary>
    public static (float[] Peaks, int Count)? Prepare(double[] mz, double[] intensity, int maxPeaks)
    {
        var keep = Enumerable.Range(0, mz.Length).Where(i => (float)mz[i] > 0f).ToArray();
        if (keep.Length < 3) return null;
        var m = keep.Select(i => (float)mz[i]).ToArray();
        var x = keep.Select(i => (float)intensity[i]).ToArray();
        var max = x.Max();
        for (var i = 0; i < x.Length; i++)
            x[i] = Math.Clamp(max > 0f ? x[i] / max : x[i], 0f, 1f);
        var idx = Enumerable.Range(0, m.Length).ToArray();
        if (idx.Length > maxPeaks)
            idx = idx.OrderByDescending(i => x[i]).ThenBy(i => i).Take(maxPeaks).ToArray();
        idx = idx.OrderBy(i => m[i]).ThenBy(i => i).ToArray();
        var peaks = new float[idx.Length * 2];
        for (var j = 0; j < idx.Length; j++)
        {
            peaks[2 * j] = m[idx[j]];
            peaks[2 * j + 1] = x[idx[j]];
        }
        return (peaks, idx.Length);
    }

    /// <summary>Unit-length embedding of one spectrum, or null if it has fewer than three peaks.</summary>
    public float[]? Embed(Spectrum s) => Embed(new[] { s })[0];

    /// <summary>Unit-length embeddings (null for spectra with fewer than three peaks), in batches of similar length.</summary>
    public float[]?[] Embed(IReadOnlyList<Spectrum> spectra, int batchSize = 32, bool normalize = true)
    {
        var result = new float[]?[spectra.Count];
        var prepared = spectra.Select((s, i) => (i, p: Prepare(s.Mz, s.Intensity, MaxPeaks), prec: (float)s.PrecursorMz))
            .Where(t => t.p is not null).OrderBy(t => t.p!.Value.Count).ToList();
        for (var start = 0; start < prepared.Count; start += batchSize)
        {
            var chunk = prepared.Skip(start).Take(batchSize).ToList();
            var len = chunk.Max(t => t.p!.Value.Count);
            var peaks = new DenseTensor<float>(new[] { chunk.Count, len, 2 });
            var mask = new DenseTensor<long>(new[] { chunk.Count, len });
            var prec = new DenseTensor<float>(new[] { chunk.Count });
            for (var b = 0; b < chunk.Count; b++)
            {
                var (p, n) = chunk[b].p!.Value;
                p.AsSpan().CopyTo(peaks.Buffer.Span.Slice(b * len * 2, n * 2));
                mask.Buffer.Span.Slice(b * len, n).Fill(1L);
                prec[b] = chunk[b].prec;
            }
            var inputs = new List<NamedOnnxValue>
            {
                NamedOnnxValue.CreateFromTensor("peaks", peaks),
                NamedOnnxValue.CreateFromTensor("attention_mask", mask),
                NamedOnnxValue.CreateFromTensor("precursor_mz", prec),
            };
            using var output = _session.Run(inputs);
            var e = output.First(r => r.Name == "embedding").AsEnumerable<float>().ToArray();
            var d = e.Length / chunk.Count;
            for (var b = 0; b < chunk.Count; b++)
            {
                var v = e.AsSpan(b * d, d).ToArray();
                if (normalize)
                {
                    var norm = (float)Math.Sqrt(v.Sum(t => (double)t * t));
                    if (norm > 0) for (var k = 0; k < v.Length; k++) v[k] /= norm;
                }
                result[chunk[b].i] = v;
            }
        }
        return result;
    }

    /// <summary>Cosine similarity of two embeddings (dot product if both have unit length).</summary>
    public static double Cosine(float[] a, float[] b)
    {
        double dot = 0, na = 0, nb = 0;
        for (var k = 0; k < a.Length; k++)
        {
            dot += (double)a[k] * b[k];
            na += (double)a[k] * a[k];
            nb += (double)b[k] * b[k];
        }
        return dot / Math.Sqrt(na * nb);
    }

    public void Dispose() => _session.Dispose();
}

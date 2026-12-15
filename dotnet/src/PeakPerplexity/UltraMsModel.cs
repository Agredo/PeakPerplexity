using Microsoft.ML.OnnxRuntime;
using Microsoft.ML.OnnxRuntime.Tensors;

namespace PeakPerplexity;

/// <summary>
/// UltraMS (github.com/Dsadd4/UltraMS, Apache-2.0) with its masked-peak heads, exported to ONNX by
/// onnx/export_ultrams.py. Inputs peaks [B, L, 2], attention_mask [B, L], precursor_mz [B], query_pos [B, M],
/// leaf [B, M]; outputs lp0 [B, M, 200], lp1 [B, M, 3, 10], lp2 [B, M, 3, 10] (log-probabilities). Both ion modes,
/// m/z up to 2,000, up to 150 peaks per window. The bits come from <see cref="UltraMs.Bits"/>.
/// </summary>
public sealed class UltraMsModel : IPeakModel
{
    private readonly InferenceSession _session;
    private readonly int _maxBatch;

    public UltraMsModel(string onnxPath, int intraOpThreads = 0, int maxBatch = 64)
        : this(new InferenceSession(onnxPath, PeakModel.Options(intraOpThreads)), maxBatch)
    {
    }

    internal UltraMsModel(InferenceSession session, int maxBatch = 64)
    {
        _session = session;
        _maxBatch = maxBatch;
    }

    /// <summary>True if the ONNX session has the UltraMS inputs.</summary>
    public static bool Fits(InferenceSession session) => session.InputMetadata.ContainsKey("leaf");

    public string Name => "UltraMS";
    public int DefaultPasses => UltraMs.DefaultPasses;
    public bool SupportsGroups => true;
    public DomainLimits Limits => DomainLimits.UltraMs;
    public double UniformBitsExact => UltraMs.UniformBitsExact;

    /// <summary>Scores every peak with m/z in (0, 2000), the base peak included. passes = 7 (default) hides every
    /// seventh peak by m/z at once (about the 15 % of pre-training); 1 hides one peak per pass.</summary>
    public SpectrumScore Score(Spectrum spectrum, int passes = UltraMs.DefaultPasses)
    {
        var peaks = new List<PeakScore>();
        var rel = UltraMs.Relative(spectrum.Intensity);
        foreach (var b in UltraMs.Batches(spectrum, passes))
        {
            var (exact, tol, rank, _) = Run(b);
            for (var slot = 0; slot < b.PeakIndices.Length; slot++)
            {
                var i = b.PeakIndices[slot];
                if (i < 0) continue;
                peaks.Add(new PeakScore(i, spectrum.Mz[i], rel[i], b.Window, exact[slot], tol[slot], rank[slot]));
            }
        }
        return new SpectrumScore(spectrum, peaks.OrderBy(p => p.PeakIndex).ToList(), UltraMs.Windows(spectrum).Count);
    }

    /// <summary>Runs one batch; returns exact bits, tolerant bits, rank of the true 10-Da interval and the top-1 flag
    /// for every slot of <see cref="UltraMsBatch.PeakIndices"/> (NaN / -1 / false for unused slots).</summary>
    public (double[] Exact, double[] Tolerant, int[] Rank0, bool[] Top1) Run(UltraMsBatch b)
    {
        var m = b.MasksPerRow;
        var slots = b.Rows * m;
        var exact = Enumerable.Repeat(double.NaN, slots).ToArray();
        var tol = Enumerable.Repeat(double.NaN, slots).ToArray();
        var rank = Enumerable.Repeat(-1, slots).ToArray();
        var top1 = new bool[slots];
        var rowLen = b.Length * 2;
        for (var start = 0; start < b.Rows; start += _maxBatch)
        {
            var n = Math.Min(_maxBatch, b.Rows - start);
            var peaks = new DenseTensor<float>(new[] { n, b.Length, 2 });
            b.Peaks.AsSpan(start * rowLen, n * rowLen).CopyTo(peaks.Buffer.Span);
            var attention = new DenseTensor<long>(new[] { n, b.Length });
            attention.Buffer.Span.Fill(1L);
            var precursor = new DenseTensor<float>(new[] { n });
            precursor.Buffer.Span.Fill(b.PrecursorMz);
            var qpos = new DenseTensor<long>(new[] { n, m });
            b.QueryPositions.AsSpan(start * m, n * m).CopyTo(qpos.Buffer.Span);
            var leaf = new DenseTensor<long>(new[] { n, m });
            b.Leaves.AsSpan(start * m, n * m).CopyTo(leaf.Buffer.Span);
            var inputs = new List<NamedOnnxValue>
            {
                NamedOnnxValue.CreateFromTensor("peaks", peaks),
                NamedOnnxValue.CreateFromTensor("attention_mask", attention),
                NamedOnnxValue.CreateFromTensor("precursor_mz", precursor),
                NamedOnnxValue.CreateFromTensor("query_pos", qpos),
                NamedOnnxValue.CreateFromTensor("leaf", leaf),
            };
            using var results = _session.Run(inputs);
            var lp0 = results.First(r => r.Name == "lp0").AsEnumerable<float>().ToArray();
            var lp1 = results.First(r => r.Name == "lp1").AsEnumerable<float>().ToArray();
            var lp2 = results.First(r => r.Name == "lp2").AsEnumerable<float>().ToArray();
            for (var k = 0; k < n * m; k++)
            {
                var slot = start * m + k;
                if (b.PeakIndices[slot] < 0) continue;
                var (e, t, r, t1) = UltraMs.Bits(lp0.AsSpan(k * UltraMs.Level0, UltraMs.Level0),
                    lp1.AsSpan(k * UltraMs.Level1Size, UltraMs.Level1Size), lp2.AsSpan(k * UltraMs.Level2Size, UltraMs.Level2Size),
                    (int)b.Leaves[slot]);
                exact[slot] = e;
                tol[slot] = t;
                rank[slot] = r;
                top1[slot] = t1;
            }
        }
        return (exact, tol, rank, top1);
    }

    public void Dispose() => _session.Dispose();
}

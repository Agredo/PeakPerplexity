using Microsoft.ML.OnnxRuntime;
using Microsoft.ML.OnnxRuntime.Tensors;

namespace PeakPerplexity;

/// <summary>Surprisal of one peak.</summary>
public sealed record PeakScore(int PeakIndex, double Mz, double RelativeIntensity, int Window, double BitsExact,
    double BitsTolerant, int Rank)
{
    public bool LowMass => Mz < SurprisalModel.LowMass;
}

/// <summary>Scores of one spectrum. Peaks that are not scored (base peak) are not listed in <see cref="Peaks"/>.</summary>
public sealed record SpectrumScore(Spectrum Spectrum, IReadOnlyList<PeakScore> Peaks, int WindowCount)
{
    private IEnumerable<PeakScore> Main => Peaks.Where(p => !p.LowMass);

    /// <summary>Main score: mean tolerant bits over scored peaks with m/z ≥ 50.</summary>
    public double BitsPerPeak => Main.Any() ? Main.Average(p => p.BitsTolerant) : double.NaN;

    public double BitsPerPeakExact => Main.Any() ? Main.Average(p => p.BitsExact) : double.NaN;
    public double MaxBits => Main.Any() ? Main.Max(p => p.BitsTolerant) : double.NaN;
    public double Top3Bits => Main.Any() ? Main.OrderByDescending(p => p.BitsTolerant).Take(3).Average(p => p.BitsTolerant) : double.NaN;
    public double Perplexity => Math.Pow(2, BitsPerPeak);
}

/// <summary>
/// DreaMS masked-peak model exported to ONNX (see onnx/export_onnx.py). For every scorable peak the m/z is hidden
/// and the model predicts a distribution over 20,000 m/z bins of 0.05 Da; the surprisal is −log2 p(true bin).
/// </summary>
public sealed class SurprisalModel : IDisposable
{
    public const int Classes = 20000;
    public const float BinSize = 0.05f;
    public const int TolerantBins = 2;
    public const double LowMass = 50.0;

    /// <summary>Bits a model without any knowledge needs per peak (all bins equally likely).</summary>
    public static readonly double UniformBitsExact = Math.Log2(Classes);

    public static readonly double UniformBitsTolerant = Math.Log2(Classes / (2.0 * TolerantBins + 1));

    private readonly InferenceSession _session;
    private readonly int _maxBatch;

    public SurprisalModel(string onnxPath, int intraOpThreads = 0, int maxBatch = 64)
    {
        var options = new SessionOptions { GraphOptimizationLevel = GraphOptimizationLevel.ORT_ENABLE_ALL };
        if (intraOpThreads > 0) options.IntraOpNumThreads = intraOpThreads;
        _session = new InferenceSession(onnxPath, options);
        _maxBatch = maxBatch;
    }

    public SpectrumScore Score(Spectrum spectrum)
    {
        var peaks = new List<PeakScore>();
        var max = spectrum.Intensity.Max();
        var windows = 0;
        foreach (var wb in Preprocessing.Batches(spectrum))
        {
            windows = Math.Max(windows, wb.Window + 1);
            var (exact, tol, rank) = Run(wb);
            for (var r = 0; r < wb.Rows; r++)
            {
                var i = wb.PeakIndices[r];
                peaks.Add(new PeakScore(i, spectrum.Mz[i], spectrum.Intensity[i] / max, wb.Window, exact[r], tol[r], rank[r]));
            }
        }
        return new SpectrumScore(spectrum, peaks.OrderBy(p => p.PeakIndex).ToList(), Math.Max(windows, Preprocessing.Windows(spectrum).Count));
    }

    /// <summary>Runs one masked batch and returns exact bits, tolerant bits (± 2 bins) and rank of the true bin.</summary>
    public (double[] Exact, double[] Tolerant, int[] Rank) Run(WindowBatch wb)
    {
        var exact = new double[wb.Rows];
        var tol = new double[wb.Rows];
        var rank = new int[wb.Rows];
        const int rowLen = Preprocessing.Rows * 2;
        for (var start = 0; start < wb.Rows; start += _maxBatch)
        {
            var n = Math.Min(_maxBatch, wb.Rows - start);
            var spec = new DenseTensor<float>(new[] { n, Preprocessing.Rows, 2 });
            var pos = new DenseTensor<long>(new[] { n });
            var buffer = spec.Buffer.Span;
            wb.Batch.AsSpan(start * rowLen, n * rowLen).CopyTo(buffer);
            for (var r = 0; r < n; r++) pos[r] = wb.MaskPositions[start + r];
            var inputs = new List<NamedOnnxValue>
            {
                NamedOnnxValue.CreateFromTensor("spec", spec),
                NamedOnnxValue.CreateFromTensor("mask_pos", pos),
            };
            using var results = _session.Run(inputs);
            var lp = results.First().AsEnumerable<float>().ToArray();
            for (var r = 0; r < n; r++)
            {
                var mz = wb.X[(int)wb.MaskPositions[start + r] * 2];
                var (e, t, k) = Bits(lp.AsSpan(r * Classes, Classes), mz);
                exact[start + r] = e;
                tol[start + r] = t;
                rank[start + r] = k;
            }
        }
        return (exact, tol, rank);
    }

    /// <summary>Class of an m/z value as in DreaMS: round(m/z / 0.05) with banker's rounding, clamped to 0..19999.</summary>
    public static int ClassOf(float mz) => Math.Clamp((int)MathF.Round(mz / BinSize, MidpointRounding.ToEven), 0, Classes - 1);

    public static (double Exact, double Tolerant, int Rank) Bits(ReadOnlySpan<float> logProbs, float mz)
    {
        var c = ClassOf(mz);
        double trueLp = logProbs[c];
        var exact = -trueLp / Math.Log(2);
        // tolerant: log-sum-exp over the bins c-2 .. c+2 (indices clamped like the Python reference)
        var lo = Math.Max(c - TolerantBins, 0);
        Span<double> g = stackalloc double[2 * TolerantBins + 1];
        var m = double.NegativeInfinity;
        for (var k = 0; k < g.Length; k++)
        {
            g[k] = logProbs[Math.Min(lo + k, Classes - 1)];
            if (g[k] > m) m = g[k];
        }
        double sum = 0;
        foreach (var v in g) sum += Math.Exp(v - m);
        var tol = -(m + Math.Log(sum)) / Math.Log(2);
        var rank = 0;
        for (var k = 0; k < logProbs.Length; k++)
            if (logProbs[k] > trueLp) rank++;
        return (exact, tol, rank);
    }

    public void Dispose() => _session.Dispose();
}

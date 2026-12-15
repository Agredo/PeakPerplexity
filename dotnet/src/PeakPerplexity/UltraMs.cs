namespace PeakPerplexity;

/// <summary>
/// One model call of UltraMS for a window: <see cref="Rows"/> passes over the same <see cref="Length"/> peaks, each
/// hiding up to <see cref="MasksPerRow"/> peaks. Arrays are row-major: Peaks [Rows x Length x 2] (m/z, intensity / max,
/// hidden peaks set to 0, 0), QueryPositions and Leaves [Rows x MasksPerRow] (unused slots repeat the first hidden
/// peak of the row and have peak index -1).
/// </summary>
public sealed record UltraMsBatch(int Window, int[] Members, float[] Peaks, int Rows, int Length, int MasksPerRow,
                                  long[] QueryPositions, long[] Leaves, int[] PeakIndices, float PrecursorMz);

/// <summary>
/// Model-free part of the UltraMS bits, an exact port of scripts/ultrams_ref.py. UltraMS predicts a hidden peak's
/// m/z coarse to fine: 10-Da interval (200 classes), 1-Da interval inside it, 0.1-Da step inside that, each finer level
/// conditioned on the true coarser interval. The chain rule gives a distribution over 20,000 leaves (0-2000);
/// bits = −log2 P(true leaf), tolerant bits = −log2 P(true leaf ± 1).
/// </summary>
public static class UltraMs
{
    public const int MaxPeaks = 150;
    public const int Context = 75;
    public const int Leaves = 20000;
    public const double MaxMz = 2000.0;

    /// <summary>Passes per window: 7 interleaved groups, each hiding about 14 % of the peaks (pre-training: 15 %).</summary>
    public const int DefaultPasses = 7;

    public const int Level0 = 200;
    public const int Level1Size = 30;   // 3 conditions x 10 classes
    public const int Level2Size = 30;

    /// <summary>Bits without any knowledge (all 20,000 leaves equally likely).</summary>
    public static readonly double UniformBitsExact = Math.Log2(Leaves);

    public static readonly double UniformBitsTolerant = Math.Log2(Leaves / 3.0);

    /// <summary>
    /// Leaf 0..19999 of an m/z value as the model sees it (float32): p = floor(m), leaf = p * 10 + round(fmod(m, 1) /
    /// 0.1) with banker's rounding, clipped to 0..9. -1 outside (0, 2000).
    /// </summary>
    public static int LeafIndex(double mz)
    {
        var m = (float)mz;
        if (!(m > 0f && m < (float)MaxMz)) return -1;
        var p = (int)MathF.Floor(m);
        var frac = m % 1f;
        var l2 = Math.Clamp((int)MathF.Round(frac / 0.1f, MidpointRounding.ToEven), 0, 9);
        return Math.Clamp(p, 0, 1999) * 10 + l2;
    }

    /// <summary>Intensities divided by the largest, clipped to [0, 1].</summary>
    public static double[] Relative(double[] intensity)
    {
        var max = intensity.Length == 0 ? 0.0 : intensity.Max();
        return intensity.Select(v => Math.Clamp(max > 0 ? v / max : v, 0.0, 1.0)).ToArray();
    }

    /// <summary>Up to 150 peaks form one window; larger spectra: the 75 strongest peaks as shared context plus 75 more
    /// per window (in order of intensity), as DreaMS with 30 + 30.</summary>
    public static IReadOnlyList<Window> Windows(Spectrum s)
    {
        var n = s.PeakCount;
        if (n <= MaxPeaks)
        {
            var all = Enumerable.Range(0, n).ToArray();
            return new[] { new Window(0, all, all) };
        }
        var rel = Relative(s.Intensity);
        var order = Enumerable.Range(0, n).OrderByDescending(i => rel[i]).ThenBy(i => i).ToArray();
        var ctx = order.Take(Context).ToArray();
        var rest = order.Skip(Context).ToArray();
        const int step = MaxPeaks - Context;
        var windows = new List<Window>();
        for (int w = 0, start = 0; start < rest.Length; w++, start += step)
        {
            var chunk = rest.Skip(start).Take(step).ToArray();
            var members = ctx.Concat(chunk).OrderBy(i => i).ToArray();
            windows.Add(new Window(w, members, w == 0 ? members : chunk.OrderBy(i => i).ToArray()));
        }
        return windows;
    }

    /// <summary>All model calls of a spectrum (peaks sorted by m/z, intensities &gt; 0). Every peak with a leaf is
    /// scored, the base peak too. passes = 1 hides one peak per pass; passes = G &gt; 1 every G-th peak by m/z.</summary>
    public static IEnumerable<UltraMsBatch> Batches(Spectrum s, int passes = DefaultPasses)
    {
        var rel = Relative(s.Intensity);
        var leaves = s.Mz.Select(LeafIndex).ToArray();
        foreach (var win in Windows(s))
        {
            var cand = win.ToScore.Where(i => leaves[i] >= 0).ToArray();
            if (cand.Length == 0) continue;
            var groups = Preprocessing.Groups(cand, s.Mz, passes);
            var posOf = new Dictionary<int, int>();
            for (var j = 0; j < win.Members.Length; j++) posOf[win.Members[j]] = j;
            int rows = groups.Length, len = win.Members.Length, m = groups.Max(g => g.Length);
            var peaks = new float[rows * len * 2];
            var qpos = new long[rows * m];
            var leaf = new long[rows * m];
            var slot = Enumerable.Repeat(-1, rows * m).ToArray();
            for (var r = 0; r < rows; r++)
            {
                for (var j = 0; j < len; j++)
                {
                    peaks[(r * len + j) * 2] = (float)s.Mz[win.Members[j]];
                    peaks[(r * len + j) * 2 + 1] = (float)rel[win.Members[j]];
                }
                var g = groups[r];
                for (var k = 0; k < m; k++)
                {
                    var i = k < g.Length ? g[k] : g[0];
                    qpos[r * m + k] = posOf[i];
                    leaf[r * m + k] = leaves[i];
                    if (k < g.Length) slot[r * m + k] = i;
                }
                foreach (var i in g)
                {
                    peaks[(r * len + posOf[i]) * 2] = 0f;
                    peaks[(r * len + posOf[i]) * 2 + 1] = 0f;
                }
            }
            yield return new UltraMsBatch(win.Index, win.Members, peaks, rows, len, m, qpos, leaf, slot, (float)s.PrecursorMz);
        }
    }

    /// <summary>log P(leaf g) for a query whose outputs were conditioned on the true leaf: lp0 [200], lp1 [3 x 10]
    /// (conditions l0 - 1, l0, l0 + 1), lp2 [3 x 10] (conditions p - 1, p, p + 1); g within one leaf of the true one.</summary>
    public static double LeafLogProb(ReadOnlySpan<float> lp0, ReadOnlySpan<float> lp1, ReadOnlySpan<float> lp2, int leaf, int g)
    {
        if (g < 0 || g >= Leaves) return double.NegativeInfinity;
        int pTrue = leaf / 10, p = g / 10, l0True = pTrue / 10, l0 = p / 10;
        return (double)lp0[l0] + lp1[(l0 - l0True + 1) * 10 + p % 10] + lp2[(p - pTrue + 1) * 10 + g % 10];
    }

    /// <summary>Exact bits, tolerant bits (± 1 leaf), rank of the true 10-Da interval (0 = most likely) and whether
    /// the true leaf is the top-1 at all three levels (conditioned on the true coarser intervals).</summary>
    public static (double Exact, double Tolerant, int Rank0, bool Top1) Bits(ReadOnlySpan<float> lp0, ReadOnlySpan<float> lp1,
        ReadOnlySpan<float> lp2, int leaf)
    {
        var t = LeafLogProb(lp0, lp1, lp2, leaf, leaf);
        var tol = LogAddExp(t, LogAddExp(LeafLogProb(lp0, lp1, lp2, leaf, leaf - 1), LeafLogProb(lp0, lp1, lp2, leaf, leaf + 1)));
        int l0 = leaf / 100, l1 = leaf / 10 % 10, l2 = leaf % 10;
        var rank = 0;
        for (var k = 0; k < Level0; k++)
            if (lp0[k] > lp0[l0]) rank++;
        var top1 = rank == 0 && ArgMax(lp1.Slice(10, 10)) == l1 && ArgMax(lp2.Slice(10, 10)) == l2;
        return (-t / Math.Log(2), -tol / Math.Log(2), rank, top1);
    }

    private static double LogAddExp(double a, double b)
    {
        if (double.IsNegativeInfinity(a)) return b;
        if (double.IsNegativeInfinity(b)) return a;
        var m = Math.Max(a, b);
        return m + double.LogP1(Math.Exp(-Math.Abs(a - b)));
    }

    private static int ArgMax(ReadOnlySpan<float> v)
    {
        var best = 0;
        for (var k = 1; k < v.Length; k++)
            if (v[k] > v[best]) best = k;
        return best;
    }
}

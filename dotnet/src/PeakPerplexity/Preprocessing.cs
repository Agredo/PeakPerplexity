namespace PeakPerplexity;

/// <summary>One model window of a spectrum: which peaks it contains and which of them are scored in it.</summary>
public sealed record Window(int Index, int[] Members, int[] ToScore);

/// <summary>
/// A preprocessed window plus the masked batch that is fed to the model: <see cref="Rows"/> rows, each hiding up to
/// <see cref="MasksPerRow"/> peaks. <see cref="MaskPositions"/> and <see cref="PeakIndices"/> hold Rows x MasksPerRow
/// slots (row by row); unused slots have position 0 and peak index -1.
/// </summary>
public sealed record WindowBatch(int Window, float[] X, float[] Batch, int Rows, int MasksPerRow, long[] MaskPositions,
                                 int[] PeakIndices);

/// <summary>
/// Exact port of the DreaMS input pipeline (SpectrumPreprocessor with n_highest_peaks = 60, precursor token with
/// intensity 1.1) and of the windowing and masking in scripts/score_spectra.py.
/// </summary>
public sealed class Preprocessing
{
    public const int MaxPeaks = 60;
    public const int Context = 30;
    public const int Rows = MaxPeaks + 1;
    public const float MaskValue = -1f;
    public const float PrecursorIntensity = 1.1f;

    /// <summary>
    /// Windows: spectra with up to 60 peaks form one window in which every peak is scored. Larger spectra are split:
    /// the 30 most intense peaks are shared context, every further window adds 30 peaks (in order of intensity).
    /// </summary>
    public static IReadOnlyList<Window> Windows(Spectrum s)
    {
        var n = s.PeakCount;
        if (n <= MaxPeaks)
        {
            var all = Enumerable.Range(0, n).ToArray();
            return new[] { new Window(0, all, all) };
        }
        // stable sort by intensity, descending (numpy argsort(-intensity, kind="stable"))
        var order = Enumerable.Range(0, n).OrderByDescending(i => s.Intensity[i]).ThenBy(i => i).ToArray();
        var ctx = order.Take(Context).ToArray();
        var rest = order.Skip(Context).ToArray();
        const int step = MaxPeaks - Context;
        var windows = new List<Window>();
        for (int w = 0, start = 0; start < rest.Length; w++, start += step)
        {
            var chunk = rest.Skip(start).Take(step).ToArray();
            var members = ctx.Concat(chunk).OrderBy(i => i).ToArray();
            var toScore = w == 0 ? members : chunk.OrderBy(i => i).ToArray();
            windows.Add(new Window(w, members, toScore));
        }
        return windows;
    }

    /// <summary>
    /// DreaMS preprocessing of the peaks of one window: keep the 60 most intense (no-op for windows), pad with zeros,
    /// intensities relative to the base peak, prepend the precursor (m/z, 1.1), float32. Returns [61 x 2] row-major.
    /// </summary>
    public static float[] Preprocess(double[] mz, double[] intensity, double precursorMz)
    {
        if (mz.Length > MaxPeaks) throw new ArgumentException("A window holds at most 60 peaks.");
        var max = intensity.Length == 0 ? 1.0 : intensity.Max();
        var x = new float[Rows * 2];
        x[0] = (float)precursorMz;
        x[1] = PrecursorIntensity;
        for (var i = 0; i < mz.Length; i++)
        {
            x[(i + 1) * 2] = (float)mz[i];
            x[(i + 1) * 2 + 1] = (float)(intensity[i] / max);
        }
        return x;
    }

    /// <summary>
    /// Which peaks are hidden together in one pass. passes = 1: one peak per pass (the reference). passes = G &gt; 1:
    /// the peaks of a window are sorted by m/z and every G-th peak goes into the same group, so neighbouring peaks
    /// (e.g. isotopes) are never hidden together; one pass per group (mode "iG" in scripts/score_spectra.py).
    /// </summary>
    public static int[][] Groups(int[] candidates, double[] mz, int passes)
    {
        if (passes <= 1 || candidates.Length <= 1) return candidates.Select(i => new[] { i }).ToArray();
        var order = candidates.OrderBy(i => mz[i]).ThenBy(i => i).ToArray();
        return Enumerable.Range(0, passes)
            .Select(k => order.Where((_, j) => j % passes == k).ToArray())
            .Where(g => g.Length > 0)
            .ToArray();
    }

    /// <summary>
    /// All masked batches of a spectrum. Each row hides one group of peaks (their m/z replaced by -1); with passes = 1
    /// every scorable peak gets its own row. Since run 6, passes = 3 gives the same quality about 8 times faster.
    /// </summary>
    public static IEnumerable<WindowBatch> Batches(Spectrum s, int passes = 1)
    {
        foreach (var win in Windows(s))
        {
            var mz = win.Members.Select(i => s.Mz[i]).ToArray();
            var it = win.Members.Select(i => s.Intensity[i]).ToArray();
            var x = Preprocess(mz, it, s.PrecursorMz);
            var posOf = new Dictionary<int, int>();
            for (var j = 0; j < win.Members.Length; j++) posOf[win.Members[j]] = j + 1;
            // the base peak (relative intensity 1.0) is never scored, as in DreaMS pre-training
            var cand = win.ToScore.Where(i => x[posOf[i] * 2 + 1] < 1.0f).ToArray();
            if (cand.Length == 0) continue;
            var groups = Groups(cand, s.Mz, passes);
            var m = groups.Max(g => g.Length);
            var pos = new long[groups.Length * m];
            var peak = Enumerable.Repeat(-1, groups.Length * m).ToArray();
            var batch = new float[groups.Length * Rows * 2];
            for (var r = 0; r < groups.Length; r++)
            {
                Array.Copy(x, 0, batch, r * Rows * 2, Rows * 2);
                for (var j = 0; j < groups[r].Length; j++)
                {
                    var p = posOf[groups[r][j]];
                    pos[r * m + j] = p;
                    peak[r * m + j] = groups[r][j];
                    batch[r * Rows * 2 + p * 2] = MaskValue;
                }
            }
            yield return new WindowBatch(win.Index, x, batch, groups.Length, m, pos, peak);
        }
    }
}

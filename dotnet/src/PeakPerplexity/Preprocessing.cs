namespace PeakPerplexity;

/// <summary>One model window of a spectrum: which peaks it contains and which of them are scored in it.</summary>
public sealed record Window(int Index, int[] Members, int[] ToScore);

/// <summary>A preprocessed window plus the masked batch that is fed to the model.</summary>
public sealed record WindowBatch(int Window, float[] X, float[] Batch, long[] MaskPositions, int[] PeakIndices)
{
    public int Rows => MaskPositions.Length;
}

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

    /// <summary>All masked batches of a spectrum: one row per scorable peak, that peak's m/z replaced by -1.</summary>
    public static IEnumerable<WindowBatch> Batches(Spectrum s)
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
            var pos = cand.Select(i => (long)posOf[i]).ToArray();
            var batch = new float[cand.Length * Rows * 2];
            for (var r = 0; r < cand.Length; r++)
            {
                Array.Copy(x, 0, batch, r * Rows * 2, Rows * 2);
                batch[r * Rows * 2 + (int)pos[r] * 2] = MaskValue;
            }
            yield return new WindowBatch(win.Index, x, batch, pos, cand);
        }
    }
}

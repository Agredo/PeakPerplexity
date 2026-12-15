using System.Globalization;

namespace PeakPerplexity;

/// <summary>Which spectra a model was trained on.</summary>
/// <param name="NegativeMode">True if negative-mode spectra (charge -1) are accepted too.</param>
/// <param name="MaxMz">Largest precursor and fragment m/z.</param>
public sealed record DomainLimits(bool NegativeMode, double MaxMz)
{
    /// <summary>DreaMS: positive mode, m/z up to 1,000.</summary>
    public static readonly DomainLimits DreaMS = new(false, 1000.0);

    /// <summary>UltraMS: both ion modes, m/z up to 2,000.</summary>
    public static readonly DomainLimits UltraMs = new(true, 2000.0);
}

/// <summary>
/// The domain a model was trained on. Default (DreaMS): positive mode, singly charged precursor, MS2, m/z up to 1,000;
/// mirrors <c>clean_and_check</c> in scripts/pp_data.py. UltraMS: either ion mode, |charge| 1, m/z up to 2,000.
/// </summary>
public static class Domain
{
    public const double MaxMz = 1000.0;

    /// <summary>Returns null if the spectrum is usable for DreaMS, otherwise the reason why not.</summary>
    public static string? Check(Spectrum s, int minPeaks = 5) => Check(s, DomainLimits.DreaMS, minPeaks);

    /// <summary>Returns null if the spectrum is usable for a model with these limits, otherwise the reason why not.</summary>
    public static string? Check(Spectrum s, DomainLimits limits, int minPeaks = 5)
    {
        var positive = IsPositive(s.Meta);
        if (positive == false && !limits.NegativeMode) return "not positive ion mode";
        var single = limits.NegativeMode ? IsSingleCharge(s.Meta) : IsSinglePositiveCharge(s.Meta);
        if (single == false) return "precursor not singly charged";
        if (IsMs2(s.Meta) == false) return "not MS2";
        var max = limits.MaxMz;
        if (!(s.PrecursorMz > 0 && s.PrecursorMz <= max))
            return string.Create(CultureInfo.InvariantCulture, $"precursor m/z outside 0-{max:0}");
        var usable = 0;
        for (var i = 0; i < s.PeakCount; i++)
            if (s.Mz[i] > 0 && s.Mz[i] < max && s.Intensity[i] > 0) usable++;
        return usable < minPeaks ? $"fewer than {minPeaks} usable peaks" : null;
    }

    /// <summary>Keeps peaks with 0 &lt; m/z &lt; 1000 and intensity &gt; 0, sorted by m/z, exact duplicates merged.</summary>
    public static Spectrum Clean(Spectrum s) => Clean(s, MaxMz);

    /// <summary>Keeps peaks with 0 &lt; m/z &lt; maxMz and intensity &gt; 0, sorted by m/z, exact duplicates merged.</summary>
    public static Spectrum Clean(Spectrum s, double maxMz)
    {
        var merged = new SortedDictionary<double, double>();
        for (var i = 0; i < s.PeakCount; i++)
        {
            var mz = s.Mz[i];
            var it = s.Intensity[i];
            if (!(mz > 0 && mz < maxMz && it > 0) || double.IsNaN(mz) || double.IsNaN(it)) continue;
            merged[mz] = merged.TryGetValue(mz, out var prev) ? prev + it : it;
        }
        return new Spectrum(s.Id, s.Name, s.PrecursorMz, merged.Keys.ToArray(), merged.Values.ToArray(), s.Meta);
    }

    /// <summary>False only if the record says negative mode or a level other than MS2 (used by the check command).</summary>
    public static bool IsPositiveMs2(Spectrum s) => IsPositive(s.Meta) != false && IsMs2(s.Meta) != false;

    private static bool? IsPositive(IReadOnlyDictionary<string, string> m)
    {
        foreach (var k in new[] { "ionmode", "ion_mode", "ion mode", "polarity" })
            if (m.TryGetValue(k, out var v)) return v.Trim().StartsWith("p", StringComparison.OrdinalIgnoreCase);
        return null;
    }

    private static bool? IsSinglePositiveCharge(IReadOnlyDictionary<string, string> m)
    {
        foreach (var k in new[] { "precursor_type", "precursortype", "adduct", "precursor type" })
            if (m.TryGetValue(k, out var v))
            {
                v = v.Replace(" ", "");
                return v.EndsWith("]+") || v.EndsWith("]1+");
            }
        if (m.TryGetValue("charge", out var c) &&
            double.TryParse(c.Replace("+", "").Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out var ch))
            return (int)ch == 0 ? null : (int)ch == 1;
        return null;
    }

    /// <summary>|charge| = 1 in either ion mode (adduct ending in ]+ ]1+ ]- ]1-, or charge ±1); null if unknown.</summary>
    private static bool? IsSingleCharge(IReadOnlyDictionary<string, string> m)
    {
        foreach (var k in new[] { "precursor_type", "precursortype", "adduct", "precursor type" })
            if (m.TryGetValue(k, out var v))
            {
                v = v.Replace(" ", "");
                return v.EndsWith("]+") || v.EndsWith("]1+") || v.EndsWith("]-") || v.EndsWith("]1-");
            }
        if (m.TryGetValue("charge", out var c) &&
            double.TryParse(c.Replace("+", "").Replace("-", "").Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out var ch))
            return (int)ch == 0 ? null : (int)ch == 1;
        return null;
    }

    private static bool? IsMs2(IReadOnlyDictionary<string, string> m)
    {
        foreach (var k in new[] { "spectrum_type", "spectrumtype", "mslevel", "ms_level" })
            if (m.TryGetValue(k, out var v)) return v.Trim().ToUpperInvariant() is "MS2" or "2";
        return null;
    }
}

using System.Diagnostics;
using System.Globalization;
using System.Text;
using PeakPerplexity;
using PeakPerplexity.Checks;

/// <summary>Options of the check command.</summary>
internal sealed record CheckOptions(string OutPath, bool All, string? ReportPath = null,
    Func<Spectrum, int?>? FlagStrongPeaks = null, string FlagDescription = "");

/// <summary>One checked spectrum with what the model adds (if a model was given).</summary>
internal sealed record CheckedSpectrum(CheckResult Result, string Source, int? FlaggedStrongPeaks, IReadOnlyList<string> Signals)
{
    /// <summary>On the review list: at least one flagged strong peak and two agreeing signals, or ten or more flagged peaks.</summary>
    public bool OnReviewList => FlaggedStrongPeaks is >= 1 && (Signals.Count >= 2 || FlaggedStrongPeaks >= 10);
}

/// <summary>
/// The check command: library checks without the model (see <see cref="LibraryCheck"/>); with a model also the
/// strong peaks that <c>clean</c> would flag, and the review list of run 8 (scripts/review_list.py).
/// </summary>
internal static class CheckCommand
{
    public const string ManyFlagged = "many flagged peaks";
    public const string PrecursorDoesNotFit = "precursor m/z does not fit";
    public const string IsotopeAsPrecursor = "isotope peak as precursor";
    public const string FarAbove = "strong peaks > 10 Da above precursor";

    public static int Run(string input, CheckOptions o)
    {
        var inv = CultureInfo.InvariantCulture;
        var sw = Stopwatch.StartNew();
        int read = 0, skipped = 0, written = 0;
        var all = new List<CheckedSpectrum>();
        using var w = new StreamWriter(o.OutPath, false, new UTF8Encoding(false));
        w.WriteLine("id,name,instrument_class,adduct,precursor_mz,expected_mz,delta_mz,precursor_finding,fits_instead," +
                    "mass_source,compared_with,ion_at_stated,ion_at_expected,reading,strong_peaks_far_above," +
                    "strongest_far_above,impossible_mass_share,stated_exact_mass,exact_mass_finding,source,flagged_strong_peaks," +
                    "signals,review_list");
        foreach (var s in SpectrumReader.Read(input))
        {
            read++;
            if (!Domain.IsPositiveMs2(s)) { skipped++; continue; }
            var r = LibraryCheck.Check(s);
            var flagged = o.FlagStrongPeaks?.Invoke(s);
            var c = new CheckedSpectrum(r, SourceOf(s), flagged, Signals(r, flagged));
            all.Add(c);
            if (!o.All && !r.HasFinding && !(flagged > 0)) continue;
            written++;
            w.WriteLine(string.Join(",", Csv(r.Id), Csv(r.Name), r.InstrumentClass, Csv(r.Adduct), r.PrecursorMz.ToString(inv),
                r.ExpectedMz?.ToString("F4", inv) ?? "", r.Delta?.ToString("F4", inv) ?? "", Csv(r.PrecursorFinding ?? ""),
                Csv(r.FitsInstead), Csv(r.MassSource), Csv(r.ComparedWith), (100 * r.IonAtStated).ToString("F1", inv),
                (100 * r.IonAtExpected).ToString("F1", inv), Csv(r.Reading), r.StrongPeaksFarAbove.ToString(inv),
                (100 * r.StrongestFarAbove).ToString("F1", inv), r.ImpossibleShare is { } imp ? (100 * imp).ToString("F3", inv) : "",
                r.StatedExactMass?.ToString(inv) ?? "",
                Csv(r.ExactMassFinding ?? ""), Csv(c.Source), flagged?.ToString(inv) ?? "", Csv(string.Join("; ", c.Signals)),
                c.OnReviewList ? "1" : "0"));
        }
        var n = read - skipped;
        var checkedMass = all.Count(c => c.Result.MassChecked);
        Console.WriteLine($"{read} spectra read, {n} checked (positive mode, MS2), {skipped} skipped; " +
                          $"precursor m/z checkable for {checkedMass} ({100.0 * checkedMass / Math.Max(n, 1):F1} %).");
        foreach (var g in all.Where(c => c.Result.PrecursorFinding is not null).GroupBy(c => c.Result.PrecursorFinding!).OrderBy(g => g.Key))
            Console.WriteLine($"  {g.Count(),6}  {g.Key}");
        Console.WriteLine($"  {all.Count(c => c.Result.HalogenIsotope),6}  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor");
        foreach (var g in all.Where(c => c.Result.ExactMassFinding is not null).GroupBy(c => c.Result.ExactMassFinding!).OrderBy(g => g.Key))
            Console.WriteLine($"  {g.Count(),6}  {g.Key}");
        Console.WriteLine($"  {all.Count(c => c.Result.StrongPeaksFarAbove > 0),6}  spectra with strong peaks more than 10 Da above the precursor");
        Console.WriteLine($"  {all.Count(c => c.Result.ImpossibleMasses),6}  spectra with at least 10 % of the intensity at masses no fragment " +
                          $"of the compound can have ({all.Count(c => c.Result.ImpossibleShare is not null)} could be judged)");
        if (o.FlagStrongPeaks is not null)
        {
            Console.WriteLine($"  {all.Count(c => c.FlaggedStrongPeaks > 0),6}  spectra with strong peaks flagged by the model ({o.FlagDescription}); " +
                              $"{all.Count(c => c.FlaggedStrongPeaks is null)} outside the model's domain");
            Console.WriteLine($"  {all.Count(c => c.OnReviewList),6}  spectra on the review list");
        }
        Console.WriteLine(string.Create(inv, $"{written} rows, {sw.Elapsed.TotalSeconds:F1} s -> {o.OutPath}"));
        if (o.ReportPath is not null)
        {
            File.WriteAllText(o.ReportPath, CheckReport.Markdown(Path.GetFileName(input), read, skipped, all, o.FlagDescription,
                o.FlagStrongPeaks is not null), new UTF8Encoding(false));
            Console.WriteLine($"report -> {o.ReportPath}");
        }
        return 0;
    }

    /// <summary>The signals of run 8 that point to a faulty spectrum (label slips do not count).</summary>
    public static IReadOnlyList<string> Signals(CheckResult r, int? flagged)
    {
        var s = new List<string>();
        if (flagged >= 10) s.Add(ManyFlagged);
        if (r.PrecursorFinding is LibraryCheck.DoesNotFit or LibraryCheck.OtherAdduct)
            s.Add(PrecursorDoesNotFit + (r.FitsInstead.Length > 0 ? $" (fits {r.FitsInstead})" : ""));
        if (r.PrecursorFinding is LibraryCheck.IsotopePeak) s.Add(IsotopeAsPrecursor);
        if (r.StrongPeaksFarAbove > 0) s.Add(FarAbove);
        return s;
    }

    /// <summary>Who the spectrum comes from: the contributor of a MassBank accession, else submitter or PI (GNPS).</summary>
    public static string SourceOf(Spectrum s)
    {
        if (s.Id.StartsWith("MSBNK-", StringComparison.Ordinal))
        {
            var parts = s.Id.Split('-');
            if (parts.Length > 2) return parts[1];
        }
        foreach (var k in new[] { "submituser", "pi", "datacollector", "contributor", "authors" })
            if (s.Meta.TryGetValue(k, out var v) && v.Trim().Length > 0) return v.Trim();
        return "–";
    }

    private static string Csv(string s) => s.Contains(',') || s.Contains('"') ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;
}

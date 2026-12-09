using System.Diagnostics;
using System.Globalization;
using System.Text;
using PeakPerplexity;
using PeakPerplexity.Checks;

/// <summary>The check command: library checks without the model (see <see cref="LibraryCheck"/>).</summary>
internal static class CheckCommand
{
    public static int Run(string input, string outPath, bool all)
    {
        var inv = CultureInfo.InvariantCulture;
        var sw = Stopwatch.StartNew();
        int read = 0, skipped = 0, checkedMass = 0, halogen = 0, farAbove = 0, written = 0;
        var findings = new SortedDictionary<string, int>();
        var exact = new SortedDictionary<string, int>();
        using var w = new StreamWriter(outPath, false, new UTF8Encoding(false));
        w.WriteLine("id,name,instrument_class,adduct,precursor_mz,expected_mz,delta_mz,precursor_finding,fits_instead," +
                    "mass_source,compared_with,ion_at_stated,ion_at_expected,reading,strong_peaks_far_above," +
                    "strongest_far_above,stated_exact_mass,exact_mass_finding");
        foreach (var s in SpectrumReader.Read(input))
        {
            read++;
            if (!Domain.IsPositiveMs2(s)) { skipped++; continue; }
            var r = LibraryCheck.Check(s);
            if (r.MassChecked) checkedMass++;
            if (r.HalogenIsotope) halogen++;
            if (r.StrongPeaksFarAbove > 0) farAbove++;
            if (r.PrecursorFinding is { } f) findings[f] = findings.GetValueOrDefault(f) + 1;
            if (r.ExactMassFinding is { } x) exact[x] = exact.GetValueOrDefault(x) + 1;
            if (!all && !r.HasFinding) continue;
            written++;
            w.WriteLine(string.Join(",", Csv(r.Id), Csv(r.Name), r.InstrumentClass, Csv(r.Adduct), r.PrecursorMz.ToString(inv),
                r.ExpectedMz?.ToString("F4", inv) ?? "", r.Delta?.ToString("F4", inv) ?? "", Csv(r.PrecursorFinding ?? ""),
                Csv(r.FitsInstead), Csv(r.MassSource), Csv(r.ComparedWith), (100 * r.IonAtStated).ToString("F1", inv),
                (100 * r.IonAtExpected).ToString("F1", inv), Csv(r.Reading), r.StrongPeaksFarAbove.ToString(inv),
                (100 * r.StrongestFarAbove).ToString("F1", inv), r.StatedExactMass?.ToString(inv) ?? "", Csv(r.ExactMassFinding ?? "")));
        }
        var n = read - skipped;
        Console.WriteLine($"{read} spectra read, {n} checked (positive mode, MS2), {skipped} skipped; " +
                          $"precursor m/z checkable for {checkedMass} ({100.0 * checkedMass / Math.Max(n, 1):F1} %).");
        foreach (var (k, v) in findings) Console.WriteLine($"  {v,6}  {k}");
        Console.WriteLine($"  {halogen,6}  (not counted) Cl/Br compound with the M+2/M+4 isotope peak as precursor");
        foreach (var (k, v) in exact) Console.WriteLine($"  {v,6}  {k}");
        Console.WriteLine($"  {farAbove,6}  spectra with strong peaks more than 10 Da above the precursor");
        Console.WriteLine(string.Create(inv, $"{written} rows, {sw.Elapsed.TotalSeconds:F1} s -> {outPath}"));
        return 0;
    }

    private static string Csv(string s) => s.Contains(',') || s.Contains('"') ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;
}

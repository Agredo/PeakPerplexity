using System.Globalization;
using System.Text;
using PeakPerplexity.Checks;

/// <summary>A Markdown report of the check command, written for library curators.</summary>
internal static class CheckReport
{
    private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    private const int Examples = 25;

    public static string Markdown(string file, int read, int skipped, IReadOnlyList<CheckedSpectrum> all, string flagDescription,
        bool withModel)
    {
        var sb = new StringBuilder();
        var n = read - skipped;
        var mass = all.Count(c => c.Result.MassChecked);
        string Pct(int k, int of) => of == 0 ? "–" : (100.0 * k / of).ToString(100.0 * k / of < 1 ? "F2" : "F1", Inv) + " %";
        int Count(Func<CheckedSpectrum, bool> f) => all.Count(f);

        sb.AppendLine($"# Library check: {Esc(file)}").AppendLine();
        sb.AppendLine($"Written by `peakperplexity check` on {DateTime.UtcNow:yyyy-MM-dd}. Every finding below means *look here*, " +
                      "not *wrong*: it says that two pieces of information in a record do not fit together, or that peaks " +
                      "cannot come from the stated precursor. How the checks work: end of this report.").AppendLine();

        sb.AppendLine("## Summary").AppendLine();
        sb.AppendLine("| | Spectra | Share of the checked spectra |").AppendLine("|---|---|---|");
        sb.AppendLine($"| Read | {read:N0} | |");
        sb.AppendLine($"| Checked (positive mode, MS2) | {n:N0} | |");
        sb.AppendLine($"| Precursor m/z checkable (compound and adduct readable) | {mass:N0} | {Pct(mass, n)} |");
        foreach (var f in PrecursorFindings)
        {
            var k = Count(c => c.Result.PrecursorFinding == f);
            if (k > 0) sb.AppendLine($"| {Capital(f)} | {k:N0} | {Pct(k, n)} |");
        }
        var hal = Count(c => c.Result.HalogenIsotope);
        if (hal > 0) sb.AppendLine($"| *Not counted:* M+2/M+4 isotope peak of a Cl/Br compound as precursor (common practice) | {hal:N0} | {Pct(hal, n)} |");
        foreach (var f in new[] { LibraryCheck.AverageWeight, LibraryCheck.ExactMassOff })
        {
            var k = Count(c => c.Result.ExactMassFinding == f);
            if (k > 0) sb.AppendLine($"| {Capital(f)} | {k:N0} | {Pct(k, n)} |");
        }
        var far = Count(c => c.Result.StrongPeaksFarAbove > 0);
        sb.AppendLine($"| Strong peaks (≥ 5 %) more than 10 Da above the precursor | {far:N0} | {Pct(far, n)} |");
        if (withModel)
        {
            var fl = Count(c => c.FlaggedStrongPeaks > 0);
            var rl = Count(c => c.OnReviewList);
            sb.AppendLine($"| Strong peaks flagged by the model ({Esc(flagDescription)}) | {fl:N0} | {Pct(fl, n)} |");
            sb.AppendLine($"| On the review list (two agreeing signals, or ten or more flagged peaks) | {rl:N0} | {Pct(rl, n)} |");
        }
        sb.AppendLine();

        // by source
        var bySource = all.GroupBy(c => c.Source)
            .Select(g => (Source: g.Key, Checked: g.Count(),
                Precursor: g.Count(c => c.Result.PrecursorFinding is not null),
                Exact: g.Count(c => c.Result.ExactMassFinding is not null),
                Far: g.Count(c => c.Result.StrongPeaksFarAbove > 0),
                Review: g.Count(c => c.OnReviewList)))
            .Where(x => x.Precursor + x.Exact + x.Far + x.Review > 0)
            .OrderByDescending(x => x.Precursor + x.Exact + x.Far + x.Review).ThenBy(x => x.Source, StringComparer.Ordinal)
            .ToList();
        if (bySource.Count > 1)
        {
            sb.AppendLine("## By source").AppendLine();
            sb.AppendLine("Source: the contributor of a MassBank accession, otherwise the submitter or PI of the record.").AppendLine();
            sb.Append("| Source | Checked | Precursor findings | Exact-mass findings | Strong peaks far above precursor |");
            sb.AppendLine(withModel ? " Review list |" : "");
            sb.AppendLine(withModel ? "|---|---|---|---|---|---|" : "|---|---|---|---|---|");
            foreach (var x in bySource.Take(30))
                sb.AppendLine($"| {Esc(x.Source)} | {x.Checked:N0} | {x.Precursor:N0} | {x.Exact:N0} | {x.Far:N0} |" +
                              (withModel ? $" {x.Review:N0} |" : ""));
            if (bySource.Count > 30) sb.AppendLine().AppendLine($"*{bySource.Count - 30} more sources with findings in the CSV.*");
            sb.AppendLine();
        }

        // precursor findings
        foreach (var f in PrecursorFindings)
        {
            var rows = all.Where(c => c.Result.PrecursorFinding == f)
                .OrderByDescending(c => c.Result.Reading.Length > 0).ThenBy(c => c.Source, StringComparer.Ordinal)
                .ThenBy(c => c.Result.Id, StringComparer.Ordinal).ToList();
            if (rows.Count == 0) continue;
            sb.AppendLine($"## {Capital(f)} ({rows.Count:N0})").AppendLine();
            sb.AppendLine(Explain(f)).AppendLine();
            sb.AppendLine("| Spectrum | Name | Adduct | Stated precursor | Expected | Fits instead | What the peaks show |");
            sb.AppendLine("|---|---|---|---|---|---|---|");
            foreach (var c in rows.Take(Examples))
            {
                var r = c.Result;
                sb.AppendLine($"| `{Esc(r.Id)}` | {Esc(Short(r.Name))} | [{Esc(r.Adduct)}]+ | {r.PrecursorMz.ToString("0.####", Inv)} | " +
                              $"{r.ExpectedMz?.ToString("F4", Inv)} | {Esc(r.FitsInstead)} | {Esc(Short(r.Reading, 90))} |");
            }
            More(sb, rows.Count);
        }

        // exact mass
        var exact = all.Where(c => c.Result.ExactMassFinding is not null).ToList();
        if (exact.Count > 0)
        {
            sb.AppendLine($"## Exact-mass field ({exact.Count:N0})").AppendLine();
            sb.AppendLine("The exact-mass field does not fit the monoisotopic mass of the formula. Often it holds the average " +
                          "molecular weight; the spectra are not affected, but tools that compute m/z values from this field are.").AppendLine();
            sb.AppendLine("| Source | Average molecular weight | Other | Example |").AppendLine("|---|---|---|---|");
            foreach (var g in exact.GroupBy(c => c.Source).OrderByDescending(g => g.Count()).Take(20))
            {
                var ex = g.First().Result;
                sb.AppendLine($"| {Esc(g.Key)} | {g.Count(c => c.Result.ExactMassFinding == LibraryCheck.AverageWeight):N0} | " +
                              $"{g.Count(c => c.Result.ExactMassFinding == LibraryCheck.ExactMassOff):N0} | `{Esc(ex.Id)}` " +
                              $"({Esc(Short(ex.Name, 30))}: {ex.StatedExactMass?.ToString(Inv)} for {Esc(ex.ComparedWith)}) |");
            }
            sb.AppendLine();
        }

        // peaks above the precursor
        var farRows = all.Where(c => c.Result.StrongPeaksFarAbove > 0)
            .OrderByDescending(c => c.Result.StrongPeaksFarAbove).ThenByDescending(c => c.Result.StrongestFarAbove).ToList();
        if (farRows.Count > 0)
        {
            sb.AppendLine($"## Strong peaks far above the precursor ({farRows.Count:N0})").AppendLine();
            sb.AppendLine("Peaks of at least 5 % more than 10 Da above the precursor cannot be fragments of a singly charged " +
                          "precursor: another ion was isolated as well, the spectrum belongs to another precursor, or the " +
                          "precursor is multiply charged (check this first for peptides and other large molecules).").AppendLine();
            sb.AppendLine("| Spectrum | Name | Precursor | Peaks far above | Strongest |").AppendLine("|---|---|---|---|---|");
            foreach (var c in farRows.Take(Examples))
                sb.AppendLine($"| `{Esc(c.Result.Id)}` | {Esc(Short(c.Result.Name))} | {c.Result.PrecursorMz.ToString("0.####", Inv)} | " +
                              $"{c.Result.StrongPeaksFarAbove} | {(100 * c.Result.StrongestFarAbove).ToString("F0", Inv)} % |");
            More(sb, farRows.Count);
        }

        // review list
        if (withModel)
        {
            var rl = all.Where(c => c.OnReviewList).OrderByDescending(c => c.Signals.Count)
                .ThenByDescending(c => c.FlaggedStrongPeaks).ToList();
            sb.AppendLine($"## Review list ({rl.Count:N0})").AppendLine();
            sb.AppendLine("Spectra where the model flags strong peaks as implausible and at least one more signal agrees, or " +
                          "where it flags ten or more. In the runs of this project, such spectra failed the checks without " +
                          "the model far more often than others (run 8).").AppendLine();
            if (rl.Count > 0)
            {
                sb.AppendLine("| Spectrum | Name | Flagged strong peaks | Signals |").AppendLine("|---|---|---|---|");
                foreach (var c in rl.Take(Examples))
                    sb.AppendLine($"| `{Esc(c.Result.Id)}` | {Esc(Short(c.Result.Name))} | {c.FlaggedStrongPeaks} | {Esc(string.Join("; ", c.Signals))} |");
                More(sb, rl.Count);
            }
        }

        sb.AppendLine("## How the checks work").AppendLine();
        sb.AppendLine("- **Precursor m/z:** the m/z expected from the compound (formula, else InChI or SMILES) and the adduct " +
                      "(precursor type, else the last word of the name). Tolerance 0.03 Da + 30 ppm; 0.6 Da for ion traps, " +
                      "triple quadrupoles and precursors given with at most one decimal. The charge follows from the adduct.");
        sb.AppendLine("- **What would fit instead:** a common adduct, the M+1 isotope, [M]+ for a permanent cation, or a " +
                      "missing isotope label. The M+2/M+4 peak of Cl/Br compounds counts as fitting.");
        sb.AppendLine("- **What the peaks show:** whether the spectrum has an ion at the stated precursor or at the expected " +
                      "m/z (≥ 1 % relative intensity).");
        sb.AppendLine("- **Strong peaks far above the precursor:** relative intensity ≥ 5 %, more than 10 Da above the precursor.");
        if (withModel)
            sb.AppendLine("- **Flagged strong peaks:** peaks of at least 5 % that the PeakPerplexity cleaning rule (intensity + " +
                          "surprisal under the DreaMS model) finds implausible. Only for spectra in the model's domain " +
                          "(positive mode, singly charged, m/z ≤ 1,000, at least 5 peaks).");
        sb.AppendLine("- Hand-checked results for MassBank and GNPS, and why model-only flags are weaker evidence: " +
                      "https://github.com/Agredo/PeakPerplexity");
        return sb.ToString();
    }

    private static readonly string[] PrecursorFindings =
    {
        LibraryCheck.DoesNotFit, LibraryCheck.OtherAdduct, LibraryCheck.IsotopePeak, LibraryCheck.PermanentCation,
        LibraryCheck.LabelMissing,
    };

    private static string Explain(string finding) => finding switch
    {
        LibraryCheck.DoesNotFit => "The stated precursor m/z fits neither the compound with the stated adduct nor a common alternative. " +
                                   "If the spectrum has an ion at the stated precursor, the compound, its structure or the adduct may " +
                                   "be wrong; if it has one at the expected m/z, the stated precursor value may be wrong.",
        LibraryCheck.OtherAdduct => "The precursor m/z fits another common adduct than the stated one.",
        LibraryCheck.IsotopePeak => "The precursor m/z is about 1.003 above the expected one: the M+1 isotope peak was taken as precursor.",
        LibraryCheck.PermanentCation => "A permanently charged compound (charged structure) is labelled with an adduct such as [M+H]+; " +
                                        "the precursor is [M]+. A labelling slip; the spectrum is probably fine.",
        LibraryCheck.LabelMissing => "The name says the compound is isotope-labelled (e.g. d5), but formula and structure are not; " +
                                     "the precursor fits the labelled compound.",
        _ => "",
    };

    private static void More(StringBuilder sb, int count)
    {
        if (count > Examples) sb.AppendLine().AppendLine($"*{count - Examples:N0} more in the CSV.*");
        sb.AppendLine();
    }

    private static string Capital(string s) => s.Length == 0 ? s : char.ToUpperInvariant(s[0]) + s[1..];
    private static string Short(string s, int max = 45) => s.Length <= max ? s : s[..(max - 1)] + "…";
    private static string Esc(string? s) => (s ?? "").Replace("|", "/").Replace("\n", " ").Replace("\r", " ");
}

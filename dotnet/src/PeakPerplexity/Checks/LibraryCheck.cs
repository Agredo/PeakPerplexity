using System.Globalization;
using System.Text.RegularExpressions;

namespace PeakPerplexity.Checks;

/// <summary>What the checks without the model found for one spectrum.</summary>
public sealed record CheckResult
{
    public required string Id { get; init; }
    public required string Name { get; init; }
    public required double PrecursorMz { get; init; }
    public string Adduct { get; init; } = "";
    public string InstrumentClass { get; init; } = "";

    /// <summary>True if compound and adduct could be read, so that the precursor m/z could be checked.</summary>
    public bool MassChecked { get; init; }
    public double? ExpectedMz { get; init; }
    public double? Delta => ExpectedMz is { } e ? PrecursorMz - e : null;
    public double Tolerance { get; init; }

    /// <summary>formula, structure (InChI/SMILES) or exact mass: where the compound's mass came from.</summary>
    public string MassSource { get; init; } = "";
    public string ComparedWith { get; init; } = "";
    public int CompoundCharge { get; init; }

    /// <summary>Null if the precursor fits; otherwise one of the <see cref="LibraryCheck"/> finding texts.</summary>
    public string? PrecursorFinding { get; init; }
    public string FitsInstead { get; init; } = "";

    /// <summary>The precursor is the M+2 (M+4 ...) peak of a Cl/Br compound: common practice, counted as fitting.</summary>
    public bool HalogenIsotope { get; init; }

    public double? StatedExactMass { get; init; }

    /// <summary>Null if fine or absent; otherwise why the exact-mass field does not fit the formula.</summary>
    public string? ExactMassFinding { get; init; }

    /// <summary>Strong peaks (relative intensity at least <see cref="LibraryCheck.StrongPeak"/>) more than 10 Da above the precursor.</summary>
    public int StrongPeaksFarAbove { get; init; }
    public double StrongestFarAbove { get; init; }

    /// <summary>Relative intensity (0-1) of the strongest peak at the stated precursor m/z and at the expected m/z.</summary>
    public double IonAtStated { get; init; }
    public double IonAtExpected { get; init; }

    /// <summary>What the peaks say about a precursor finding (empty if no finding or no evidence).</summary>
    public string Reading { get; init; } = "";

    /// <summary>
    /// Share (0-1) of the intensity at masses that no fragment of the stated compound can have; null if it cannot be
    /// judged (no composition, multiply charged, low-resolution instrument, peak m/z with at most two decimals).
    /// </summary>
    public double? ImpossibleShare { get; init; }

    /// <summary>At least <see cref="LibraryCheck.ImpossibleShareFinding"/> of the intensity at impossible masses.</summary>
    public bool ImpossibleMasses => ImpossibleShare >= LibraryCheck.ImpossibleShareFinding;

    public bool HasFinding => PrecursorFinding is not null || ExactMassFinding is not null || StrongPeaksFarAbove > 0
                              || ImpossibleMasses;
}

/// <summary>
/// Checks of a library record that do not need the model (run 8, scripts/review_list.py):
/// <list type="number">
/// <item>Does the precursor m/z fit the stated compound and adduct? The compound's mass comes from the formula,
/// otherwise from InChI/SMILES, otherwise from the exact-mass field. Tolerance 0.03 Da + 30 ppm, or 0.6 Da for
/// low-resolution instruments and precursors given with at most one decimal.</item>
/// <item>Does the exact-mass field fit the formula (some records hold the average molecular weight)?</item>
/// <item>Are there strong peaks more than 10 Da above the precursor? They cannot be fragments of a singly charged
/// precursor.</item>
/// <item>How much of the intensity lies at masses that no fragment of the stated compound can have (run 10)? Each
/// element shifts the mass away from a whole number by a fixed amount (its mass defect: H +0.0078, O -0.0051,
/// Cl -0.031 ...). A fragment keeps some of the atoms, so its defect lies between the sum of all negative and the sum
/// of all positive defects, plus the adduct ion. Peaks outside this window are noise or another compound.</item>
/// </list>
/// </summary>
public static class LibraryCheck
{
    public const double StrongPeak = 0.05;
    public const double FarAbove = 10.0;
    public const double ClBrStep = 1.9975;   // 37Cl - 35Cl = 1.99705, 81Br - 79Br = 1.99795
    public const double C13Step = 1.00336;
    public const double DeuteriumStep = 1.006277;

    public const string DoesNotFit = "precursor m/z does not fit compound and adduct";
    public const string OtherAdduct = "precursor m/z fits another adduct";
    public const string IsotopePeak = "M+1 isotope peak as precursor";
    public const string PermanentCation = "permanent cation labelled with an adduct (fits [M]+)";
    public const string LabelMissing = "labelled compound, label missing from formula or structure";
    public const string AverageWeight = "exact mass field holds the average molecular weight";
    public const string ExactMassOff = "exact mass field does not fit the formula";
    public const string ImpossibleMassesFinding = "intensity at masses no fragment of the compound can have";

    /// <summary>A finding from this share of the intensity at impossible masses on.</summary>
    public const double ImpossibleShareFinding = 0.10;

    /// <summary>Widens the defect window: one hydrogen more or less (0.0078) plus a 13C or 37Cl isotope (about 0.004).</summary>
    public const double ImpossibleMargin = 0.012;

    /// <summary>Findings that are slips in the labels, not signs of a wrong spectrum.</summary>
    public static bool IsLabelSlip(string? finding) => finding is PermanentCation or LabelMissing;

    private static readonly HashSet<string> LowResolution = new() { "Ion trap", "Triple quad", "other" };
    private static readonly Regex IsotopeLabel = new(@"(?:\b|[\[(\-_])(?:d|D)\d{1,2}(?:\b|[\])])|deuter|13C|15N",
        RegexOptions.IgnoreCase | RegexOptions.Compiled);
    private static readonly Regex CommentSmiles = new(@"SMILES=([^""\s]+)", RegexOptions.Compiled);

    /// <summary>Coarse instrument class, as instrument_class() in scripts/pp_data.py.</summary>
    public static string InstrumentClass(IReadOnlyDictionary<string, string> meta)
    {
        var t = string.Join(" ", new[] { "instrument_type", "source_instrument", "instrument" }
            .Select(k => meta.GetValueOrDefault(k, ""))).ToUpperInvariant();
        if (new[] { "ORBITRAP", "EXACTIVE", "FT", "LUMOS", "ELITE", "FUSION" }.Any(t.Contains)) return "Orbitrap/FT";
        if (t.Contains("TOF")) return "QTOF/TOF";
        if (new[] { "QQQ", "-QQ", " QQ", "TRIPLE", "TQD", "TQS" }.Any(t.Contains) || t.StartsWith("QQ", StringComparison.Ordinal))
            return "Triple quad";
        if (new[] { "TRAP", "-IT", " IT", "QIT", "LTQ" }.Any(t.Contains)) return "Ion trap";
        return "other";
    }

    /// <summary>Runs all checks on one spectrum.</summary>
    public static CheckResult Check(Spectrum s)
    {
        var meta = s.Meta;
        var adduct = Adducts.FromMeta(meta, s.Name);
        var instrument = InstrumentClass(meta);
        var formula = meta.GetValueOrDefault("formula", "");
        var smiles = meta.GetValueOrDefault("smiles", "");
        if (smiles.Length == 0 && meta.TryGetValue("comments", out var comments))
        {
            var cm = CommentSmiles.Match(comments);
            if (cm.Success) smiles = cm.Groups[1].Value;
        }
        var inchi = meta.GetValueOrDefault("inchi", "");

        // the formula first: some records hold the average molecular weight in the exact mass field
        var comp = formula.Length > 0 ? Composition.FromFormula(formula) : null;
        string source = "formula", compared = formula;
        if (comp is null)
        {
            comp = Composition.FromStructure(smiles, inchi);
            source = "structure";
            compared = Composition.FromInchi(inchi) is not null ? inchi : smiles;
        }
        double? stated = null;
        if (double.TryParse(meta.GetValueOrDefault("exactmass", meta.GetValueOrDefault("exact_mass", "")),
                NumberStyles.Float, CultureInfo.InvariantCulture, out var em) && double.IsFinite(em) && em > 0)
            stated = em;
        string? exactFinding = null;
        if (comp is not null && stated is { } st && Math.Abs(st - comp.Mass) > 0.01)
            exactFinding = comp.AverageWeight > 0 && Math.Abs(st - comp.AverageWeight) < 0.06 ? AverageWeight : ExactMassOff;
        var mass = comp?.Mass;
        var charge = comp?.Charge ?? 0;
        var halogens = comp?.Halogens ?? 0;
        if (mass is null && stated is not null) { mass = stated; source = "exact mass"; compared = stated.Value.ToString(CultureInfo.InvariantCulture); }
        if (mass is null) { source = ""; compared = ""; }

        var (far, strongest) = PeaksFarAbove(s, adduct);
        var result = new CheckResult
        {
            Id = s.Id, Name = s.Name, PrecursorMz = s.PrecursorMz, Adduct = adduct, InstrumentClass = instrument,
            MassSource = source, ComparedWith = compared, CompoundCharge = charge, StatedExactMass = stated,
            ExactMassFinding = exactFinding, StrongPeaksFarAbove = far, StrongestFarAbove = strongest,
            ImpossibleShare = ImpossibleShare(s, comp?.Atoms, charge, adduct, LowResolution.Contains(instrument)),
        };
        if (mass is null || adduct.Length == 0) return result;
        var expected = Adducts.Shift(adduct, mass.Value);
        if (expected is null) return result;
        var prec = s.PrecursorMz;
        if (adduct == "M" && charge > 1) expected = (mass.Value - charge * Elements.Electron) / charge; // e.g. pancuronium [M]2+
        var single = Adducts.Shift(adduct, mass.Value, single: true)!.Value;
        if (Math.Abs(prec - single) < Math.Abs(prec - expected.Value)) expected = single; // the record may mean a singly charged ion
        var coarse = Math.Abs(prec * 10 - Math.Round(prec * 10)) < 1e-6; // stated with at most one decimal
        var lowRes = LowResolution.Contains(instrument) || coarse;
        var tol = lowRes ? 0.6 : 0.03 + 30e-6 * prec;
        var delta = prec - expected.Value;
        result = result with { MassChecked = true, ExpectedMz = expected, Tolerance = tol };
        if (Math.Abs(delta) <= tol) return result;
        if (halogens > 0 && Enumerable.Range(1, halogens).Any(k => Math.Abs(delta - k * ClBrStep) <= tol))
            return result with { HalogenIsotope = true };

        string finding;
        var fits = "";
        if (IsotopeLabel.IsMatch(s.Name) && Enumerable.Range(2, 11).Any(k =>
                Math.Abs(delta - k * DeuteriumStep) <= tol || Math.Abs(delta - k * C13Step) <= tol))
            finding = LabelMissing;
        else if (!lowRes && Math.Abs(delta - C13Step) <= tol)
            finding = IsotopePeak;
        else
        {
            foreach (var alt in Adducts.Alternatives)
            {
                if (alt == adduct) continue;
                if (Adducts.Shift(alt, mass.Value) is { } e2 && Math.Abs(prec - e2) <= tol) { fits = $"[{alt}]+"; break; }
            }
            finding = fits == "[M]+" && charge > 0 ? PermanentCation : fits.Length > 0 ? OtherAdduct : DoesNotFit;
        }
        var (atStated, atExpected) = IonsAt(s, prec, expected.Value, tol >= 0.5 ? 0.5 : 0.02);
        var reading = (atStated >= 0.01, atExpected >= 0.01) switch
        {
            (true, false) => "spectrum has an ion at the stated precursor, none at the expected m/z: compound, structure or adduct may be wrong",
            (false, true) => "spectrum has an ion at the expected m/z, none at the stated precursor: the stated precursor m/z may be wrong",
            (true, true) => "ions at both m/z (two precursors isolated together?)",
            _ => "",
        };
        return result with
        {
            PrecursorFinding = finding, FitsInstead = fits, IonAtStated = atStated, IonAtExpected = atExpected,
            Reading = IsLabelSlip(finding) ? "" : reading,
        };
    }

    private static (int Count, double Strongest) PeaksFarAbove(Spectrum s, string adduct)
    {
        if (s.PeakCount == 0 || Adducts.ChargeOf(adduct) > 1) return (0, 0);
        var max = s.Intensity.Max();
        if (!(max > 0)) return (0, 0);
        int n = 0;
        double strongest = 0;
        for (var i = 0; i < s.PeakCount; i++)
        {
            var rel = s.Intensity[i] / max;
            if (rel >= StrongPeak && s.Mz[i] > s.PrecursorMz + FarAbove) { n++; strongest = Math.Max(strongest, rel); }
        }
        return (n, strongest);
    }

    /// <summary>
    /// Range of mass defects (m/z minus the nearest whole number) that a fragment ion of the compound can have: each
    /// element's defect times its count, negative and positive parts summed separately, plus the adduct ion or a
    /// proton, widened by <see cref="ImpossibleMargin"/>. Null for multiply charged adducts. As defect_window in
    /// scripts/review_list.py.
    /// </summary>
    public static (double Low, double High)? DefectWindow(IReadOnlyDictionary<string, int> atoms, string adduct)
    {
        var shift = Adducts.Shift(adduct, 0.0);
        if (shift is null || shift != Adducts.Shift(adduct, 0.0, single: true)) return null;
        var k = Regex.Match(adduct.Trim(), @"^(\d*)M");
        var mult = k.Success && k.Groups[1].Value.Length > 0 ? int.Parse(k.Groups[1].Value, CultureInfo.InvariantCulture) : 1;
        double lo = 0, hi = 0;
        foreach (var el in atoms.Keys.OrderBy(e => e, StringComparer.Ordinal))
        {
            var mono = Elements.Monoisotopic[el];
            var d = mono - Math.Round(mono);
            if (d < 0) lo += atoms[el] * d;
            else hi += atoms[el] * d;
        }
        var dIon = shift.Value - Math.Round(shift.Value);
        return (mult * lo + Math.Min(dIon, -Elements.Electron) - ImpossibleMargin,
                mult * hi + Math.Max(dIon, Elements.Proton - 1.0) + ImpossibleMargin);
    }

    /// <summary>
    /// Share of the intensity (peaks up to 2.5 Da above the precursor) outside the defect window, with 20 ppm (at least
    /// 0.005 Da) for the measurement. As impossible_share in scripts/review_list.py.
    /// </summary>
    public static double? ImpossibleShare(Spectrum s, IReadOnlyDictionary<string, int>? atoms, int charge, string adduct, bool lowRes)
    {
        if (atoms is null || adduct.Length == 0 || lowRes || charge > 1 || s.PeakCount == 0) return null;
        if (DefectWindow(atoms, adduct) is not { } win) return null;
        double total = 0;
        var coarse = 0;
        for (var i = 0; i < s.PeakCount; i++)
        {
            total += s.Intensity[i];
            if (Math.Abs(s.Mz[i] * 100 - Math.Round(s.Mz[i] * 100)) < 1e-6) coarse++;
        }
        if (!(total > 0) || (double)coarse / s.PeakCount >= 0.9) return null;
        double kept = 0, bad = 0;
        for (var i = 0; i < s.PeakCount; i++)
        {
            var mz = s.Mz[i];
            if (mz > s.PrecursorMz + 2.5) continue;
            kept += s.Intensity[i];
            var tol = Math.Max(20e-6 * mz, 0.005);
            var v = mz - (win.Low - tol);
            if (v - Math.Floor(v) > (win.High - win.Low) + 2 * tol) bad += s.Intensity[i];
        }
        return kept > 0 ? bad / kept : null;
    }

    private static (double Stated, double Expected) IonsAt(Spectrum s, double stated, double expected, double tol)
    {
        if (s.PeakCount == 0) return (0, 0);
        var max = s.Intensity.Max();
        if (!(max > 0)) return (0, 0);
        double a = 0, b = 0;
        for (var i = 0; i < s.PeakCount; i++)
        {
            var rel = s.Intensity[i] / max;
            if (Math.Abs(s.Mz[i] - stated) <= tol) a = Math.Max(a, rel);
            if (Math.Abs(s.Mz[i] - expected) <= tol) b = Math.Max(b, rel);
        }
        return (a, b);
    }
}

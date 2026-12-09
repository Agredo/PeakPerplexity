using System.Globalization;
using System.Text.RegularExpressions;

namespace PeakPerplexity.Checks;

/// <summary>
/// Adduct labels such as M+H, M+Na, M+H-H2O or M+2H: reading them from a record and computing the m/z they give for
/// a compound. Mirrors adduct() in scripts/pp_data.py and adduct_shift() in scripts/review_list.py.
/// </summary>
public static class Adducts
{
    /// <summary>Charge carriers (positive ions, electron mass already removed).</summary>
    public static readonly IReadOnlyDictionary<string, double> Ions = new Dictionary<string, double>
    {
        ["H"] = 1.007276, ["Na"] = 22.989218, ["K"] = 38.963158, ["Li"] = 7.015455, ["NH4"] = 18.033823,
        ["Ag"] = 106.904544,
    };

    /// <summary>Neutral groups written as abbreviations; other groups are read as formulas.</summary>
    public static readonly IReadOnlyDictionary<string, double> Neutrals = new Dictionary<string, double>
    {
        ["H2O"] = 18.010565, ["NH3"] = 17.026549, ["CO2"] = 43.989829, ["CO"] = 27.994915, ["CH3OH"] = 32.026215,
        ["MeOH"] = 32.026215, ["ACN"] = 41.026549, ["HCOOH"] = 46.005479, ["FA"] = 46.005479,
        ["CH3COOH"] = 60.021129, ["HAc"] = 60.021129, ["C2H4O2"] = 60.021129,
    };

    /// <summary>Common adducts tried when the stated one does not fit (singly charged, positive mode).</summary>
    public static readonly string[] Alternatives =
    {
        "M+H", "M+Na", "M+K", "M+NH4", "M", "M+H-H2O", "M+H-2H2O", "M+H-NH3", "2M+H", "2M+Na", "M+ACN+H", "M+CH3OH+H",
    };

    private static readonly Regex Label = new(@"^\[?(M(?:[+\-][A-Za-z0-9+\-]*)?)\]?\d*[+\-]?$", RegexOptions.Compiled);
    private static readonly Regex Whole = new(@"^(\d*)M((?:[+-]\d*[A-Za-z][A-Za-z0-9]*)*)$", RegexOptions.Compiled);
    private static readonly Regex Term = new(@"([+-])(\d*)([A-Za-z][A-Za-z0-9]*)", RegexOptions.Compiled);
    private static readonly Regex Typo = new(@"(?<=[+-])(\d*)H20(?![0-9A-Za-z])", RegexOptions.Compiled);
    private static readonly HashSet<string> Missing = new(StringComparer.OrdinalIgnoreCase)
        { "", "n/a", "na", "none", "null", "nan", "-", " " };

    /// <summary>
    /// The adduct of a record, e.g. "M+H": from precursor_type / adduct, otherwise the last word of the name (GNPS);
    /// empty if none is found. Labels starting with a number of molecules (2M+H) are not read.
    /// </summary>
    public static string FromMeta(IReadOnlyDictionary<string, string> meta, string name)
    {
        string? v = null;
        foreach (var k in new[] { "precursor_type", "adduct", "precursortype", "ion_type" })
            if (meta.TryGetValue(k, out var x) && !Missing.Contains(x.Trim())) { v = x.Trim(); break; }
        if (v is null)
        {
            var words = name.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries);
            v = words.Length > 0 ? words[^1] : "";
        }
        var m = Label.Match(v.Trim());
        return m.Success ? m.Groups[1].Value : "";
    }

    /// <summary>
    /// The m/z of [adduct] for a neutral monoisotopic mass (positive ions). The charge is the number of charge
    /// carriers, so M+2H and M+H+Na are doubly charged; <paramref name="single"/> gives the singly charged reading.
    /// Null for labels that cannot be understood: negative-mode labels (M-H2O-H, M+Cl), labels without a charge
    /// carrier (M-H2O, M+NH3) and numeric losses (M+H-99).
    /// </summary>
    public static double? Shift(string adduct, double mass, bool single = false)
    {
        var a = Typo.Replace(adduct.Trim(), "$1H2O");
        var m = Whole.Match(a);
        if (!m.Success) return null;
        var total = (m.Groups[1].Value.Length > 0 ? int.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture) : 1) * mass;
        var terms = Term.Matches(m.Groups[2].Value);
        if (terms.Count == 0) return total - Elements.Electron; // M: a permanent cation or a radical cation
        var charge = 0;
        foreach (Match t in terms)
        {
            var k = (t.Groups[2].Value.Length > 0 ? int.Parse(t.Groups[2].Value, CultureInfo.InvariantCulture) : 1)
                    * (t.Groups[1].Value == "+" ? 1 : -1);
            var grp = t.Groups[3].Value;
            if (Ions.TryGetValue(grp, out var ion))
            {
                total += k * ion;
                charge += k;
                continue;
            }
            double? val = Neutrals.TryGetValue(grp, out var n) ? n : Composition.Count(grp)?.Mass;
            if (val is null) return null;
            total += k * val.Value;
        }
        if (charge < 1) return null;
        return single ? total : total / charge;
    }

    /// <summary>The charge an adduct label implies (number of charge carriers); 1 for M; 0 if not understood.</summary>
    public static int ChargeOf(string adduct)
    {
        var m = Whole.Match(Typo.Replace(adduct.Trim(), "$1H2O"));
        if (!m.Success) return 0;
        var terms = Term.Matches(m.Groups[2].Value);
        if (terms.Count == 0) return 1;
        var charge = 0;
        foreach (Match t in terms)
            if (Ions.ContainsKey(t.Groups[3].Value))
                charge += (t.Groups[2].Value.Length > 0 ? int.Parse(t.Groups[2].Value, CultureInfo.InvariantCulture) : 1)
                          * (t.Groups[1].Value == "+" ? 1 : -1);
        return charge;
    }
}

using System.Text.Json;
using PeakPerplexity;
using PeakPerplexity.Checks;
using Xunit;
using Xunit.Abstractions;

namespace PeakPerplexity.Tests;

/// <summary>
/// The checks without the model (<see cref="LibraryCheck"/>) against the Python reference (scripts/review_list.py
/// with RDKit). Vectors: scripts/check_vectors.py on MassBank records.
/// </summary>
public class CheckTests
{
    private readonly ITestOutputHelper _out;
    public CheckTests(ITestOutputHelper output) => _out = output;

    private static JsonElement Vectors() => JsonDocument.Parse(
        File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "testdata", "check_vectors.json"))).RootElement;

    [Theory]
    [InlineData("C6H12O6", 180.063388, 0, 0)]
    [InlineData("C5H14NO+", 104.107539, 1, 0)]
    [InlineData("[C15H23N6O5S]+", 399.145064, 1, 0)]
    [InlineData("C12H8Cl6", 361.875716, 0, 6)]
    public void Formula(string formula, double mass, int charge, int halogens)
    {
        var c = Composition.FromFormula(formula)!;
        Assert.Equal(mass, c.Mass, 5);
        Assert.Equal(charge, c.Charge);
        Assert.Equal(halogens, c.Halogens);
    }

    [Theory]
    [InlineData("C6H12O6D")]   // D is not an element symbol here, as in RDKit
    [InlineData("glucose")]
    [InlineData("")]
    public void Formula_not_read(string formula) => Assert.Null(Composition.FromFormula(formula));

    [Theory]
    [InlineData("Cn1cnc2c1c(=O)n(C)c(=O)n2C", 194.080376, 0)]          // caffeine, aromatic
    [InlineData("C[N+](C)(C)CCO.[Cl-]", 104.107539, 1)]                 // choline chloride: largest component
    [InlineData("c1ccc2[nH]ccc2c1", 117.057849, 0)]                     // indole
    [InlineData("[2H]C([2H])([2H])N1C=NC2=C1C(=O)N(C)C(=O)N2C", 197.099206, 0)] // caffeine-d3
    public void Smiles(string smiles, double mass, int charge)
    {
        var c = Composition.FromSmiles(smiles)!;
        Assert.Equal(mass, c.Mass, 5);
        Assert.Equal(charge, c.Charge);
    }

    [Theory]
    [InlineData("M+H", 100.0, 101.007276)]
    [InlineData("M+Na", 100.0, 122.989218)]
    [InlineData("M+H-H2O", 100.0, 82.996711)]
    [InlineData("M+H-H20", 100.0, 82.996711)]   // a common typo
    [InlineData("M+2H", 100.0, 51.007276)]      // doubly charged
    [InlineData("M", 100.0, 99.999451)]
    public void Adduct_shift(string adduct, double mass, double mz) => Assert.Equal(mz, Adducts.Shift(adduct, mass)!.Value, 6);

    [Theory]
    [InlineData("M-H2O")]   // no charge carrier
    [InlineData("M+Cl")]    // negative mode
    [InlineData("M-H2O-H")] // negative mode
    [InlineData("M+H-99")]  // numeric loss
    public void Adduct_not_understood(string adduct) => Assert.Null(Adducts.Shift(adduct, 100.0));

    [Fact]
    public void Impossible_masses()
    {
        // synephrine C9H13NO2, [M+H]+: 58.9605 and 100.5044 cannot be fragments (values from scripts/review_list.py)
        var c = Composition.FromFormula("C9H13NO2")!;
        var w = LibraryCheck.DefectWindow(c.Atoms!, "M+H")!.Value;
        Assert.Equal(-0.02271976, w.Low, 6);
        Assert.Equal(0.12407542, w.High, 6);
        var s = new Spectrum("x", "synephrine", 168.1017, new[] { 58.9605, 100.5044, 150.0906, 168.1017 },
            new[] { 7.0, 7, 100, 50 });
        Assert.Equal(0.0853659, LibraryCheck.ImpossibleShare(s, c.Atoms, 0, "M+H", lowRes: false)!.Value, 6);
        Assert.Null(LibraryCheck.ImpossibleShare(s, c.Atoms, 0, "M+H", lowRes: true));
        Assert.Null(LibraryCheck.ImpossibleShare(s, c.Atoms, 0, "M+2H", lowRes: false));
        Assert.Null(LibraryCheck.ImpossibleShare(s, null, 0, "M+H", lowRes: false));
        // a hexachlorinated compound: its strongly negative mass defects are allowed by its formula
        var pcb = Composition.FromFormula("C12H4Cl6")!;
        var s2 = new Spectrum("y", "hexachlorobiphenyl", 357.8439, new[] { 287.9062, 322.8751, 357.8439 },
            new[] { 30.0, 50, 100 });
        Assert.Equal(0.0, LibraryCheck.ImpossibleShare(s2, pcb.Atoms, 0, "M", lowRes: false)!.Value, 9);
        // isotope-labelled structures are not judged
        Assert.Null(Composition.FromSmiles("[2H]C([2H])([2H])N1C=NC2=C1C(=O)N(C)C(=O)N2C")!.Atoms);
        Assert.Equal(13, Composition.FromSmiles("CNCC(O)c1ccc(O)cc1")!.Atoms!["H"]);
    }

    [Fact]
    public void Structures_match_rdkit()
    {
        int n = 0, bad = 0;
        foreach (var s in Vectors().GetProperty("structures").EnumerateArray())
        {
            var text = s.GetProperty("text").GetString()!;
            var c = s.GetProperty("kind").GetString() == "smiles" ? Composition.FromSmiles(text) : Composition.FromInchi(text);
            n++;
            if (c is not null && Math.Abs(c.Mass - s.GetProperty("mass").GetDouble()) < 1e-4 &&
                c.Charge == s.GetProperty("charge").GetInt32() && c.Halogens == s.GetProperty("halogens").GetInt32())
                continue;
            bad++;
            _out.WriteLine($"differs: {text} -> {c}");
        }
        _out.WriteLine($"structures: {n - bad} of {n} identical to RDKit");
        Assert.True(bad <= n / 200, $"{bad} of {n} structures differ from RDKit");
    }

    [Fact]
    public void Checks_match_python()
    {
        int n = 0, bad = 0, findings = 0, judged = 0, impossible = 0;
        static bool SameShare(double? net, JsonElement py) =>
            py.ValueKind == JsonValueKind.Null ? net is null : net is { } x && Math.Abs(x - py.GetDouble()) < 1e-6;
        foreach (var v in Vectors().GetProperty("cases").EnumerateArray())
        {
            var meta = new Dictionary<string, string>();
            foreach (var p in v.GetProperty("meta").EnumerateObject())
                if (p.Value.GetString() is { Length: > 0 } val) meta[p.Name] = val;
            var peaks = v.GetProperty("peaks").EnumerateArray().Select(p => (p[0].GetDouble(), p[1].GetDouble()))
                .OrderBy(p => p.Item1).ToArray();
            var spec = new Spectrum(v.GetProperty("id").GetString()!, meta.GetValueOrDefault("name", ""),
                v.GetProperty("precursor_mz").GetDouble(), peaks.Select(p => p.Item1).ToArray(),
                peaks.Select(p => p.Item2).ToArray(), meta);
            var r = LibraryCheck.Check(spec);
            n++;
            var expected = v.GetProperty("expected");
            var ok = r.Adduct == v.GetProperty("adduct").GetString()
                     && r.InstrumentClass == v.GetProperty("instrument_class").GetString()
                     && r.MassChecked == v.GetProperty("checked").GetBoolean()
                     && (expected.ValueKind == JsonValueKind.Null || Math.Abs(r.ExpectedMz!.Value - expected.GetDouble()) < 1e-4)
                     && (r.PrecursorFinding ?? "") == v.GetProperty("finding").GetString()
                     && r.FitsInstead == v.GetProperty("fits_instead").GetString()
                     && r.HalogenIsotope == v.GetProperty("halogen_isotope").GetBoolean()
                     && (r.ExactMassFinding is not null) == v.GetProperty("exact_mass_off").GetBoolean()
                     && SameShare(r.ImpossibleShare, v.GetProperty("impossible_share"));
            if (r.PrecursorFinding is not null) findings++;
            if (r.ImpossibleShare is not null) judged++;
            if (r.ImpossibleMasses) impossible++;
            if (ok) continue;
            bad++;
            _out.WriteLine($"differs: {spec.Id}: {r.Adduct} {r.ExpectedMz} '{r.PrecursorFinding}' share {r.ImpossibleShare} vs " +
                           $"{v.GetProperty("adduct")} {expected} '{v.GetProperty("finding")}' share {v.GetProperty("impossible_share")}");
        }
        _out.WriteLine($"checks: {n - bad} of {n} records identical to Python ({findings} with a precursor finding; " +
                       $"impossible masses judged for {judged}, {impossible} with a finding)");
        Assert.Equal(0, bad);
    }
}

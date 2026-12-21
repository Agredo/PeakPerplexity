using System.Text.Json;
using PeakPerplexity;
using Xunit;
using Xunit.Abstractions;

namespace PeakPerplexity.Tests;

/// <summary>Compares rule v2 (<see cref="NoiseRuleV2"/>, <see cref="PeakFeatures"/>, <see cref="MassDefectBand"/>) with
/// the Python reference (scripts/rule_v2.py, testdata/noise_rule_v2.json).</summary>
public class NoiseRuleV2Tests
{
    private readonly ITestOutputHelper _out;

    public NoiseRuleV2Tests(ITestOutputHelper output) => _out = output;

    private static readonly Lazy<JsonElement> Vectors = new(() =>
    {
        var path = Path.Combine(AppContext.BaseDirectory, "testdata", "noise_rule_v2.json");
        return JsonDocument.Parse(File.ReadAllText(path)).RootElement;
    });

    private static double[] Doubles(JsonElement a, double nullValue = double.NaN) =>
        a.EnumerateArray().Select(x => x.ValueKind == JsonValueKind.Null ? nullValue : x.GetDouble()).ToArray();

    [Fact]
    public void Band_matches_python()
    {
        var band = Vectors.Value.GetProperty("band");
        var lo = Doubles(band.GetProperty("lo"), double.PositiveInfinity);
        var hi = Doubles(band.GetProperty("hi"), double.NegativeInfinity);
        Assert.Equal(lo.Length, MassDefectBand.Lo.Count);
        for (var n = 0; n < lo.Length; n++)
        {
            Assert.Equal(lo[n], MassDefectBand.Lo[n], 12);
            Assert.Equal(hi[n], MassDefectBand.Hi[n], 12);
        }
        _out.WriteLine($"rule v2: mass-defect band identical to Python ({lo.Length} nominal masses)");
    }

    [Fact]
    public void Coefficients_match_python()
    {
        var v = Vectors.Value;
        var rule = NoiseRuleV2.Candidate;
        Assert.Equal(2, v.GetProperty("version").GetInt32());
        Assert.Equal(v.GetProperty("intercept").GetDouble(), rule.Intercept, 12);
        var names = v.GetProperty("features").EnumerateArray().Select(x => x.GetString()!).ToArray();
        Assert.Equal(PeakFeatures.Names, names);
        var coef = v.GetProperty("coefficients");
        for (var k = 0; k < names.Length; k++)
            Assert.Equal(coef.GetProperty(names[k]).GetDouble(), rule.Coefficients[k], 12);
        Assert.Equal(Doubles(v.GetProperty("losses")), PeakFeatures.Losses);
        Assert.Equal(v.GetProperty("threshold").GetDouble(), rule.Threshold, 12);
        Assert.Equal(v.GetProperty("strong_rel").GetDouble(), rule.StrongIntensity, 12);
        Assert.Equal(v.GetProperty("min_mz").GetDouble(), rule.MinMz, 12);
        Assert.Equal(v.GetProperty("max_peaks").GetInt32(), rule.MaxPeaks);
    }

    [Fact]
    public void Features_probabilities_and_decisions_match_python()
    {
        var rule = NoiseRuleV2.Candidate;
        double maxFeature = 0, maxP = 0;
        int peaks = 0, spectra = 0;
        foreach (var s in Vectors.Value.GetProperty("spectra").EnumerateArray())
        {
            var mz = Doubles(s.GetProperty("mz"));
            var rel = Doubles(s.GetProperty("rel"));
            var prec = s.GetProperty("precursor_mz").GetDouble();
            var capped = s.GetProperty("capped").EnumerateArray().Select(x => x.GetInt32()).ToArray();
            Assert.Equal(capped, rule.Capped(rel));

            var f = PeakFeatures.Compute(capped.Select(i => mz[i]).ToArray(), capped.Select(i => rel[i]).ToArray(), prec);
            var expected = s.GetProperty("features");
            foreach (var name in PeakFeatures.Names)
            {
                var e = Doubles(expected.GetProperty(name));
                for (var j = 0; j < e.Length; j++)
                {
                    maxFeature = Math.Max(maxFeature, Math.Abs(e[j] - f[name][j]));
                    Assert.True(Math.Abs(e[j] - f[name][j]) < 1e-9, $"{s.GetProperty("id")}: {name}[{j}] {f[name][j]} vs {e[j]}");
                }
            }

            var decisions = rule.Decide(mz, rel, prec);
            var p = Doubles(s.GetProperty("p"));
            var reason = s.GetProperty("decision").EnumerateArray().Select(x => x.GetString()).ToArray();
            for (var i = 0; i < mz.Length; i++)
            {
                Assert.Equal(double.IsNaN(p[i]), double.IsNaN(decisions[i].Probability));
                if (!double.IsNaN(p[i]))
                {
                    maxP = Math.Max(maxP, Math.Abs(p[i] - decisions[i].Probability));
                    Assert.True(Math.Abs(p[i] - decisions[i].Probability) < 1e-9);
                }
                Assert.Equal(reason[i], decisions[i].Reason ?? "keep");
            }
            peaks += mz.Length;
            spectra++;
        }
        _out.WriteLine($"rule v2: {spectra} spectra, {peaks} peaks identical to Python " +
                       $"(features max |.NET - Python| {maxFeature:E1}, p(noise) {maxP:E1}, decisions all equal)");
    }

    [Fact]
    public void Decisions_follow_clean_v11()
    {
        // a strong peak with a loss no neutral formula can have, and weak isolated peaks: p(noise) high
        double prec = 300.1234;
        double[] mz = { 45.0, 101.5, 150.0601, 199.9, 251.4, 300.1234 };
        double[] rel = { 0.002, 0.002, 1.0, 0.002, 0.30, 0.2 };
        var rule = NoiseRuleV2.Candidate with { Threshold = 0.0 };   // everything suspicious
        var d = rule.Decide(mz, rel, prec);
        Assert.Null(d[0].Reason);                 // below m/z 50: never decided
        Assert.True(double.IsNaN(d[0].Probability));
        Assert.Null(d[2].Reason);                 // base peak: never removed
        Assert.Equal("noise", d[1].Reason);       // weak: removed
        Assert.Equal("review", d[4].Reason);      // strong (>= 5 %): only flagged
        Assert.Equal("review", d[5].Reason);
        Assert.False(d[4].Removed);
        Assert.True(d[1].Removed);

        var none = NoiseRuleV2.Candidate with { Threshold = 1.0 };  // nothing suspicious
        Assert.All(none.Decide(mz, rel, prec), x => Assert.Null(x.Reason));

        var many = Enumerable.Range(0, 250).Select(i => 60.0 + i).ToArray();
        var manyRel = many.Select((_, i) => (i + 1) / 250.0).ToArray();
        var capped = (NoiseRuleV2.Candidate with { Threshold = 1.0 }).Decide(many, manyRel, 400.0);
        Assert.Equal(50, capped.Count(x => x.Reason == "cap"));      // the 50 weakest beyond the 200 most intense
        Assert.All(capped.Take(50), x => Assert.Equal("cap", x.Reason));
    }
}

using System.Text.Json;
using PeakPerplexity;
using Xunit;

namespace PeakPerplexity.Tests;

/// <summary>Compares <see cref="NoiseRule.V1"/> with the rule fitted in Python (scripts/cleaning_rule.py).</summary>
public class NoiseRuleTests
{
    private static JsonElement Rule()
    {
        var path = Path.Combine(AppContext.BaseDirectory, "testdata", "noise_rule.json");
        return JsonDocument.Parse(File.ReadAllText(path)).RootElement;
    }

    [Fact]
    public void Coefficients_match_python()
    {
        var r = Rule();
        var v1 = NoiseRule.V1;
        Assert.Equal(1, r.GetProperty("version").GetInt32());
        Assert.Equal(r.GetProperty("intercept").GetDouble(), v1.Intercept, 12);
        Assert.Equal(r.GetProperty("c_log10_rel").GetDouble(), v1.CoefLog10Intensity, 12);
        Assert.Equal(r.GetProperty("c_bits").GetDouble(), v1.CoefBits, 12);
        Assert.Equal(r.GetProperty("rel_floor").GetDouble(), v1.RelFloor, 12);
        Assert.Equal(r.GetProperty("min_mz").GetDouble(), v1.MinMz, 12);
        Assert.Equal(r.GetProperty("default_threshold").GetDouble(), v1.Threshold, 12);
        Assert.Equal(r.GetProperty("max_bits").GetDouble(), v1.MaxBits, 12);
        Assert.Equal(r.GetProperty("strong_rel").GetDouble(), v1.StrongIntensity, 12);
    }

    [Fact]
    public void Probabilities_match_python()
    {
        foreach (var c in Rule().GetProperty("test_cases").EnumerateArray())
        {
            var p = NoiseRule.V1.Probability(c.GetProperty("rel").GetDouble(), c.GetProperty("bits").GetDouble());
            Assert.Equal(c.GetProperty("p").GetDouble(), p, 9);
        }
    }

    [Fact]
    public void Removal_reasons()
    {
        var rule = NoiseRule.V1;
        static PeakScore Peak(double mz, double rel, double bits) => new(0, mz, rel, 0, bits, bits, 0);

        Assert.Equal("noise", rule.Reason(Peak(200, 0.002, 10)));   // weak and fairly surprising
        Assert.Null(rule.Reason(Peak(200, 0.05, 10)));             // stronger, same surprise: stays
        Assert.Equal("bits", rule.Reason(Peak(200, 0.04, 15)));     // p(noise) 0.27, but worse than blind guessing
        Assert.Equal("review", rule.Reason(Peak(200, 0.5, 18)));    // strong: only flagged (v1.1)
        Assert.Equal("review", rule.Reason(Peak(200, 0.06, 25)));   // strong and p(noise) 0.79: still only flagged
        Assert.False(rule.ShouldRemove(Peak(200, 0.5, 18)));
        Assert.Null(rule.Reason(Peak(40, 0.002, 20)));              // below m/z 50: never removed

        var bitsOnly = rule with { Threshold = 1.0 };                // --max-noise off
        Assert.Null(bitsOnly.Reason(Peak(200, 0.002, 10)));
        var noiseOnly = rule with { MaxBits = double.PositiveInfinity }; // --max-bits off
        Assert.Null(noiseOnly.Reason(Peak(200, 0.5, 18)));
        var v1 = rule with { StrongIntensity = double.PositiveInfinity }; // --strong off: decision of rule v1
        Assert.Equal("bits", v1.Reason(Peak(200, 0.5, 18)));
        Assert.Equal("noise", v1.Reason(Peak(200, 0.06, 25)));
    }
}

using System.Text.Json;
using PeakPerplexity;
using Xunit;
using Xunit.Abstractions;

namespace PeakPerplexity.Tests;

/// <summary>
/// UltraMS port against the Python reference: test vectors from onnx/export_ultrams.py (leaf cases, windows, bits of
/// PyTorch and of every ONNX variant, mode i7). The model tests need peakperplexity-ultrams-{variant}.onnx in
/// PEAKPERPLEXITY_MODEL_DIR (CI: the release ultrams-onnx-v1) and are skipped otherwise.
/// </summary>
public class UltraMsTests
{
    private readonly ITestOutputHelper _out;

    public UltraMsTests(ITestOutputHelper output) => _out = output;

    private static readonly string VectorPath = Path.Combine(AppContext.BaseDirectory, "testdata", "ultrams_vectors.json");

    private static JsonDocument? LoadVectors() =>
        File.Exists(VectorPath) ? JsonDocument.Parse(File.ReadAllText(VectorPath)) : null;

    private static Spectrum ToSpectrum(JsonElement s) => new(
        s.GetProperty("sid").GetString()!, s.GetProperty("sid").GetString()!, s.GetProperty("precursor_mz").GetDouble(),
        s.GetProperty("mz").EnumerateArray().Select(v => v.GetDouble()).ToArray(),
        s.GetProperty("intensity").EnumerateArray().Select(v => v.GetDouble()).ToArray());

    private static double[] Values(JsonElement a) =>
        a.EnumerateArray().Select(v => v.ValueKind == JsonValueKind.Null ? double.NaN : v.GetDouble()).ToArray();

    [Fact]
    public void Leaves_match_the_pretraining_targets()
    {
        Assert.Equal(1000, UltraMs.LeafIndex(100.0));
        Assert.Equal(1001, UltraMs.LeafIndex(100.05));   // float32 100.05000305: rounds up
        Assert.Equal(1009, UltraMs.LeafIndex(100.96));
        Assert.Equal(1099, UltraMs.LeafIndex(109.99));
        Assert.Equal(19999, UltraMs.LeafIndex(1999.97)); // step 9 also covers 0.85-1.0
        Assert.Equal(-1, UltraMs.LeafIndex(0.0));
        Assert.Equal(-1, UltraMs.LeafIndex(2000.0));
        using var doc = LoadVectors();
        if (doc is null) { _out.WriteLine("no UltraMS vectors, Python cases skipped"); return; }
        var n = 0;
        foreach (var c in doc.RootElement.GetProperty("leaf_cases").EnumerateArray())
        {
            Assert.Equal(c.GetProperty("leaf").GetInt32(), UltraMs.LeafIndex(c.GetProperty("mz").GetDouble()));
            n++;
        }
        _out.WriteLine($"{n} leaf cases identical to Python");
    }

    [Fact]
    public void Uniform_distribution_gives_reference_bits()
    {
        var lp0 = Enumerable.Repeat((float)-Math.Log(200), 200).ToArray();
        var lp1 = Enumerable.Repeat((float)-Math.Log(10), 30).ToArray();
        var (exact, tol, rank, _) = UltraMs.Bits(lp0, lp1, lp1, UltraMs.LeafIndex(123.4));
        Assert.True(Math.Abs(UltraMs.UniformBitsExact - exact) < 1e-4);
        Assert.True(Math.Abs(UltraMs.UniformBitsTolerant - tol) < 1e-4);
        Assert.Equal(0, rank);
        // at the edges only two leaves exist
        var (_, tolEdge, _, _) = UltraMs.Bits(lp0, lp1, lp1, 0);
        Assert.True(Math.Abs(Math.Log2(UltraMs.Leaves / 2.0) - tolEdge) < 1e-4);
    }

    [Fact]
    public void Neighbouring_leaves_across_interval_borders_use_the_neighbouring_conditions()
    {
        // leaf 1000 (100.0 Da): its lower neighbour 999 lies in the previous 1-Da and 10-Da interval
        var lp0 = Enumerable.Repeat(float.NegativeInfinity, 200).ToArray();
        lp0[9] = (float)Math.Log(0.25);
        lp0[10] = (float)Math.Log(0.75);
        var lp1 = Enumerable.Repeat(float.NegativeInfinity, 30).ToArray();
        lp1[0 * 10 + 9] = 0f;   // condition l0 - 1 (90-100 Da): all mass on 99 Da
        lp1[1 * 10 + 0] = 0f;   // condition l0 (100-110 Da): all mass on 100 Da
        var lp2 = Enumerable.Repeat(float.NegativeInfinity, 30).ToArray();
        lp2[0 * 10 + 9] = 0f;   // condition p - 1 (99 Da): all mass on 99.9
        lp2[1 * 10 + 0] = (float)Math.Log(0.5);
        lp2[1 * 10 + 1] = (float)Math.Log(0.5);
        var (exact, tol, _, top1) = UltraMs.Bits(lp0, lp1, lp2, 1000);
        Assert.True(Math.Abs(-Math.Log2(0.75 * 0.5) - exact) < 1e-5);
        Assert.True(Math.Abs(-Math.Log2(0.25 + 0.75 * 0.5 + 0.75 * 0.5) - tol) < 1e-5);
        Assert.True(top1);
    }

    [Fact]
    public void Windows_and_passes_cover_every_peak_once()
    {
        var n = 290;
        var mz = Enumerable.Range(0, n).Select(i => 50.0 + i * 3.1).ToArray();
        var it = Enumerable.Range(0, n).Select(i => (double)((i * 37) % 101 + 1)).ToArray();
        var s = new Spectrum("t", "t", 1200, mz, it);
        var windows = UltraMs.Windows(s);
        Assert.Equal(3, windows.Count);
        Assert.All(windows, w => Assert.True(w.Members.Length <= UltraMs.MaxPeaks));
        var scored = UltraMs.Batches(s).SelectMany(b => b.PeakIndices.Where(i => i >= 0)).ToList();
        Assert.Equal(n, scored.Count);
        Assert.Equal(n, scored.Distinct().Count());
        var first = UltraMs.Batches(s).First();
        Assert.Equal(UltraMs.DefaultPasses, first.Rows);
        // hidden peaks are (0, 0), the rest keep m/z and relative intensity
        for (var r = 0; r < first.Rows; r++)
            for (var k = 0; k < first.MasksPerRow; k++)
            {
                if (first.PeakIndices[r * first.MasksPerRow + k] < 0) continue;
                var pos = (int)first.QueryPositions[r * first.MasksPerRow + k];
                Assert.Equal(0f, first.Peaks[(r * first.Length + pos) * 2]);
                Assert.Equal(0f, first.Peaks[(r * first.Length + pos) * 2 + 1]);
            }
    }

    [Fact]
    public void Domain_accepts_negative_mode_and_up_to_2000_for_UltraMS_only()
    {
        var meta = new Dictionary<string, string> { ["ion_mode"] = "NEGATIVE", ["precursor_type"] = "[M-H]-" };
        var mz = new[] { 60.0, 80.0, 120.0, 300.0, 1400.0 };
        var it = new[] { 10.0, 20.0, 30.0, 40.0, 50.0 };
        var neg = new Spectrum("n", "n", 1500.0, mz, it, meta);
        Assert.Equal("not positive ion mode", Domain.Check(neg));
        Assert.Null(Domain.Check(neg, DomainLimits.UltraMs));
        var twice = new Spectrum("d", "d", 700.0, mz, it, new Dictionary<string, string> { ["precursor_type"] = "[M-2H]2-" });
        Assert.Equal("precursor not singly charged", Domain.Check(twice, DomainLimits.UltraMs));
        Assert.Equal(5, Domain.Clean(neg, UltraMs.MaxMz).PeakCount);
        Assert.Equal(4, Domain.Clean(neg).PeakCount);
    }

    [Fact]
    public void Windows_match_python()
    {
        using var doc = LoadVectors();
        if (doc is null) { _out.WriteLine("no UltraMS vectors, skipped"); return; }
        var n = 0;
        foreach (var s in doc.RootElement.GetProperty("spectra").EnumerateArray())
        {
            var spectrum = ToSpectrum(s);
            var expected = s.GetProperty("window").EnumerateArray().Select(v => v.GetInt32()).ToArray();
            var actual = Enumerable.Repeat(-1, spectrum.PeakCount).ToArray();
            foreach (var b in UltraMs.Batches(spectrum))
                foreach (var i in b.PeakIndices.Where(i => i >= 0))
                    actual[i] = b.Window;
            Assert.Equal(expected, actual);
            Assert.Equal(s.GetProperty("n_windows").GetInt32(), UltraMs.Windows(spectrum).Count);
            n++;
        }
        _out.WriteLine($"{n} UltraMS spectra: windows identical to Python");
    }

    public static IEnumerable<object[]> Variants() => new[] { "fp16", "int8", "int4" }.Select(v => new object[] { v });

    [Theory]
    [MemberData(nameof(Variants))]
    public void Bits_match_python_onnxruntime(string variant)
    {
        using var doc = LoadVectors();
        var dir = Environment.GetEnvironmentVariable("PEAKPERPLEXITY_MODEL_DIR");
        var path = dir is null ? null : Path.Combine(dir, $"peakperplexity-ultrams-{variant}.onnx");
        if (doc is null || path is null || !File.Exists(path))
        {
            if (Environment.GetEnvironmentVariable("PEAKPERPLEXITY_REQUIRE_ULTRAMS") == "1")
                throw new FileNotFoundException("UltraMS model or vectors missing", path ?? VectorPath);
            _out.WriteLine($"UltraMS {variant}: model or vectors missing, skipped");
            return;
        }
        using var model = PeakModel.Open(path);
        Assert.IsType<UltraMsModel>(model);
        double maxDiffOrt = 0, sumDiffTorch = 0;
        var count = 0;
        foreach (var s in doc.RootElement.GetProperty("spectra").EnumerateArray())
        {
            if (!s.TryGetProperty($"bits_exact_{variant}", out var pyExact)) { _out.WriteLine($"{variant}: no Python bits"); return; }
            var py = Values(pyExact);
            var pyTol = Values(s.GetProperty($"bits_tolerant_{variant}"));
            var torch = Values(s.GetProperty("bits_exact_pytorch"));
            var spectrum = ToSpectrum(s);
            var score = model.Score(spectrum, UltraMs.DefaultPasses);
            Assert.Equal(py.Count(double.IsFinite), score.Peaks.Count);
            foreach (var p in score.Peaks)
            {
                maxDiffOrt = Math.Max(maxDiffOrt, Math.Max(Math.Abs(p.BitsExact - py[p.PeakIndex]), Math.Abs(p.BitsTolerant - pyTol[p.PeakIndex])));
                sumDiffTorch += Math.Abs(p.BitsExact - torch[p.PeakIndex]);
                count++;
            }
        }
        _out.WriteLine($"UltraMS {variant}: {count} peaks, max |.NET - Python ORT| = {maxDiffOrt:E2} bits, " +
                       $"mean |.NET - PyTorch| = {sumDiffTorch / Math.Max(count, 1):F4} bits");
        Assert.True(maxDiffOrt < 1e-3, $"UltraMS {variant}: .NET differs from Python onnxruntime by {maxDiffOrt} bits");
    }
}

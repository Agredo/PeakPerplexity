using System.Text.Json;
using PeakPerplexity;
using Xunit;
using Xunit.Abstractions;

namespace PeakPerplexity.Tests;

/// <summary>
/// Compares the .NET port with the Python reference: test vectors are written by onnx/export_onnx.py
/// (preprocessed windows, mask positions and bits from PyTorch and from every ONNX variant).
/// </summary>
public class VectorTests
{
    private readonly ITestOutputHelper _out;

    public VectorTests(ITestOutputHelper output) => _out = output;

    private static readonly string VectorPath = Path.Combine(AppContext.BaseDirectory, "testdata", "vectors.json");

    private static JsonDocument? LoadVectors()
    {
        if (File.Exists(VectorPath)) return JsonDocument.Parse(File.ReadAllText(VectorPath));
        if (Environment.GetEnvironmentVariable("PEAKPERPLEXITY_REQUIRE_VECTORS") == "1")
            throw new FileNotFoundException("Test vectors missing", VectorPath);
        return null;
    }

    private static Spectrum ToSpectrum(JsonElement s) => new(
        s.GetProperty("sid").GetString()!, s.GetProperty("sid").GetString()!, s.GetProperty("precursor_mz").GetDouble(),
        s.GetProperty("mz").EnumerateArray().Select(v => v.GetDouble()).ToArray(),
        s.GetProperty("intensity").EnumerateArray().Select(v => v.GetDouble()).ToArray());

    [Fact]
    public void Preprocessing_matches_python_exactly()
    {
        using var doc = LoadVectors();
        if (doc is null) { _out.WriteLine("no test vectors, skipped"); return; }
        var n = 0;
        foreach (var s in doc.RootElement.GetProperty("spectra").EnumerateArray())
        {
            var spectrum = ToSpectrum(s);
            var batches = Preprocessing.Batches(spectrum).ToList();
            var expected = s.GetProperty("windows").EnumerateArray().ToList();
            Assert.Equal(expected.Count, batches.Count);
            for (var w = 0; w < batches.Count; w++)
            {
                var e = expected[w];
                var b = batches[w];
                Assert.Equal(e.GetProperty("window").GetInt32(), b.Window);
                var x = e.GetProperty("x").EnumerateArray().SelectMany(r => r.EnumerateArray()).Select(v => v.GetSingle()).ToArray();
                Assert.Equal(x.Length, b.X.Length);
                for (var i = 0; i < x.Length; i++) Assert.Equal(x[i], b.X[i]);
                Assert.Equal(e.GetProperty("pos").EnumerateArray().Select(v => v.GetInt64()), b.MaskPositions);
                Assert.Equal(e.GetProperty("peak_index").EnumerateArray().Select(v => v.GetInt32()), b.PeakIndices);
                n++;
            }
            // several hidden peaks per pass (models v2): same groups as Python
            var grouped = Preprocessing.Batches(spectrum, 3).ToList();
            Assert.Equal(expected.Count, grouped.Count);
            for (var w = 0; w < grouped.Count; w++)
            {
                if (!expected[w].TryGetProperty("groups", out var g)) continue;
                var pos = g.GetProperty("pos").EnumerateArray().SelectMany(r => r.EnumerateArray()).Select(v => v.GetInt64());
                var slot = g.GetProperty("slot").EnumerateArray().SelectMany(r => r.EnumerateArray()).Select(v => v.GetInt32());
                Assert.Equal(g.GetProperty("pos").GetArrayLength(), grouped[w].Rows);
                Assert.Equal(pos, grouped[w].MaskPositions);
                Assert.Equal(slot, grouped[w].PeakIndices);
                n++;
            }
        }
        _out.WriteLine($"{n} windows identical to Python (one and three passes)");
    }

    public static IEnumerable<object[]> Variants() => new[] { "int8", "fp8", "int4" }.Select(v => new object[] { v });

    [Theory]
    [MemberData(nameof(Variants))]
    public void Bits_match_python_onnxruntime(string variant)
    {
        using var doc = LoadVectors();
        var dir = Environment.GetEnvironmentVariable("PEAKPERPLEXITY_MODEL_DIR");
        var path = dir is null ? null : Path.Combine(dir, $"peakperplexity-dreams-{variant}.onnx");
        if (doc is null || path is null || !File.Exists(path)) { _out.WriteLine($"{variant}: model or vectors missing, skipped"); return; }

        using var model = new SurprisalModel(path);
        double maxDiffOrt = 0, sumDiffTorch = 0;
        var count = 0;
        foreach (var s in doc.RootElement.GetProperty("spectra").EnumerateArray())
        {
            var batches = Preprocessing.Batches(ToSpectrum(s)).ToList();
            var expected = s.GetProperty("windows").EnumerateArray().ToList();
            for (var w = 0; w < batches.Count; w++)
            {
                var e = expected[w];
                if (!e.TryGetProperty($"bits_exact_{variant}", out var pyExact)) { _out.WriteLine($"{variant}: no Python bits"); return; }
                var pyTol = e.GetProperty($"bits_tolerant_{variant}").EnumerateArray().Select(v => v.GetDouble()).ToArray();
                var torch = e.GetProperty("bits_exact_pytorch").EnumerateArray().Select(v => v.GetDouble()).ToArray();
                var py = pyExact.EnumerateArray().Select(v => v.GetDouble()).ToArray();
                var (exact, tol, _) = model.Run(batches[w]);
                for (var i = 0; i < exact.Length; i++)
                {
                    maxDiffOrt = Math.Max(maxDiffOrt, Math.Max(Math.Abs(exact[i] - py[i]), Math.Abs(tol[i] - pyTol[i])));
                    sumDiffTorch += Math.Abs(exact[i] - torch[i]);
                    count++;
                }
            }
        }
        _out.WriteLine($"{variant}: {count} peaks, max |.NET - Python ORT| = {maxDiffOrt:E2} bits, " +
                       $"mean |.NET - PyTorch| = {sumDiffTorch / Math.Max(count, 1):F4} bits");
        Assert.True(maxDiffOrt < 1e-3, $"{variant}: .NET differs from Python onnxruntime by {maxDiffOrt} bits");
    }

    [Theory]
    [MemberData(nameof(Variants))]
    public void Group_bits_match_python_onnxruntime(string variant)
    {
        using var doc = LoadVectors();
        var dir = Environment.GetEnvironmentVariable("PEAKPERPLEXITY_MODEL_DIR");
        var path = dir is null ? null : Path.Combine(dir, $"peakperplexity-dreams-{variant}.onnx");
        if (doc is null || path is null || !File.Exists(path)) { _out.WriteLine($"{variant}: model or vectors missing, skipped"); return; }
        using var model = new SurprisalModel(path);
        if (!model.SupportsGroups) { _out.WriteLine($"{variant}: model v1 (one peak per pass), skipped"); return; }

        double maxDiffOrt = 0;
        var count = 0;
        foreach (var s in doc.RootElement.GetProperty("spectra").EnumerateArray())
        {
            var batches = Preprocessing.Batches(ToSpectrum(s), 3).ToList();
            var expected = s.GetProperty("windows").EnumerateArray().ToList();
            for (var w = 0; w < batches.Count; w++)
            {
                if (!expected[w].TryGetProperty("groups", out var g) ||
                    !g.TryGetProperty($"bits_exact_{variant}", out var pyExact)) { _out.WriteLine($"{variant}: no Python group bits"); return; }
                var py = pyExact.EnumerateArray().Select(v => v.GetDouble()).ToArray();
                var pyTol = g.GetProperty($"bits_tolerant_{variant}").EnumerateArray().Select(v => v.GetDouble()).ToArray();
                var (exact, tol, _) = model.Run(batches[w]);
                var valid = Enumerable.Range(0, exact.Length).Where(k => batches[w].PeakIndices[k] >= 0).ToArray();
                Assert.Equal(py.Length, valid.Length);
                for (var i = 0; i < valid.Length; i++)
                {
                    maxDiffOrt = Math.Max(maxDiffOrt, Math.Max(Math.Abs(exact[valid[i]] - py[i]), Math.Abs(tol[valid[i]] - pyTol[i])));
                    count++;
                }
            }
        }
        _out.WriteLine($"{variant}, three passes: {count} peaks, max |.NET - Python ORT| = {maxDiffOrt:E2} bits");
        Assert.True(maxDiffOrt < 1e-3, $"{variant}: .NET differs from Python onnxruntime by {maxDiffOrt} bits (three passes)");
    }
}

public class UnitTests
{
    [Fact]
    public void Uniform_distribution_gives_reference_bits()
    {
        var lp = Enumerable.Repeat((float)-Math.Log(SurprisalModel.Classes), SurprisalModel.Classes).ToArray();
        var (exact, tol, rank) = SurprisalModel.Bits(lp, 123.456f);
        Assert.Equal(SurprisalModel.UniformBitsExact, exact, 3);
        Assert.Equal(SurprisalModel.UniformBitsTolerant, tol, 3);
        Assert.Equal(0, rank);
    }

    [Fact]
    public void Classes_use_bankers_rounding_and_clamp()
    {
        Assert.Equal(2469, SurprisalModel.ClassOf(123.456f));
        Assert.Equal(0, SurprisalModel.ClassOf(0.01f));
        Assert.Equal(SurprisalModel.Classes - 1, SurprisalModel.ClassOf(999.999f));
    }

    [Fact]
    public void Groups_take_every_third_peak_by_mz()
    {
        var mz = new[] { 100.0, 101.0, 150.0, 151.0, 200.0, 250.0, 300.0 };
        var groups = Preprocessing.Groups(new[] { 6, 5, 4, 3, 2, 1, 0 }, mz, 3);
        Assert.Equal(new[] { new[] { 0, 3, 6 }, new[] { 1, 4 }, new[] { 2, 5 } }, groups);
        Assert.Equal(7, Preprocessing.Groups(new[] { 0, 1, 2, 3, 4, 5, 6 }, mz, 1).Length);
        Assert.Equal(2, Preprocessing.Groups(new[] { 3, 0 }, mz, 3).Length);
    }

    [Fact]
    public void Large_spectra_are_split_into_windows_covering_every_peak_once()
    {
        var n = 137;
        var mz = Enumerable.Range(0, n).Select(i => 50.0 + i * 3.1).ToArray();
        var it = Enumerable.Range(0, n).Select(i => (double)((i * 37) % 101 + 1)).ToArray();
        var windows = Preprocessing.Windows(new Spectrum("t", "t", 600, mz, it));
        Assert.All(windows, w => Assert.True(w.Members.Length <= Preprocessing.MaxPeaks));
        var scored = windows.SelectMany(w => w.ToScore).ToList();
        Assert.Equal(n, scored.Count);
        Assert.Equal(n, scored.Distinct().Count());
    }

    [Fact]
    public void Reads_mgf_and_msp()
    {
        var dir = Directory.CreateTempSubdirectory();
        var mgf = Path.Combine(dir.FullName, "a.mgf");
        File.WriteAllText(mgf, "BEGIN IONS\nNAME=Caffeine\nPEPMASS=195.0877 1000\nCHARGE=1+\nIONMODE=Positive\n138.0662 999\n110.0713\t30\n42.0338 10\nEND IONS\n");
        var msp = Path.Combine(dir.FullName, "a.msp");
        File.WriteAllText(msp, "Name: Caffeine\nDB#: MSBNK-1\nPrecursor_type: [M+H]+\nIon_mode: P\nPrecursorMZ: 195.0877\nNum Peaks: 3\n42.0338 10\n110.0713 30 \"x\"\n138.0662 999\n\n");
        var a = SpectrumReader.Read(mgf).Single();
        var b = SpectrumReader.Read(msp).Single();
        Assert.Equal(3, a.PeakCount);
        Assert.Equal(a.Mz, b.Mz);
        Assert.Equal("MSBNK-1", b.Id);
        Assert.Null(Domain.Check(a, minPeaks: 3));
        Assert.Null(Domain.Check(b, minPeaks: 3));
    }
}

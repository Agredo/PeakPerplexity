using System.Text.Json;
using PeakPerplexity;
using Xunit;
using Xunit.Abstractions;

namespace PeakPerplexity.Tests;

/// <summary>
/// UltraMS embedding models (MoNA contrastive, Search, Unsupervised) against the Python reference: vectors written by
/// onnx/export_ultrams_embed.py (embeddings of PyTorch and of every ONNX variant). The model tests need
/// peakperplexity-ultrams-{kind}-{variant}.onnx in PEAKPERPLEXITY_MODEL_DIR and are skipped otherwise.
/// </summary>
public class UltraMsEmbedderTests
{
    private readonly ITestOutputHelper _out;

    public UltraMsEmbedderTests(ITestOutputHelper output) => _out = output;

    [Fact]
    public void Prepare_keeps_the_strongest_peaks_sorted_by_mz()
    {
        var mz = new[] { 300.0, 100.0, 0.0, 200.0, 150.0 };
        var it = new[] { 10.0, 40.0, 99.0, 20.0, 5.0 };
        var (peaks, n) = UltraMsEmbedder.Prepare(mz, it, 3)!.Value;
        Assert.Equal(3, n);
        Assert.Equal(new[] { 100f, 1f, 200f, 0.5f, 300f, 0.25f }, peaks);
        Assert.Null(UltraMsEmbedder.Prepare(new[] { 0.0, 100.0, 200.0 }, new[] { 1.0, 2.0, 3.0 }, 150));
    }

    public static IEnumerable<object[]> Cases() =>
        from kind in new[] { "mona", "search", "unsupervised" }
        from variant in new[] { "fp16", "int8", "int4" }
        select new object[] { kind, variant };

    [Theory]
    [MemberData(nameof(Cases))]
    public void Embeddings_match_python_onnxruntime(string kind, string variant)
    {
        var vectors = Path.Combine(AppContext.BaseDirectory, "testdata", $"ultrams_{kind}_vectors.json");
        var dir = Environment.GetEnvironmentVariable("PEAKPERPLEXITY_MODEL_DIR");
        var path = dir is null ? null : Path.Combine(dir, $"peakperplexity-ultrams-{kind}-{variant}.onnx");
        if (!File.Exists(vectors) || path is null || !File.Exists(path))
        {
            _out.WriteLine($"UltraMS {kind} {variant}: model or vectors missing, skipped");
            return;
        }
        using var doc = JsonDocument.Parse(File.ReadAllText(vectors));
        using var model = new UltraMsEmbedder(path);
        Assert.Equal(doc.RootElement.GetProperty("max_peaks").GetInt32(), model.MaxPeaks);
        double maxDiff = 0, minCos = 1, minCosCapped = 1;
        var n = 0;
        foreach (var s in doc.RootElement.GetProperty("spectra").EnumerateArray())
        {
            if (!s.TryGetProperty($"embedding_{variant}", out var py)) { _out.WriteLine($"{kind} {variant}: no Python embedding"); return; }
            var spectrum = new Spectrum(s.GetProperty("sid").GetString()!, "", s.GetProperty("precursor_mz").GetDouble(),
                s.GetProperty("mz").EnumerateArray().Select(v => v.GetDouble()).ToArray(),
                s.GetProperty("intensity").EnumerateArray().Select(v => v.GetDouble()).ToArray());
            var expected = py.EnumerateArray().Select(v => v.GetSingle()).ToArray();
            var actual = model.Embed(new[] { spectrum }, normalize: false)[0]!;
            Assert.Equal(expected.Length, actual.Length);
            var cos = UltraMsEmbedder.Cosine(expected, actual);
            if (spectrum.PeakCount > model.MaxPeaks)
            {
                // peaks of equal intensity at the cut-off may be chosen differently from numpy
                minCosCapped = Math.Min(minCosCapped, cos);
                continue;
            }
            maxDiff = Math.Max(maxDiff, expected.Zip(actual, (a, b) => Math.Abs(a - b)).Max());
            minCos = Math.Min(minCos, cos);
            n++;
        }
        _out.WriteLine($"UltraMS {kind} {variant}: {n} spectra, max |.NET - Python ORT| = {maxDiff:E2}, min cosine {minCos:F6}" +
                       (minCosCapped < 1 ? $"; spectra cut to {model.MaxPeaks} peaks: min cosine {minCosCapped:F4}" : ""));
        Assert.True(maxDiff < 1e-3 && minCos > 0.99999, $"UltraMS {kind} {variant}: .NET differs from Python ({maxDiff}, {minCos})");
        Assert.True(minCosCapped > 0.99, $"UltraMS {kind} {variant}: cut spectra differ ({minCosCapped})");
    }
}

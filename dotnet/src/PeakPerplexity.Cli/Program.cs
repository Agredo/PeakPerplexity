using System.Diagnostics;
using System.Globalization;
using System.Text;
using PeakPerplexity;

var inv = CultureInfo.InvariantCulture;

if (args.Length < 2 || args[0] is "-h" or "--help")
{
    Console.WriteLine("""
        PeakPerplexity: per-peak surprisal of MS/MS spectra with the DreaMS model (ONNX)

        Usage:
          peakperplexity score <spectra.mgf|msp> --model <model.onnx> [--out scores.csv] [--peaks peaks.csv]
          peakperplexity clean <spectra.mgf|msp> --model <model.onnx> --out cleaned.mgf [--max-bits 14.3]

        score  writes one row per spectrum (bits per peak, max, top-3, perplexity) and optionally one row per peak.
        clean  removes peaks whose exact surprisal is above --max-bits (default: 14.3 bits = worse than blind
               guessing) and writes the remaining spectra as MGF. The base peak is never removed.
        Spectra outside the DreaMS domain (negative mode, charge > 1, m/z > 1000, < 5 peaks) are skipped.
        """);
    return 1;
}

var command = args[0];
var input = args[1];
string? Opt(string name) { var i = Array.IndexOf(args, name); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }
var modelPath = Opt("--model") ?? Environment.GetEnvironmentVariable("PEAKPERPLEXITY_MODEL")
    ?? throw new ArgumentException("--model is required");
var maxBits = double.Parse(Opt("--max-bits") ?? "14.3", inv);

using var model = new SurprisalModel(modelPath);
var sw = Stopwatch.StartNew();
int ok = 0, skipped = 0;

if (command == "score")
{
    var outPath = Opt("--out") ?? Path.ChangeExtension(input, ".scores.csv");
    var peaksPath = Opt("--peaks");
    using var w = new StreamWriter(outPath, false, new UTF8Encoding(false));
    using var pw = peaksPath is null ? null : new StreamWriter(peaksPath, false, new UTF8Encoding(false));
    w.WriteLine("id,name,precursor_mz,n_peaks,n_scored,windows,bits_per_peak,bits_per_peak_exact,max_bits,top3_bits,perplexity,skipped");
    pw?.WriteLine("id,mz,rel_intensity,window,bits_exact,bits_tolerant,rank,low_mass");
    foreach (var raw in SpectrumReader.Read(input))
    {
        var reason = Domain.Check(raw);
        if (reason is not null)
        {
            skipped++;
            w.WriteLine(string.Create(inv, $"{Csv(raw.Id)},{Csv(raw.Name)},{raw.PrecursorMz},{raw.PeakCount},0,0,,,,,,{Csv(reason)}"));
            continue;
        }
        var s = Domain.Clean(raw);
        var r = model.Score(s);
        ok++;
        w.WriteLine(string.Create(inv,
            $"{Csv(s.Id)},{Csv(s.Name)},{s.PrecursorMz},{s.PeakCount},{r.Peaks.Count},{r.WindowCount},{r.BitsPerPeak:F3},{r.BitsPerPeakExact:F3},{r.MaxBits:F3},{r.Top3Bits:F3},{r.Perplexity:F1},"));
        if (pw is not null)
            foreach (var p in r.Peaks)
                pw.WriteLine(string.Create(inv, $"{Csv(s.Id)},{p.Mz},{p.RelativeIntensity:F5},{p.Window},{p.BitsExact:F3},{p.BitsTolerant:F3},{p.Rank},{(p.LowMass ? 1 : 0)}"));
    }
    Console.WriteLine($"{ok} spectra scored, {skipped} skipped, {sw.Elapsed.TotalSeconds:F1} s -> {outPath}");
}
else if (command == "clean")
{
    var outPath = Opt("--out") ?? throw new ArgumentException("--out is required for clean");
    var cleaned = new List<Spectrum>();
    var removed = 0;
    foreach (var raw in SpectrumReader.Read(input))
    {
        if (Domain.Check(raw) is not null) { skipped++; cleaned.Add(raw); continue; }
        var s = Domain.Clean(raw);
        var drop = model.Score(s).Peaks.Where(p => !p.LowMass && p.BitsExact > maxBits).Select(p => p.PeakIndex).ToHashSet();
        removed += drop.Count;
        var keep = Enumerable.Range(0, s.PeakCount).Where(i => !drop.Contains(i)).ToArray();
        cleaned.Add(new Spectrum(s.Id, s.Name, s.PrecursorMz, keep.Select(i => s.Mz[i]).ToArray(),
            keep.Select(i => s.Intensity[i]).ToArray(), s.Meta));
        ok++;
    }
    SpectrumReader.WriteMgf(outPath, cleaned);
    Console.WriteLine($"{ok} spectra cleaned ({removed} peaks above {maxBits} bits removed), {skipped} left unchanged, " +
                      $"{sw.Elapsed.TotalSeconds:F1} s -> {outPath}");
}
else
{
    Console.Error.WriteLine($"Unknown command '{command}'. Use score or clean.");
    return 1;
}
return 0;

static string Csv(string s) => s.Contains(',') || s.Contains('"') ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;

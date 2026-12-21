using System.Diagnostics;
using System.Globalization;
using System.Text;
using PeakPerplexity;

var inv = CultureInfo.InvariantCulture;

if (args.Length < 2 || args[0] is "-h" or "--help")
{
    Console.WriteLine("""
        PeakPerplexity: per-peak surprisal of MS/MS spectra with a masked-peak model (DreaMS or UltraMS, ONNX)

        Usage:
          peakperplexity check <library.mgf|msp> [--out findings.csv] [--report report.md] [--all]
                               [--model <model.onnx> [--max-noise 0.9] [--passes 3]]
          peakperplexity score <spectra.mgf|msp> --model <model.onnx> [--out scores.csv] [--peaks peaks.csv] [--passes 3]
          peakperplexity clean <spectra.mgf|msp> --model <model.onnx> --out cleaned.mgf [--passes 3]
                               [--max-noise 0.5] [--max-bits 14.3] [--strong 0.05] [--review review.csv]
          peakperplexity clean <spectra.mgf|msp> --rule v2 --out cleaned.mgf [--max-noise 0.5] [--strong 0.05]
                               [--review review.csv]

        --model   a DreaMS or an UltraMS model (peakperplexity-dreams-*.onnx, peakperplexity-ultrams-*.onnx); which one
                  is detected from its inputs. UltraMS also scores negative-mode spectra and m/z up to 2000.
        --passes  how many passes per model window: DreaMS 3 (default) hides every third peak (by m/z) at once, about
                  8 times faster than 1 at the same quality (run 6); 1 hides one peak per pass (reference).
                  Models v1 (onnx-models-v1) support only 1 and are used that way automatically. UltraMS: 7 (default),
                  about the 15 % of peaks it hid in pre-training.

        score  writes one row per spectrum (bits per peak, max, top-3, perplexity, peaks that clean would remove)
               and optionally one row per peak (bits, noise probability, decision: noise/bits/review/keep).
        clean  removes a peak (m/z >= 50) if its noise probability from intensity + bits is above --max-noise
               (default 0.5) or its exact surprisal is above --max-bits (default 14.3 bits = worse than blind
               guessing), and writes the remaining spectra as MGF. Peaks at or above --strong relative intensity
               (default 5 %) are never removed, only flagged ('review'; listed with --review). The base peak is
               never removed. --max-noise off: bits only. --max-bits off: noise probability only.
               --strong off: strong peaks are removed too (rule v1).
               Calibrated on curated MassBank spectra. For raw libraries with many very weak peaks (e.g. GNPS),
               --max-noise 0.9 keeps more weak real peaks; for Orbitrap spectra 0.7 is a good compromise.
               --rule v2: no model. The noise probability comes from the spectrum alone (intensity, intensity above
               the spectrum's weakest peak, mass defect against the precursor's, possible losses, isotope and
               neutral-loss links; run 13). Uses at most the 200 most intense peaks and removes the weaker rest, as
               in training. Same --max-noise and --strong; no --max-bits. Found real noise better than rule v1 in the
               project's replicate tests (AUC 0.87/0.88 vs. 0.83/0.83); calibrated on curated MassBank spectra too.
        check  checks a library without the model (no --model needed): does the precursor m/z fit the stated
               compound (formula, else InChI/SMILES) and adduct? Does the exact-mass field fit the formula? Are there
               strong peaks (>= 5 %) more than 10 Da above the precursor? Writes one row per spectrum with a finding
               (--all: every spectrum). Positive-mode MS2 spectra only; any precursor m/z. --report writes a summary
               for curators (Markdown). With --model also counts the strong peaks clean would flag (--max-noise,
               default 0.9) and marks the review list: spectra with two agreeing signals or ten or more flagged peaks.
        Spectra outside the model's domain are skipped by score and clean (DreaMS: negative mode, charge > 1, m/z > 1000,
        < 5 peaks; UltraMS: charge > 1, m/z > 2000, < 5 peaks). clean and check --model need the DreaMS model: the noise
        rule is fitted on DreaMS bits; with UltraMS, score writes the bits without noise probabilities.
        """);
    return 1;
}

var command = args[0];
var input = args[1];
string? Opt(string name) { var i = Array.IndexOf(args, name); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }
if (command == "check")
{
    CultureInfo.CurrentCulture = inv;
    IPeakModel? checkModel = null;
    Func<Spectrum, int?>? flag = null;
    var flagDescription = "";
    if (Opt("--model") is { } checkModelPath)
    {
        var m = checkModel = PeakModel.Open(checkModelPath);
        if (m is not SurprisalModel)
        {
            Console.Error.WriteLine("check --model needs the DreaMS model: the noise rule is fitted on DreaMS bits.");
            m.Dispose();
            return 1;
        }
        var p = int.Parse(Opt("--passes") ?? "3", inv);
        if (p > 1 && !m.SupportsGroups) p = 1;
        var maxNoise = double.Parse(Opt("--max-noise") ?? "0.9", inv);
        var flagRule = NoiseRule.V1 with { Threshold = maxNoise };
        flag = s => Domain.Check(s) is null ? m.Score(Domain.Clean(s), p).Peaks.Count(pk => flagRule.Reason(pk) == "review") : null;
        flagDescription = string.Create(inv, $"clean v1.1 with --max-noise {maxNoise}");
    }
    try
    {
        return CheckCommand.Run(input, new CheckOptions(Opt("--out") ?? Path.ChangeExtension(input, ".check.csv"),
            args.Contains("--all"), Opt("--report"), flag, flagDescription));
    }
    finally
    {
        checkModel?.Dispose();
    }
}
if (command == "clean" && (Opt("--rule") ?? "v1").Equals("v2", StringComparison.OrdinalIgnoreCase))
    return CleanV2(input);
if (Opt("--rule") is { } ruleName && !ruleName.Equals("v1", StringComparison.OrdinalIgnoreCase))
{
    Console.Error.WriteLine($"Unknown --rule '{ruleName}'. Use v1 (with --model) or v2 (clean, no model).");
    return 1;
}
var modelPath = Opt("--model") ?? Environment.GetEnvironmentVariable("PEAKPERPLEXITY_MODEL")
    ?? throw new ArgumentException("--model is required");
double Limit(string name, string fallback, double off)
{
    var v = Opt(name) ?? fallback;
    return v.Equals("off", StringComparison.OrdinalIgnoreCase) ? off : double.Parse(v, inv);
}
var rule = NoiseRule.V1 with
{
    Threshold = Limit("--max-noise", "0.5", 1.0),
    MaxBits = Limit("--max-bits", "14.3", double.PositiveInfinity),
    StrongIntensity = Limit("--strong", "0.05", double.PositiveInfinity),
};

using var model = PeakModel.Open(modelPath);
var isDreams = model is SurprisalModel;
var limits = model.Limits;
var passes = int.Parse(Opt("--passes") ?? model.DefaultPasses.ToString(inv), inv);
if (passes > 1 && !model.SupportsGroups)
{
    Console.Error.WriteLine("Note: this model (v1) hides one peak per pass; using --passes 1. Models v2 are about 8 times faster.");
    passes = 1;
}
var sw = Stopwatch.StartNew();
int ok = 0, skipped = 0;

if (command == "score")
{
    var outPath = Opt("--out") ?? Path.ChangeExtension(input, ".scores.csv");
    var peaksPath = Opt("--peaks");
    using var w = new StreamWriter(outPath, false, new UTF8Encoding(false));
    using var pw = peaksPath is null ? null : new StreamWriter(peaksPath, false, new UTF8Encoding(false));
    w.WriteLine("id,name,precursor_mz,n_peaks,n_scored,windows,bits_per_peak,bits_per_peak_exact,max_bits,top3_bits,perplexity,n_removed_by_clean,skipped");
    pw?.WriteLine("id,mz,rel_intensity,window,bits_exact,bits_tolerant,rank,low_mass,noise_probability,clean");
    foreach (var raw in SpectrumReader.Read(input))
    {
        var reason = Domain.Check(raw, limits);
        if (reason is not null)
        {
            skipped++;
            w.WriteLine(string.Create(inv, $"{Csv(raw.Id)},{Csv(raw.Name)},{raw.PrecursorMz},{raw.PeakCount},0,0,,,,,,,{Csv(reason)}"));
            continue;
        }
        var s = Domain.Clean(raw, limits.MaxMz);
        var r = model.Score(s, passes);
        ok++;
        // the noise rule is fitted on DreaMS bits; with UltraMS the rule columns stay empty
        var removed = isDreams ? r.Peaks.Count(rule.ShouldRemove).ToString(inv) : "";
        w.WriteLine(string.Create(inv,
            $"{Csv(s.Id)},{Csv(s.Name)},{s.PrecursorMz},{s.PeakCount},{r.Peaks.Count},{r.WindowCount},{r.BitsPerPeak:F3},{r.BitsPerPeakExact:F3},{r.MaxBits:F3},{r.Top3Bits:F3},{r.Perplexity:F1},{removed},"));
        if (pw is not null)
            foreach (var p in r.Peaks)
                pw.WriteLine(string.Create(inv,
                    $"{Csv(s.Id)},{p.Mz},{p.RelativeIntensity:F5},{p.Window},{p.BitsExact:F3},{p.BitsTolerant:F3},{p.Rank},{(p.LowMass ? 1 : 0)},") +
                    (isDreams ? string.Create(inv, $"{rule.Probability(p):F4},{rule.Reason(p) ?? "keep"}") : ","));
    }
    Console.WriteLine($"{ok} spectra scored with {model.Name} ({passes} pass{(passes == 1 ? "" : "es")} per window), {skipped} skipped, " +
                      $"{sw.Elapsed.TotalSeconds:F1} s -> {outPath}");
}
else if (command == "clean")
{
    if (!isDreams)
    {
        Console.Error.WriteLine("clean needs the DreaMS model: the noise rule is fitted on DreaMS bits.");
        return 1;
    }
    var outPath = Opt("--out") ?? throw new ArgumentException("--out is required for clean");
    var cleaned = new List<Spectrum>();
    int byNoise = 0, byBits = 0, total = 0;
    var reviewPath = Opt("--review");
    var review = new List<string>();
    foreach (var raw in SpectrumReader.Read(input))
    {
        if (Domain.Check(raw) is not null) { skipped++; cleaned.Add(raw); continue; }
        var s = Domain.Clean(raw);
        total += s.PeakCount;
        var drop = new HashSet<int>();
        foreach (var p in model.Score(s, passes).Peaks)
        {
            switch (rule.Reason(p))
            {
                case "noise": byNoise++; drop.Add(p.PeakIndex); break;
                case "bits": byBits++; drop.Add(p.PeakIndex); break;
                case "review":
                    review.Add(string.Create(inv,
                        $"{Csv(s.Id)},{Csv(s.Name)},{p.Mz},{p.RelativeIntensity:F5},{p.BitsExact:F3},{rule.Probability(p):F4}"));
                    break;
            }
        }
        var keep = Enumerable.Range(0, s.PeakCount).Where(i => !drop.Contains(i)).ToArray();
        cleaned.Add(new Spectrum(s.Id, s.Name, s.PrecursorMz, keep.Select(i => s.Mz[i]).ToArray(),
            keep.Select(i => s.Intensity[i]).ToArray(), s.Meta));
        ok++;
    }
    SpectrumReader.WriteMgf(outPath, cleaned);
    var removed = byNoise + byBits;
    if (reviewPath is not null)
        File.WriteAllLines(reviewPath, review.Prepend("id,name,mz,rel_intensity,bits_exact,noise_probability"));
    Console.WriteLine(string.Create(inv,
        $"{ok} spectra cleaned: {removed} of {total} peaks removed ({100.0 * removed / Math.Max(total, 1):F1} %; " +
        $"{byNoise} with p(noise) > {rule.Threshold}, {byBits} more with bits > {rule.MaxBits}), " +
        $"{review.Count} strong peaks flagged for review, {skipped} left unchanged, {sw.Elapsed.TotalSeconds:F1} s -> {outPath}"));
}
else
{
    Console.Error.WriteLine($"Unknown command '{command}'. Use check, score or clean.");
    return 1;
}
return 0;

// clean with rule v2: no model, the noise probability comes from the spectrum alone
int CleanV2(string path)
{
    CultureInfo.CurrentCulture = inv;
    var outPath = Opt("--out") ?? throw new ArgumentException("--out is required for clean");
    var v2 = NoiseRuleV2.Candidate with
    {
        Threshold = Limit("--max-noise", "0.5", 1.0),
        StrongIntensity = Limit("--strong", "0.05", double.PositiveInfinity),
    };
    var watch = Stopwatch.StartNew();
    var cleaned = new List<Spectrum>();
    int done = 0, left = 0, total = 0, byNoise = 0, byCap = 0;
    var review = new List<string>();
    foreach (var raw in SpectrumReader.Read(path))
    {
        if (Domain.Check(raw) is not null) { left++; cleaned.Add(raw); continue; }
        var s = Domain.Clean(raw);
        total += s.PeakCount;
        var decisions = v2.Decide(s);
        foreach (var d in decisions)
        {
            if (d.Reason == "noise") byNoise++;
            else if (d.Reason == "cap") byCap++;
            else if (d.Reason == "review")
                review.Add(string.Create(inv, $"{Csv(s.Id)},{Csv(s.Name)},{d.Mz},{d.RelativeIntensity:F5},,{d.Probability:F4}"));
        }
        var keep = decisions.Where(d => !d.Removed).Select(d => d.PeakIndex).ToArray();
        cleaned.Add(new Spectrum(s.Id, s.Name, s.PrecursorMz, keep.Select(i => s.Mz[i]).ToArray(),
            keep.Select(i => s.Intensity[i]).ToArray(), s.Meta));
        done++;
    }
    SpectrumReader.WriteMgf(outPath, cleaned);
    if (Opt("--review") is { } reviewPath)
        File.WriteAllLines(reviewPath, review.Prepend("id,name,mz,rel_intensity,bits_exact,noise_probability"));
    var removed = byNoise + byCap;
    Console.WriteLine(string.Create(inv,
        $"{done} spectra cleaned with rule v2 (no model): {removed} of {total} peaks removed ({100.0 * removed / Math.Max(total, 1):F1} %; " +
        $"{byNoise} with p(noise) > {v2.Threshold}, {byCap} beyond the {v2.MaxPeaks} most intense), " +
        $"{review.Count} strong peaks flagged for review, {left} left unchanged, {watch.Elapsed.TotalSeconds:F1} s -> {outPath}"));
    return 0;
}

static string Csv(string s) => s.Contains(',') || s.Contains('"') ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;

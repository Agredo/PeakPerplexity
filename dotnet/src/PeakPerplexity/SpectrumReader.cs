using System.Globalization;
using System.Text;

namespace PeakPerplexity;

/// <summary>Reads MGF and MSP (NIST / MassBank) files.</summary>
public static class SpectrumReader
{
    private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

    public static IEnumerable<Spectrum> Read(string path) =>
        Path.GetExtension(path).ToLowerInvariant() switch
        {
            ".mgf" => ReadMgf(path),
            ".msp" => ReadMsp(path),
            _ => throw new NotSupportedException($"Unsupported file type: {path}"),
        };

    public static IEnumerable<Spectrum> ReadMgf(string path)
    {
        var meta = new Dictionary<string, string>();
        var peaks = new List<(double Mz, double Int)>();
        var inside = false;
        var index = 0;
        foreach (var raw in File.ReadLines(path))
        {
            var line = raw.Trim();
            if (line.Length == 0) continue;
            if (line == "BEGIN IONS")
            {
                inside = true;
                meta = new Dictionary<string, string>();
                peaks = new List<(double, double)>();
                continue;
            }
            if (line == "END IONS")
            {
                inside = false;
                index++;
                var prec = FirstNumber(meta, "pepmass", "precursor_mz", "precursormz");
                if (prec is null || peaks.Count == 0) continue;
                var id = meta.GetValueOrDefault("spectrumid") ?? meta.GetValueOrDefault("title") ?? index.ToString(Inv);
                var name = meta.GetValueOrDefault("name") ?? meta.GetValueOrDefault("title") ?? $"spectrum {index}";
                yield return Build(id, name, prec.Value, peaks, meta);
                continue;
            }
            if (!inside) continue;
            if (StartsWithNumber(line))
            {
                if (TryParsePeak(line, out var p)) peaks.Add(p);
            }
            else
            {
                var eq = line.IndexOf('=');
                if (eq > 0) meta[line[..eq].Trim().ToLowerInvariant()] = line[(eq + 1)..].Trim();
            }
        }
    }

    public static IEnumerable<Spectrum> ReadMsp(string path)
    {
        var meta = new Dictionary<string, string>();
        var peaks = new List<(double Mz, double Int)>();
        var index = 0;

        Spectrum? Flush()
        {
            Spectrum? result = null;
            if (meta.Count > 0 || peaks.Count > 0)
            {
                index++;
                var prec = FirstNumber(meta, "precursormz", "precursor_mz", "precursor m/z", "pepmass");
                if (prec is not null && peaks.Count > 0)
                {
                    var id = meta.GetValueOrDefault("db#") ?? meta.GetValueOrDefault("accession") ?? index.ToString(Inv);
                    result = Build(id, meta.GetValueOrDefault("name") ?? $"spectrum {index}", prec.Value, peaks, meta);
                }
            }
            meta = new Dictionary<string, string>();
            peaks = new List<(double, double)>();
            return result;
        }

        foreach (var raw in File.ReadLines(path))
        {
            var line = raw.Trim();
            if (line.Length == 0)
            {
                var s = Flush();
                if (s is not null) yield return s;
                continue;
            }
            if (StartsWithNumber(line))
            {
                foreach (var chunk in line.Split(';'))
                    if (TryParsePeak(chunk, out var p)) peaks.Add(p);
            }
            else
            {
                var colon = line.IndexOf(':');
                if (colon > 0) meta[line[..colon].Trim().ToLowerInvariant()] = line[(colon + 1)..].Trim();
            }
        }
        var last = Flush();
        if (last is not null) yield return last;
    }

    /// <summary>Writes spectra as MGF (used by the clean command).</summary>
    public static void WriteMgf(string path, IEnumerable<Spectrum> spectra)
    {
        using var w = new StreamWriter(path, false, new UTF8Encoding(false));
        foreach (var s in spectra)
        {
            w.WriteLine("BEGIN IONS");
            foreach (var (k, v) in s.Meta)
            {
                if (k is "pepmass") continue;
                w.WriteLine($"{k.ToUpperInvariant()}={v}");
            }
            w.WriteLine(string.Create(Inv, $"PEPMASS={s.PrecursorMz}"));
            for (var i = 0; i < s.PeakCount; i++)
                w.WriteLine(string.Create(Inv, $"{s.Mz[i]} {s.Intensity[i]}"));
            w.WriteLine("END IONS");
            w.WriteLine();
        }
    }

    private static Spectrum Build(string id, string name, double prec, List<(double Mz, double Int)> peaks,
        Dictionary<string, string> meta)
    {
        var sorted = peaks.OrderBy(p => p.Mz).ToArray();
        return new Spectrum(id, name, prec, sorted.Select(p => p.Mz).ToArray(), sorted.Select(p => p.Int).ToArray(),
            new Dictionary<string, string>(meta));
    }

    private static bool StartsWithNumber(string line) =>
        line.Length > 0 && (char.IsDigit(line[0]) || ((line[0] == '-' || line[0] == '+') && line.Length > 1 && char.IsDigit(line[1])));

    private static bool TryParsePeak(string text, out (double Mz, double Int) peak)
    {
        peak = default;
        var parts = text.Replace('\t', ' ').Split(' ', StringSplitOptions.RemoveEmptyEntries);
        if (parts.Length < 2) return false;
        if (!double.TryParse(parts[0], NumberStyles.Float, Inv, out var mz)) return false;
        if (!double.TryParse(parts[1], NumberStyles.Float, Inv, out var intensity)) return false;
        peak = (mz, intensity);
        return true;
    }

    private static double? FirstNumber(Dictionary<string, string> meta, params string[] keys)
    {
        foreach (var k in keys)
        {
            if (!meta.TryGetValue(k, out var v)) continue;
            var first = v.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries).FirstOrDefault();
            if (first is not null && double.TryParse(first, NumberStyles.Float, Inv, out var d)) return d;
        }
        return null;
    }
}

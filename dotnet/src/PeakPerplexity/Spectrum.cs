namespace PeakPerplexity;

/// <summary>An MS/MS spectrum: precursor m/z and peaks (m/z, intensity), peaks sorted by m/z.</summary>
public sealed class Spectrum
{
    public Spectrum(string id, string name, double precursorMz, double[] mz, double[] intensity,
        IReadOnlyDictionary<string, string>? meta = null)
    {
        if (mz.Length != intensity.Length)
            throw new ArgumentException("m/z and intensity arrays must have the same length.");
        Id = id;
        Name = name;
        PrecursorMz = precursorMz;
        Mz = mz;
        Intensity = intensity;
        Meta = meta ?? new Dictionary<string, string>();
    }

    public string Id { get; }
    public string Name { get; }
    public double PrecursorMz { get; }
    public double[] Mz { get; }
    public double[] Intensity { get; }

    /// <summary>All key/value metadata of the record, keys in lower case.</summary>
    public IReadOnlyDictionary<string, string> Meta { get; }

    public int PeakCount => Mz.Length;
}

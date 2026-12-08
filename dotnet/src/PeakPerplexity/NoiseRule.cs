namespace PeakPerplexity;

/// <summary>
/// Decides which peaks the <c>clean</c> command removes. A peak with m/z ≥ <see cref="MinMz"/> is removed if
/// <list type="bullet">
/// <item>its noise probability (from relative intensity and exact bits) is above <see cref="Threshold"/>, or</item>
/// <item>its exact surprisal is above <see cref="MaxBits"/> (worse than blind guessing), whatever its intensity.</item>
/// </list>
/// The base peak is never scored and therefore never removed.
/// </summary>
/// <remarks>
/// The noise probability is a logistic model fitted on MassBank replicate groups: peaks found in no other replicate
/// ("singletons") against peaks found in at least half of them (scripts/cleaning_rule.py, results/cleaning_rule/).
/// It is calibrated on those data (mostly QTOF spectra with relative intensities ≥ 0.1 %); intensities below
/// <see cref="RelFloor"/> are treated as <see cref="RelFloor"/>. The replicate data contain almost no strong noise
/// peaks, so the fitted part never removes strong peaks; the <see cref="MaxBits"/> part covers that case.
/// </remarks>
public sealed record NoiseRule(
    double Intercept,
    double CoefLog10Intensity,
    double CoefBits,
    double RelFloor,
    double MinMz,
    double Threshold,
    double MaxBits)
{
    /// <summary>Rule v1, fitted on scoring run 4 (268 replicate groups, 24,541 reproducible and 8,107 singleton peaks).</summary>
    public static NoiseRule V1 { get; } = new(
        Intercept: -9.026999830996685,
        CoefLog10Intensity: -2.7158408722199145,
        CoefBits: 0.2814540989239071,
        RelFloor: 1e-3,
        MinMz: 50.0,
        Threshold: 0.5,
        MaxBits: 14.3);

    /// <summary>Probability that a peak is noise, given its intensity relative to the base peak and its exact bits.</summary>
    public double Probability(double relativeIntensity, double bitsExact)
    {
        var z = Intercept + CoefLog10Intensity * Math.Log10(Math.Max(relativeIntensity, RelFloor)) + CoefBits * bitsExact;
        return 1.0 / (1.0 + Math.Exp(-z));
    }

    public double Probability(PeakScore peak) => Probability(peak.RelativeIntensity, peak.BitsExact);

    /// <summary>Why a peak would be removed: null if it stays.</summary>
    public string? Reason(PeakScore peak)
    {
        if (peak.Mz < MinMz) return null;
        if (Probability(peak) > Threshold) return "noise";
        if (peak.BitsExact > MaxBits) return "bits";
        return null;
    }

    public bool ShouldRemove(PeakScore peak) => Reason(peak) is not null;
}

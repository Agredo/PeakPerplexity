namespace PeakPerplexity;

/// <summary>
/// Decides which peaks the <c>clean</c> command removes. A peak with m/z ≥ <see cref="MinMz"/> is suspicious if
/// <list type="bullet">
/// <item>its noise probability (from relative intensity and exact bits) is above <see cref="Threshold"/>, or</item>
/// <item>its exact surprisal is above <see cref="MaxBits"/> (worse than blind guessing).</item>
/// </list>
/// Suspicious peaks below <see cref="StrongIntensity"/> are removed; stronger ones are only flagged for review
/// (since v1.1). The base peak is never scored and therefore never removed.
/// </summary>
/// <remarks>
/// The noise probability is a logistic model fitted on MassBank replicate groups: peaks found in no other replicate
/// ("singletons") against peaks found in at least half of them (scripts/cleaning_rule.py, results/cleaning_rule/).
/// Its ranking held on 243 MassBank groups and 31 GNPS groups it was not fitted on (run 5); its probabilities are
/// calibrated for curated MassBank QTOF spectra. In raw spectra (GNPS) and Orbitrap spectra weak peaks are real more
/// often, and a higher <see cref="Threshold"/> (0.9 or 0.7) keeps more of them.
/// Why strong peaks are only flagged: in 542 replicate groups (runs 4 and 5), the peaks of at least 5 % that rule v1
/// would have removed were reproducible peaks 358 times and singletons 27 times.
/// </remarks>
public sealed record NoiseRule(
    double Intercept,
    double CoefLog10Intensity,
    double CoefBits,
    double RelFloor,
    double MinMz,
    double Threshold,
    double MaxBits,
    double StrongIntensity = 0.05)
{
    /// <summary>Rule v1 (fitted on scoring run 4: 268 replicate groups, 24,541 reproducible and 8,107 singleton peaks),
    /// with the v1.1 decision: peaks at or above 5 % relative intensity are only flagged.</summary>
    public static NoiseRule V1 { get; } = new(
        Intercept: -9.026999830996685,
        CoefLog10Intensity: -2.7158408722199145,
        CoefBits: 0.2814540989239071,
        RelFloor: 1e-3,
        MinMz: 50.0,
        Threshold: 0.5,
        MaxBits: 14.3,
        StrongIntensity: 0.05);

    /// <summary>Probability that a peak is noise, given its intensity relative to the base peak and its exact bits.</summary>
    public double Probability(double relativeIntensity, double bitsExact)
    {
        var z = Intercept + CoefLog10Intensity * Math.Log10(Math.Max(relativeIntensity, RelFloor)) + CoefBits * bitsExact;
        return 1.0 / (1.0 + Math.Exp(-z));
    }

    public double Probability(PeakScore peak) => Probability(peak.RelativeIntensity, peak.BitsExact);

    /// <summary>
    /// "noise" or "bits" if the peak is removed (and why), "review" if it is suspicious but strong and therefore kept,
    /// null if it is not suspicious.
    /// </summary>
    public string? Reason(PeakScore peak)
    {
        if (peak.Mz < MinMz) return null;
        var reason = Probability(peak) > Threshold ? "noise" : peak.BitsExact > MaxBits ? "bits" : null;
        return reason is not null && peak.RelativeIntensity >= StrongIntensity ? "review" : reason;
    }

    public bool ShouldRemove(PeakScore peak) => Reason(peak) is "noise" or "bits";
}

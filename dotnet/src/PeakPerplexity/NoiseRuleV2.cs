namespace PeakPerplexity;

/// <summary>
/// Mass defects that plausible neutral CHNOPS formulas can have, per nominal mass (0 … 1200): C ≤ 85, N ≤ 10, O ≤ 25,
/// S ≤ 3, P ≤ 2, hydrogen at most 2C + N + P + 3, element ratios as in the "seven golden rules" (generous); without
/// carbon at most H4, O4, N2, S1, P1. Exact port of <c>mass_defect_band</c> in scripts/rule_v2.py.
/// </summary>
public static class MassDefectBand
{
    public const int MaxNominal = 1200;

    private const double C = 12.0, H = 1.00782503207, N = 14.0030740048, O = 15.99491461956, S = 31.97207100,
        P = 30.97376163;

    /// <summary>Lowest mass defect per nominal mass; +∞ where no formula has that nominal mass.</summary>
    public static IReadOnlyList<double> Lo => _lo;

    /// <summary>Highest mass defect per nominal mass; −∞ where no formula has that nominal mass.</summary>
    public static IReadOnlyList<double> Hi => _hi;

    private static readonly double[] _lo;
    private static readonly double[] _hi;

    static MassDefectBand()
    {
        _lo = Enumerable.Repeat(double.PositiveInfinity, MaxNominal + 1).ToArray();
        _hi = Enumerable.Repeat(double.NegativeInfinity, MaxNominal + 1).ToArray();
        for (var n = 0; n <= 10; n++)
        for (var o = 0; o <= 25; o++)
        for (var s = 0; s <= 3; s++)
        for (var p = 0; p <= 2; p++)
        for (var c = 0; c <= 85; c++)
        {
            var hMax = 2 * 85 + n + p + 3;
            for (var h = 0; h <= hMax; h++)
            {
                if (h > 2 * c + n + p + 3) break;
                var ok = c >= 1
                    ? h <= 3.1 * c + 4 && o <= 1.2 * c + 2 && n <= 1.3 * c + 1 && s <= 0.8 * c + 1 && p <= 0.3 * c + 1
                    : h <= 4 && o <= 4 && n <= 2 && s <= 1 && p <= 1;
                if (!ok || c + h + n + o + s + p == 0) continue;
                var nom = c * 12 + h + n * 14 + o * 16 + s * 32 + p * 31;
                if (nom > MaxNominal) continue;
                // same order of operations as numpy: c*C + h*H + n*N + o*O + s*S + p*P, left to right
                var mass = c * C + h * H + n * N + o * O + s * S + p * P;
                var md = mass - nom;
                if (md < _lo[nom]) _lo[nom] = md;
                if (md > _hi[nom]) _hi[nom] = md;
            }
        }
    }

    /// <summary>
    /// Distance (Da) of a neutral mass from the band: 0 if some plausible formula has this mass; NaN below 0.9 Da.
    /// The nominal mass is unknown for large mass defects, so the three nearest nominal masses are tried.
    /// </summary>
    public static double Distance(double delta)
    {
        if (!(delta >= 0.9)) return double.NaN;
        var best = double.PositiveInfinity;
        var r = (int)Math.Round(delta);   // round half to even, as numpy
        for (var k = -1; k <= 1; k++)
        {
            var n = Math.Clamp(r + k, 1, MaxNominal);
            var md = delta - n;
            var d = md < _lo[n] ? _lo[n] - md : md > _hi[n] ? md - _hi[n] : 0.0;
            if (d < best) best = d;
        }
        return best;
    }
}

/// <summary>
/// The features of rule v2 for every peak of one spectrum, from its own peaks and precursor m/z only (no formula, no
/// structure, no model). Exact port of <c>spectrum_features</c> in scripts/rule_v2.py; arrays are aligned with the
/// peaks passed in (sorted by m/z).
/// </summary>
public sealed class PeakFeatures
{
    public const double Iso = 1.003355;
    public const double RelFloor = 1e-3;
    public const double BadTolerance = 0.002;

    /// <summary>Common neutral losses (Da): CH3, CH4, NH3, H2O, HCN, CO, C2H4, CH2O, CH3OH, H2S, C2H2O, C3H6, HNCO, CO2,
    /// C2H4O, HCOOH, C4H8, N(CH3)3, C2H4O2, SO3, H3PO4, pentose, deoxyhexose, hexose, glucuronic acid.</summary>
    public static readonly double[] Losses =
    {
        15.023475, 16.0313, 17.026549, 18.010565, 27.010899, 27.994915, 28.0313, 30.010565, 32.026215, 34.005479,
        42.010565, 42.04695, 43.005814, 43.989829, 44.026215, 46.005479, 56.0626, 59.073499, 60.021129, 79.956815,
        97.976895, 132.042259, 146.057909, 162.052824, 176.032088,
    };

    /// <summary>Names of the rule's features, in the order of <see cref="NoiseRuleV2.Coefficients"/>.</summary>
    public static readonly string[] Names =
    {
        "li", "li_floor", "log_n_peaks", "abs_md_dev", "loss_out_capped", "loss_impossible", "bad_diff_share0",
        "iso_parent", "links", "good_link_int",
    };

    private PeakFeatures(double[][] values) => Values = values;

    /// <summary>Values[feature][peak], features in the order of <see cref="Names"/>.</summary>
    public double[][] Values { get; }

    public int PeakCount => Values[0].Length;

    public double[] this[string name] => Values[Array.IndexOf(Names, name)];

    private static double Tol(double mz) => 0.003 + 10e-6 * mz;

    /// <summary>Features of all peaks. mz sorted ascending; rel relative to the base peak.</summary>
    public static PeakFeatures Compute(IReadOnlyList<double> mz, IReadOnlyList<double> rel, double precursorMz)
    {
        var n = mz.Count;
        if (rel.Count != n) throw new ArgumentException("m/z and intensity must have the same length.");
        var v = Names.Select(_ => new double[n]).ToArray();
        if (n == 0) return new PeakFeatures(v);
        var r = new double[n];
        var min = double.PositiveInfinity;
        for (var i = 0; i < n; i++)
        {
            r[i] = Math.Max(rel[i], 1e-9);
            if (r[i] < min) min = r[i];
        }
        var logN = Math.Log10(n);
        var mdp = precursorMz - Math.Round(precursorMz);
        for (var i = 0; i < n; i++)
        {
            var m = mz[i];
            var t = Tol(m);
            v[0][i] = Math.Log10(Math.Max(r[i], RelFloor));                // li
            v[1][i] = Math.Log10(r[i] / min);                               // li_floor
            v[2][i] = logN;                                                 // log_n_peaks
            var md = m - Math.Round(m);
            v[3][i] = Math.Abs(md - mdp * m / precursorMz);                 // abs_md_dev
            var lossOut = MassDefectBand.Distance(precursorMz - m);
            if (double.IsNaN(lossOut)) lossOut = 0.0;
            v[4][i] = Math.Min(lossOut, 0.05);                              // loss_out_capped
            v[5][i] = lossOut > BadTolerance ? 1.0 : 0.0;                   // loss_impossible

            int heavier = 0, bad = 0;
            double good = 0.0;
            var isoParent = false;
            for (var j = 0; j < n; j++)
            {
                var d = mz[j] - m;
                if (Math.Abs(d + Iso) < t && r[j] > r[i]) isoParent = true;
                if (d > 0.9 && d < 150)
                {
                    heavier++;
                    if (MassDefectBand.Distance(d) > BadTolerance) bad++;
                    else good += r[j];
                }
            }
            var links = 0;
            foreach (var loss in Losses)
            {
                bool up = false, down = false;
                for (var j = 0; j < n && !(up && down); j++)
                {
                    var d = mz[j] - m;
                    if (Math.Abs(d - loss) < t) up = true;
                    if (Math.Abs(d + loss) < t) down = true;
                }
                links += (up ? 1 : 0) + (down ? 1 : 0);
            }
            v[6][i] = heavier > 0 ? (double)bad / heavier : 0.0;            // bad_diff_share0
            v[7][i] = isoParent ? 1.0 : 0.0;                                // iso_parent
            v[8][i] = links;                                                // links
            v[9][i] = Math.Log10(1e-3 + good);                              // good_link_int
        }
        return new PeakFeatures(v);
    }
}

/// <summary>What clean (rule v2) does with one peak.</summary>
/// <param name="Reason">"noise" (removed), "cap" (beyond the 200 most intense peaks, removed), "review" (suspicious
/// but strong, kept) or null (kept).</param>
/// <param name="Probability">p(noise); NaN for peaks that are not decided (base peak, m/z &lt; 50, cap).</param>
public sealed record PeakDecision(int PeakIndex, double Mz, double RelativeIntensity, double Probability, string? Reason)
{
    public bool Removed => Reason is "noise" or "cap";
}

/// <summary>
/// Cleaning rule v2: decides which peaks are noise without any model (run 13). A logistic regression over ten
/// features of the spectrum itself (<see cref="PeakFeatures"/>): intensity, intensity above the spectrum's weakest
/// peak, number of peaks, mass defect against the precursor's, whether the loss to the precursor and the mass
/// differences to heavier peaks are possible for a neutral CHNOPS formula, 13C isotope partner, links by common
/// neutral losses, and the intensity of heavier peaks linked by a possible loss.
/// </summary>
/// <remarks>
/// Fitted on the MassBank replicate groups of run 4 (singletons against reproducible peaks; scripts/noise_features.py,
/// results/run13/rule_v2_candidate.json). On the run-5 groups it was not fitted on, its AUC was 0.87 (MassBank) and
/// 0.88 (GNPS), against 0.83 and 0.83 for rule v1 (intensity + DreaMS bits). Like rule v1 it is calibrated for curated
/// MassBank spectra and overestimates the noise in raw libraries (GNPS: use a higher threshold, e.g. 0.9).
/// As in training, the features use at most the 200 most intense peaks; the weaker rest is removed ('cap').
/// Positive mode, charge 1, m/z ≤ 1000 (the domain it was fitted on).
/// </remarks>
public sealed record NoiseRuleV2(
    double Intercept,
    double[] Coefficients,
    double Threshold = 0.5,
    double StrongIntensity = 0.05,
    double MinMz = 50.0,
    int MaxPeaks = 200)
{
    /// <summary>The candidate fitted in run 13 (results/run13/rule_v2_candidate.json), with the decisions of clean
    /// v1.1: threshold 0.5, peaks at or above 5 % only flagged.</summary>
    public static NoiseRuleV2 Candidate { get; } = new(
        Intercept: -5.8518516339371125,
        Coefficients: new[]
        {
            -1.4639822312443502,  // li
            -3.033893361297285,   // li_floor
            1.638077065398037,    // log_n_peaks
            1.4526048044209208,   // abs_md_dev
            55.042202900361126,   // loss_out_capped
            -0.9452789230986273,  // loss_impossible
            0.47884695066790617,  // bad_diff_share0
            -0.7112182260189636,  // iso_parent
            -0.1978859072959454,  // links
            -0.1942288219354168,  // good_link_int
        });

    /// <summary>p(noise) for every peak of a feature set.</summary>
    public double[] Probabilities(PeakFeatures f)
    {
        if (Coefficients.Length != PeakFeatures.Names.Length)
            throw new InvalidOperationException($"rule v2 needs {PeakFeatures.Names.Length} coefficients.");
        var p = new double[f.PeakCount];
        for (var i = 0; i < p.Length; i++)
        {
            var z = Intercept;
            for (var k = 0; k < Coefficients.Length; k++) z += Coefficients[k] * f.Values[k][i];
            p[i] = 1.0 / (1.0 + Math.Exp(-z));
        }
        return p;
    }

    /// <summary>Indices of the <see cref="MaxPeaks"/> most intense peaks, in m/z order (ties as numpy's stable
    /// argsort: of equal intensities the later peaks are kept).</summary>
    public int[] Capped(IReadOnlyList<double> rel)
    {
        if (rel.Count <= MaxPeaks) return Enumerable.Range(0, rel.Count).ToArray();
        return Enumerable.Range(0, rel.Count).OrderBy(i => rel[i]).ThenBy(i => i)
            .Skip(rel.Count - MaxPeaks).OrderBy(i => i).ToArray();
    }

    /// <summary>Decisions for all peaks. mz sorted ascending; rel relative to the base peak.</summary>
    public PeakDecision[] Decide(IReadOnlyList<double> mz, IReadOnlyList<double> rel, double precursorMz)
    {
        var n = mz.Count;
        var result = new PeakDecision[n];
        var idx = Capped(rel);
        var inCap = new bool[n];
        foreach (var i in idx) inCap[i] = true;
        for (var i = 0; i < n; i++)
            if (!inCap[i]) result[i] = new PeakDecision(i, mz[i], rel[i], double.NaN, "cap");
        if (idx.Length == 0) return result;
        var f = PeakFeatures.Compute(idx.Select(i => mz[i]).ToArray(), idx.Select(i => rel[i]).ToArray(), precursorMz);
        var p = Probabilities(f);
        var basePos = 0;
        for (var j = 1; j < idx.Length; j++)
            if (rel[idx[j]] > rel[idx[basePos]]) basePos = j;
        for (var j = 0; j < idx.Length; j++)
        {
            var i = idx[j];
            if (j == basePos || mz[i] < MinMz)
            {
                result[i] = new PeakDecision(i, mz[i], rel[i], double.NaN, null);
                continue;
            }
            string? reason = p[j] > Threshold ? (rel[i] >= StrongIntensity ? "review" : "noise") : null;
            result[i] = new PeakDecision(i, mz[i], rel[i], p[j], reason);
        }
        return result;
    }

    /// <summary>Decisions for a spectrum prepared by <see cref="Domain.Clean(Spectrum)"/> (sorted by m/z).</summary>
    public PeakDecision[] Decide(Spectrum s)
    {
        var max = s.PeakCount == 0 ? 1.0 : s.Intensity.Max();
        return Decide(s.Mz, s.Intensity.Select(x => x / max).ToArray(), s.PrecursorMz);
    }
}

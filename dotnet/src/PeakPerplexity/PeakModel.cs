using Microsoft.ML.OnnxRuntime;

namespace PeakPerplexity;

/// <summary>A masked-peak model that scores every peak of a spectrum in bits (DreaMS or UltraMS).</summary>
public interface IPeakModel : IDisposable
{
    /// <summary>"DreaMS" or "UltraMS".</summary>
    string Name { get; }

    /// <summary>Passes per window used when none are given: 3 (DreaMS), 7 (UltraMS).</summary>
    int DefaultPasses { get; }

    /// <summary>False for DreaMS models v1, which hide one peak per pass only.</summary>
    bool SupportsGroups { get; }

    /// <summary>Which spectra the model was trained on (ion mode, m/z range).</summary>
    DomainLimits Limits { get; }

    /// <summary>Exact bits of blind guessing (log2 of the number of m/z classes).</summary>
    double UniformBitsExact { get; }

    SpectrumScore Score(Spectrum spectrum, int passes);
}

public static class PeakModel
{
    /// <summary>
    /// Session options for both models. Newer ONNX Runtime versions fuse the INT8 weights (DequantizeLinear + MatMul)
    /// into kernels that also round the activations to 8 bits; without the fusion the INT8 models compute in float32 as
    /// verified against PyTorch. No effect on INT4 (MatMulNBits).
    /// </summary>
    public static SessionOptions Options(int intraOpThreads = 0)
    {
        var options = new SessionOptions { GraphOptimizationLevel = GraphOptimizationLevel.ORT_ENABLE_ALL };
        options.AddSessionConfigEntry("session.disable_quant_qdq", "1");
        if (intraOpThreads > 0) options.IntraOpNumThreads = intraOpThreads;
        return options;
    }

    /// <summary>Opens a DreaMS or UltraMS ONNX model; which one is decided by the model's inputs.</summary>
    public static IPeakModel Open(string onnxPath, int intraOpThreads = 0)
    {
        var session = new InferenceSession(onnxPath, Options(intraOpThreads));
        if (UltraMsModel.Fits(session)) return new UltraMsModel(session);
        if (session.InputMetadata.ContainsKey("mask_pos")) return new SurprisalModel(session);
        var embedding = UltraMsEmbedder.Fits(session);
        session.Dispose();
        if (embedding)
            throw new ArgumentException($"{onnxPath} is an UltraMS embedding model (one vector per spectrum); use UltraMsEmbedder.");
        throw new ArgumentException($"{onnxPath} is neither a DreaMS nor an UltraMS model from PeakPerplexity.");
    }
}

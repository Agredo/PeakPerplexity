# PeakPerplexity.Net

Quality control for MS/MS spectral libraries (MGF, MSP), in .NET 11. Part of [PeakPerplexity](https://github.com/Agredo/PeakPerplexity).

## Command-line tool

Requires the .NET 11 SDK (for `dotnet tool install`) or runtime.

```bash
dotnet tool install --global PeakPerplexity.Tool        # or: dotnet tool install --global --add-source <folder with the .nupkg> PeakPerplexity.Tool

# checks without a model: precursor m/z against compound and adduct, exact-mass field, strong peaks above the precursor
peakperplexity check library.msp --out findings.csv --report report.md

# also flag implausible strong peaks with the DreaMS model, and list the spectra to review first
peakperplexity check library.msp --report report.md --model peakperplexity-dreams-int8.onnx

# per-peak surprisal; remove probable noise peaks
peakperplexity score library.mgf --model peakperplexity-dreams-int8.onnx --out scores.csv --peaks peaks.csv
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-noise 0.9

# the same without any model: rule v2 (intensity, noise floor and chemistry from m/z; since 0.3.0)
peakperplexity clean library.mgf --rule v2 --out cleaned.mgf --max-noise 0.9
```

The ONNX models (INT8 117 MB, INT4 73 MB) are not part of the package; download them from the release
[`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2). They are derived from the
DreaMS weights (Bushuiev et al., CC BY 4.0) and distributed under the same license.

`--model` also accepts an UltraMS model (FP16 412 MB, INT8 210 MB, INT4 137 MB from the release
[`ultrams-onnx-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1); derived from the UltraMS weights, Apache 2.0). The
tool recognizes the model by its inputs. With UltraMS, `score` also takes negative-mode spectra and m/z up to 2,000.
`clean` and `check --model` need DreaMS, because cleaning rule v1 is fitted on DreaMS bits. `clean --rule v2` needs
no model at all: its noise probability comes from the spectrum alone (intensity, intensity above the spectrum's weakest
peak, mass defect against the precursor's, whether losses are possible for a neutral formula, isotope and neutral-loss
links). It found real noise better than rule v1 in the project's replicate tests.

The library also has `UltraMsEmbedder` for the UltraMS embedding models (MoNA contrastive, Search): one unit-length
vector per spectrum, compared by cosine, e.g. for open library search. These models are not released yet.

## What the results mean

- **`check` (no model)** found most of the errors that held up when checked by hand: precursor values that do not fit
  the compound, wrong adducts, formulas without their isotope label, average molecular weights in the exact-mass
  field, ions far above the precursor.
- **Strong peaks the model flags** point to real problems where a second signal agrees.
- **`clean`** removes probable noise peaks. With the usual cosine search this does not identify more compounds
  (runs 9 and 14). Where every peak counts (binary similarity, entropy with raw spectra) it helps, mostly by removing
  weak peaks as such. `--rule v2` (no model) was never worse than raw spectra in these tests and better than rule v1,
  so it is the better choice for cleaning.

Details, numbers and limits: [README of the project](https://github.com/Agredo/PeakPerplexity#readme).

## Library

```csharp
using PeakPerplexity;
using PeakPerplexity.Checks;

using var model = new SurprisalModel("peakperplexity-dreams-int8.onnx");
foreach (var spectrum in SpectrumReader.Read("library.msp"))
{
    var r = LibraryCheck.Check(spectrum);                      // no model needed
    if (r.PrecursorFinding is not null)
        Console.WriteLine($"{r.Id}: {r.PrecursorFinding} (stated {r.PrecursorMz}, expected {r.ExpectedMz:F4})");

    if (Domain.Check(spectrum) is null)                        // positive mode, charge 1, m/z <= 1000, >= 5 peaks
    {
        var score = model.Score(Domain.Clean(spectrum), 3);    // bits per peak, three passes per window
        var flagged = score.Peaks.Count(p => NoiseRule.V1.Reason(p) == "review");

        // rule v2: no model; per peak p(noise) and "noise", "cap", "review" or null (kept)
        var decisions = NoiseRuleV2.Candidate.Decide(Domain.Clean(spectrum));
        var removed = decisions.Count(d => d.Removed);
    }
}
```

## License

Code: [MIT](https://github.com/Agredo/PeakPerplexity/blob/main/LICENSE). The ONNX models are not part of this package; they are derived from the DreaMS weights (Bushuiev et al.) and licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

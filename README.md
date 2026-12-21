# PeakPerplexity

**English** · [Deutsch](README.de.md)

**How surprised is an AI model by a mass spectrum?**

PeakPerplexity measures how *plausible* a tandem mass spectrum (MS/MS) is for a model that has seen millions of real spectra. The goal is to check spectral libraries automatically for noisy, broken or mis-assigned entries.

### Results at a glance

**In short:** the idea works in principle, but differently than hoped. The model's "surprise" does recognize implausible peaks, yet for cleaning spectra it adds little over the peak intensity, and cleaned spectra are not found more often in library search. Since run 13 a rule without any model (intensity above the spectrum's floor plus chemistry from m/z) even finds real noise better than intensity + bits; since run 14 it is in the .NET tool (`clean --rule v2`) and made library search worse in none of 15 comparisons. What has proved most useful are simple checks that need no model at all: they find real errors even in curated libraries, and almost all of their findings held up when checked by hand.

| Question | Answer | Where |
|---|---|---|
| Does the model recognize added noise peaks? | **Yes**, much better than classical measures: AUC 0.91, spectral entropy 0.59 | [run 2](#714-run-2-7-december-2026) |
| Does it recognize real noise (peaks that do not reproduce in repeated measurements)? | **Only a little better than intensity alone:** AUC 0.81 → 0.85 | [cleaning rule](#711-cleaning-rule-v1-intensity--bits-8-december-2026) |
| Does cleaning improve library search? | **Hardly, with the usual cosine.** Removing the weakest peaks does as well as rule v1 (run 9). Rule v2 without a model is never worse than raw spectra, better than v1 in all 15 comparisons, and beats removing as many of the weakest peaks in 2; gains only where every peak counts (binary, entropy) | [run 9](#76-run-9-does-cleaning-help-library-search-10-december-2026), [run 14](#71-run-14-rule-v2-in-net-and-in-library-search-21-december-2026-latest) |
| Does the model point to faulty spectra in whole libraries? | **As a pointer, yes:** where it flags ten or more strong peaks, the precursor fails to fit the stated compound 126 times as often | [run 8](#77-run-8-the-whole-massbank-library-and-a-review-list-9-december-2026) |
| Does stage 2 (FLARE: does the spectrum fit its structure?) find wrong structures? | **Grossly wrong ones partly** (37 % at 5 % false alarms), similar ones hardly (11 %); chimeric spectra hardly | [run 10a](#75-run-10-stage-2-does-the-spectrum-fit-its-stated-structure-10-december-2026) |
| Do both stages together work better than one? | **No.** Against spectra of the same compound from other labs, stage 1 adds nothing to stage 2 | [run 10b](#75-run-10-stage-2-does-the-spectrum-fit-its-stated-structure-10-december-2026) |
| Is the newer masked model UltraMS better than DreaMS? | **It predicts peaks far better, but does not find noise better:** real peaks cost 3 instead of 9 bits; added noise peaks AUC 0.94 vs. 0.95, real noise with intensity 0.84 vs. 0.85. New: it also works in negative mode (0.90 and 0.86), which DreaMS cannot score. ONNX models (FP16, INT8, INT4) as a [release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1) | [run 11](#74-run-11-ultrams-instead-of-dreams-15-december-2026) |
| Do the two other UltraMS models (MoNA, Search) help? | **For library search, with a big caveat:** in open search (no precursor filter) Search finds the right compound clearly more often than cosine (78 % instead of 61 % within MassBank); with a precursor filter MoNA helps between libraries (+9 points). But both were trained on public libraries that contain these spectra; for bits they bring nothing | [run 12](#73-run-12-the-two-ultrams-embedding-models-15-december-2026) |
| Does the model find real noise better than numbers without a model? | **No.** Intensity above the spectrum's weakest peak plus chemistry from m/z alone (mass defect, possible losses, links between peaks) beat intensity + bits: AUC 0.87 vs. 0.83 (MassBank), 0.88 vs. 0.83 (GNPS); the bits add at most 0.006 on top. Chemistry also gives the first signal for chimeric spectra (0.64–0.68, bits 0.51–0.53), but only for a random second compound | [run 13](#72-run-13-noise-without-the-model-16-december-2026) |
| What finds real errors best? | **Checks without a model:** precursor against compound and adduct, exact-mass field, strong peaks far above the precursor, intensity at masses no fragment can have. Confirmed by hand: 123 of 125 precursor findings in MassBank, 718 of 949 spectra in GNPS; of 26 spectra suggested in run 10, 24 | [run 8](#77-run-8-the-whole-massbank-library-and-a-review-list-9-december-2026), [run 10b](#75-run-10-stage-2-does-the-spectrum-fit-its-stated-structure-10-december-2026) |

**What this means for the project:**
- **The aim shifts from cleaning to quality control.** The original plan was to remove noise with the model. That works, but intensity alone does almost as well, a rule without a model does better (run 13), and library search does not improve. The real benefit is finding faulty *entries*: wrong precursors, wrong exact masses, noise spectra, spectra stored under another compound.
- **The most useful product is `peakperplexity check`** (.NET, no model, about 4 seconds for all of MassBank). It writes a report per contributor for curators ([MassBank](results/review/check_massbank.md), [GNPS](results/review/check_gnps.md)). Among its findings: 6,166 MassBank records with the average molecular weight in the exact-mass field, and 1,084 MassBank spectra with at least 10 % of their intensity at impossible masses.
- **The models are an optional extra, not the core.**
  - DreaMS (stage 1) flags implausible strong peaks.
  - FLARE (stage 2) points to spectra stored under another compound whose masses still fit, which no check without a structure model can see.
  - Both give ranked lists to look at, not verdicts.
  - UltraMS (run 11) can stand in for DreaMS where DreaMS cannot be used: negative mode and m/z up to 2,000. In positive mode it is not better.
  - For cleaning, the model is no longer needed: rule v2 (run 13) uses only intensity, the noise floor and chemistry from m/z. In .NET since run 14 (`clean --rule v2`); in library search it is never worse than raw spectra and better than v1.
- **The compression idea is half confirmed.** A learned model measures plausibility much better than classical measures, but it is not enough for a precise quality score or for cleaning. A true likelihood (an autoregressive model instead of a masked one) has not been tested. A far better masked model (UltraMS, run 11) does not find noise better either, so the limit seems to lie in the task more than in the model: weak real peaks and noise look alike. Run 13 corrects this in part: numbers without a model reach 0.87–0.89, so a good part of the limit lay in what the score looks at, not in the task.
- **Sensible next steps:** report the confirmed findings to MassBank and GNPS, publish the NuGet packages, bring explained intensity and FLARE into `check`, and test rule v2 (in .NET since run 14) in negative mode and against Spectral Denoising. Further: a ground truth from raw data and a discriminator instead of a predictor ([section 6](#beyond-surprise-three-ideas-after-run-13-not-yet-tested)).

> **Status:** proof of concept, 14 runs so far. Stages 1 and 2 run as GitHub Actions on public MassBank, GNPS and MassSpecGym data; results are added to this README after every run ([section 7](#7-results)). Latest:
> - Added noise peaks in curated spectra are found with AUC 0.91 (spectral entropy: 0.59), single noise peaks with 0.95.
> - On **real** noise (peaks that appear in only one of several replicate measurements) intensity alone reaches 0.81; intensity + bits reach 0.85.
> - From this, a cleaning rule ([section 7.11](#711-cleaning-rule-v1-intensity--bits-8-december-2026)): it removes about half of the non-reproducible peaks (old rule: 18 %) at 6.5 % of the reproducible ones. Fitted mostly on QTOF data.
> - Checked on 274 replicate groups it had never seen, from MassBank and, for the first time, GNPS ([section 7.10](#710-run-5-does-the-cleaning-rule-hold-on-new-data-9-december-2026)): its ranking holds (AUC 0.83, as good as a rule fitted on those data), but in raw GNPS spectra weak peaks are real more often, so a higher threshold fits there. Strong peaks (≥ 5 %) are now only flagged, never removed.
> - Run 7 scored the whole GNPS core library (12,194 spectra, [section 7.8](#78-run-7-the-whole-gnps-core-library-9-december-2026)): with the setting for raw libraries `clean` removes a quarter of the peaks (2.4 % of the intensity), and 3,991 spectra contain strong but implausible peaks; the extreme cases look like wrong or contaminated spectra.
> - Run 8 scored the whole MassBank library (63,117 spectra, [section 7.7](#77-run-8-the-whole-massbank-library-and-a-review-list-9-december-2026)). Two checks that do not use the model confirm the flags: where the model flags ten or more strong peaks, the precursor m/z fails to fit the stated compound 126 times as often as in unflagged MassBank spectra, and strong peaks far above the precursor are 62 times as common. From this, a [review list](results/review/review_list.csv) of 415 spectra for curators and a [list of 7,125 metadata findings](results/review/metadata_issues.csv), e.g. 6,166 MassBank records with the average molecular weight in the exact-mass field.
> - **Run 9: for library search the model adds nothing over intensity** ([section 7.6](#76-run-9-does-cleaning-help-library-search-10-december-2026)). With cosine and entropy similarity, the right compound comes first equally often with and without `clean` (within half a percentage point), in MassBank, in GNPS and across both, with and without a precursor filter. Where every peak counts (binary similarity) and raw GNPS spectra are involved, cleaning the library side helps, by up to 4.4 points in open search, but removing the same number of the weakest peaks helps just as much. The model's value lies in the flags on strong peaks and, above all, in the checks without the model.
> - Since run 6 scoring is about 8 times faster (several hidden peaks per pass) at the same quality ([section 7.9](#79-run-6-eight-times-faster-9-december-2026)).
> - **Run 10: stage 2, does the spectrum fit its stated structure?** ([section 7.5](#75-run-10-stage-2-does-the-spectrum-fit-its-stated-structure-10-december-2026)) [FLARE](https://github.com/Agredo/FLARE.Net) ranks the stated structure among candidates with the same formula. On molecules it has never seen, it catches 37 % of random wrong structures at 5 % false alarms, but only 11 % of similar ones. On MassBank and GNPS, checked against spectra of the same compound from other contributors at a similar energy, FLARE's flags are 4 times as common among spectra that match none of them, but stage 1 adds nothing to stage 2. A new check without a model, intensity at masses that no fragment of the compound can have, is 160 times as common there and is now part of `check`. Of 26 suggested spectra checked by hand, 24 show a real or very likely problem, 13 of them very likely another compound whose precursor still fits.
> - **Run 11: UltraMS instead of DreaMS?** ([section 7.4](#74-run-11-ultrams-instead-of-dreams-15-december-2026)) [UltraMS](https://github.com/Dsadd4/UltraMS) is a newer, larger masked model, trained on 160 million spectra of both ion modes. Exported to ONNX (FP16 412 MB, INT8 210 MB, INT4 137 MB, [release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1)) and checked on the same 7,913 spectra as DreaMS: it predicts real peaks far better (3.1 instead of 9.0 bits per peak), but it does not find noise better (added noise peaks AUC 0.94 vs. 0.95, real noise together with intensity 0.84 vs. 0.85, noisy spectra clearly worse). New: it also works in negative mode (added noise 0.90, real noise 0.86 with intensity), which DreaMS cannot score. In .NET with the same numbers as Python.
> - **Run 12: the two UltraMS embedding models** ([section 7.3](#73-run-12-the-two-ultrams-embedding-models-15-december-2026)). MoNA contrastive and Search give one vector per spectrum for similarity search; exported to ONNX (FP16, INT8, INT4) and in .NET. In the library search of run 9, Search finds the right compound in open search far more often than cosine (+14 to +18 points), MoNA helps with a precursor filter between MassBank and GNPS (+4 to +9 points). Both were trained on public libraries that contain these spectra, so the gain may partly be memory; a fair test needs unseen spectra.
> - **Run 13: noise without the model?** ([section 7.2](#72-run-13-noise-without-the-model-16-december-2026)). A handful of numbers computed from the peaks alone (intensity above the spectrum's weakest peak; mass defect against the precursor's, possible losses, links by common neutral losses and isotopes) put against the DreaMS bits on the replicate ground truth of runs 4 and 5. A logistic rule on them without any model (rule v2 candidate) reaches AUC 0.87 (MassBank) and 0.88 (GNPS) on groups it was not fitted on, against 0.83 and 0.83 for intensity + bits; the bits add at most 0.006 on top. The strongest single number is the intensity above the floor. On added peaks the chemistry matches the bits and gives a first signal for chimeric spectra (with a random second compound). Close to Spectral Denoising (Kong et al. 2025), here without a formula. In .NET since run 14.
> - **Run 14: rule v2 in .NET and in library search** ([section 7.1](#71-run-14-rule-v2-in-net-and-in-library-search-21-december-2026-latest)). `peakperplexity clean --rule v2` cleans without any model and gives the same numbers as Python (to 10⁻¹⁵). In the library search of run 9 (same queries) clean v2 is worse than raw spectra in none of 15 combinations of experiment and measure, better in 7, and better than clean v1 in all 15 (clearly in 8). Against removing as many of the weakest peaks it wins 2 and loses none (v1: none and 2). With the usual cosine search and a precursor filter nothing changes; the gains come where every peak counts (binary cosine, entropy with raw GNPS spectra).
> - Chimeric spectra are found neither by the model nor by stage 2 (run 10); for wrong precursors a simple mass check against the stated compound helps (run 8).
> - **New:** the checks without the model are also in .NET, since run 10 including the intensity at impossible masses. `peakperplexity check` reads any MGF or MSP library and needs no model; all of MassBank (about 80,000 spectra) takes 3 to 4 seconds. Its results match the Python reference for 100 % of the MassBank and 99.9 % of the GNPS spectra. With `--report` it writes a report for curators ([MassBank](results/review/check_massbank.md), [GNPS](results/review/check_gnps.md)); with `--model` it adds the model's flags and the review list. Library and tool build as NuGet packages, not yet published ([section 9.2](#92-onnx-models-and-net)).
> - The model runs in **.NET** via ONNX (8-bit and 4-bit, 73–117 MB) with the same numbers as Python ([section 9.2](#92-onnx-models-and-net)); the models are available as a [release](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2). Since run 11 UltraMS too (137–412 MB, [release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1)).

![A library spectrum before and after adding random noise peaks. Each peak is colored by how surprising it is for the model; the added peaks (▼) are clearly darker.](results/run2/figures/example_noise.png)

*Each line is a peak, colored by how surprised the model is by it (light = expected, dark = surprising). Bottom: the same spectrum with random noise peaks added (▼). The model was never told which peaks were added, yet it finds most of them surprising. This is a typical case from run 2, not a hand-picked one.*

### How this document is organized

The text starts very simple and gets more technical step by step. You can stop reading at any point and still know what this is about.

| Part | For whom | Content |
|---|---|---|
| [1. The idea in plain words](#1-the-idea-in-plain-words) | everyone | What this is about, no jargon |
| [2. Background from both worlds](#2-background-from-both-worlds) | newcomers from chemistry *or* computer science | Mass spectrometry and language models, five minutes each |
| [3. Prediction is compression](#3-prediction-is-compression) | curious readers | Probability, bits, arithmetic coding |
| [4. Two ways to train a model](#4-two-ways-to-train-a-model) | curious readers | Masked, autoregressive, and both together |
| [5. The starting model: DreaMS](#5-the-starting-model-dreams) | specialists | Data, architecture, training objectives |
| [6. The PeakPerplexity approach](#6-the-peakperplexity-approach) | specialists | The three stages, with formulas, and ideas beyond them |
| [7. Results](#7-results) | everyone | What was detected and what was not, with example spectra |
| [8. Open questions, risks and validation](#8-open-questions-risks-and-validation) | specialists | What can go wrong and how we test it |
| [9. Implementation and roadmap](#9-implementation-and-roadmap) | developers | Python, GitHub Actions, ONNX, .NET |
| [Glossary](#glossary) · [Sources](#sources) · [License](#license) | everyone | Terms, literature, license |

---

## 1. The idea in plain words

Imagine you have read German or English texts all your life. Then you read the sentence:

> *"The dog barks loudly inside the fridge."*

The grammar is fine, yet you pause. You did not expect the last words: they **surprise** you. This surprise can be measured.

A computer model that has read a lot of text can say, for every word, how likely it is at this position. Unlikely words are surprising, and a text full of surprises is suspicious: maybe a typo, maybe nonsense.

**PeakPerplexity applies this idea to measurement data from chemistry.** A mass spectrum is a kind of "fingerprint" of a molecule. A model that has seen millions of such fingerprints knows what real spectra look like. Show it a spectrum with interference signals, or one stored under the wrong molecule, and it is surprised.

**Why?** Chemists identify unknown substances by comparing their measured spectrum with large reference collections, the *spectral libraries*. Faulty entries in these libraries lead to wrong results. PeakPerplexity is meant to find such entries automatically.

**Where does the idea come from?** From data compression. The best modern compressors work exactly like this: a model predicts what comes next, and only the surprise is stored. The less surprising something is, the smaller the file. How well something compresses is therefore a measure of how *normal* it is.

---

## 2. Background from both worlds

This project sits between two fields. Here is a short introduction for readers coming from either side.

### 2.1 Mass spectrometry in five minutes (for non-chemists)

1. **Weighing molecules.** A mass spectrometer charges molecules electrically (turning them into *ions*) and measures their mass, more precisely the ratio of mass to charge, **m/z**.
2. **Break and weigh again.** In *tandem mass spectrometry (MS/MS)* one specific ion is selected (the **precursor ion**), broken into fragments by collisions with gas, and the fragments are weighed.
3. **The spectrum.** The result is a list of **peaks**: each peak is a pair of *m/z* (how heavy is the fragment?) and *intensity* (how often did it occur?). Because a molecule breaks according to the rules of chemistry, this pattern is characteristic of its structure: a chemical fingerprint.
4. **Spectral libraries.** Collections of reference spectra with known structures, e.g. *GNPS* or *MassBank*. A measurement is identified by searching for the most similar reference spectrum.
5. **What can go wrong:**
   - **Noise:** interference peaks that do not come from the molecule.
   - **Chimeric spectra:** two different molecules were selected and fragmented together, so their fragments are mixed.
   - **Wrong annotation:** the spectrum is clean but stored under the wrong structure.
   - **Wrong metadata:** e.g. a wrong precursor mass, or broken exports.

### 2.2 Language models in five minutes (for non-computer scientists)

1. **What a language model does.** It learns how likely text building blocks, so-called **tokens** (words or parts of words), are in a given context.
2. **Learning without a teacher.** Nobody has to label the data beforehand: the task is hidden in the text itself. Part of it is hidden and the model has to guess it. This is called **self-supervised learning**, and it therefore works with huge amounts of data.
3. **Two ways of guessing:**
   - **Fill in the blank** (*masked* model, best-known example: BERT): individual tokens are hidden, the model fills them in using the text to the left *and* right.
   - **Continue writing** (*autoregressive* model, best-known example: GPT): the model always predicts the next token and only sees what came before.
4. **The transformer.** Today's standard architecture for such models. Its core, *attention*, lets every element of an input look at all others and weigh which ones matter right now.
5. **The bridge to chemistry.** A spectrum is also just a sequence of building blocks, namely peaks. The same methods can therefore be used to train a model on hundreds of millions of *unlabeled* spectra.

### 2.3 Probability, surprise, bits

The surprise about an event with probability $p$ is measured in **bits**:

$$\text{surprisal}(x) = -\log_2 p(x)$$

| Event | Probability | Surprise |
|---|---|---|
| A coin shows heads | 1/2 | 1 bit |
| A die shows a six | 1/6 | ≈ 2.6 bits |
| One specific out of 1,024 options | 1/1024 | 10 bits |

For a whole sequence (a sentence or a spectrum) the surprises of all building blocks are added up. This sum is the **negative log-likelihood**. Divided by the number of building blocks it gives **bits per token**, here **bits per peak**.

**Perplexity** is derived from it:

$$\text{perplexity} = 2^{\text{bits per peak}}$$

Intuitively: *among how many equally likely options did the model have to guess, on average?* A perplexity of 8 means the model was as unsure as if it had to roll a die with 8 sides. Hence the name of the project.

---

## 3. Prediction is compression

### 3.1 The basic idea

Claude Shannon showed that an event with probability $p$ can at best be stored in $-\log_2 p$ bits. Frequent things short, rare things long (like in Morse code, where the frequent "E" is a single dot). Whoever *predicts* well can *compress* well, and vice versa.

### 3.2 Arithmetic coding

The method that reaches this limit in practice is **arithmetic coding**:

1. Start with the interval $[0, 1)$.
2. For each token, split the current interval into pieces whose widths match the predicted probabilities, and keep the piece of the actual token.
3. At the end a tiny interval remains. Its width is the product of all probabilities. Describing a number inside it takes about $-\log_2(\text{width})$ bits: exactly the sum of the surprises (plus at most two bits).

Coupling an arithmetic coder with a good prediction model gives a compressor. The catch: decompression needs **exactly the same model** computing exactly the same probabilities, otherwise everything breaks.

### 3.3 Language models as compressors

- The **Hutter Prize** challenges contestants to compress 1 GB of Wikipedia text (*enwik9*) as much as possible. The leaders are now compressors with neural prediction models.
- The DeepMind paper ***Language Modeling Is Compression*** shows that large language models combined with arithmetic coding even compress images and audio better than specialized formats.

### 3.4 What this means for us

PeakPerplexity **does not need the coder itself**. We only need the number it minimizes: *how many bits would it take to store this spectrum with this model?* Many bits means unexpected, and unexpected means suspicious.

---

## 4. Two ways to train a model

Let a spectrum $S$ consist of $n$ peaks $x_1, \dots, x_n$. The two training styles from 2.2 give different kinds of probabilities.

### 4.1 Masked modeling (fill in the blank, BERT style)

- **Training:** part of the tokens is hidden (15 % for BERT, 30 % of the peaks for DreaMS). The model learns to reconstruct them from the rest.
- **Strength:** it sees context in both directions and therefore learns very good **representations** (*embeddings*), e.g. for searching similar spectra.
- **Weakness:** it only gives conditional probabilities of the form $p(x_i \mid \text{rest})$, but **no true probability for the whole spectrum**.

**Workaround: the pseudo-log-likelihood (PLL).** Hide each peak once, on its own, and add up how surprised the model is each time:

$$\mathrm{PLL}(S) = \sum_{i=1}^{n} \log p_\theta\left(x_i \mid S_{\setminus i}\right)$$

- This is not a normalized probability, but it has proven itself as a score: in language processing (*Masked Language Model Scoring*, Salazar et al. 2020), in protein language models for scoring mutations, and in particle physics at the LHC, where events that reconstruct poorly count as anomalies.
- **Cost:** one model pass per peak instead of one per spectrum.

### 4.2 Autoregressive modeling (continue writing, GPT style)

- **Training:** the model always predicts the next token from all previous ones.
- **Strength:** by the chain rule, the product of these predictions is the **exact probability** of the whole sequence:

$$\log p_\theta(S) = \sum_{i=1}^{n} \log p_\theta\left(x_i \mid x_1, \dots, x_{i-1}\right)$$

  It can be computed in a single pass and handed directly to an arithmetic coder.
- **Weakness:** it needs an **order**. Text has a natural one, a spectrum does not: peaks are an unordered set.

### 4.3 Combining both

Language models have proven hybrids:

| Method | Idea |
|---|---|
| **XLNet** | Autoregressive, but over *random orders* of the tokens. Gives true likelihoods and still context from both sides. |
| **GLM** | *Autoregressive blank infilling*: gaps are masked and then filled token by token, autoregressively. |
| **UL2** | *Mixture of denoisers*: mixes several fill-in-the-blank tasks and continuation in one training run. |

**XLNet is particularly interesting for spectra:** if a model learns to predict peaks in *any* order, the missing natural order is no longer a problem. We have not found such a combination for mass spectra in a first search.

---

## 5. The starting model: DreaMS

**DreaMS** (*Deep Representations Empowering the Annotation of Mass Spectra*, Bushuiev et al., Pluskal lab, *Nature Biotechnology* 2025) is a transformer pre-trained self-supervised on MS/MS spectra. It is the natural starting point because it already is exactly the masked peak model we need for the pseudo-log-likelihood.

### 5.1 Training data: GeMS

- Mined from the GNPS part of the data repository **MassIVE**: 249,422 files with 814 million MS/MS spectra, 714 million after removing empty or corrupted ones.
- Filtered into three quality tiers: **GeMS-A** (42 M), **GeMS-B** (100 M), **GeMS-C** (201 M).
- Filters include: **positive ionization mode** only, **singly charged** precursors only, precursor and maximum m/z **≤ 1,000 Da**, spectra in **centroid** format.
- Duplicates and very similar spectra were thinned out with *locality-sensitive hashing*. Pre-training used **GeMS-A10**.

### 5.2 Architecture

- **Transformer encoder** with 7 layers, 8 attention heads, 1,024-dimensional hidden state, about **116 M parameters**.
- **Peaks as a set:** no positional encoding, the order of the peaks does not matter.
- **Encoding of a peak:**
  - m/z through **Fourier features** (sine and cosine at fixed frequencies): low frequencies capture the integer mass, high frequencies the decimal part.
  - Intensity and raw m/z through a separate, shallow branch. Both parts are concatenated.
  - Attention additionally receives the **Fourier differences of all peak pairs**, so the model can directly recognize **neutral losses** (mass differences between fragments).
- **Precursor token:** the precursor mass is prepended as an extra peak (artificial intensity 1.1), never masked, and acts as a "master node" that collects information from the whole spectrum. Its output vector is the **DreaMS embedding** (1,024 dimensions).
- **Maximum number of peaks:** 60 in pre-training, 100 for fine-tuning. With more peaks, the most intense ones are kept.

### 5.3 Training objectives

1. **Masked peak prediction** (weight 0.8):
   - 30 % of the peaks are masked, **sampled in proportion to their intensity**.
   - Only the m/z of a masked peak is hidden (replaced by −1); **its intensity stays visible**.
   - The model predicts a **probability distribution over 20,000 m/z bins** from 0 to 1,000 Da, each 0.05 Da wide. This is classification with a softmax, not regression.
   - **Loss function:** according to the training script (`dreams/training/pre_train.sh`) a **focal loss with γ = 5**, not plain cross-entropy. Focal loss multiplies the cross-entropy by $(1 - p_t)^{\gamma}$, where $p_t$ is the probability of the correct bin. Easy peaks thus hardly count in training, hard ones almost fully. This matters for our bits (see 5.5).
2. **Retention order** (weight 0.2): two spectra from the same LC-MS/MS run; the model predicts which molecule left the chromatography column first.

### 5.4 Availability: which file we need

- **Code:** [github.com/pluskal-lab/DreaMS](https://github.com/pluskal-lab/DreaMS), MIT license.
- **Weights:** on [Zenodo](https://zenodo.org/records/10997887) (license CC BY 4.0) and [Hugging Face](https://huggingface.co/roman-bushuiev/DreaMS) (`roman-bushuiev/DreaMS`):

| File | Size | Content |
|---|---|---|
| **`ssl_model.ckpt`** | ≈ 1.4 GB | Pre-training checkpoint **with** the masked-peak prediction head (`ff_out`). **The file PeakPerplexity needs.** |
| `embedding_model.ckpt` | ≈ 1.2 GB | Contrastively fine-tuned embedding model, without the peak head |
| `embedding_model_massspecgym.ckpt` | ≈ 1.2 GB | Variant of the embedding model (for MassSpecGym, judging by its name) |
| `DreaMS_embedding_model_torchscript.pt` | 468 MB | Embedding model as TorchScript, without the peak head |

- **Size (confirmed in run 1):** 116.1 M parameters (464 MB in float32), of which 20.5 M sit in the head `ff_out`. The rest of the 1.4 GB are **optimizer states** from training (928 MB). An ONNX export only needs the weights: about half a gigabyte in float32, much less when quantized.
- **Pitfall when loading:** the convenience interface of the DreaMS library (`PreTrainedModel.from_ckpt` in `dreams/api.py`, which e.g. the embedding functions build on) **removes the prediction head by default**: `remove_unused_backbone_parameters` deletes `ff_out`, `mz_masking_loss` and `ro_out`. PeakPerplexity therefore loads the checkpoint directly through the model class (`DreaMS.load_from_checkpoint`).

### 5.5 Why DreaMS fits so well, and where it falls short

**Fits:** the masked peak head already outputs a **normalized distribution over m/z bins**. For every peak, $p(\text{correct bin} \mid \text{rest})$ can be read off directly. Stage 1 needs **no new training**.

**Falls short:**
- **The probabilities are not calibrated by design.** Because training used focal loss (γ = 5) instead of plain cross-entropy, the softmax outputs are no longer a maximum-likelihood estimate. We expected overly cautious probabilities. **Run 1 shows the opposite, but only weakly:** the best temperature is T* = 1.15, so the model is slightly overconfident, and calibration only lowers the mean bits from 8.89 to 8.82. In practice this hardly matters.
- **Only m/z is predicted.** Intensity is an input, not a target. The PLL therefore measures *are the peaks at plausible positions?*, not *are the intensities plausible?*
- **Resolution 0.05 Da.** Bits depend on the bin width; small mass deviations already count as a miss. A tolerant score (± 0.1 Da) is the main score since run 2, but it barely changes the results (section 7).
- **Training domain:** positive mode, charge 1, ≤ 1,000 Da, at most 60 peaks. Spectra outside it (e.g. negative mode) are foreign to the model and would falsely look suspicious; they must be excluded or handled separately.
- **Masking proportional to intensity:** weak peaks were rarely masked in training, so predictions for them may be less reliable.
- **Small fragments:** peaks below m/z 50 are a blind spot (section 7).
- **Unfamiliar instruments:** spectra from triple quadrupoles (nominal mass) are clearly more surprising than those from QTOF or Orbitrap instruments (section 7).

### 5.6 A second model: UltraMS (run 11)

[UltraMS](https://github.com/Dsadd4/UltraMS) (preprint, November 2026) is a newer model of the same kind: a transformer encoder that learned by hiding peaks and guessing their m/z. The authors report that it guesses hidden peaks correctly far more often than DreaMS. Run 11 tests whether that makes it the better stage-1 model.

| | DreaMS | UltraMS |
|---|---|---|
| Training spectra | GeMS-A10 (from MassIVE/GNPS), positive mode | 160.6 million from MassIVE/GNPS, both ion modes |
| Size | 7 layers, 116 M parameters | 16 layers, 208 M parameters |
| m/z range, peaks per window | up to 1,000, 60 peaks | up to 2,000, 150 peaks |
| Hidden peaks in training | 30 %, chosen in proportion to intensity | 15 %, chosen at random |
| What the model sees of a hidden peak | its intensity, not its m/z; peaks as a set without positions | neither m/z nor intensity, but its position: peaks are sorted by m/z and carry position embeddings, so the model knows between which two peaks the hidden one lies |
| Prediction | one distribution over 20,000 bins of 0.05 Da | coarse to fine: 10-Da interval (200 classes), then 1-Da interval (10), then 0.1-Da step (10) |
| License | weights CC BY 4.0 | code and weights Apache 2.0 |

**Bits from UltraMS.** The finer levels are predicted given the coarser interval; in training that was the true interval half of the time. Conditioning on the true intervals gives, by the chain rule, a proper distribution over 20,000 leaves of 0.1 Da:

$$b_i = -\log_2\left[p_\theta(\ell_0) \cdot p_\theta(\ell_1 \mid \ell_0) \cdot p_\theta(\ell_2 \mid \ell_0, \ell_1)\right]$$

Blind guessing again costs $\log_2 20000 \approx 14.3$ bits; tolerant bits sum the true leaf and its two neighbours (± 0.1 Da). The released checkpoint `UltraMS-Unsupervised` still contains these heads, although the UltraMS package itself only uses the embeddings. Scoring hides every seventh peak (by m/z) per pass, close to the 15 % of training; one peak per pass gives the same bits (r = 0.99). Each hidden peak is set to (0, 0), as in training.

---

## 6. The PeakPerplexity approach

### Stage 1: Is the spectrum plausible on its own?

For a spectrum with peaks $(m_i, I_i)$, $i = 1, \dots, n$:

$$b_i = -\log_2 p_\theta\left(\mathrm{bin}(m_i) \mid S \text{ with peak } i \text{ masked}\right)$$

From these, several scores:

| Score | Formula | Finds |
|---|---|---|
| **Bits per peak** | $\bar b = \frac{1}{n}\sum_i b_i$ | generally unusual spectra |
| **Perplexity** | $2^{\bar b}$ | the same, more intuitive |
| **Maximum** | $\max_i b_i$ | single absurd peaks |
| **Peak map** | all $b_i$ | *which* peaks are off, for visualization |

**Reference:** a model that has learned nothing and considers all 20,000 bins equally likely needs $\log_2 20000 \approx 14.3$ bits per peak. Real spectra should be clearly below that.

**As implemented since run 2:**
- **Tolerant bits:** $b_i^{\pm} = -\log_2 \sum_{|k - \mathrm{bin}(m_i)| \le 2} p_\theta(k \mid \dots)$, i.e. the probability within ± 0.1 Da. Blind guessing then costs $\log_2 4000 \approx 12.0$ bits.
- **Main score:** mean tolerant bits over all peaks with m/z ≥ 50; peaks below m/z 50 are reported separately.
- **Every peak is scored:** spectra with more than 60 peaks are split into windows: the 30 strongest peaks as shared context plus 30 further peaks per window.
- **The base peak is not scored**, just as DreaMS never masked it in training.
- **With UltraMS (run 11):** bits from three levels by the chain rule ([section 5.6](#56-a-second-model-ultrams-run-11)), windows of the 75 strongest peaks plus 75 more, the base peak is scored too; comparisons with DreaMS use the peaks both scored.

**Normalization and calibration:** bits per peak instead of the sum, so that long spectra do not automatically score worse. In addition the values can be calibrated by peak count, precursor mass, instrument and collision energy, e.g. as a percentile among comparable spectra.

**Calibrating the probabilities:** simplest via *temperature scaling*: the logits $z$ of the head are divided by a single temperature $T$, $p_T = \mathrm{softmax}(z / T)$, with $T$ chosen to minimize the mean negative log-likelihood on held-out clean spectra. Run 1 found this unnecessary (T* = 1.15, almost no effect).

**Finds:** noise, artifacts, random peaks. Results in [section 7](#7-results).

### Stage 2: Does the spectrum fit the stated structure?

A clean spectrum stored under the **wrong structure** looks completely normal to stage 1. This needs a signal that includes the structure:

- **FLARE score:** rates how well a structure explains a spectrum (peak-to-atom similarity), see [FLARE.Net](https://github.com/Agredo/FLARE.Net) and [FLARE.onnx](https://github.com/Agredo/FLARE.onnx).
- Optionally: **predicted vs. measured CCS value** (ion mobility), see [CCSPredict.Net](https://github.com/Agredo/CCSPredict.Net).

Combining both axes gives a simple classification:

|  | **fits the structure** | **does not fit the structure** |
|---|---|---|
| **spectrum plausible** | ✅ fine | ⚠️ suspected wrong annotation |
| **spectrum implausible** | ⚠️ noise, structure probably still right | ❌ candidate for removal |

This combination of "spectrum alone" and "spectrum given structure" is the original part of this project. Run 10 tests it ([section 7.5](#75-run-10-stage-2-does-the-spectrum-fit-its-stated-structure-10-december-2026)):

- **As implemented:** FLARE's scores are only comparable within one spectrum, so stage 2 uses the *percentile* of the stated structure among candidate structures with the same formula. Explained intensity (the share of the intensity that subformulas of the stated formula explain) serves as a second signal without a model.
- **Result:** against spectra of the same compound from other contributors at a similar energy, stage 2 (FLARE) flags spectra that match none of them 4 times as often as spectra that agree, but stage 1 adds nothing to it (12.3 % mismatching spectra with both flags, 11.4 % with stage 2 alone, 2.9 % with neither). Grossly wrong structures are found, similar ones and chimeric spectra hardly. The strongest signals are two checks without a model: explained intensity and intensity at impossible masses.

### Stage 3: True likelihood (later)

- Extend DreaMS with an **autoregressive head** or continue training it in a hybrid way (section 4.3).
- Order either fixed (e.g. by m/z, or from the precursor downwards, matching neutral losses) or **XLNet-style over random orders**.
- Benefit: true, normalized bits per spectrum in **one** pass instead of one per peak.
- By-product: a real **neural compressor for spectral libraries**, a very tangible demonstration of the idea from section 3.

### Beyond surprise: three ideas (after run 13, not yet tested)

Runs 4 to 13 point the same way. What finds errors are **consistency checks** between independent sources: the spectrum against its metadata, against chemistry, against other labs. The surprise of one general model mostly measures how *typical* a spectrum is, not whether it is *right*. Run 13 adds that numbers without a model (noise floor, mass defect, possible losses) do better than the bits at finding real noise ([section 7.2](#72-run-13-noise-without-the-model-16-december-2026)). Three ideas follow from this; none has been tested yet.

**Idea 1: a discriminator instead of a predictor (ELECTRA for spectra).**
- **Why.** DreaMS and UltraMS learned to *predict* where a hidden peak lies, as a distribution over thousands of m/z bins. Run 11 showed that predicting far better does not find noise better. Finding errors is a different task: deciding whether a peak *belongs* to this spectrum and this record.
- **The model from language processing.** ELECTRA (Clark et al., 2020) replaces some tokens with plausible ones sampled from a small masked model (the *generator*) and trains a second network (the *discriminator*) to tell, for every token, whether it is original or replaced. For the same compute it learns better than masked modeling, because every token gives a training signal, not only the 15 % that were hidden.
- **For spectra:**
  - *Generator:* DreaMS or UltraMS, already exported to ONNX, sample plausible peaks for hidden positions. The fakes are then not random, unlike the easy noise peaks of runs 1 to 4.
  - *Further negatives* from the real error types found by hand in runs 8 and 10:
    - fragments of a second compound within the isolation window (co-isolation);
    - the precursor of the M+1 isotope or of another adduct;
    - the average instead of the monoisotopic mass;
    - shifted masses, an isomer, the wrong charge.
  - *Input:* the peaks plus the metadata (precursor m/z, adduct, formula or structure, collision energy, instrument).
  - *Output, in one pass:* p(foreign) per peak and p(inconsistent) per record.
  - This would unite stage 1, stage 2 and the checks of `check` in one model, trained on the catalogue of real errors.
- **Related work.** For MALDI-TOF spectra, a transformer was pre-trained as a peak discriminator with peaks swapped between spectra (Maldi Transformer, De Waele et al. 2025). For the quality control of MS/MS spectra we have not found it (short search).
- **Risks and cost.**
  - The discriminator can learn the generator's quirks instead of real errors; hence the real error types as negatives.
  - It must be evaluated on what exists: the replicate ground truth (runs 4, 5), the realistic chimeras of run 10a and the evidence of run 10b.
  - A discriminator can be small (a few million parameters), but training needs a GPU or a long CPU run.

**Idea 2: a better ground truth from raw data.**
- **Singleton is not the same as noise.** Run 4 has 5,514 "ambiguous" peaks, found in some but fewer than half of the other replicates: weak real peaks are found by chance. A latent-class model would correct the labels: a real peak has a detection probability that depends on its intensity, noise does not repeat. It would also estimate how high an AUC can get at all.
- **Raw data on MassIVE give labels for millions of peaks**, from Orbitrap instruments and raw spectra too (roadmap item 14):
  - *Dilution series:* real fragments fade together with the precursor, noise does not. Kong et al. (2025) benchmarked with 240 standards in 13 dilution steps.
  - *Co-elution:* a real fragment follows the chromatogram of its precursor. MS2Purifier (Xing et al. 2021) correlates the two from DIA data; DNMS2Purifier (Zhao et al. 2023) across the samples of a study.
  - *Precursor purity from the MS1 scan:* the selected precursor's share of the intensity in the isolation window (msPurity, Lawson et al. 2017). A free label for chimeric spectra.
  - *Absolute intensities and noise levels* from the raw files: the real signal-to-noise ratio, for which run 13's "intensity above the floor" is only a stand-in.

**Idea 3: a likelihood ratio instead of raw bits (compression, corrected).**
- **The problem:** novelty is not error ([section 8.2](#82-risks)). Carotenoids, triple quadrupoles and fragments below m/z 50 look suspicious because they are rare, not because they are wrong.
- **Known from image models:** Serrà et al. (2020) showed that the likelihood of generative models is dominated by how complex the input is. Their correction subtracts the length that a general-purpose compressor needs for the same input, which gives a likelihood ratio.
- **For spectra:** score = bits(DreaMS) − bits(a simple background model), e.g. a mass-defect prior per instrument and m/z range. What surprises only because it is rare surprises both models and cancels out. This keeps the compression idea of [section 3](#3-prediction-is-compression) and can be tested on the stored peaks without a new model run.
- **Fits with this: four fields per peak instead of per spectrum.** A peak that is plausible in general (bits or chemistry) but not explained by the stated structure (subformulas, fragmentation tree) points to a co-isolated compound. That is the error type stages 1 and 2 have hardly found so far.

---

## 7. Results

Results are added here after every run. Raw numbers per run are in `results/run*/` (`summary.md`, `scores.csv`, `peaks.csv`, figures).

**How to read the example spectra:** each vertical line is a peak, its height is the relative intensity. The color shows how surprised the model is by this peak: light blue = expected, dark blue = surprising, gray = base peak (not scored, like in DreaMS training). Numbers above peaks are their bits; above the "no knowledge" mark on the color bar (14.3 bits exact in run 1, 12.0 bits tolerant from run 2 on) the model is worse than blind guessing. ▼ marks peaks we added on purpose. The gray band is the region below m/z 50. Example spectra for added errors are always the *typical* case: the spectrum whose separation is closest to the median over all spectra.

### 7.1 Run 14: rule v2 in .NET and in library search (21 December 2026, latest)

Run 13 left rule v2 as a candidate in Python. Run 14 ports it to .NET and repeats the library search of run 9 with it. Details: [`results/run14/summary.md`](results/run14/summary.md); scripts: [`rule_v2.py`](scripts/rule_v2.py), [`search_benchmark.py`](scripts/search_benchmark.py) (option `--rule-v2`).

**In .NET: `peakperplexity clean <library> --rule v2 --out cleaned.mgf`, no model.**
- **Same decisions as clean v1.1:** a peak with m/z ≥ 50 is removed if p(noise) is above `--max-noise` (default 0.5); peaks at or above 5 % are only flagged (`--strong`); the base peak is never removed.
- **As in training,** the features use at most the 200 most intense peaks; the weaker rest is removed (reason `cap`).
- **Same numbers as Python:**
  - on 13 test spectra (1,151 peaks, one of them with 400 peaks for the cap) the features agree to 4·10⁻¹⁶ and p(noise) to 2·10⁻¹⁶, and all decisions are equal; the mass-defect band is identical;
  - Python has one implementation ([`rule_v2.py`](scripts/rule_v2.py)), which run 13 now uses too (its results are unchanged); every run 14 checks that the .NET test vectors are still up to date.
- **Fast:** the five DreaMS example spectra in 0.2 s (with the DreaMS model: 0.7 s).
- Packages 0.3.0. Domain as fitted: positive mode, charge 1, m/z ≤ 1000.

**In library search.** The queries and libraries of run 9, with the same thresholds (0.5 for MassBank, 0.9 for GNPS).
- **How much each rule removes:**
  - MassBank: clean v2 11.8 % of the peaks, clean v1 14.1 %;
  - GNPS: v2 31.3 %, v1 25.6 %;
  - both rules remove the same 161,866 (MassBank) and 181,882 (GNPS) peaks.
- **The controls** remove as many peaks as v2 does: the weakest ones, or random ones.

*Change in queries identified against raw spectra (percentage points). Last column: v2 against removing as many of the weakest peaks, on the same queries. **Bold:** the 95 % interval excludes zero (bootstrap over queries).*

| Experiment | Measure | Raw spectra | Clean v1 (model) | Clean v2 (no model) | v2 vs. as many weakest |
|---|---|---|---|---|---|
| MassBank across labs | cosine | 88.40 % | −0.10 | +0.02 | **+0.08** |
| | entropy | 89.35 % | −0.20 | +0.05 | +0.07 |
| | binary | 88.55 % | −0.25 | +0.23 | −0.03 |
| GNPS against MassBank | cosine | 84.08 % | −0.09 | +0.09 | 0.00 |
| | entropy | 86.39 % | +0.44 | **+0.75** | **+0.75** |
| | binary | 80.37 % | **+1.25** | **+2.83** | −0.47 |
| MassBank against GNPS | cosine | 86.70 % | −0.18 | −0.02 | +0.07 |
| | entropy | 88.52 % | −0.25 | +0.12 | +0.03 |
| | binary | 85.23 % | **+0.70** | **+1.72** | +0.13 |
| MassBank across labs, open search | cosine | 59.37 % | **−0.40** | −0.07 | −0.07 |
| | binary | 58.37 % | −0.37 | **+1.43** | +0.20 |
| GNPS against MassBank, open search | cosine | 53.07 % | +0.10 | **+0.43** | +0.27 |
| | binary | 46.07 % | **+4.37** | **+6.17** | −0.60 |
| MassBank against GNPS, open search | cosine | 46.50 % | −0.27 | +0.13 | +0.07 |
| | binary | 40.17 % | **+1.90** | **+3.07** | −0.30 |

*6,000 queries per experiment with a precursor filter (3,210 for GNPS against MassBank), 3,000 in open search; the same queries as in run 9, whose raw and v1 results run 14 reproduces exactly.*

![Change in queries identified against raw spectra, per variant (v1, removing as many of the weakest peaks as v1, v1 on the library side only, v2, removing as many of the weakest or of random peaks as v2, v2 on the library side only), with 95 % intervals, for the six experiments](results/run14/figures/search.png)

- **Never worse than raw spectra.** Clean v2 loses queries in none of the 15 combinations of experiment and measure and wins in 7. Clean v1 wins in 4 and loses in one (open search within MassBank, −0.40 points).
- **Better than v1 in all 15**, by +0.12 to +1.80 points on the same queries. The 95 % interval lies above zero in 8 of them and touches zero in 2 more.
- **The question of run 9: does the rule pick better peaks than removing as many of the weakest?**
  - v2 is better in 2 of 15 (MassBank across labs with cosine, +0.08; GNPS against MassBank with entropy, +0.75) and worse in none;
  - v1 is better in none and worse in 2 (binary cosine, −0.84 and −0.87).
- **With the usual cosine and a precursor filter nothing changes** (−0.02 to +0.09 points). The large gains come where every peak counts (binary cosine, and entropy with raw GNPS queries), and there they come mostly from removing weak peaks as such.

**What this means.**
- **For cleaning, rule v2 is the better default, and it needs no model.** It is never worse than raw spectra, better than v1, and at least as good as removing the weakest peaks.
- **Run 9's conclusion stands, a little weaker.** Most of what cleaning gains comes from removing weak peaks. V2 is the first rule whose choice of peaks adds something to that, but only a little. Cleaning still does not identify more compounds in the usual cosine search.

**Limits.**
- Each comparison has its own interval. With 15 combinations and several comparisons each, one or two intervals that exclude zero can be chance; the two cases where v2 beats the weakest-peaks control are the least certain part.
- The same data as run 9: high resolution, positive mode, the 200 strongest peaks per spectrum; for GNPS the threshold 0.9, which removes more with v2 than with v1. Raw GNPS spectra are again where v2's calibration is weakest (run 13).
- Negative mode and m/z above 1000 not tested; v2 is still fitted only on the run-4 MassBank groups, which are mostly QTOF.

### 7.2 Run 13: noise without the model? (16 December 2026)

Runs 4, 5 and 11 left a question open. For real noise the bits add only a little over intensity, and a far better predictor (UltraMS) does not change that. Does the limit lie in the task, or in what the score looks at? Run 13 builds a handful of numbers that need no model at all, from the stored peaks of runs 4 and 5, and puts them against the DreaMS bits on exactly the same peaks. No model was run; the script takes about 2 minutes on a free runner. Details: [`results/run13/summary.md`](results/run13/summary.md); script: [`scripts/noise_features.py`](scripts/noise_features.py).

**The features.** They use only m/z, relative intensity and the precursor m/z; no formula, no structure.
- **Intensity above the floor:** log10 of the peak's intensity over the weakest peak of the same spectrum. Relative intensity measures a peak against the base peak. Whether a weak peak is real depends on its distance from the noise level, and the weakest peak a spectrum keeps is a rough stand-in for that level.
- **Chemistry from m/z:**
  - mass defect against the precursor's, scaled by m/z (a fragment keeps part of the precursor's atoms, so its mass defect is roughly proportional);
  - whether the loss to the precursor is possible for a neutral formula: its distance from the band of mass defects that plausible CHNOPS formulas have at that nominal mass;
  - the share of mass differences below 150 Da to heavier peaks that no neutral formula can have;
  - links to other peaks by 25 common neutral losses (H2O, NH3, CO, CO2, hexose …) and 13C isotope partners.
- **Two models:**
  - a logistic rule on ten of these features, without bits (**rule v2 candidate**, a formula like rule v1 that .NET can compute; coefficients in [`rule_v2_candidate.json`](results/run13/rule_v2_candidate.json));
  - gradient boosting on all of them, to see how much they carry at most.
  
  Both were fitted on the run-4 MassBank groups and tested unchanged on the run-5 groups, as in run 5.

**Real noise: replicate groups.**

| Features | MassBank, new groups: AUC | GNPS: AUC | Singletons caught at 5 % of the reproducible peaks (MassBank / GNPS) |
|---|---|---|---|
| intensity alone | 0.79 | 0.77 | 20 % / 15 % |
| intensity + DreaMS bits (rule v1, refitted on the same peaks) | 0.83 | 0.83 | 39 % / 34 % |
| intensity + intensity above the floor (no model) | 0.83 | 0.85 | 24 % / 31 % |
| **rule v2 candidate: intensity, floor and chemistry (no model)** | **0.87** | **0.88** | **44 % / 38 %** |
| rule v2 candidate + DreaMS bits | 0.88 | 0.88 | 47 % / 39 % |
| gradient boosting, no model | 0.89 | 0.86 | 47 % / 35 % |
| gradient boosting + DreaMS bits | 0.89 | 0.86 | 49 % / 38 % |

*Tested on the 243 MassBank groups (6,849 singletons, 24,288 reproducible peaks) and 31 GNPS groups (3,729 and 9,398) of run 5, which the rules were not fitted on. Singletons and reproducible peaks as in runs 4 and 5; scored peaks with m/z ≥ 50.*

![Left and middle: singleton peaks removed against reproducible peaks removed, for intensity alone, rule v1, the rule v2 candidate and gradient boosting, on the run-5 MassBank and GNPS groups. Right: AUC at the same intensity for bits alone, rule v1 and the rule v2 candidate](results/run13/figures/replicates.png)

- **Without any model, the rule v2 candidate beats intensity + bits:**
  - MassBank: +0.038 AUC (95 % interval +0.029 to +0.047, groups resampled);
  - GNPS: +0.044 (+0.016 to +0.072).
- **The bits add almost nothing on top:** +0.006 on MassBank (+0.003 to +0.008), +0.004 on GNPS (−0.001 to +0.011).
- **The strongest single feature is intensity above the floor.** Shuffling it in the boosted model costs 0.14 AUC, shuffling the intensity relative to the base peak 0.05, the mass defect 0.016. Together with intensity, the floor alone does as much as the bits (0.83 and 0.85, against 0.83 and 0.83).
- **At the same intensity the difference is largest**, which is where cleaning decisions are made (MassBank):
  - below 1 %: 0.78 (bits alone 0.70, rule v1 0.73);
  - 1–5 %: 0.83 (0.69 and 0.74).
- **By instrument (MassBank):** QTOF 0.87 (rule v1: 0.84), Orbitrap 0.85 (0.82). The 4 GNPS Orbitrap groups (97 singletons) are too few to judge (0.65 against 0.68).
- **Calibration, as with rule v1 in run 5:** on MassBank p(noise) roughly means what it says (0.9–1.0: 93 % singletons); on GNPS it overestimates the noise (0.9–1.0: 70 %). Raw libraries again need a higher threshold.

**Added peaks (synthetic, run 4).** The chemistry features alone, without intensity, against the bits; added and original peaks in the same spectra.

| Data | Added | DreaMS bits | Chemistry without position (no model) | Chemistry + bits |
|---|---|---|---|---|
| MassBank | noise peaks | 0.95 | 0.96 | 0.98 |
| MassBank | weak noise peaks (0.5–3 %) | 0.94 | 0.96 | 0.97 |
| MassBank | chimeric | 0.51 | **0.66** | 0.69 |
| GNPS | noise peaks | 0.85 | 0.85 | 0.91 |
| GNPS | weak noise peaks | 0.88 | 0.86 | 0.92 |
| GNPS | chimeric | 0.53 | **0.68** | 0.74 |
| GNPS gold | noise peaks | 0.78 | 0.79 | 0.84 |
| GNPS gold | weak noise peaks | 0.86 | 0.79 | 0.90 |
| GNPS gold | chimeric | 0.53 | **0.64** | 0.72 |

*Gradient boosting on the chemistry features, 2-fold cross-validation by source spectrum. "Without position": without the m/z relative to the precursor, which in these chimeric spectra partly gives away the added peaks (all of them lie below the first precursor; position alone reaches 0.57 to 0.69).*

![ROC-AUC of DreaMS bits, chemistry without position, and both, for added noise peaks, weak noise peaks and chimeric spectra in MassBank, GNPS and GNPS gold](results/run13/figures/added_peaks.png)

- **Random noise peaks:** chemistry is as good as the bits, together they are better on raw GNPS spectra (0.91 instead of 0.85). This is the easy case, though: a random m/z has a random mass defect, which any mass-defect check catches (as noted in runs 1 and 2).
- **Chimeric spectra: for the first time a signal** (0.64 to 0.68; bits 0.51 to 0.53). The fragments of a second compound do not fit the first one's mass defect. Caveat: here the second compound is a *random* library compound. A compound isolated together with the precursor lies within about 1 Da of it and often has a similar mass defect; the realistic chimeras of run 10a are the fairer test and have not been repeated.

**What this means.**
- **The limit of stage 1 lies largely in the features, not in the task.** The ceiling of 0.85 seen in runs 4, 5 and 11 moves to 0.87–0.89 with numbers that need no model. The DreaMS bits mostly carry what the noise floor and explicit chemistry (mass defect, possible losses, links) say directly.
- **For cleaning, the model is no longer needed.** The rule v2 candidate is a formula over numbers that .NET can compute as fast as `check` does. Since run 14 it is in .NET: `clean --rule v2`.
- **The chemistry is not new.** Spectral Denoising (Kong et al., Fiehn lab, *Nature Methods* 2025) removes electronic noise by intensity and chemical noise by checking that the loss to the precursor has a plausible formula, with the compound's formula. Run 13 is a variant without a formula and the first comparison with a learned model on this project's replicate ground truth. Spectral Denoising itself should become a baseline.
- **What remains for the models:** the flags on strong peaks (run 8), stage 2 (run 10), negative mode (run 11) and search (run 12). And as a source of plausible fakes for a discriminator ([section 6](#6-the-peakperplexity-approach)).

**Limits.**
- Fitted on mostly QTOF MassBank groups; the GNPS ground truth is small (31 groups, 4 of them Orbitrap). Positive mode and charge 1 only.
- Intensity above the floor depends on how a library cuts weak peaks (MassBank contributors use different thresholds). Raw data with absolute intensities and noise levels would measure the real signal-to-noise ratio.
- The CHNOPS band leaves out halogens: losses such as HCl count as impossible. The fitted models learn around that, a hard rule would not.
- In .NET since run 14 (`clean --rule v2`), not tested in negative mode.

### 7.3 Run 12: the two UltraMS embedding models (15 December 2026)

Besides the Unsupervised model of [run 11](#74-run-11-ultrams-instead-of-dreams-15-december-2026), UltraMS comes with two checkpoints trained further for spectrum similarity: **MoNA contrastive** (spectra of the same molecule in the MoNA library pulled together; 1,024 numbers per spectrum, at most 100 peaks) and **Search** (spectrum-to-spectrum training for the authors' UltraAtlas search; 512 numbers, 150 peaks). Both turn a spectrum into one vector; two spectra are compared by the cosine of their vectors. Run 12 exports them to ONNX and asks what they bring to PeakPerplexity: as peak models (bits), and for finding a spectrum's compound in a library, the setting of [run 9](#76-run-9-does-cleaning-help-library-search-10-december-2026). Embedding all 75,311 spectra of runs 7 and 8 took 20 free runners 10 to 20 minutes. Details: [`results/run12/summary.md`](results/run12/summary.md), ONNX checks in [`onnx/results_ultrams_embed/`](onnx/results_ultrams_embed/); scripts: [`export_ultrams_embed.py`](onnx/export_ultrams_embed.py), [`embed_library.py`](scripts/embed_library.py), [`embed_search.py`](scripts/embed_search.py).

**As peak models: nothing new.** Both checkpoints still contain working heads for hidden peaks, but they are slightly worse than the Unsupervised model: 2.8 and 2.9 instead of 2.5 bits per peak, added noise peaks AUC 0.935 and 0.927 instead of 0.944.

**For library search: one model per task.** Share of queries with the right compound first (same queries as run 9):

| Experiment | Cosine (peaks) | Entropy (peaks) | MoNA | Search | Unsupervised (for comparison) |
|---|---|---|---|---|---|
| MassBank across labs, precursor ± 0.02 Da (6,000 queries) | 88.9 % | **90.0 %** | 88.3 % | 85.3 % | 74.2 % |
| GNPS against MassBank, precursor (228) | 65.4 % | 63.6 % | **74.1 %** | 65.8 % | 55.3 % |
| MassBank against GNPS, precursor (1,392) | 90.3 % | 91.5 % | **93.9 %** | 88.6 % | 84.7 % |
| MassBank across labs, open search (3,000) | 60.5 %* | – | 55.4 % | **78.1 %** | 36.1 % |
| GNPS against MassBank, open search (267) | 34.1 %* | – | 39.3 % | **50.9 %** | 8.6 % |
| MassBank against GNPS, open search (1,483) | 67.6 %* | – | 62.9 % | **82.1 %** | 16.7 % |

*\* binned cosine (0.02 Da), as in run 9.*

- **Open search** (every library spectrum is a candidate, as when the precursor is wrong or for related compounds): Search finds the right compound 14 to 18 points more often than cosine. It also tells the right compound from the best wrong one better (AUC 0.76 instead of 0.60 within MassBank, 0.81 instead of 0.65 from MassBank to GNPS).
- **With a precursor filter** MoNA helps between libraries (+8.8 points GNPS against MassBank, +3.6 the other way), within MassBank it is as good as cosine; entropy similarity stays slightly ahead there. Search is not better with a precursor filter (−3.6 to +0.4 points).
- **The Unsupervised vector is not made for this** (6 to 51 points behind cosine): only the fine-tuned models carry the compound identity.
- **Big caveat: the models may have seen these spectra.** MoNA contains MassBank, and the Search model was trained on public libraries that merge MassBank, GNPS and others. Part of the gain may be memory. For quality control this matters twice: a model that learned a library's labels tends to pull a mislabelled spectrum towards its stated, wrong compound, and so can hide exactly the errors PeakPerplexity looks for. A fair test needs spectra the models have not seen, e.g. records added to MassBank after their training.

![Share of queries with the right compound first, per experiment: cosine and entropy similarity on the peaks against the three UltraMS embeddings](results/run12/figures/search_embeddings.png)

**ONNX and .NET.** Both models as FP16 (410 MB), INT8 (210 MB) and INT4 (137 MB). Against PyTorch: FP16 cosine 1.00000, INT8 at least 0.9998 with the same nearest neighbour for every check spectrum, INT4 at least 0.98. One embedding takes 0.08 to 0.09 s per spectrum (INT8, GitHub runner). In .NET, `UltraMsEmbedder` computes the same vectors as Python (largest difference 0.000005).

**What this means:**
- **For stage 1 (bits) the Unsupervised model stays the right UltraMS model.**
- **Search is the strongest tool for open search, MoNA for search with a precursor between libraries.** Both are candidates for a check "does this spectrum resemble the other spectra of its compound?", but only after a test on spectra they have not seen.

### 7.4 Run 11: UltraMS instead of DreaMS? (15 December 2026)

DreaMS turned out to find added noise well, but real noise hardly better than intensity alone. Is that a limit of the model? [UltraMS](#56-a-second-model-ultrams-run-11) is newer, twice as large, trained on 160 million spectra of both ion modes, and according to its authors it guesses hidden peaks correctly far more often. If the model were the limit, UltraMS should find noise better. Run 11 tests this on exactly the spectra DreaMS scored in runs 4 and 5 (7,913 spectra, paired peak by peak), plus 3,139 new MassBank spectra in negative mode. Nothing was retrained; export and checks took 7 minutes, scoring 20 free runners for about 10 minutes each. Details: [`results/run11/summary.md`](results/run11/summary.md), ONNX check [`onnx/results_ultrams/verification.md`](onnx/results_ultrams/verification.md); scripts: [`ultrams_ref.py`](scripts/ultrams_ref.py), [`export_ultrams.py`](onnx/export_ultrams.py), [`ultrams_compare.py`](scripts/ultrams_compare.py).

**UltraMS knows spectra much better.** A hidden real peak costs it 3.1 bits on average instead of 9.0 with DreaMS (the same peaks of the 500 clean MassBank spectra). For 44 % of the peaks the true 0.1-Da step is its top choice at all three levels. The added noise peaks get fewer bits too, though (9.5 instead of 16.9): UltraMS also finds plausible places for random peaks. The overlap of the two groups, and with it the separation, stays about the same.

![Bits of the original and the added peaks in the 500 noisy MassBank spectra, the same peaks for both models. With UltraMS every peak costs far fewer bits, the added ones too; the two groups overlap about as much as with DreaMS.](results/run11/figures/bits_distribution.png)

**But it does not find noise better.** ROC-AUC, same spectra and peaks for both models:

| Test | DreaMS | UltraMS | without a model |
|---|---|---|---|
| MassBank: added noise peaks vs. original peaks | **0.95** | 0.94 | – |
| MassBank: noisy vs. clean spectrum (most surprising peak) | **0.91** | 0.84 | 0.59 (entropy) |
| GNPS: noisy vs. clean spectrum (most surprising peak) | **0.75** | 0.59 | 0.55 (entropy) |
| MassBank replicates: singletons, bits alone | **0.74** | 0.71 | – |
| MassBank replicates: singletons, intensity + bits | **0.85** | 0.84 | 0.81 (intensity) |
| GNPS replicates: singletons, intensity + bits | 0.83 | **0.86** | 0.78 (intensity) |
| Intensity + both models (MassBank / GNPS replicates) | 0.86 / 0.87 | | |

- **At the peak level the two are equal, at the spectrum level DreaMS is clearly better**, most of all on raw GNPS spectra (0.75 vs. 0.59). In clean spectra UltraMS's most surprising peak is often as surprising as an added one. The DreaMS numbers are from runs 4 and 5 (one hidden peak per pass); with three per pass, the default since run 6, DreaMS was as good or better.
- **On the GNPS replicates UltraMS is better** (bits alone 0.83 vs. 0.79). UltraMS was trained on GNPS/MassIVE data; whether it has seen these spectra could not be checked.
- **The two models only partly agree** (correlation of the bits 0.48). Together they gain about 0.01 over the better model alone: too little for a second model in practice.
- **Checked and ruled out:** UltraMS knows between which two peaks a hidden one lies, and its bits rise with that gap (correlation about 0.5; DreaMS: about 0). Subtracting this information does not improve the detection.

![ROC-AUC of DreaMS and UltraMS on the same spectra, for added noise, noisy spectra and the replicate groups; dashed: the best measure without a model](results/run11/figures/auc_comparison.png)

**New: negative mode.** DreaMS was trained on positive mode only and cannot score the 25,401 usable negative-mode spectra in MassBank (29 % of the usable ones). UltraMS can, almost as well as in positive mode:

| Test (MassBank) | Positive mode | Negative mode |
|---|---|---|
| Added noise peaks vs. original peaks | 0.94 | 0.90 |
| Noisy vs. clean spectrum (most surprising peak) | 0.84 | 0.80 |
| Real noise (replicates): intensity alone | 0.81 | 0.81 |
| Real noise: intensity + UltraMS bits | 0.84 | 0.86 (314 groups, 8,327 singletons) |

**ONNX and .NET.** Three variants, published as the [release `ultrams-onnx-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1): FP16 412 MB (mean deviation from PyTorch 0.001 bits), INT8 210 MB (0.04 bits), INT4 137 MB (0.26 bits); the noise detection stays the same (0.944–0.945). Only the weights are reduced, the computation runs in float32. PeakPerplexity.Net recognizes the model by its inputs; .NET and Python agree to 0.00002 bits (48 tests). UltraMS takes about 1 s per spectrum on a GitHub runner, twice as long as DreaMS with three passes.

**What this means:**
- **A better predictor is not a better noise detector.** UltraMS knows spectra far better than DreaMS, yet finds noise no better. The limit of stage 1 seems to lie less in the model than in the task: weak real peaks and noise look alike, and intensity carries most of the signal.
- **UltraMS is worth keeping for what DreaMS cannot do:** negative mode and m/z up to 2,000. For positive mode DreaMS stays the default: as good or better, twice as fast, half the size, and the cleaning rule is fitted on it.
- **Still open:** a cleaning rule fitted on UltraMS bits (needed for `clean` in negative mode).

### 7.5 Run 10: stage 2, does the spectrum fit its stated structure? (10 December 2026)

Stage 1 asks whether a spectrum is plausible on its own. Stage 2 asks whether it fits the structure stored with it: the second axis of the four-field table in [section 6](#6-the-peakperplexity-approach). Run 10 tests stage 2 and its combination with stage 1. Nothing was retrained; both parts ran on free runners (15 and 19 minutes). Details: [`results/stage2/summary.md`](results/stage2/summary.md) (10a), [`results/stage2_library/summary.md`](results/stage2_library/summary.md) (10b), [hand check](results/stage2_library/hand_check.md); scripts: [`flare_ref.py`](scripts/flare_ref.py), [`stage2_benchmark.py`](scripts/stage2_benchmark.py), [`stage2_library.py`](scripts/stage2_library.py).

**Two signals for stage 2:**
- **FLARE** ([FLARE.Net](https://github.com/Agredo/FLARE.Net), INT8 model, 7 MB) rates how well the atoms of a structure explain the peaks.
  - Its scores can only be compared within one spectrum. The signal is therefore a *rank*: the percentile of the stated structure among up to 255 candidate structures with the same formula (MassSpecGym's formula candidates, other skeletons only).
  - The Python port used here gives FLARE.Net's reference results: identical inputs for 40 of 40 spectra, scores within the INT8 tolerance, the same best candidate 40 of 40 times.
- **Explained intensity**, without a model: the share of the intensity that subformulas of the stated formula plus the adduct can explain (10 ppm, fragments ± one hydrogen, 13C isotope peaks). It is the best of 24 settings, chosen on half of the data and confirmed on the other half. Fragments of a second compound isolated together with the first should mostly not be explainable.

**A fair test.** FLARE was trained on the training fold of [MassSpecGym](https://github.com/pluskal-lab/MassSpecGym), which comes largely from MassBank, MoNA and GNPS. Its test fold is at least 10 structural edits away from every training molecule. Run 10a therefore tests on the test fold; a sample of the training fold shows how much better FLARE looks on spectra it has seen.

**Run 10a: built-in errors on MassSpecGym** (3,000 test-fold spectra, 1,500 training-fold spectra; each keeps its formula, adduct and precursor):

| Built-in error | Signal | Unseen molecules: AUC | Caught at 5 % false alarms | Seen molecules: AUC | Caught |
|---|---|---|---|---|---|
| wrong structure: random candidate with the same formula | FLARE percentile | 0.85 | 37 % | 0.97 | 82 % |
| wrong structure: the candidate most similar to the true one (median Tanimoto 0.62) | FLARE percentile | 0.65 | 11 % | 0.77 | 21 % |
| chimeric spectrum: second compound at 25 / 50 / 100 % | explained intensity | 0.73 / 0.74 / 0.76 | 10 / 19 / 29 % | – | – |
| chimeric spectrum: second compound at 25 / 50 / 100 % | FLARE percentile of the true structure | 0.57 / 0.58 / 0.59 | 8 / 9 / 10 % | – | – |

*Chimeric: the peaks of a second compound with a precursor at most 1 Da away and another formula are mixed in, its base peak at 25, 50 or 100 % of the first compound's (1,966 pairs). AUC intervals: [summary](results/stage2/summary.md).*

![FLARE percentile of the true structure, of a random wrong structure and of the most similar wrong structure, for molecules unseen and seen by FLARE](results/stage2/figures/wrong_structure.png)

![Explained intensity and FLARE percentile for clean and chimeric spectra](results/stage2/figures/chimeric.png)

- **FLARE finds grossly wrong structures, similar ones hardly.**
  - The true structure comes first among about 255 candidates in 22.8 % of the unseen spectra, roughly what the FLARE authors report.
  - A random wrong structure is caught 37 % of the time.
  - A structure like the true one is caught only 11 % of the time. That is the typical real mix-up, e.g. a positional isomer.
- **On spectra it has seen, FLARE looks much better:** 82 % instead of 37 %. On MassBank and GNPS, which are mostly in its training data, it will therefore look better than it is.
- **Chimeric spectra stay hard.**
  - FLARE ignores peaks that the formula cannot explain, so it barely notices them.
  - Explained intensity catches 10 to 29 %, and above m/z 500 hardly any (4.5 % with the second compound at 50 %): the subformulas of a larger formula explain most foreign peaks by chance.
  - A tighter tolerance (3 or 5 ppm) does not help, because it pushes correct spectra with mass errors above 5 ppm below the threshold.

**Run 10b: MassBank and GNPS, against independent evidence.**
- **Scored:** 55,701 high-resolution spectra whose precursor fits the stated formula and adduct (51,663 MassBank, 4,038 GNPS), with four signals:
  - FLARE against up to 128 candidates with the same formula (stage 2);
  - explained intensity (no model);
  - intensity at masses that no fragment of the compound can have (no model; new in `check`, [section 9.2](#92-onnx-models-and-net));
  - the stage-1 flags of runs 7 and 8 (at least one strong peak flagged).
- **Thresholds:** 5 % false alarms on correct, unseen spectra (run 10a); for impossible masses 10 % of the intensity.
- **Evidence without any model:** the spectra of the same compound and adduct from *other* contributors at a *similar collision energy* (within a factor of 2; normalized energies converted to eV; ion-trap CID left out).
  - A spectrum *agrees* if its best cosine to at least two such spectra is at least 0.7 (20,215 spectra).
  - It *matches none* if the best cosine is below 0.3 (837 spectra).

| Signal | AUC: matches none vs. agrees | Flagged among spectra that agree | Flagged among spectra that match none |
|---|---|---|---|
| intensity at impossible masses (no model) | 0.64 | 0.1 % | **17.9 %** |
| explained intensity (no model) | 0.68 | 2.8 % | **29.9 %** |
| FLARE percentile (stage 2) | 0.65 | 0.7 % | 3.1 % |
| strong peaks flagged by the model (stage 1) | 0.57 | 20.0 % | 31.8 % |

| Stage 1: spectrum plausible? | Stage 2: fits the structure? | Spectra | With independent evidence | Of these, match no other contributor |
|---|---|---|---|---|
| plausible | fits | 41,762 | 18,916 | 2.9 % |
| plausible | does not fit | 570 | 149 | 11.4 % |
| implausible | fits | 13,036 | 5,052 | 5.1 % |
| implausible | does not fit | 333 | 73 | 12.3 % |

![Share of spectra that match none of the other contributors' spectra of the same compound at a similar energy, per field of stage 1 × stage 2](results/stage2_library/figures/four_fields.png)

- **The checks without a model are the strongest signals.**
  - Intensity at impossible masses flags 0.1 % of the spectra that agree with other contributors and 17.9 % of those that match none, about 160 times as often.
  - Explained intensity flags 10 times as often (2.8 % vs. 29.9 %).
- **FLARE adds a weaker signal:** 4 times as often (0.7 % vs. 3.1 %). For compounds outside its training data there is no enrichment (2.4 % vs. 2.4 %, but only 41 spectra that match none), so part of its signal on these libraries may come from what it has seen.
- **The combination with stage 1 adds nothing.**
  - Spectra flagged by both stages match no other contributor about as often as those flagged by stage 2 alone (12.3 % and 11.4 %, against 2.9 % with no flag).
  - Stage 1 alone gives 5.1 %.
  - In a first version, without comparing energies, the combination looked better (30.7 % vs. 5.9 %). Most of that came from differing collision energies, which also make spectra look implausible to stage 1.
- **Comparing only at similar energy matters:** it removes 64 % of the apparent mismatches (2,302 → 837).
- **Checked by hand:** the 26 spectra that FLARE ranks lowest and that match no other contributor at a similar energy, all from MassBank ([hand check](results/stage2_library/hand_check.md)).
  - 24 show a real or very likely problem:
    - 13 very likely belong to another compound, e.g. phenylbutazone and simazine from one contributor and dodecylamine from another (below). Their precursor fits, so the checks of run 8 cannot see them.
    - 4 tyramine spectra have no precursor, only one foreign ion.
    - 7 are noise spectra or have shifted masses.
  - 2 are unclear. No false alarm from collision energies is left.

![Two flagged library spectra (top) against the spectrum of the same compound from another contributor at a similar energy (bottom)](results/stage2_library/figures/examples.png)

*Left: phenylbutazone at 40 eV from two contributors, both QTOF. The two spectra share no fragment (cosine 0.02); FLARE ranks the stated structure below about 95 % of the candidates. Right: "dodecylamine" shows a series of iminium ions (CnH2n+2N+, base peak 114.13) as a secondary or tertiary amine would; the primary amine gives alkyl cations (43.05, 57.07, 71.09). Blue peaks can be explained by the formula, so the formula alone cannot tell these cases apart.*

**What this means.**
- To find faulty library spectra, the cheap checks without a model work best. Intensity at impossible masses is very specific and is now part of `check` (.NET); explained intensity catches more.
- FLARE adds what no check without a structure model can see: spectra stored under another compound whose precursor and masses still fit. As a filter it is weak. It gives a ranked list to look at, not a verdict.
- The four-field idea (stage 1 × stage 2) does not hold up against the independent evidence: here stage 1 adds nothing to stage 2.

**Limits.**
- "Matches none" also includes other instruments and energy scales; converting normalized energies is approximate.
- FLARE has seen most library compounds; outside its training data the evidence is thin (41 spectra).
- The candidates come from PubChem via MassSpecGym, not from the compounds a library could actually confuse.
- The thresholds come from MassSpecGym (Orbitrap and QTOF, [M+H]+ and [M+Na]+).
- Stage 2 and explained intensity are not yet in .NET: FLARE.Net exists, but `check` would need a compact file of candidates per formula.

### 7.6 Run 9: does cleaning help library search? (10 December 2026)

The decisive practical question for `clean`: is the right compound found more often when spectra are cleaned? Run 9 needs no new model run. It reuses the bits from runs 7 and 8 and took about 15 minutes on a free runner per part. Details: [`results/search/summary.md`](results/search/summary.md); script: [`scripts/search_benchmark.py`](scripts/search_benchmark.py).

- **Search:**
  - With a precursor filter: a query is compared with all library spectra within 0.02 Da of its precursor m/z.
  - Open search: every library spectrum is a candidate (spectra binned to 0.02 Da).
  - A query counts as identified if the right compound (first block of the InChIKey) ranks first. Only high-resolution spectra, and only queries whose compound is in the library.
- **Three similarity measures:**
  - cosine of square-root intensities;
  - entropy similarity (Li et al. 2021);
  - binary cosine, where every peak counts the same (as when matched peaks are counted).
- **Three pairings:**
  - MassBank across labs: each spectrum against the spectra of the *other* contributors;
  - GNPS spectra as queries against MassBank;
  - MassBank spectra against GNPS as the (raw) library.
- **Variants:**
  - raw;
  - `clean` with the model (`--max-noise` 0.5 for MassBank, 0.9 for GNPS);
  - the same number of peaks removed per spectrum, but the *weakest* ones (intensity only);
  - the same number removed at random;
  - `clean` on one side only.

| Search | Pairing | Measure | Identified, raw | `clean` (model) | Same number of weakest peaks removed | Same number of random peaks removed |
|---|---|---|---|---|---|---|
| precursor filter | MassBank across labs (6,000) | cosine / entropy / binary | 88.4 / 89.3 / 88.5 % | −0.1 / −0.2 / −0.3 | −0.1 / −0.3 / −0.1 | −0.6 / −0.7 / −1.0 |
| precursor filter | GNPS against MassBank (3,210) | cosine / entropy / binary | 84.1 / 86.4 / 80.4 % | −0.1 / +0.4 / **+1.3** | −0.2 / +0.5 / **+2.1** | −0.9 / −1.9 / −0.7 |
| precursor filter | MassBank against GNPS (6,000) | cosine / entropy / binary | 86.7 / 88.5 / 85.2 % | −0.2 / −0.3 / **+0.7** | −0.2 / −0.3 / **+0.8** | −0.9 / −0.9 / −0.5 |
| open | MassBank across labs (3,000) | cosine / binary | 59.4 / 58.4 % | −0.4 / −0.4 | −0.3 / +0.5 | −1.5 / −3.1 |
| open | GNPS against MassBank (3,000) | cosine / binary | 53.1 / 46.1 % | +0.1 / **+4.4** | +0.2 / **+5.0** | −1.9 / −4.2 |
| open | MassBank against GNPS (3,000) | cosine / binary | 46.5 / 40.2 % | −0.3 / **+1.9** | −0.1 / **+2.1** | −1.5 / −1.7 |

*Changes in percentage points against raw; number of queries in brackets. Bold: the 95 % bootstrap interval excludes zero and the change is positive. Intervals in the figure and the details.*

![Change in queries identified against raw spectra, per variant, pairing and measure, with 95 % intervals](results/search/figures/search.png)

- **With the usual measures, no.** With cosine and entropy similarity, cleaning does not change how often the right compound comes first: all changes lie within half a percentage point, in curated MassBank, in raw GNPS and across both, with and without a precursor filter.
- **Where every peak counts and raw spectra are involved, cleaning helps.** With binary cosine and GNPS on either side, cleaning gains 0.7 to 4.4 points, most in open search (GNPS queries against MassBank: 46.1 % → 50.5 %). The gain comes from cleaning the *library*: cleaning only the queries does not help, because it lowers all scores of a query alike.
- **But the model is no better than intensity.** Removing the same number of the *weakest* peaks gains as much or slightly more, everywhere. For search, the bits add nothing over an intensity threshold.
- **The removed peaks are the right ones to remove.** Removing as many peaks at random costs 0.5 to 4 points, so both methods take away peaks that matter less than average ones.

**What this means.**
- For search with the usual measures, `clean` is not needed.
- For methods that count peaks (binary similarity, matched-peak thresholds as in molecular networking), cleaning helps when raw spectra such as GNPS are involved, but removing the weakest peaks is just as good and needs no model.
- The model's value lies elsewhere: in the flags on strong, implausible peaks (run 8). The checks without the model are the most useful part so far.

**Limits.**
- 6,000 randomly chosen queries per pairing with a precursor filter (all 3,210 identifiable GNPS queries), 3,000 in open search.
- Queries of the same compound at several collision energies are not independent.
- Thresholds as recommended in run 5; molecular networking itself (modified cosine between different compounds) was not tested.

### 7.7 Run 8: the whole MassBank library and a review list (9 December 2026)

Run 8 does for MassBank what run 7 did for GNPS: every usable spectrum (63,117 of 118,839 records; positive mode, charge 1, precursor m/z ≤ 1,000), 1,992,415 peaks, three passes per window, 20 parallel jobs, 28 minutes in total (0.35 s per spectrum). Then a new script puts both libraries side by side with two checks that **do not use the model at all**, to see whether the flags point to real errors. Details: [`results/run8/library/summary.md`](results/run8/library/summary.md) and [`results/review/summary.md`](results/review/summary.md); scripts: [`scripts/library_report.py`](scripts/library_report.py), [`scripts/review_list.py`](scripts/review_list.py).

| `--max-noise 0.9` | GNPS core library (run 7) | MassBank (run 8) |
|---|---|---|
| Spectra | 12,194 | 63,117 |
| Peaks removed | 25.6 % | 5.5 % |
| Their share of the total intensity | 2.4 % | 0.4 % |
| Strong peaks (≥ 5 %) flagged for review | 7.8 % (in 3,991 spectra) | 4.0 % (in 16,556 spectra) |
| Spectra with a peak more than 1 Da above the precursor | 58 % | 8.7 % |

- **MassBank is curated, and it shows.** It has no peaks below 0.1 % at all (MassBank stores intensities from 1 to 999), the median spectrum loses nothing, and peaks above the precursor are rare. Orbitrap and QTOF spectra lose 2.4 % and 4.0 % of their peaks.
- **Not for triple quadrupoles.** Their spectra lose 32 % of their peaks, and the top of the "most noise" list consists only of such spectra (e.g. atropine, 21 of 22 peaks). As noted in run 5, the rule was not made for them.

![Left: share of the peaks removed per MassBank spectrum (--max-noise 0.9), by instrument class. Right: share of the peaks removed or flagged, by relative intensity](results/run8/library/figures/library_overview.png)

**Are flagged spectra really faulty? Two checks without the model.**

1. **Does the precursor m/z fit the stated compound and adduct?**
   - The expected m/z comes from the formula, otherwise from the structure (SMILES/InChI, via RDKit), plus the adduct (from the record, or from the end of the name in GNPS).
   - The tolerance is 0.03 Da + 30 ppm, or 0.6 Da for low-resolution instruments and for precursors given with at most one decimal. The charge follows from the adduct ([M+2H] is doubly charged); negative-mode labels are skipped.
   - Not counted as errors: the M+2 or M+4 isotope peak of compounds with chlorine or bromine (often chosen on purpose), a permanent cation labelled [M+H]+, and a labelled compound (e.g. d5) whose formula lacks the label. These are listed separately.
2. **Is there a strong peak (≥ 5 %) more than 10 Da above the precursor?** Such a peak cannot be a fragment of that precursor.

| Strong peaks flagged by the model | GNPS: spectra | precursor m/z does not fit | strong peak far above precursor | MassBank: spectra | precursor m/z does not fit | strong peak far above precursor |
|---|---|---|---|---|---|---|
| none | 8,203 | 4.1 % | 1.3 % | 46,561 | 0.07 % | 0.18 % |
| 1–9 | 3,693 | 8.2 % | 8.4 % | 16,474 | 0.41 % | 2.7 % |
| 10 or more | 298 | 11.9 % | 46.3 % | 82 | 9.3 % | 11.0 % |

*The precursor check needs a formula or structure and a readable adduct; that holds for 74 % of the GNPS spectra and 96 % of the MassBank spectra.*

![Share of the spectra that fail the two checks without the model, by number of strong peaks the model flags; GNPS left, MassBank right](results/review/figures/review_checks.png)

- **Yes, the flags point to real problems.** Spectra with ten or more flagged strong peaks fail the independent checks much more often:
  - in MassBank, 126 times more often for the precursor and 62 times more often for peaks far above it;
  - in GNPS, 2.9 and 36 times more often.
  
  The model never saw the stated compound or adduct.
- **But not all of them.** Most flagged spectra pass both checks. They may still be wrong (a wrong compound with a fitting mass), or just unusual: carotenoids such as lycopene have 20 to 26 flagged peaks and pass both checks.
- **And the model misses many metadata errors.** Of the precursor mismatches, 258 of 480 in GNPS and 33 of 105 in MassBank are in spectra without any flag. This matches runs 1 to 4, where wrong precursors were not found; the mass check is the right tool for those.

**The review list** ([`results/review/review_list.csv`](results/review/review_list.csv)) has 415 spectra (GNPS 333, MassBank 82). Each has at least one flagged strong peak and either two agreeing signals or ten or more flagged peaks. 198 have two or more signals. Examples:

- **GNPS, wrong or contaminated spectra:**
  - *linarin* (CCMSLIB00010012058) and *vanillic acid* (CCMSLIB00010012057): the precursor fits, but 101 and 85 strong peaks are flagged, and 81 and 150 strong peaks lie far above the precursor (figure below, middle).
  - *Scytophycin B* (CCMSLIB00000424861): the precursor m/z 770.486 is 50 Da below the expected [M+H]+ (820.521), and 45 strong peaks are flagged (figure below, top).
- **MassBank:**
  - 54 glycan spectra from Fukuyama University state precursors about 149 Da above the [M+H]+ of their formula (e.g. 863 instead of 714.3). This looks like a derivatization label that is missing from formula and structure.
  - A cluster ion of *L-aspartic acid* ([2M+2Na−3H]⁺, MSBNK-mFam-MC21_000750) has 25 flagged strong peaks up to m/z 930, far above its precursor at 309.

![Three spectra from the GNPS part of the review list: precursor does not fit (top; dashed: stated precursor, dash-dot: expected from compound and adduct), many strong peaks above the precursor (middle), many flagged peaks only (bottom)](results/review/figures/review_examples_gnps_library.png)

![Three spectra from the MassBank part of the review list: glycan with a precursor 149 Da above its formula (top), aspartic acid cluster with strong peaks far above the precursor (middle), lycopene with many flagged peaks but no other signal (bottom)](results/review/figures/review_examples_massbank_library.png)

**Metadata findings in all spectra, flagged or not** ([`results/review/metadata_issues.csv`](results/review/metadata_issues.csv), 7,125 rows). These come from the mass check alone; the spectra themselves may be fine.

| | GNPS | MassBank |
|---|---|---|
| Precursor m/z does not fit compound and adduct | 399 | 88 |
| Precursor m/z fits another common adduct instead (e.g. [M+NH4]+ for [M+H]+) | 76 | 17 |
| M+1 isotope peak as precursor | 5 | 0 |
| Permanent cation labelled [M+H]+ (fits [M]+) | 344 | 10 |
| Labelled compound, label missing from the formula | 0 | 10 |
| Exact-mass field does not fit the formula | not given | 6,176 |
| *Not counted: M+2/M+4 isotope peak of a Cl/Br compound as precursor* | *38* | *21* |

- **MassBank:**
  - **Exact-mass field.** 6,166 records, almost all from RIKEN (4,483) and RIKEN ReSpect (1,673), store the average molecular weight in the exact-mass field. For example, gelsenicine has 326.396 there instead of 326.163. This is harmless for the spectra, but any tool that computes m/z from this field is off by 0.1 to 0.6 Da.
  - **Wrong adduct.** Pesticide spectra from Waters are labelled [M+H]+, but their precursors fit [M+NH4]+ (phenmedipham: 318.2, [M+NH4]+ 318.1, [M+H]+ 301.1).
  - **Precursor one too high.** Triple-quadrupole spectra from Keio University give integer precursors one too high (carnitine 163, [M+H]+ 162.1).
  - **Precursor of another compound.** Seven *deoxyguanosine* spectra from Eawag have their precursor at 186.091, although [M+H]+ is 268.104.
- **GNPS:** a spectrum in the gold library named *4-aminobutanoate* (GABA, CCMSLIB00005884701) has its precursor at m/z 104.107, the m/z of choline, not of GABA (104.071). The spectrum is mostly choline (with its fragment at 60.081) plus weak GABA ions: both were isolated together.

**Hand check** ([`results/review/hand_check.md`](results/review/hand_check.md), [`hand_check.csv`](results/review/hand_check.csv), [`scripts/hand_check.py`](scripts/hand_check.py)). Afterwards every MassBank finding was looked at in its record (stated precursor, precursor type, formula, structure, peaks). GNPS findings were sorted by rules that were first checked by hand on examples and, for a few spectra, against the GNPS spectrum page.

- **Metadata findings hold up.** In MassBank, 123 of the 125 precursor findings are plain from the record; 2 remain plausible (a possible calibration offset, a deviation of 0.095 Da). All 6,176 exact-mass findings hold. In GNPS, 718 of the 949 spectra with findings are confirmed.
- **The review list holds up where two signals agree.** Of its 198 spectra with two or more signals, 122 are confirmed and 75 plausible. The 215 spectra with only the model's flags have no independent evidence (e.g. the carotenoids).
- **The hand check corrected the mass check.** The first version treated [M+2H] and [M+H+Na] as singly charged and misread a few labels such as "M+H-H20"; GNPS precursor findings fell from 506 to 480 after the fix.
- **And it explained some flags.** 22 peptide spectra in GNPS are labelled [M+H]+, but their precursor is doubly or triply charged. The peaks above their precursor are ordinary fragments, so there the model's flags point to the wrong charge in the metadata, not to noise.
- **Strong peaks above the precursor** are clearly impossible as fragments in 55 GNPS and 6 MassBank spectra (e.g. the [M+Na]+ isolated together with the [M+H]+ of a lipid). In 89 more GNPS spectra they are impossible only if the precursor is singly charged, which the metadata do not prove.

**Limits.**

- *Confirmed* means the inconsistency is plain from the record or the peaks, not that the correct value is known.
- The mass check is only as good as the metadata it can read. It cannot check 26 % of the GNPS spectra (no usable structure or adduct), and it skips cluster ions such as [2M+…].
- Nothing has been reported to the library maintainers yet. Drafts for MassBank (GitHub issues) and GNPS exist, but they are not in this repository and have not been sent.

**In .NET:** both checks without the model are available as `peakperplexity check` ([section 9.2](#92-onnx-models-and-net)), with a report per library for curators: [MassBank](results/review/check_massbank.md) and [GNPS](results/review/check_gnps.md), findings grouped by source.

### 7.8 Run 7: the whole GNPS core library (9 December 2026)

The first run on a whole library: every usable spectrum of the GNPS core library (12,194 of 16,032; positive mode, charge 1, precursor m/z ≤ 1,000), 1,306,703 peaks, scored with three passes per window. 20 parallel jobs on GitHub, 0.77 s per spectrum, no time-out. Details: [`results/run7/library/summary.md`](results/run7/library/summary.md); one row per spectrum, with what `clean` would remove and flag: [`results/run7/library/spectra.csv`](results/run7/library/spectra.csv). Script: [`scripts/library_report.py`](scripts/library_report.py).

| | Default (`--max-noise 0.5`) | `--max-noise 0.9` (recommended for raw libraries, run 5) |
|---|---|---|
| Peaks removed | 54.1 % | 25.6 % |
| Their share of the total intensity | 4.5 % | 2.4 % |
| Strong peaks (≥ 5 %) flagged for review | 15,445 in 3,991 spectra | 15,445 in 3,991 spectra |

![Left: share of the peaks removed per spectrum (--max-noise 0.9), by instrument class. Right: share of the peaks removed or flagged, by relative intensity](results/run7/library/figures/library_overview.png)

- **What is removed is mostly the weak floor.** With 0.9: 69 % of the peaks below 0.1 % intensity, 20 % of those between 0.1 and 1 %, 10 % between 1 and 5 %, and never a strong peak. That is a quarter of all peaks, but only 2.4 % of the intensity. Half of the spectra lose at most 10.7 % of their peaks; Orbitrap spectra lose 29.7 % of all peaks, QTOF spectra 21.7 %, ion traps 36.8 %.
- **Strong but implausible peaks.** 15,445 strong peaks (7.8 % of all strong peaks) are flagged for review. A single flagged peak means little: in run 5 most of them were reproducible. Dozens in one spectrum, however, point to a wrong or contaminated spectrum. The extreme cases: *linarin* (precursor m/z 593) with 200 peaks, 101 of them flagged, many between m/z 600 and 1,000, far above its precursor (figure below, bottom); *vanillic acid*, a molecule of 168 Da, with 200 peaks, 85 of them flagged; a spectrum named *test1*.
- **Peaks above the precursor** are common in GNPS: 7,093 of the 12,194 spectra have a peak more than 1 Da above it (isotopes, noise, other compounds). Of the 298 spectra with at least ten flagged strong peaks, 70 % have one (all spectra: 58 %).

![Three spectra from the GNPS core library: a typical one (top), the one with the largest share of noise (middle; 26 of 28 peaks removed, all below 0.5 %) and the one with the most flagged peaks (bottom: linarin, 101 strong peaks flagged, many above the precursor)](results/run7/library/figures/library_examples.png)

**Limits.** Whether every flagged spectrum is really faulty has not been checked one by one; *flagged* means *look here*, not *wrong*. The thresholds come from MassBank and the small GNPS ground truth of run 5.

**Next:** the same for MassBank (63,117 usable spectra), and a closer look at the spectra with the most flagged peaks. Both done in run 8 ([section 7.7](#77-run-8-the-whole-massbank-library-and-a-review-list-9-december-2026)).

### 7.9 Run 6: eight times faster (9 December 2026)

So far every peak needed its own pass through the model: hide the peak, let the model guess, next peak. A spectrum with 30 peaks took 30 passes (4.2 s per spectrum on a GitHub runner). DreaMS was trained differently: it hid about 30 % of the peaks at once. Run 6 tests whether scoring can do the same, hiding several peaks per pass and taking all their bits from that one pass. Details: [`results/run6/speed_check/summary.md`](results/run6/speed_check/summary.md), script: [`scripts/speed_check.py`](scripts/speed_check.py).

**How the peaks are grouped.** In mode *i3* the peaks of a window are sorted by m/z and every third peak is hidden in the same pass (peaks 1, 4, 7 … in the first pass, 2, 5, 8 … in the second, 3, 6, 9 … in the third). Neighbouring peaks such as isotopes are therefore never hidden together, and each pass hides about a third of the peaks, as in training. Also tested: two and four groups (*i2*, *i4*) and three random groups (*r3*). All modes ran on the same 1,969 spectra: a smaller mix of the synthetic benchmark (150 MassBank and 60 GNPS spectra, each with its corrupted copies) and replicate groups (149 MassBank, 31 GNPS).

| Mode | Time per spectrum | Faster by | Largest loss in ROC-AUC (10 tests) | Same `clean` decision (MassBank / GNPS replicates) |
|---|---|---|---|---|
| one hidden peak per pass (until now) | 4.21 s | – | – | – |
| i2 | 0.38 s | 11.1× | 0.002 | 96.6 % / 97.1 % |
| **i3 (new default)** | 0.53 s | 8.0× | 0.001 | 97.1 % / 97.7 % |
| i4 | 0.67 s | 6.3× | 0.003 | 97.6 % / 98.0 % |
| r3 (random) | 0.53 s | 8.0× | 0.003 | 97.1 % / 97.6 % |

| ROC-AUC | One hidden peak per pass | i3 |
|---|---|---|
| MassBank: added noise peaks | 0.950 | 0.955 |
| MassBank: weak added noise peaks | 0.944 | 0.944 |
| GNPS: added noise peaks | 0.836 | 0.835 |
| MassBank replicates: singletons (rule v1) | 0.829 | 0.829 |
| GNPS replicates: singletons (rule v1) | 0.832 | 0.834 |
| GNPS: noisy spectra (most surprising peak) | 0.735 | 0.831 |

- **All four modes are as good as the reference.** No ROC-AUC drops by more than 0.003, some even rise a little.
- **Peak by peak the numbers differ** (i3: mean deviation 0.87 bits, correlation 0.95), in both directions, with a slight shift towards fewer bits (−0.31 bits on average). The ranking stays the same, and `clean` makes the same decision for 97 % of the peaks. One possible reason for the shift: hiding a third of the peaks is closer to the training than hiding one.
- **Why i3 and not the fastest mode i2:** i3 hides about a third of the peaks per pass, like the training, and stays closer to the reference peak by peak (correlation 0.95 against 0.92). i2 would be another 1.4 times faster.
- **One surprise:** on the raw GNPS spectra the spectrum-level score (the most surprising peak) gets clearly better (0.74 → 0.83). Why has not been checked yet.

![Left: change in ROC-AUC against one hidden peak per pass, for four tests and four modes; the shaded band is ± 0.01. Right: bits per peak, mode i3 against the reference](results/run6/speed_check/figures/speed_check.png)

**In .NET (models v2).** The ONNX graph now takes several hidden positions per row (`mask_pos [batch, masks]`); with one position per row it computes exactly what models v1 did. Checked like v1 ([`onnx/results/verification.md`](onnx/results/verification.md)): same sizes and accuracy (INT8: 117 MB, mean deviation from PyTorch 0.04 bits with one and with three passes), and .NET agrees with Python ONNX Runtime to 10⁻¹⁴ bits in both modes. On the five DreaMS example spectra the command-line tool needs 1.2 s instead of 6.2 s; Python ONNX Runtime on 165 spectra 0.66 s instead of 3.29 s per spectrum (INT8) and 0.35 s instead of 2.62 s (INT4). `--passes 3` is the new default; with models v1 the tool falls back to one hidden peak per pass. Download: release [`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2).

**Next:** score a whole library (first the GNPS core library, then MassBank) and look at what PeakPerplexity finds there.

### 7.10 Run 5: does the cleaning rule hold on new data? (9 December 2026)

Rule v1 was fitted on the replicate groups of run 4. Run 5 tests it, unchanged, on replicate groups it has never seen: the 243 remaining MassBank groups (the instrument classes took turns in the budget: 173 QTOF, 61 Orbitrap, 9 triple quadrupole) and, for the first time, replicate groups from GNPS. The synthetic benchmark was left out. Details: [`results/run5/rule_check/summary.md`](results/run5/rule_check/summary.md), [`results/run5/summary.md`](results/run5/summary.md), script: [`scripts/rule_check.py`](scripts/rule_check.py).

**How the GNPS groups came about.** GNPS has no field for the collision energy, but many names contain it (*TYRAMINE - 20.0 eV M+H*). A first version of run 5 ignored that: 69 of its 95 GNPS groups mixed energies (20, 30, 40 eV …), so peaks that only form at one energy counted as noise. That version was discarded; the energy is now read from the name. 31 GNPS groups remain (27 QTOF, 4 Orbitrap; 121 spectra), mostly raw spectra with up to 200 peaks.

| | MassBank (new groups) | GNPS |
|---|---|---|
| Groups | 243 | 31 |
| Reproducible / singleton peaks | 24,288 / 6,849 | 9,398 / 3,729 |
| AUC intensity alone | 0.79 | 0.78 |
| AUC bits alone | 0.73 | 0.79 |
| **AUC rule v1, unchanged** | **0.83** | **0.83** |
| AUC of a rule fitted on these data (cross-validated) | 0.83 | 0.83 |
| Singletons among peaks below 0.1 % / 0.1–0.3 % | none below 0.1 % / 64 % | 55 % / 36 % |
| `clean` (default): singletons / reproducible peaks removed | 46.9 % / 8.3 % | 88.3 % / 41.8 % |
| … reproducible *intensity* removed | 0.9 % | 2.6 % |
| `clean --max-noise 0.9`: singletons / reproducible peaks removed | 21.0 % / 1.6 % | 60.8 % / 14.1 % |

- **The ranking holds.** On both new data sets rule v1 separates singletons from reproducible peaks as well as a rule fitted on those data themselves (AUC 0.83 in both cases, on MassBank and on GNPS). The same holds per instrument (QTOF 0.84 vs. 0.84, Orbitrap 0.82 vs. 0.81). A separate rule per instrument is not needed.
- **What does not carry over is the meaning of the probability.** On the new MassBank groups p(noise) roughly means what it says (of the peaks with p(noise) between 0.9 and 1.0, 89 % are singletons). In GNPS, weak peaks are real much more often: of the peaks below 0.1 % intensity (MassBank has none) 45 % are reproducible, and between 0.1 and 0.3 % only 36 % are singletons (MassBank: 64 %). The default therefore removes 41.8 % of the reproducible GNPS peaks. They are tiny and carry 2.6 % of the reproducible intensity, but they are real.
- **Orbitrap, a milder case:** of the Orbitrap peaks in MassBank with p(noise) above 0.8, 54 % are singletons (QTOF 87 %).

![New MassBank groups. Left: share of singleton peaks removed against share of reproducible peaks removed, for rule v1, intensity alone and bits alone, with three clean settings. Right: predicted p(noise) against the observed share of singletons, for QTOF and Orbitrap](results/run5/rule_check/figures/rule_check_massbank_replicates.png)

![GNPS groups, the same plots: the ranking holds (left), but p(noise) overestimates the noise (right)](results/run5/rule_check/figures/rule_check_gnps_replicates.png)

**Strong peaks are now only flagged (`clean` v1.1).** In the 542 groups of runs 4 and 5, rule v1 would have removed 385 peaks with at least 5 % relative intensity. 358 of them were reproducible, only 27 singletons. Since v1.1, `clean` keeps such peaks and can list them for review (`--review`). This barely changes how much noise is removed (new MassBank groups: 47.0 % → 46.9 % of the singletons), but it lowers the removed reproducible intensity from 2.8 % to 0.9 % (GNPS: from 5.3 % to 2.6 %).

**Which setting for which data** (run 5, new groups only)

| Data | Setting | Singletons removed | Reproducible peaks removed (their intensity) |
|---|---|---|---|
| Curated QTOF spectra (like MassBank) | default (`--max-noise 0.5`) | 46 % | 7.2 % (1.0 %) |
| Orbitrap spectra | `--max-noise 0.7` | 47 % | 9.2 % (0.4 %) |
| Raw libraries with many very weak peaks (like GNPS) | `--max-noise 0.9` | 61 % | 14.1 % (1.3 %) |
| Triple quadrupole | do not use `clean` (bits carry no information) | – | – |

**Limits**
- The GNPS ground truth is small: 31 groups, only 4 of them Orbitrap. Raw Orbitrap spectra are therefore practically untested.
- *Reproducible* does not mean *correct*: a contaminant that is present in every replicate counts as reproducible. Replicates only reveal random noise, not systematic errors.

**Next:** a larger ground truth for raw spectra (other libraries with technical replicates, especially Orbitrap); faster scoring.

### 7.11 Cleaning rule v1: intensity + bits (8 December 2026)

*Update after run 5 ([section 7.10](#710-run-5-does-the-cleaning-rule-hold-on-new-data-9-december-2026)): the rule holds on new data; since `clean` v1.1, peaks with at least 5 % intensity are only flagged, never removed.*

Run 4 showed that intensity and bits together separate real noise best. This step turns that into a rule for `clean`, using only the numbers from run 4 (no new scoring run). Details: [`results/cleaning_rule/summary.md`](results/cleaning_rule/summary.md), script: [`scripts/cleaning_rule.py`](scripts/cleaning_rule.py).

**The rule.** A logistic model, fitted on the 32,648 labeled peaks of the 268 replicate groups, gives every peak a noise probability:

```
p(noise) = 1 / (1 + e^(−z)),   z = −9.03 − 2.72 · log10(relative intensity) + 0.28 · bits (exact)
```

In words: a peak that is ten times weaker has 15 times the odds of being noise; every extra bit of surprise raises the odds by a third. About 10 bits of extra surprise weigh as much as a peak ten times weaker. Relative intensities below 0.1 % count as 0.1 %, the lowest value in the MassBank data.

**`clean` now removes a peak if p(noise) > 0.5 or its bits are above 14.3** (worse than blind guessing, the old rule). The second part is needed because the replicate data contain almost no strong noise peaks (11 singletons above 20 % intensity). The fitted part therefore never removes a strong peak, however implausible it is.

![Left: share of singleton peaks removed against share of reproducible peaks removed, for the rule, intensity alone and bits alone. Right: reproducible and singleton peaks in the plane of intensity and bits, with the region the new clean removes](results/cleaning_rule/figures/cleaning_rule.png)

| Criterion (real noise in the replicates, cross-validated) | Singletons removed | Reproducible peaks removed |
|---|---|---|
| Old `clean`: bits > 14.3 | 17.6 % | 1.7 % |
| Relative intensity < 0.5 % | 22.7 % | 2.5 % |
| Relative intensity < 1 % | 68.8 % | 24.3 % |
| p(noise) > 0.7 | 28.5 % | 1.5 % |
| p(noise) > 0.7 or bits > 14.3 | 31.7 % | 2.8 % |
| **New `clean`: p(noise) > 0.5 or bits > 14.3** | **48.9 %** | **6.5 %** |

- **The bits add a lot.** At the same price (5 % of the reproducible peaks removed) the rule catches 47 % of the singletons, intensity alone 31 %, bits alone 28 %.
- **Compared with the old `clean`:** with p(noise) > 0.7 the rule removes fewer reproducible peaks (1.5 % vs. 1.7 %) and still 1.6 times as many singletons. The default 0.5 removes almost half of the singletons at 6.5 % of the reproducible peaks.
- **The probabilities are calibrated** on these data: of the peaks with p(noise) between 0.5 and 0.6, 54 % are singletons; between 0.9 and 1.0, 94 %.

![A typical replicate spectrum before cleaning: removed peaks in orange, peaks found in no other replicate circled](results/cleaning_rule/figures/cleaning_example.png)

*A typical case (the spectrum whose shares of removed singletons and removed reproducible peaks are closest to the overall ones): the new `clean` removes 6 of 46 peaks, 5 of them singletons. 5 of the 10 singletons stay; 1 of 27 reproducible peaks is removed.*

**Where the rule reaches beyond its data**

| | MassBank | GNPS | GNPS gold |
|---|---|---|---|
| Peaks below 0.1 % intensity | 0 % | 26 % | 40 % |
| Clean spectra, peaks removed by the old `clean` | 5.6 % | 23.6 % | 30.4 % |
| Clean spectra, peaks removed by the new `clean` | 22.4 % | 53.9 % | 69.8 % |
| Added noise peaks removed: old → new | 73 → 83 % | 74 → 90 % | 65 → 91 % |
| Added *weak* noise peaks removed: old → new | 68 → 75 % | 73 → 80 % | 68 → 76 % |

- **Mostly QTOF.** 200 of the 268 groups come from QTOF instruments (AUC of the rule 0.86). On Orbitrap spectra (57 groups) the rule removes 54 % of the singletons but also 17 % of the reproducible peaks; with `--max-noise 0.7`, 36 % and 10 %. The reason: Orbitrap spectra contain many more weak real fragments (18 % of their reproducible peaks are below 0.5 % intensity, in QTOF spectra 1 %). On triple quadrupoles (11 groups) the bits carry no information (AUC 0.50), and `clean` removes more reproducible peaks (15 %) than singletons (3 %); it should not be used on them.
- **In practice the rule is an intensity cut that the bits shift.** In the MassBank spectra the 22.4 % it removes are close to the share of singletons in the replicate data (25 %). In the raw GNPS spectra it removes more than half of the peaks, because 26–40 % of them are weaker than anything in the MassBank data. Whether that is right cannot be checked without a ground truth for GNPS.
- **On added peaks, the rule alone is worse than the bits alone** (MassBank: AUC 0.73 vs. 0.95): the added peaks were given the intensities of real peaks on purpose. Real noise is different: it is weak. That is why `clean` combines both.

**Next**
- A ground truth beyond MassBank QTOF: replicate groups from GNPS and from Orbitrap data, to check the rule and to refit it per instrument if needed.
- Faster scoring (several masked peaks per pass).

### 7.12 Run 4 (8 December 2026)

**What was new**
- **Stricter replicate groups:** the replicates of a group must resemble each other (cosine ≥ 0.7; members below that are removed one by one). 268 groups, 1,092 spectra, 24,541 reproducible and 8,107 singleton peaks (m/z ≥ 50).
- **Exact bits** are now the primary score for decisions about single peaks.
- **GNPS at the peak level**, plus a curated subset **"GNPS gold"** (200 spectra rated with the best library quality).
- **At most 200 peaks per spectrum** (the most intense ones), and jobs dealt out by their number of windows. All 6,791 spectra were scored, no runner hit the time limit (4.4 s per spectrum). Details: [`results/run4/summary.md`](results/run4/summary.md).

**Real noise: the bits help, but on their own they no longer beat intensity**

![Left: surprisal of reproducible vs. singleton peaks. Right: separation at the same intensity](results/run4/figures/replicate_peaks.png)

| Score (ROC-AUC singleton vs. reproducible) | Run 3 | Run 4, stricter groups |
|---|---|---|
| PeakPerplexity bits, exact bin | 0.80 | 0.74 |
| PeakPerplexity bits, tolerant (± 0.1 Da) | 0.75 | 0.70 |
| Intensity alone (weaker = more suspicious) | 0.73 | 0.81 |
| Model with intensity only (5-fold cross-validation by group) | 0.73 | 0.80 |
| Model with intensity + bits (5-fold cross-validation by group) | 0.80 | **0.85** |

- **The stricter groups change the picture.** When the replicates really agree, almost all singletons are weak peaks: 5,574 of 8,107 are below 1 % intensity, only 11 are above 20 %. Intensity alone therefore gets stronger (0.73 → 0.81), the bits alone get weaker (0.80 → 0.74).
- **What holds in both runs: bits + intensity beat intensity alone** (run 3: 0.73 → 0.80, run 4: 0.80 → 0.85). At the same intensity the bits still separate (0.70 below 1 % intensity, 0.71 at 1–5 %), which is exactly where cleaning decisions are made. Above 5 % there are too few singletons to say much (137 and 11).
- **Consequence:** a cleaning rule should combine intensity and bits instead of using a fixed bits threshold ([roadmap](#93-roadmap)).
- **By instrument:** QTOF/TOF 0.74, Orbitrap/FT 0.64, triple quadrupole 0.50 (no signal, as in run 3).

![Three replicate spectra of voacristine that agree well with each other; peaks found in no other replicate are circled](results/run4/figures/replicate_example.png)

*With the stricter groups the replicates look alike (compare procyanidin B1 in run 3). The circled singletons are all small peaks, which is why intensity alone already separates well.*

**GNPS at the peak level: works despite the raw spectra**

| | MassBank | GNPS | GNPS gold |
|---|---|---|---|
| Spectrum level, noise peaks (max score) | **0.91** | 0.75 | 0.68 |
| Spectrum level, weak noise peaks (max score) | 0.88 | 0.65 | 0.63 |
| Peak level, noise peaks (exact bits) | **0.95** | 0.85 | 0.78 |
| Peak level, weak noise peaks (exact bits) | 0.94 | **0.88** | 0.86 |
| Median AUC within a spectrum, weak noise peaks | 0.97 | 0.92 | 0.89 |
| Peak level, chimeric | 0.51 | 0.53 | 0.53 |
| Clean spectra: median number of peaks | 17 | 96 | 109 |
| Clean spectra with a peak > 1 Da above the precursor | 8 % | 60 % | 66 % |

*ROC-AUC. Spectral entropy reaches only 0.54–0.59 for noise and weak noise peaks in all three data sets.*

- **MassBank confirms runs 2 and 3.**
- **GNPS:** at the spectrum level a little better than in run 3 (0.75 vs. 0.69), at the peak level clearly useful. For raw spectra the score is a **peak filter**, not a spectrum filter.
- **"GNPS gold" is not cleaner.** Its spectra have even more peaks and more peaks above the precursor. The label rates the *annotation* (is the structure right?), not the quality of the spectrum.

![GNPS: surprisal of original vs. added peaks (tolerant bits; exact bits separate slightly better, see table)](results/run4/figures/peak_level_gnps.png)

**Still not detected:** chimeric spectra (peak level 0.51–0.53) and wrong precursor m/z (at most 0.58). Both need stage 2.

**Next**
- A cleaning rule from intensity + bits, fitted on the replicate data, in Python and .NET.
- Faster scoring: mask several peaks per pass, as in training, and check the result against the current one-peak-per-pass reference.

### 7.13 Run 3 (8 December 2026)

**What was new**
- **Real ground truth.** MassBank replicate groups: spectra of the same compound (full InChIKey) with the same adduct, instrument type, collision energy and contributor, exact duplicates removed. A peak counts as **reproducible** if it appears in at least half of the other replicates, as a **singleton** if it appears in none (tolerance 0.01 Da + 10 ppm, 0.3 Da for low-resolution instruments). 183 groups, 710 spectra, 14,272 reproducible and 7,054 singleton peaks (m/z ≥ 50).
- **Second data set:** the GNPS library (12,194 usable spectra), 250 clean spectra, each with five corrupted copies, as for MassBank.
- **Calibration per data set and instrument class** (robust z-score against the clean spectra of the same class) and a **top-3 score** (mean of the three most surprising peaks).
- **Coverage:** one of 10 runners hit the 150-minute time limit because some GNPS spectra have thousands of peaks. 90 % of the jobs were scored (4,750 spectra). Jobs were dealt out to the runners in turn, so the missing 10 % are a slice across all conditions. Details: [`results/run3/summary.md`](results/run3/summary.md).

**Real noise: peaks that appear in only one replicate**

![Left: surprisal of reproducible vs. singleton peaks. Right: separation at the same intensity](results/run3/figures/replicate_peaks.png)

| Score | ROC-AUC singleton vs. reproducible |
|---|---|
| PeakPerplexity bits, exact bin | **0.80** |
| PeakPerplexity bits, tolerant (± 0.1 Da) | 0.75 |
| Intensity alone (weaker = more suspicious) | 0.73 |
| Model with intensity only (5-fold cross-validation by group) | 0.73 |
| Model with intensity + bits (5-fold cross-validation by group) | **0.80** |

- **The score finds real noise, not only noise we made ourselves:** peaks that show up in only one replicate are clearly more surprising. Within a single spectrum the median separation is 0.77.
- **It is more than an intensity detector:** singletons are mostly weak peaks, so intensity alone already reaches 0.73. But at the *same* intensity the bits still separate them (0.71–0.79 in all four intensity ranges), and adding the bits to the intensity raises the cross-validated AUC from 0.73 to 0.80.
- **Exact beats tolerant at the peak level** (0.80 vs. 0.75; for added noise peaks in MassBank 0.95 vs. 0.92): real fragments sit at exactly the right mass, so the precise bin carries information. Exact bits are the better choice for deciding about single peaks.
- **Not on triple quadrupoles** (AUC 0.49, 283 peaks): nominal-mass data carry too little mass information.
- **Caveat: the ground truth itself is imperfect.** In the example below, replicate 1 is barely fragmented while replicates 2 and 3 are well fragmented, so several "singletons" are real fragments that the other replicates simply did not show. Next step: only accept groups whose replicates agree with each other.

![Three replicate spectra of procyanidin B1; peaks found in no other replicate are circled](results/run3/figures/replicate_example.png)

**Second data set GNPS: much weaker, because GNPS spectra are not clean**

| Error type | MassBank: mean | MassBank: max | GNPS: mean | GNPS: max | GNPS: spectral entropy |
|---|---|---|---|---|---|
| + noise peaks | 0.80 | **0.91** | 0.59 | 0.69 | 0.55 |
| + weak noise peaks (0.5–3 %) | 0.77 | 0.88 | 0.57 | 0.60 | 0.56 |
| Chimeric | 0.57 | 0.71 | 0.55 | 0.60 | 0.64 |
| Wrong precursor m/z | 0.58 | 0.57 | 0.49 | 0.42 | 0.49 |
| Random m/z (extreme) | 0.97 | 0.84 | 0.76 | 0.34 | 0.51 |

*ROC-AUC per spectrum, clean vs. corrupted. MassBank confirms run 2.*

- **Why GNPS is so different:** the GNPS library spectra are largely raw. Median 96 peaks per spectrum (MassBank: 18), half of them have more than 100, the largest 25,684; 142 of the 227 "clean" ones (63 %) have peaks above the precursor. The "clean" reference is therefore already noisy: its most surprising peak sits at 17 bits (median), in MassBank at 11.4. A few added noise peaks hardly change that.
- **At the peak level it still works:** within a GNPS spectrum, added noise peaks are more surprising than the original ones (median separation 0.83, weak noise 0.89). For raw spectra the useful question is therefore *which peaks to drop*, not *is this spectrum bad*.
- **Calibration per instrument class brought nothing** (MassBank 0.80 → 0.81, GNPS 0.59 → 0.59). The **top-3 score** behaves like the maximum.

![ROC curves for GNPS: clean vs. noisy and clean vs. weakly noisy spectra](results/run3/figures/roc_noise_gnps.png)

![A GNPS library spectrum (diacylglycerol, sodium adduct) with many peaks far above the precursor; the model gives them 20 bits and more](results/run3/figures/example_library_error_gnps.png)

![Clean spectra by data set and instrument class](results/run3/figures/by_instrument.png)

**Next: run 4**
- Stricter replicate groups (replicates must be similar to each other) and exact bits for peak-level decisions.
- GNPS: evaluate at the peak level and add a curated subset.
- Cap the number of peaks per spectrum and balance the runners, so that no runner hits the time limit.
- Then the ONNX export for .NET.

### 7.14 Run 2 (7 December 2026)

**What changed against run 1**
- **More data:** 500 clean MassBank spectra (NIST format only) instead of 120, each with five corrupted copies, plus the 5 DreaMS examples: 3,005 spectra and 117,601 scored peaks, computed on 6 GitHub runners in parallel (2.6 s per spectrum). Details: [`results/run2/summary.md`](results/run2/summary.md).
- **Every peak is scored:** 62 of the 500 spectra have more than 60 peaks (up to 582); they are split into windows.
- **Main score:** tolerant bits (± 0.1 Da), averaged over peaks with m/z ≥ 50.
- **New error type:** weak noise peaks at only 0.5–3 % of the base peak.
- **Breakdown by instrument type.** MC-30 and temperature scaling dropped.

![Box plots of the mean bits per peak per spectrum for clean and corrupted spectra, run 2](results/run2/figures/distribution.png)

**Separation of clean and corrupted spectra (ROC-AUC; 1.0 = perfect, 0.5 = chance)**

| Error type | PeakPerplexity: mean bits/peak | PeakPerplexity: most surprising peak (max bits) | Spectral entropy | Number of peaks | Added vs. original peaks (peak level) |
|---|---|---|---|---|---|
| + noise peaks | 0.80 | **0.91** | 0.59 | 0.60 | 0.92 |
| + weak noise peaks (0.5–3 %) | 0.76 | 0.88 | 0.55 | 0.60 | 0.91 |
| Chimeric (2 molecules) | 0.56 | 0.70 | 0.71 | 0.74 | 0.52 |
| Wrong precursor m/z | 0.58 | 0.56 | 0.50 | 0.50 | – |
| Random m/z (extreme) | 0.97 | 0.84 | 0.50 | 0.50 | – |

**What was detected: noise, including weak noise**

![ROC curves for clean vs. noisy and clean vs. weakly noisy spectra](results/run2/figures/roc_noise.png)

- The **most surprising peak** of a spectrum separates spectra with added noise from clean ones with **AUC 0.91** (weak noise: 0.88), far ahead of spectral entropy (0.59 and 0.55).
- Within a typical spectrum the added peaks rank above the original ones: median separation 0.96 (weak noise: 0.94); in 88 % (84 %) of the spectra it is above 0.8.
- **Success criterion** (AUC > 0.9, clearly above spectral entropy): **met for normal noise with the max score, not yet for weak noise (0.88) and not with the mean (0.80).**
- Two caveats: the maximum grows with the number of peaks (but peak count alone only reaches 0.60), and our noise peaks sit at random positions. That is an easy case: real noise (contaminants, isotope peaks, electronic spikes) can look more plausible. Run 3 tests real noise.

![A clean spectrum and the same spectrum with weak noise peaks at 0.5–3 % intensity; the added peaks are dark](results/run2/figures/example_noise_weak.png)

![Histograms of single-peak surprisal in run 2: added noise peaks are clearly more surprising, fragments of a second molecule are not](results/run2/figures/peak_level.png)

**What was not detected: chimeric spectra and wrong precursors**

- Fragments of a second molecule are exactly as plausible as the original ones (peak level 0.52). Spectral entropy and peak count do better here (0.71 and 0.74), but only because a chimeric spectrum simply has more peaks. This needs stage 2.
- A wrong precursor mass is hardly noticed (0.58).

![A clean spectrum and its chimeric version, run 2](results/run2/figures/example_chimeric.png)

**What the changes brought**
- Leaving out peaks below m/z 50 raised the separation for noise from 0.74 to 0.80 (same run, same spectra).
- Tolerant scoring (± 0.1 Da) barely matters: 0.79 exact vs. 0.80 tolerant.

**Where the model is unsure (clean spectra)**
- **Higher masses:** the correct bin is among the model's top 10 guesses for 26 % of the peaks at m/z 50–100, but only for 7 % above m/z 400; bits rise from 7.3 to 9.7.
- **Weak original peaks:** 8.5 bits below 1 % intensity vs. 6.8 bits above 20 %. Real weak peaks are already somewhat surprising, which makes weak noise harder to spot.
- **Below m/z 50:** 24 bits on average, never among the top 10 guesses.

![A small molecule whose fragments below m/z 50 are very surprising for the model](results/run2/figures/example_low_mass.png)

**Novelty vs. error: instrument type matters**

![Mean bits per peak of clean spectra by instrument type](results/run2/figures/by_instrument.png)

Clean spectra from triple quadrupoles (LC-ESI-QQ, nominal mass) cost 8.8 bits per peak on average, those from QTOF and Orbitrap instruments (QTOF, QFT, ITFT) 7.2–7.5. Part of what the score measures is therefore "unfamiliar instrument", not "error". Scores must be compared within an instrument type.

**Real problems found in MassBank**

![An L-serine spectrum from MassBank with implausible peaks, two of them above the precursor](results/run2/figures/example_library_error.png)

- **L-serine** (Q Exactive, MassBank accession MSBNK-mFam-MC20_001692): the base peak at m/z 60.045 is a plausible serine fragment, but the nine other peaks have decimals that are impossible for fragments of serine (e.g. m/z 81.28, 92.52), and two of them lie above the precursor (113.78 and 119.45). This looks like electronic noise. Honest caveat: a mass-defect rule would also catch it.
- **Glycyrrhizin** (triple quadrupole, collision energy 10): the spectrum contains essentially only the unfragmented precursor and its isotopes at nominal mass. A spectrum with little information rather than an error.
- 40 of the 500 clean spectra have a peak more than 1 Da above the precursor; most of these are probably isotope peaks of the precursor, not errors.

**Next: run 3**
- **Real ground truth:** replicate spectra of the same compound with the same instrument and collision energy in MassBank. Peaks present in all replicates are real; peaks seen only once are probably noise. This tests the score on real noise instead of noise we made.
- **Calibration per instrument type** (percentile within comparable spectra).
- **Combined score:** e.g. the mean of the three most surprising peaks, between "mean" and "max".
- **GNPS** as a second data set.

### 7.15 Run 1 (7 December 2026): first stage-1 test

**Setup.** 120 clean MassBank spectra (60 for calibration, 60 for evaluation) plus 60 corrupted copies per error type, and the 5 DreaMS example spectra. Scored on a GitHub CPU runner, 3.1 s per spectrum. Details: [`results/run1/summary.md`](results/run1/summary.md). The sample is small; the AUC values are rough (about ± 0.1).

**Error types we built in on purpose:**
- **+ noise peaks:** random peaks between m/z 50 and the precursor, with intensities taken from the spectrum's own peaks, so they cannot be spotted by intensity alone.
- **chimeric:** the fragments of a second, random library compound mixed in (co-isolation).
- **wrong precursor m/z:** the precursor mass of another spectrum, still above all fragments.
- **random m/z (extreme case):** every peak moved to a random position. A sanity check.

**Overview: one value per spectrum**

![Box plots of the mean bits per peak for clean and corrupted spectra](results/run1/figures/distribution.png)

| Question | Result |
|---|---|
| How surprised is the model by clean spectra? | ≈ 9–10 bits per peak instead of 14.3 without knowledge. It has learned something, but it hits the exact 0.05 Da bin in only ≈ 5 % of cases |
| Does it detect added noise peaks? | **Yes, at the peak level:** 16.5 instead of 9.5 bits, AUC 0.91 (0.95 above m/z 50). Within a single spectrum the median separation is 0.96. **At the spectrum level** AUC 0.73 (0.80 without peaks below m/z 50), better than spectral entropy (0.61) and peak count (0.60) |
| Also weak noise peaks? | **Yes:** even added peaks below 5 % relative intensity are recognized (AUC 0.88), as long as they are among the 60 strongest peaks |
| Does it detect chimeric spectra? | **No** (AUC 0.49): fragments of a second real molecule look just as plausible. Expected: this is what stage 2 is for |
| Does it detect a wrong precursor mass? | Hardly (AUC 0.58) |
| Sanity check: random m/z | Passed (AUC 0.90; 0.97 without peaks below m/z 50) |
| Does calibration matter? | No: T* = 1.15, mean bits 8.89 → 8.82 |

**What was detected: added noise peaks**

A typical case from run 1 (the example closest to the median over all spectra):

![Run 1: a library spectrum before and after adding noise peaks](results/run1/figures/example_noise.png)

The peak-level view over all spectra:

![Histograms of single-peak surprisal: original vs. added peaks, for noise and for chimeric spectra](results/run1/figures/peak_level.png)

*Left: added noise peaks (orange) are clearly more surprising than the original peaks (blue). Right: fragments of a second molecule are just as unsurprising as the original ones.*

![ROC curves: PeakPerplexity vs. spectral entropy vs. peak count for clean vs. noisy spectra](results/run1/figures/roc_noise.png)

**What was not detected: chimeric spectra**

![A library spectrum and its chimeric version; the mixed-in fragments of a second molecule are not more surprising](results/run1/figures/example_chimeric.png)

*The ▼ peaks come from a different molecule, but each of them is a chemically plausible fragment. A model that only sees the spectrum cannot know that they belong to the wrong molecule.*

**A real error in the library**

Among the most surprising "clean" library spectra is a real error: a β-alanine spectrum (precursor m/z 90.0) with a peak at m/z 499.7, far above the precursor, plus odd values such as 16.4 and 30.2. Honest caveat: a simple rule ("no fragments above the precursor") would also have found this one.

![b-Ala spectrum from MassBank with a peak far above the precursor](results/run1/figures/example_library_error.png)

**A blind spot: small fragments below m/z 50**

Peaks below m/z 50 cost on average 25 bits, more than blind guessing (14.3), and none of them was among the model's top-10 guesses. Several of the most "suspicious" clean spectra are suspicious only for this reason. Our hypothesis (not yet tested): such small masses are rare in the training data because many instruments only measure from about m/z 50. This is **novelty, not error**.

![Imazamox spectrum with many small fragments below m/z 50 that the model finds very surprising](results/run1/figures/example_low_mass.png)

**Other observations**
- The model is weaker at higher masses: top-10 hit rate 29 % for m/z 50–100, 21 % for 100–200, 8 % above 200.
- 4 of 120 clean spectra are above 14.3 bits per peak: there the model is confidently wrong.
- Run 1 read both MassBank files (NIST and RIKEN format), which probably contain the same records twice. From run 2 on only the NIST format is used.

**Conclusions for run 2**
- Score peaks below m/z 50 separately instead of averaging them in.
- Tolerant scoring: sum the probability over ± 0.1 Da (± 2 bins), so that small mass deviations do not count like gross errors.
- Split spectra with more than 60 peaks into windows so that every peak gets a score.
- A dedicated test with weak noise peaks.
- A larger sample, and a breakdown by instrument type (novelty vs. error).
- Drop MC-30 and temperature scaling: no relevant effect in run 1.

---

## 8. Open questions, risks and validation

### 8.1 Open design questions

- **Order** for the autoregressive objective: fixed or permuted?
- **Tokenizing m/z:** bins as in DreaMS, two-level (integer part + mass defect), or relative to the previous peak or precursor (neutral losses)?
- **Intensities:** model them (discretized) or leave them out?
- **Aggregation:** mean, maximum, distribution, or a combination?
- **Cost** of the PLL: batching all single-peak masks of a spectrum into one pass (done since run 1).

### 8.2 Risks

1. **Novelty is not the same as error.** DreaMS mainly knows *typical* spectra. Rare but correct spectra (unusual compound classes, small fragments, other instruments) will also be surprising. Run 1 shows this for fragments below m/z 50, run 2 for spectra from triple quadrupoles. Countermeasure: evaluate separately by compound class, instrument and distance to the training data.
2. **Wrong annotations** are invisible to stage 1; only stage 2 addresses them (confirmed by the chimeric test in run 1).
3. **Calibration:** without normalization the score mostly measures peak count, mass and instrument type.
4. **Training domain of DreaMS** (positive mode, ≤ 1,000 Da, ≤ 60 peaks): everything outside must be handled separately.
5. **Novelty of the approach** is so far only backed by a short, targeted search, not by a full literature review.

### 8.3 State of research (short search)

- **Not found:** a combination of masked and autoregressive or compression-based likelihood for quality control of MS/MS spectra.
- **Existing, as building blocks:**
  - Self-supervised spectrum models: DreaMS (masked), dIon.
  - Reconstruction score as an anomaly measure: language processing, particle physics.
  - Likelihood models for spectra given a peptide: proteomics.
  - Library cleaning today: mostly **rule-based** (matchms pipeline, Spectraverse, STRIKER for metadata).
  - Denoising with chemistry and chromatography (found after run 13): **Spectral Denoising** (Kong et al. 2025: electronic noise by intensity, chemical noise by plausible losses to the precursor, with the formula), **MS2Purifier** and **DNMS2Purifier** (co-elution of fragment and precursor, correlation across samples), **msPurity** (precursor purity in the isolation window). Run 13 is a variant of the first without a formula.
  - Discriminative pre-training (ELECTRA) on spectra: only for MALDI-TOF (Maldi Transformer), not for the quality control of MS/MS spectra.

### 8.4 Validation

- **Success criterion for the proof of concept:** noisy spectra are separated from clean ones with **AUC > 0.9** at the spectrum level, **clearly better than spectral entropy**, and this holds on more than one data set (MassBank and GNPS). Status after run 4: met on curated MassBank spectra (0.91 with the max score for added noise, entropy 0.59; 0.88 for weak noise). Not met on the raw GNPS spectra at the spectrum level (0.75 and 0.65), but at the peak level they reach 0.85 and 0.88. On real noise from replicates the bits alone (0.74) are weaker than intensity alone (0.81), but together they reach 0.85.
- **Built-in errors** (since run 1): noise peaks, weak noise peaks (since run 2), chimeric spectra, swapped precursors, random m/z.
- **Real ground truth** (since run 3, stricter since run 4, GNPS since run 5): MassBank holds several spectra of the same compound under the same conditions. Peaks that appear in most replicates are real; peaks that appear only once are likely noise. This tests the score on real noise instead of noise we made ourselves. Raw data on MassIVE with repeated scans of the same precursor would be an even cleaner source.
- **Novelty vs. error** (planned): compare correct spectra of rare compound classes and instruments with the corrupted ones.
- **Baselines:** spectral entropy, matchms filters, peak count, simple noise estimators; since run 13 a rule without a model (intensity above the floor + chemistry from m/z). Planned: Spectral Denoising (Kong et al. 2025).
- **Metrics:** ROC-AUC and PR-AUC; manual review of the most suspicious GNPS and MassBank entries (done in run 8).
- **Practical benefit** (since run 9): is the right compound found more often in library search after cleaning? With the usual similarity measures no; with peak-counting measures and raw GNPS spectra involved yes, but an intensity threshold does as well ([section 7.6](#76-run-9-does-cleaning-help-library-search-10-december-2026)).

---

## 9. Implementation and roadmap

### 9.1 What exists

| File | Purpose |
|---|---|
| [`.github/workflows/dreams-pll.yml`](.github/workflows/dreams-pll.yml) | GitHub Action: installs DreaMS (pinned commit) with CPU PyTorch, downloads `ssl_model.ckpt` and the spectra, runs the scripts, commits the results |
| [`scripts/inspect_checkpoint.py`](scripts/inspect_checkpoint.py) | Checks what is inside the checkpoint (training settings, head `ff_out`, optimizer states) |
| [`scripts/prepare_jobs.py`](scripts/prepare_jobs.py) | Builds the job list: synthetic benchmark on MassBank and GNPS, MassBank replicate groups with per-peak labels |
| [`scripts/score_spectra.py`](scripts/score_spectra.py) | Bits per peak (exact and tolerant), windows for large spectra; runs in parallel shards |
| [`scripts/summarize.py`](scripts/summarize.py) | Merges the shards, computes all AUCs and breakdowns, writes `summary.md` |
| [`scripts/pp_data.py`](scripts/pp_data.py) | MGF/MSP parsers, corruptions, ROC-AUC (numpy only) |
| [`scripts/make_figures.py`](scripts/make_figures.py) | Example spectra and plots for this README (no model needed) |
| [`scripts/cleaning_rule.py`](scripts/cleaning_rule.py) | Fits and checks the cleaning rule (intensity + bits) on the replicate data; writes the coefficients for .NET |
| [`scripts/rule_check.py`](scripts/rule_check.py) | Checks the cleaning rule, unchanged, on the replicate groups of a later run (runs in the workflow since run 5) |
| [`scripts/speed_check.py`](scripts/speed_check.py) | Compares scoring with several hidden peaks per pass against one per pass (run 6) |
| [`scripts/library_report.py`](scripts/library_report.py) | Report on a whole library: what `clean` removes and flags, lists of conspicuous spectra, figures (run 7) |
| [`scripts/review_list.py`](scripts/review_list.py) | Review list for curators: combines the model's flags with two checks without the model (precursor m/z vs. compound and adduct, strong peaks far above the precursor); also lists metadata findings (run 8). Python reference for the check of intensity at impossible masses (run 10) |
| [`scripts/hand_check.py`](scripts/hand_check.py) | Hand check of the review list and the metadata findings: the notes from looking at each MassBank record, and the rules used for GNPS (run 8) |
| [`.github/workflows/review.yml`](.github/workflows/review.yml) | GitHub Action: rebuilds the review list from the committed library runs without the model and compares `peakperplexity check` (.NET) with Python (a few minutes) |
| [`scripts/check_vectors.py`](scripts/check_vectors.py) | Test vectors for the .NET library checks from the Python reference (RDKit) |
| [`scripts/compare_dotnet_check.py`](scripts/compare_dotnet_check.py) | Compares `peakperplexity check` with the Python reference on whole libraries |
| [`scripts/search_benchmark.py`](scripts/search_benchmark.py) | Library search with and without cleaning: precursor filter and open search, cosine, entropy and binary similarity, intensity and random controls (run 9); with `--rule-v2` also clean v2 and its controls, compared on the same queries (run 14) |
| [`.github/workflows/search.yml`](.github/workflows/search.yml) | GitHub Action: runs the search benchmark on the committed library runs, without the model (about 15 minutes) |
| [`scripts/flare_ref.py`](scripts/flare_ref.py) | FLARE in Python (preprocessing, molecule features, ONNX scoring), checked against FLARE.Net's reference data; explained intensity (stage 2) |
| [`scripts/stage2_benchmark.py`](scripts/stage2_benchmark.py) | Run 10a: wrong structures and chimeric spectra built into MassSpecGym, test fold vs. training fold |
| [`scripts/stage2_library.py`](scripts/stage2_library.py) | Run 10b: stage 2 on MassBank and GNPS, against the spectra of other contributors, four fields with stage 1 |
| [`scripts/stage2_examples.py`](scripts/stage2_examples.py) | Run 10b: example figure (flagged spectrum against another contributor's spectrum of the same compound) |
| [`.github/workflows/stage2.yml`](.github/workflows/stage2.yml), [`stage2-library.yml`](.github/workflows/stage2-library.yml) | GitHub Actions for run 10a and 10b: download MassSpecGym and the FLARE INT8 model (7 MB), no DreaMS model needed (15 and 19 minutes) |
| [`results/`](results/) | One folder per run with summary, CSV files and figures; [`results/cleaning_rule/`](results/cleaning_rule/) for the cleaning rule |
| [`.github/workflows/onnx-dotnet.yml`](.github/workflows/onnx-dotnet.yml) | GitHub Action: ONNX export and verification, then .NET tests and a test run of the command-line tool |
| [`.github/workflows/dotnet.yml`](.github/workflows/dotnet.yml) | GitHub Action: .NET tests and the command-line tool against the released models (a few minutes, no export); runs on every branch that changes the .NET code |
| [`onnx/export_onnx.py`](onnx/export_onnx.py) | Exports DreaMS with the masked-peak head to ONNX, quantizes it, compares it with PyTorch and writes test vectors for .NET |
| [`onnx/results/`](onnx/results/) | Verification report ([`verification.md`](onnx/results/verification.md)) and .NET report ([`dotnet.md`](onnx/results/dotnet.md)) |
| [`dotnet/src/PeakPerplexity/`](dotnet/src/PeakPerplexity/) | **PeakPerplexity.Net**: .NET 11 library (MGF/MSP reader, preprocessing, ONNX Runtime scoring with DreaMS or UltraMS, UltraMS embeddings (`UltraMsEmbedder`), cleaning rule, library checks without the model in `Checks/`) |
| [`dotnet/src/PeakPerplexity.Cli/`](dotnet/src/PeakPerplexity.Cli/) | Command-line tool `peakperplexity` (`check`, `score`, `clean`); `check --report` writes the Markdown report for curators ([`CheckReport.cs`](dotnet/src/PeakPerplexity.Cli/CheckReport.cs)); packed as the .NET tool `PeakPerplexity.Tool` |
| [`dotnet/README.md`](dotnet/README.md) | Readme of the two NuGet packages: installation, commands, library example |
| [`dotnet/tests/`](dotnet/tests/) | xUnit tests against test vectors from Python |
| [`.github/workflows/release-onnx.yml`](.github/workflows/release-onnx.yml) | Publishes the models of an export run as a GitHub release (settings in [`.github/release-notes/release.env`](.github/release-notes/release.env)) |
| [`scripts/ultrams_ref.py`](scripts/ultrams_ref.py) | Run 11: UltraMS bits (leaves, windows, passes, chain rule), the same pipeline on PyTorch and on ONNX Runtime |
| [`onnx/export_ultrams.py`](onnx/export_ultrams.py) | Run 11: exports UltraMS with its masked-peak heads to ONNX (INT8, INT4), compares with PyTorch, writes test vectors for .NET; report in [`onnx/results_ultrams/`](onnx/results_ultrams/) |
| [`scripts/ultrams_jobs.py`](scripts/ultrams_jobs.py), [`score_ultrams.py`](scripts/score_ultrams.py), [`ultrams_compare.py`](scripts/ultrams_compare.py) | Run 11: rebuild the spectra of runs 4 and 5 plus negative-mode MassBank spectra, score them with the INT8 model, compare with DreaMS |
| [`onnx/export_ultrams_embed.py`](onnx/export_ultrams_embed.py) | Run 12: exports the UltraMS embedding models (MoNA, Search; Unsupervised for comparison) to ONNX (FP16, INT8, INT4), compares with PyTorch, checks their masked-peak heads; report in [`onnx/results_ultrams_embed/`](onnx/results_ultrams_embed/) |
| [`scripts/embed_library.py`](scripts/embed_library.py), [`embed_search.py`](scripts/embed_search.py) | Run 12: embed the library spectra of runs 7 and 8, library search as in run 9 with the embeddings |
| [`.github/workflows/ultrams-embed.yml`](.github/workflows/ultrams-embed.yml) | GitHub Action for run 12: export the three models, embed on 20 free runners, search, commit the results |
| [`.github/workflows/ultrams.yml`](.github/workflows/ultrams.yml) | GitHub Action for run 11: download UltraMS from Hugging Face, export and check, score on 20 free runners, commit the results |
| [`scripts/noise_features.py`](scripts/noise_features.py) | Run 13: numbers without a model (intensity above the spectrum's floor; mass defect, possible losses, neutral-loss and isotope links from m/z) against the DreaMS bits, on the replicate ground truth of runs 4 and 5 and the added peaks of run 4; writes the rule v2 candidate ([`rule_v2_candidate.json`](results/run13/rule_v2_candidate.json)) |
| [`.github/workflows/noise-features.yml`](.github/workflows/noise-features.yml) | GitHub Action for run 13: no model, no download, about 2 minutes; runs on every branch that changes the script and commits the results there |
| [`scripts/rule_v2.py`](scripts/rule_v2.py) | Rule v2 without a model: mass-defect band, features, p(noise) and decisions, one implementation for runs 13 and 14; writes and checks the .NET test vectors |
| [`.github/workflows/rule-v2.yml`](.github/workflows/rule-v2.yml) | GitHub Action for run 14: checks the .NET test vectors, then the library search of run 9 with clean v2 and its controls (about 10 minutes); runs on every branch that changes rule v2 or the search script |

### 9.2 ONNX models and .NET

DreaMS with its masked-peak head is exported to ONNX (input: up to 61 peaks incl. the precursor token, plus the positions of the masked peaks; output: log-probabilities over the 20,000 m/z bins for each masked peak; since models v2 several per row). To save space, **only variants with 8 bits or fewer per weight are kept**; the float32 model (464 MB) exists only temporarily for the comparison.

| Variant | Size | Time per spectrum (CPU) | Mean deviation from PyTorch (bits) | 99th percentile | Pearson r | Noise detection AUC |
|---|---|---|---|---|---|---|
| PyTorch (reference) | – | 3.26 s | 0 | 0 | 1 | 0.953 |
| **INT8** | 117 MB | 3.30 s | **0.04** | 0.18 | 0.9999 | 0.953 |
| FP8 (E4M3) | 117 MB | 3.37 s | 0.12 | 0.47 | 0.9995 | 0.954 |
| **INT4** | 73 MB | 2.78 s | 0.49 | 2.03 | 0.991 | 0.953 |
| *INT8 dynamic (discarded)* | 117 MB | 1.48 s | 4.28 | 12.49 | 0.558 | 0.613 |

*165 spectra (5 DreaMS examples, 80 MassBank spectra, the same 80 with added noise peaks), 5,496 peaks. Details: [`onnx/results/verification.md`](onnx/results/verification.md).*

- **Only the weights are quantized**, the computation stays in float32. Quantizing the activations too (dynamic INT8) would be twice as fast, but the scores fall apart (AUC 0.61).
- **Recommendation:** INT8 as the default (closest to PyTorch), INT4 when size matters: the noise detection is unchanged, single peaks deviate by half a bit on average. FP8 is as large as INT8 but less precise.
- **The .NET port computes the same numbers as Python:** windows, masks and precursor token are identical, the bits agree with Python ONNX Runtime to within 0.0001 bits (exactly on the same machine), and the cleaning rule agrees with Python to within 10⁻⁹ (rule v2: 10⁻¹⁵, decisions identical). 62 tests (19 of them for UltraMS, 4 for rule v2) run in every workflow run.
- **ONNX Runtime 1.31** (the same version as FLARE.Net) since 10 December 2026. Newer ONNX Runtime versions (checked: 1.31 and 1.32) fuse the INT8 weights with the following matrix multiplication and then also round the activations to 8 bits: up to 0.5 bits off. PeakPerplexity.Net turns this fusion off (`session.disable_quant_qdq = 1`), which keeps the bits within 0.00002 of the reference and is even slightly faster. Anyone loading the INT8 model with a recent ONNX Runtime elsewhere should do the same. The INT4 model is not affected.
- **Speed:** with one hidden peak per pass about 3.5 s per spectrum on a GitHub runner; with models v2 and `--passes 3` (default) about 5 to 8 times faster ([section 7.9](#79-run-6-eight-times-faster-9-december-2026)).

```bash
# bits per spectrum (and optionally per peak) as CSV; three passes per window (default, models v2)
peakperplexity score library.mgf --model peakperplexity-dreams-int8.onnx --out scores.csv --peaks peaks.csv

# one hidden peak per pass (the reference, slower; the only mode of models v1)
peakperplexity score library.mgf --model peakperplexity-dreams-int8.onnx --out scores.csv --passes 1

# remove peaks that are probably noise (p(noise) > 0.5) or more surprising than blind guessing (14.3 bits)
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf

# Orbitrap spectra, raw libraries with many very weak peaks (e.g. GNPS); list the strong peaks flagged for review
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-noise 0.7
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-noise 0.9 --review review.csv

# bits only (as before rule v1); strong peaks removed too (as in rule v1)
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-noise off
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --strong off

# rule v2 (runs 13 and 14): no model; same --max-noise and --strong; at most the 200 most intense peaks are kept
peakperplexity clean library.mgf --rule v2 --out cleaned.mgf
peakperplexity clean library.mgf --rule v2 --out cleaned.mgf --max-noise 0.9 --review review.csv
```

Peaks at or above 5 % relative intensity are never removed, only flagged (`--strong`, since v1.1). Which `--max-noise` suits which data is in [section 7.10](#710-run-5-does-the-cleaning-rule-hold-on-new-data-9-december-2026). The per-peak CSV of `score` also contains the noise probability and the decision (`noise`, `bits`, `review` or `keep`).

**Checks without the model (`check`).** The checks from runs 8 and 10 need neither the model nor a cheminformatics library:

```bash
# one row per spectrum with a finding (--all: every spectrum); no --model needed
peakperplexity check library.msp --out findings.csv
```

- **What it checks:**
  - whether the precursor m/z fits the stated compound and adduct (mass from the formula, otherwise from InChI or SMILES; the charge follows from the adduct; Cl/Br isotope peaks count as fitting);
  - whether the exact-mass field fits the formula;
  - whether strong peaks (≥ 5 %) lie more than 10 Da above the precursor;
  - how much of the intensity lies at masses that no fragment of the stated compound can have (since run 10). Every element shifts the mass away from a whole number by a fixed amount, its mass defect (H +0.0078, N +0.0031, O −0.0051, Cl −0.031 …). A fragment keeps some of the atoms, so its defect lies between the sum of all negative and the sum of all positive defects of the compound, plus the adduct ion (± 0.012 for one hydrogen and an isotope, 20 ppm for the measurement). A finding from 10 % of the intensity; only high-resolution, singly charged spectra with peak m/z to more than two decimals. Such peaks are noise, ions of another compound isolated together with the precursor, or m/z values that are off. MassBank: 1,084 of 71,057 spectra that can be judged (1.5 %; 873 of them from mFam); GNPS: 1,631 of 9,269 (17.6 %). Against spectra of other contributors (run 10b) it is very specific: it flags 0.1 % of the spectra that agree with them and 17.9 % of those that match none.
- **Per finding,** the CSV says what would fit instead (another adduct, the M+1 isotope, [M]+ for a permanent cation) and what the peaks show: an ion at the stated precursor, at the expected m/z, at both or at neither.
- **Same results as Python.** .NET reads formulas, InChI (charge, proton and isotope layers) and SMILES with its own small reader. On the spectra of runs 7 and 8 it agrees with the Python reference (RDKit) for 100 % of MassBank (63,117 spectra) and 99.9 % of GNPS (12,194; [details](results/review/dotnet_check.md)); the share at impossible masses agrees for 100 % and 99.93 %. The 12 GNPS differences are structures that RDKit cannot read or reads differently, e.g. an InChI of a cation without its charge layer.
- **Fast:** all 79,649 positive-mode MS2 spectra of MassBank in 3 to 4 seconds on a GitHub runner.
- **Tested** with vectors from Python ([`scripts/check_vectors.py`](scripts/check_vectors.py)) in every .NET workflow run, and on both whole libraries in [`review.yml`](.github/workflows/review.yml).

**Report for curators and review list.** `--report` adds a Markdown report that a curator can read without the CSV:

```bash
# report: summary, findings by source, examples per kind of finding
peakperplexity check library.msp --out findings.csv --report report.md

# with the model: also the strong peaks it flags (clean v1.1) and the review list
peakperplexity check library.msp --out findings.csv --report report.md --model peakperplexity-dreams-int8.onnx --max-noise 0.9
```

- **The report** has a summary table, a table by source (MassBank contributor, otherwise the submitter or PI of a record), up to 25 examples per kind of precursor finding, exact-mass findings by source, the spectra with strong peaks far above the precursor, and a short description of each check. Reports for the two whole libraries, written by [`review.yml`](.github/workflows/review.yml): [MassBank](results/review/check_massbank.md) (79,649 spectra checked; 358 precursor findings, 8,043 exact-mass findings, 600 spectra with strong peaks far above the precursor) and [GNPS](results/review/check_gnps.md) (13,681 checked; 1,202 precursor findings, 780 with strong peaks far above). Every finding means *look here*, not *wrong*; how many held up when checked by hand is in [section 7.7](#77-run-8-the-whole-massbank-library-and-a-review-list-9-december-2026).
- **With `--model`** the CSV gets three more columns: the number of strong peaks the model flags (`flagged_strong_peaks`), the number of agreeing signals and whether the spectrum is on the review list (at least one flagged peak and two signals, or ten or more flagged peaks, as in run 8). The model is optional; without it `check` stays a pure metadata and peak check.

**NuGet packages.** Library and tool are packed in every .NET workflow run: `PeakPerplexity.Net` (the library, about 50 KB) and `PeakPerplexity.Tool` (the command-line tool as a .NET tool, about 106 MB because it carries ONNX Runtime for Windows, Linux and macOS). The workflow installs the packed tool and runs `check` with it as a test. The packages are kept as a workflow artifact for 30 days and are **not yet published** on nuget.org; the models are never part of a package. Once published:

```bash
dotnet tool install -g PeakPerplexity.Tool
peakperplexity check library.msp --out findings.csv --report report.md
```

**UltraMS (run 11).** Exported the same way from the Hugging Face checkpoint `dsadd4/UltraMS-Unsupervised`, with FP16 instead of a float32 file as the precise variant (inputs: peaks, attention mask, precursor m/z, positions and leaves of the hidden peaks; outputs: log-probabilities of the three levels). In INT8 and INT4 the m/z codebooks stay float32.

| Variant | Size | Mean deviation from PyTorch (bits) | 99th percentile | Pearson r | Noise detection AUC |
|---|---|---|---|---|---|
| PyTorch (reference) | – | 0 | 0 | 1 | 0.944 |
| FP16 | 412 MB | 0.001 | 0.003 | 1.0000 | 0.944 |
| **INT8** | 210 MB | **0.04** | 0.21 | 0.9998 | 0.945 |
| **INT4** | 137 MB | 0.26 | 1.23 | 0.994 | 0.945 |

*125 spectra (5 DreaMS examples, 30 positive and 30 negative MassBank spectra, the same 60 with added noise peaks), 7 passes per window. Details: [`onnx/results_ultrams/verification.md`](onnx/results_ultrams/verification.md).*

`--model` accepts either model; PeakPerplexity.Net recognizes it by its inputs. With UltraMS, `score` also takes negative-mode spectra and m/z up to 2,000 and uses 7 passes per window. `clean` and `check --model` still need DreaMS, because the cleaning rule is fitted on DreaMS bits. .NET and Python agree to 0.00002 bits.

```bash
peakperplexity score negative_mode.msp --model peakperplexity-ultrams-int8.onnx --out scores.csv --peaks peaks.csv
```

**UltraMS embedding models (run 12).** MoNA contrastive and Search as `peakperplexity-ultrams-{mona|search}-{fp16|int8|int4}.onnx` (inputs: peaks, attention mask, precursor m/z; output: `embedding`). In .NET:

```csharp
using var search = new UltraMsEmbedder("peakperplexity-ultrams-search-int8.onnx");
float[]? a = search.Embed(spectrumA), b = search.Embed(spectrumB);   // unit length
double similarity = UltraMsEmbedder.Cosine(a!, b!);
```

So far a workflow artifact of [`ultrams-embed`](.github/workflows/ultrams-embed.yml) (kept 14 days), not a release; derived from the UltraMS weights (Apache 2.0).

**Getting the UltraMS models:** FP16, INT8 and INT4 from the release [`ultrams-onnx-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1), with SHA-256 checksums, a description of inputs and outputs, and the Apache 2.0 license text. **Recommendation:** INT8 as the default, FP16 when the bits should match PyTorch as closely as possible (0.001 bits), INT4 when size matters. To build them yourself: the [`ultrams`](.github/workflows/ultrams.yml) workflow, or locally `python onnx/export_ultrams.py --ckpt model.pt --massbank <msp> --examples <mgf>`. They are derived from the UltraMS weights (Li et al., Apache 2.0) and distributed under the same license.

**Getting the models:** INT8 and INT4 can be downloaded from the release [`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2), with SHA-256 checksums and a description of inputs and outputs (several hidden peaks per pass, run 6). The older release [`onnx-models-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v1) hides one peak per pass and still works with `--passes 1`. FP8 is not published (as large as INT8, less precise). To build them yourself: the `onnx-dotnet` workflow, or locally `python onnx/export_onnx.py --ckpt ssl_model.ckpt --massbank <msp> --examples <mgf>`. The models are derived from the DreaMS weights (Bushuiev et al., CC BY 4.0) and are distributed under the same license.

### 9.3 Roadmap

1. ✅ Load `ssl_model.ckpt` with its head and check the stored training settings (run 1).
2. ✅ Bits per peak for MassBank spectra, benchmark with built-in errors, baselines (run 1).
3. ✅ Run 2: tolerant scoring, low-mass peaks separate, windows for spectra with more than 60 peaks, weak-noise test, 500 spectra, breakdown by instrument.
4. ✅ Run 3: real ground truth from replicate spectra, calibration per instrument class, top-3 score, GNPS as a second data set.
5. ✅ Run 4: stricter replicate groups, exact bits at the peak level, GNPS at the peak level and a curated subset, peak cap and balanced runners.
6. ✅ **.NET:** DreaMS with head as ONNX (INT8, FP8, INT4, verified against PyTorch, following [FLARE.onnx](https://github.com/Agredo/FLARE.onnx)) and **PeakPerplexity.Net** with the command-line tool (`score`, `clean`).
7. ✅ ONNX models published: release [`onnx-models-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v1) (INT8, INT4), since run 6 [`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2).
8. ✅ Cleaning rule v1 from intensity + bits, fitted on the replicate data of run 4, used by `clean` in .NET.
9. ✅ Run 5: cleaning rule checked on 243 new MassBank groups and 31 GNPS groups; the ranking holds, no rule per instrument needed; `clean` v1.1 only flags strong peaks; recommended thresholds per kind of data.
10. ✅ Run 6: several hidden peaks per pass, about 8 times faster at the same quality; ONNX models v2 and `--passes` in .NET.
11. ✅ Score whole libraries: GNPS core library (run 7), MassBank (run 8); review list for curators, checked with two tests that do not use the model. Checked by hand: the metadata findings and the spectra with two agreeing signals hold up. Next: report them to the maintainers of both libraries (drafts exist, not sent).
12. ✅ The checks without the model in .NET: `peakperplexity check`, same results as Python.
13. ✅ Run 9: does a cleaned library find more compounds correctly? With cosine and entropy similarity no, with and without a precursor filter. With binary similarity and raw GNPS spectra involved, cleaning helps (open search up to +4.4 points), but removing the weakest peaks helps as much: the model adds nothing over intensity. Not yet tested: analog search, molecular networking.
14. Larger ground truth for raw spectra, especially Orbitrap (other libraries with technical replicates).
15. ◐ NuGet packages `PeakPerplexity.Net` and `PeakPerplexity.Tool` (0.3.0): built and tested in every .NET workflow run, not yet published. Still open: peak maps with [MolDraw.Net](https://github.com/Agredo/MolDraw.Net).
16. Novelty vs. error: rare compound classes.
17. ✅ Run 10: FLARE as stage 2 and the combination with stage 1, on MassSpecGym (unseen molecules) and on MassBank and GNPS against the spectra of other contributors. Grossly wrong structures are found, similar ones and chimeric spectra hardly; against spectra of other contributors at a similar energy FLARE enriches mismatching spectra 4-fold, and stage 1 adds nothing to it. New check without a model: intensity at impossible masses (in `check`). Still open: stage 2 and explained intensity in .NET (compact candidate file per formula).
18. ✅ Run 11: UltraMS as a second stage-1 model, as ONNX (INT8, INT4) and in .NET. It predicts peaks far better but finds noise no better than DreaMS; new is negative mode. Models published as the release [`ultrams-onnx-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1) (FP16, INT8, INT4). Still open: a cleaning rule on UltraMS bits.
19. ✅ Run 12: the UltraMS embedding models (MoNA, Search) as ONNX and in .NET. Search is much better than cosine in open search, MoNA between libraries with a precursor filter; both may have seen the test spectra. Still open: a test on spectra they have not seen, and with it a check "does this spectrum resemble the other spectra of its compound?".
20. Only if all this holds up: autoregressive head or hybrid training (stage 3).
21. ✅ Run 13: numbers without a model (intensity above the spectrum's floor, chemistry from m/z) against the DreaMS bits. On real noise a logistic rule on them (rule v2 candidate) beats intensity + bits (AUC 0.87 / 0.88 vs. 0.83 / 0.83 on unseen MassBank and GNPS groups); the bits add at most 0.006. First signal for chimeric spectra (random second compound).
22. ◐ Rule v2 in .NET and in library search ([run 14](#71-run-14-rule-v2-in-net-and-in-library-search-21-december-2026-latest)): ✅ `clean --rule v2` without a model, identical to Python; ✅ in library search never worse than raw spectra and better than v1. Still open: negative mode, Spectral Denoising as a baseline.
23. Ground truth from raw data: dilution series, co-elution, precursor purity, absolute intensities and noise levels (together with item 14; [section 6](#beyond-surprise-three-ideas-after-run-13-not-yet-tested)).
24. A discriminator instead of a predictor (ELECTRA for spectra), with DreaMS or UltraMS as the generator and the real error types of runs 8 and 10 as negatives.
25. Likelihood ratio: bits minus a simple background model, for novelty vs. error (together with item 16); four fields per peak for chimeric spectra.

---

## Glossary

| Term | Meaning |
|---|---|
| **m/z** | Mass-to-charge ratio of an ion, the "position" of a peak |
| **Peak** | A signal in the spectrum: m/z and intensity |
| **MS/MS** | Tandem mass spectrometry: select an ion, break it, measure the fragments |
| **Precursor** | The selected ion before it is broken |
| **Base peak** | The most intense peak of a spectrum (relative intensity 1.0) |
| **Mass defect** | Difference between the exact and the nearest whole mass (e.g. H +0.0078, O −0.0051); it depends on the elements, so it tells which formulas a mass can have |
| **Neutral loss** | Mass difference between two peaks, corresponds to a split-off uncharged piece |
| **Chimeric spectrum** | Mixture of the fragments of two molecules |
| **Spectral library** | Collection of reference spectra with known structures |
| **Token** | A building block a model processes (word, part of a word, here: a peak) |
| **Transformer / attention** | Model architecture in which every element looks at all others, weighted |
| **Self-supervised learning** | Training without labels; the task is hidden in the data itself |
| **Masked model** | Learns to fill in hidden building blocks from the rest (fill in the blank) |
| **Autoregressive model** | Learns to predict the next building block from the previous ones |
| **Embedding** | A vector of numbers summarizing the content (here: a spectrum) |
| **Surprisal** | Surprise in bits: $-\log_2 p$ |
| **Log-likelihood** | Sum of the log probabilities of all building blocks |
| **Pseudo-log-likelihood** | Substitute for it in masked models: hide each building block once and add up |
| **Perplexity** | $2^{\text{bits per building block}}$, "among how many options did it have to guess?" |
| **Arithmetic coding** | Compression method that packs almost optimally using a model's probabilities |
| **Focal loss** | Modified cross-entropy that down-weights easy cases in training; distorts the output probabilities |
| **Calibration** | Adjusting a model's probabilities so they match how often it is actually right |
| **Temperature scaling** | Simplest calibration: divide all logits by one learned number $T$ |
| **Discriminator** | A model that decides whether an input (here: a peak) is original or was replaced, instead of predicting it |
| **Likelihood ratio** | Probability under one model divided by that under another; cancels out what both find unusual |
| **ROC-AUC** | Probability that a randomly chosen bad example gets a higher score than a randomly chosen good one; 1.0 = perfect, 0.5 = chance |

---

## Sources

**Compression and scoring with language models**
- [Language Modeling Is Compression](https://arxiv.org/abs/2309.10668) (Delétang et al.)
- [Masked Language Model Scoring](https://aclanthology.org/2020.acl-main.240.pdf) (Salazar et al., ACL 2020)
- [Event Tokenization and Masked-Token Prediction for Anomaly Detection at the Large Hadron Collider](https://arxiv.org/abs/2509.26218)

**Mass spectrometry and machine learning**
- [Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS](https://doi.org/10.1038/s41587-025-02663-3) (Nature Biotechnology), [code](https://github.com/pluskal-lab/DreaMS), [documentation](https://dreams-docs.readthedocs.io/)
- [dIon: Fragmentation-Based Invariance for Self-Supervised Learning of Tandem Mass Spectra](https://arxiv.org/abs/2610.06282)
- [Learning Concave Conditional Likelihood Models for Improved Analysis of Tandem Mass Spectra](https://arxiv.org/abs/1909.02136)
- [Spectral entropy outperforms MS/MS dot product similarity for small-molecule compound identification](https://www.nature.com/articles/s41592-021-01331-z) (Nature Methods)

**Cleaning spectral libraries**
- [Reproducible MS/MS library cleaning pipeline in matchms](https://jcheminf.biomedcentral.com/articles/10.1186/s13321-024-00878-1)
- [Comprehensive Curation and Harmonization of Small-Molecule MS/MS Libraries in Spectraverse](https://pubs.acs.org/ancham/article/98/5/3934/5076608/Comprehensive-Curation-and-Harmonization-of-Small)
- [STRIKER: a spectral metadata repairing tool](https://link.springer.com/article/10.1186/s13321-026-01150-4)

**Data**
- [MassBank-data releases](https://github.com/MassBank/MassBank-data/releases) (spectra used in the runs)
- [MassSpecGym: A benchmark for the discovery and identification of molecules](https://arxiv.org/abs/2410.23326) (Bushuiev et al., NeurIPS 2024), [data](https://huggingface.co/datasets/roman-bushuiev/MassSpecGym) (run 10)

**Stage 2**
- [FLARE: Fine-grained Learning for Alignment of spectra-molecule REpresentation Enhances Metabolite Annotation](https://www.biorxiv.org/content/10.64898/2026.01.27.702086v1) (bioRxiv 2026), [demo](https://huggingface.co/spaces/HassounLab/FLARE); .NET port [FLARE.Net](https://github.com/Agredo/FLARE.Net), ONNX models [FLARE.onnx](https://github.com/Agredo/FLARE.onnx)

**Second stage-1 model (run 11)**
- [Deciphering Molecular Language for Spectral Interpretation with a Foundation Model Pretrained on Repository-Wide Metabolomics Data](https://www.biorxiv.org/content/10.64898/2026.11.14.766667v1) (UltraMS, bioRxiv 2026), [code](https://github.com/Dsadd4/UltraMS), [model](https://huggingface.co/dsadd4/UltraMS-Unsupervised)

**Training and calibration**
- [Focal Loss for Dense Object Detection](https://arxiv.org/abs/1708.02002) (Lin et al., 2017)
- [On Calibration of Modern Neural Networks](https://arxiv.org/abs/1706.04599) (Guo et al., 2017): temperature scaling

**Hybrid training objectives (language models)**
- XLNet (Yang et al., 2019), GLM (Du et al., 2022), UL2 (Tay et al., 2022)

**Run 13 and the ideas in section 6**
- [Denoising Search doubles the number of metabolite and exposome annotations in human plasma using an Orbitrap Astral mass spectrometer](https://doi.org/10.1038/s41592-025-02646-x) (Kong et al., *Nature Methods* 2025): Spectral Denoising
- [Recognizing Contamination Fragment Ions in Liquid Chromatography–Tandem Mass Spectrometry Data](https://pubs.acs.org/doi/10.1021/jasms.0c00478) (Xing et al., *JASMS* 2021): MS2Purifier
- [De Novo Cleaning of Chimeric MS/MS Spectra for LC-MS/MS-Based Metabolomics](https://doi.org/10.1021/acs.analchem.3c00736) (Zhao et al., *Analytical Chemistry* 2023): DNMS2Purifier
- [msPurity: Automated Evaluation of Precursor Ion Purity for Mass Spectrometry-Based Fragmentation in Metabolomics](https://doi.org/10.1021/acs.analchem.6b04358) (Lawson et al., *Analytical Chemistry* 2017)
- [ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators](https://arxiv.org/abs/2003.10555) (Clark et al., ICLR 2020)
- [Pre-trained Maldi Transformers improve MALDI-TOF MS-based prediction](https://doi.org/10.1016/j.compbiomed.2025.109695) (De Waele et al., *Computers in Biology and Medicine* 2025)
- [Input complexity and out-of-distribution detection with likelihood-based generative models](https://arxiv.org/abs/1909.11480) (Serrà et al., ICLR 2020)

## License

- **Code** (Python scripts, workflows, the .NET library and the command-line tool): [MIT](LICENSE).
- **ONNX models:** derived from the DreaMS weights (Bushuiev et al.) and distributed, like them, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). They are not covered by the MIT license and are not part of the NuGet packages. The UltraMS models ([release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1), run 11) are derived from the UltraMS weights (Li et al.) and distributed, like them, under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
- **Spectra and metadata** in `results/` and in the figures come from MassBank and GNPS and remain under the licenses of those libraries.

# PeakPerplexity

**Wie überrascht ist ein KI-Modell von einem Massenspektrum?**

PeakPerplexity misst, wie *plausibel* ein Tandem-Massenspektrum (MS/MS) für ein Modell ist, das Millionen echter Spektren gesehen hat. Ziel ist es, Spektralbibliotheken automatisch auf verrauschte, kaputte oder falsch zugeordnete Einträge zu prüfen.

> **Status:** Konzept / Ideenphase, noch kein Code. Dieses Dokument hält die Idee, ihren technischen Hintergrund und den geplanten Weg fest.

### Wie dieses Dokument aufgebaut ist

Der Text beginnt ganz einfach und wird Schritt für Schritt technischer. Man kann jederzeit aufhören zu lesen und hat trotzdem verstanden, worum es geht.

| Teil | Für wen | Inhalt |
|---|---|---|
| [1. Die Idee in einfachen Worten](#1-die-idee-in-einfachen-worten) | alle | Worum es geht, ganz ohne Fachbegriffe |
| [2. Die Grundlagen beider Welten](#2-die-grundlagen-beider-welten) | Einsteiger aus Chemie *oder* Informatik | Massenspektrometrie und Sprachmodelle in je fünf Minuten |
| [3. Vorhersage ist Kompression](#3-vorhersage-ist-kompression) | Interessierte | Wahrscheinlichkeit, Bits, arithmetische Kodierung |
| [4. Zwei Arten, ein Modell zu trainieren](#4-zwei-arten-ein-modell-zu-trainieren) | Interessierte | Maskiert, autoregressiv und beides zusammen |
| [5. Das Ausgangsmodell: DreaMS](#5-das-ausgangsmodell-dreams) | Fachleute | Daten, Architektur, Trainingsziele |
| [6. Der Ansatz von PeakPerplexity](#6-der-ansatz-von-peakperplexity) | Fachleute | Die drei Stufen mit Formeln |
| [7. Offene Fragen, Risiken, Validierung](#7-offene-fragen-risiken-und-validierung) | Fachleute | Was schiefgehen kann und wie wir es prüfen |
| [8. Umsetzung und nächste Schritte](#8-umsetzung-und-nächste-schritte) | Entwickler | Python, ONNX, .NET |
| [Glossar](#glossar) · [Quellen](#quellen) | alle | Begriffe und Literatur |

---

## 1. Die Idee in einfachen Worten

Stell dir vor, du hast dein Leben lang deutsche Texte gelesen. Dann liest du den Satz:

> *„Der Hund bellt laut im Kühlschrank.“*

Grammatisch ist alles richtig, trotzdem stutzt du. Das letzte Wort hast du nicht erwartet, es **überrascht** dich. Genau diese Überraschung kann man messen.

Ein Computermodell, das sehr viele Texte gelesen hat, kann für jedes Wort sagen, wie wahrscheinlich es an dieser Stelle ist. Unwahrscheinliche Wörter sind überraschend, und ein Text voller Überraschungen ist verdächtig: vielleicht ein Tippfehler, vielleicht Unsinn.

**PeakPerplexity überträgt diese Idee auf Messdaten aus der Chemie.** Ein Massenspektrum ist eine Art „Fingerabdruck“ eines Moleküls. Ein Modell, das Millionen solcher Fingerabdrücke gesehen hat, weiß, wie echte Spektren aussehen. Zeigt man ihm ein Spektrum mit Störsignalen oder ein Spektrum, das zu einem falschen Molekül gespeichert wurde, ist es überrascht.

**Wozu?** Chemiker identifizieren unbekannte Stoffe, indem sie ihr gemessenes Spektrum mit großen Nachschlagewerken vergleichen, den *Spektralbibliotheken*. Stehen dort fehlerhafte Einträge, führen sie zu falschen Ergebnissen. PeakPerplexity soll solche Einträge automatisch aufspüren.

**Woher kommt die Idee?** Aus der Datenkompression. Die besten modernen Packprogramme arbeiten genau so: Sie lassen ein Modell vorhersagen, was als Nächstes kommt, und speichern nur die Überraschung. Je weniger überraschend etwas ist, desto kleiner wird die Datei. Wie gut sich etwas packen lässt, ist also ein Maß dafür, wie *normal* es ist.

---

## 2. Die Grundlagen beider Welten

Dieses Projekt sitzt zwischen zwei Fachgebieten. Hier je eine kurze Einführung für alle, die aus der jeweils anderen Richtung kommen.

### 2.1 Massenspektrometrie in fünf Minuten (für Nicht-Chemiker)

1. **Wiegen von Molekülen.** Ein Massenspektrometer macht Moleküle elektrisch geladen (*Ionen*) und misst ihre Masse, genauer das Verhältnis von Masse zu Ladung, kurz **m/z**.
2. **Zerbrechen und nochmal wiegen.** Bei der *Tandem-Massenspektrometrie (MS/MS)* wird ein bestimmtes Ion ausgewählt (das **Präkursor-Ion**), durch Stöße mit Gas in Bruchstücke zerlegt, und dann werden die Bruchstücke gewogen.
3. **Das Spektrum.** Das Ergebnis ist eine Liste von **Peaks**: Jeder Peak ist ein Paar aus *m/z* (wie schwer ist das Bruchstück?) und *Intensität* (wie häufig kam es vor?). Weil ein Molekül nach den Regeln der Chemie bricht, ist dieses Muster typisch für seine Struktur, ein chemischer Fingerabdruck.
4. **Spektralbibliotheken.** Sammlungen von Referenzspektren mit bekannter Struktur, etwa *GNPS* oder *MassBank*. Eine Messung wird identifiziert, indem man das ähnlichste Referenzspektrum sucht.
5. **Was schiefgehen kann:**
   - **Rauschen:** Störpeaks, die nicht vom Molekül stammen.
   - **Chimäre Spektren:** Zwei verschiedene Moleküle wurden gleichzeitig ausgewählt und zerlegt, ihre Bruchstücke sind vermischt.
   - **Falsche Annotation:** Das Spektrum ist sauber, aber unter der falschen Struktur gespeichert.
   - **Falsche Metadaten:** z. B. eine falsche Präkursormasse oder kaputte Exporte.

### 2.2 Sprachmodelle in fünf Minuten (für Nicht-Informatiker)

1. **Was ein Sprachmodell tut.** Es lernt für Textbausteine, sogenannte **Tokens** (Wörter oder Wortteile), wie wahrscheinlich sie in einem bestimmten Zusammenhang sind.
2. **Lernen ohne Lehrer.** Niemand muss die Daten vorher beschriften: Die Aufgabe steckt im Text selbst. Man versteckt einen Teil und lässt das Modell raten. Das heißt **selbstüberwachtes Lernen** und funktioniert deshalb mit riesigen Datenmengen.
3. **Zwei Arten zu raten:**
   - **Lückentext** (*maskiertes* Modell, bekanntestes Beispiel: BERT): Einzelne Tokens werden verdeckt, das Modell ergänzt sie mithilfe des Textes links *und* rechts davon.
   - **Weiterschreiben** (*autoregressives* Modell, bekanntestes Beispiel: GPT): Das Modell sagt immer das nächste Token voraus und sieht nur, was davor stand.
4. **Der Transformer.** Die heute übliche Bauart solcher Modelle. Ihr Kern, die *Attention*, lässt jedes Element einer Eingabe auf alle anderen schauen und gewichten, welche gerade wichtig sind.
5. **Die Brücke zur Chemie.** Ein Spektrum ist auch nur eine Folge von Bausteinen, nämlich von Peaks. Man kann also dieselben Verfahren nutzen und ein Modell auf Hunderten Millionen *unbeschrifteter* Spektren trainieren.

### 2.3 Wahrscheinlichkeit, Überraschung, Bits

Die Überraschung über ein Ereignis mit Wahrscheinlichkeit $p$ misst man in **Bits**:

$$\text{Surprisal}(x) = -\log_2 p(x)$$

| Ereignis | Wahrscheinlichkeit | Überraschung |
|---|---|---|
| Münzwurf zeigt Kopf | 1/2 | 1 Bit |
| Würfel zeigt eine Sechs | 1/6 | ≈ 2,6 Bit |
| Eine bestimmte von 1.024 Möglichkeiten | 1/1024 | 10 Bit |

Für eine ganze Folge (einen Satz oder ein Spektrum) addiert man die Überraschungen aller Bausteine. Diese Summe heißt **negative Log-Likelihood**. Teilt man durch die Zahl der Bausteine, erhält man **Bits pro Token**, hier **Bits pro Peak**.

Die **Perplexität** ist daraus abgeleitet:

$$\text{Perplexität} = 2^{\text{Bits pro Peak}}$$

Anschaulich: *Zwischen wie vielen gleich wahrscheinlichen Möglichkeiten musste das Modell im Schnitt raten?* Eine Perplexität von 8 heißt: Das Modell war so unsicher, als hätte es zwischen 8 Möglichkeiten würfeln müssen. Daher der Name des Projekts.

---

## 3. Vorhersage ist Kompression

### 3.1 Der Grundgedanke

Claude Shannon hat gezeigt: Ein Ereignis mit Wahrscheinlichkeit $p$ lässt sich im besten Fall mit $-\log_2 p$ Bits speichern. Häufiges kurz, Seltenes lang (wie beim Morsealphabet, wo das häufige „E“ nur ein Punkt ist). Wer also gut *vorhersagt*, kann gut *komprimieren*, und umgekehrt.

### 3.2 Arithmetische Kodierung

Das Verfahren, das diesen Grenzwert praktisch erreicht, heißt **arithmetische Kodierung**:

1. Man startet mit dem Zahlenintervall $[0, 1)$.
2. Für jedes Token teilt man das aktuelle Intervall in Stücke, deren Breite den vorhergesagten Wahrscheinlichkeiten entspricht, und wählt das Stück des tatsächlichen Tokens.
3. Am Ende bleibt ein winziges Intervall übrig. Seine Breite ist das Produkt aller Wahrscheinlichkeiten. Um eine Zahl darin eindeutig zu beschreiben, braucht man etwa $-\log_2(\text{Breite})$ Bits, also genau die Summe der Überraschungen (plus höchstens zwei Bits).

Koppelt man einen arithmetischen Kodierer an ein gutes Vorhersagemodell, entsteht ein Kompressor. Die Bedingung: Beim Entpacken muss **exakt dasselbe Modell** exakt dieselben Wahrscheinlichkeiten berechnen, sonst bricht alles zusammen.

### 3.3 Sprachmodelle als Packprogramme

- Beim **Hutter Prize** geht es darum, 1 GB Wikipedia-Text (*enwik9*) so klein wie möglich zu bekommen. Die Spitzenreiter sind inzwischen Kompressoren mit neuronalen Vorhersagemodellen.
- Das DeepMind-Paper ***Language Modeling Is Compression*** zeigt, dass große Sprachmodelle in Verbindung mit arithmetischer Kodierung sogar Bilder und Audio besser packen als spezialisierte Formate.

### 3.4 Was das für uns heißt

Für PeakPerplexity brauchen wir **den Kodierer gar nicht**. Uns interessiert nur die Zahl, die er minimiert: *Wie viele Bits bräuchte man, um dieses Spektrum mit diesem Modell zu speichern?* Viele Bits heißt unerwartet, und unerwartet heißt verdächtig.

---

## 4. Zwei Arten, ein Modell zu trainieren

Ein Spektrum $S$ bestehe aus $n$ Peaks $x_1, \dots, x_n$. Die beiden Trainingsarten aus 2.2 liefern unterschiedliche Arten von Wahrscheinlichkeiten.

### 4.1 Maskiertes Modellieren (Lückentext, BERT-Stil)

- **Training:** Ein Teil der Tokens wird verdeckt (bei BERT 15 %, bei DreaMS 30 % der Peaks). Das Modell lernt, sie aus dem Rest zu rekonstruieren.
- **Stärke:** Es sieht den Kontext in beide Richtungen und lernt dadurch sehr gute **Repräsentationen** (*Embeddings*), z. B. für die Suche nach ähnlichen Spektren.
- **Schwäche:** Es liefert nur bedingte Wahrscheinlichkeiten der Form $p(x_i \mid \text{Rest})$, aber **keine echte Wahrscheinlichkeit für das ganze Spektrum**.

**Ausweg: die Pseudo-Log-Likelihood (PLL).** Man verdeckt jeden Peak einmal einzeln und summiert, wie überrascht das Modell jeweils ist:

$$\mathrm{PLL}(S) = \sum_{i=1}^{n} \log p_\theta\left(x_i \mid S_{\setminus i}\right)$$

- Das ist keine normierte Wahrscheinlichkeit, hat sich aber als Bewertungsmaß bewährt: in der Sprachverarbeitung (*Masked Language Model Scoring*, Salazar et al. 2020), bei Protein-Sprachmodellen zur Bewertung von Mutationen, und in der Teilchenphysik am LHC, wo schlecht rekonstruierbare Ereignisse als Anomalien gelten.
- **Kosten:** ein Modelldurchlauf pro Peak statt einem pro Spektrum.

### 4.2 Autoregressives Modellieren (Weiterschreiben, GPT-Stil)

- **Training:** Das Modell sagt jeweils das nächste Token aus allen vorherigen voraus.
- **Stärke:** Nach der Kettenregel ergibt das Produkt dieser Vorhersagen die **exakte Wahrscheinlichkeit** der ganzen Folge:

$$\log p_\theta(S) = \sum_{i=1}^{n} \log p_\theta\left(x_i \mid x_1, \dots, x_{i-1}\right)$$

  Das lässt sich in einem einzigen Durchlauf berechnen und direkt an einen arithmetischen Kodierer übergeben.
- **Schwäche:** Es braucht eine **Reihenfolge**. Text hat eine natürliche, ein Spektrum nicht: Peaks sind eine ungeordnete Menge.

### 4.3 Beides verbinden

Bei Sprachmodellen gibt es erprobte Mischformen:

| Verfahren | Idee |
|---|---|
| **XLNet** | Autoregressiv, aber über *zufällige Reihenfolgen* der Tokens. Liefert echte Likelihoods und trotzdem Kontext von beiden Seiten. |
| **GLM** | *Autoregressive blank infilling*: Lücken werden maskiert und dann Token für Token autoregressiv aufgefüllt. |
| **UL2** | *Mixture of Denoisers*: mischt verschiedene Lückentext-Aufgaben und Weiterschreiben in einem Training. |

**Für Spektren besonders interessant ist XLNet:** Wenn ein Modell lernt, Peaks in *beliebiger* Reihenfolge vorherzusagen, ist das Problem der fehlenden natürlichen Reihenfolge elegant gelöst. Eine solche Kombination für Massenspektren haben wir in einer ersten Suche nicht gefunden.

---

## 5. Das Ausgangsmodell: DreaMS

**DreaMS** (*Deep Representations Empowering the Annotation of Mass Spectra*, Bushuiev et al., Pluskal-Labor, *Nature Biotechnology* 2025) ist ein Transformer, der selbstüberwacht auf MS/MS-Spektren vortrainiert wurde. Es ist der naheliegende Startpunkt, weil es bereits genau das maskierte Peak-Modell ist, das wir für die Pseudo-Log-Likelihood brauchen.

### 5.1 Trainingsdaten: GeMS

- Gewonnen aus dem GNPS-Teil des Datenrepositoriums **MassIVE**: 249.422 Dateien mit 814 Mio. MS/MS-Spektren, nach Entfernen leerer oder defekter Spektren 714 Mio.
- Gefiltert in drei Qualitätsstufen: **GeMS-A** (42 Mio.), **GeMS-B** (100 Mio.), **GeMS-C** (201 Mio.).
- Filter u. a.: nur **positiver Ionisierungsmodus**, nur **einfach geladene** Präkursoren, Präkursor- und maximales m/z **≤ 1.000 Da**, Spektren im **Centroid**-Format.
- Doppelte und sehr ähnliche Spektren wurden per *Locality-Sensitive Hashing* ausgedünnt. Vortrainiert wurde auf **GeMS-A10**.

### 5.2 Architektur

- **Transformer-Encoder** mit 7 Schichten, 8 Attention-Köpfen, 1.024-dimensionalem Hidden State, rund **116 Mio. Parameter**.
- **Peaks als Menge:** keine Positionskodierung, die Reihenfolge der Peaks spielt keine Rolle.
- **Kodierung eines Peaks:**
  - m/z über **Fourier-Features** (Sinus und Kosinus bei festen Frequenzen): niedrige Frequenzen erfassen die ganzzahlige Masse, hohe den Nachkommaanteil.
  - Intensität und rohes m/z über einen eigenen, flachen Zweig. Beide Teile werden aneinandergehängt.
  - Die Attention bekommt zusätzlich die **Fourier-Differenzen aller Peak-Paare**. So kann das Modell **Neutralverluste** (Massendifferenzen zwischen Bruchstücken) direkt erkennen.
- **Präkursor-Token:** Die Präkursormasse wird als zusätzlicher Peak (künstliche Intensität 1,1) vorangestellt, nie maskiert, und sammelt als „Hauptknoten“ die Information des ganzen Spektrums. Sein Ausgabevektor ist das **DreaMS-Embedding** (1.024 Dimensionen).
- **Maximale Peakzahl:** 60 im Vortraining, 100 beim Feintuning. Bei mehr Peaks werden die intensivsten behalten.

### 5.3 Trainingsziele

1. **Maskierte Peak-Vorhersage** (Gewicht 0,8):
   - 30 % der Peaks werden maskiert, **ausgewählt proportional zur Intensität**.
   - Beim maskierten Peak wird nur das m/z verdeckt (ersetzt durch −1), **die Intensität bleibt sichtbar**.
   - Das Modell sagt eine **Wahrscheinlichkeitsverteilung über 20.000 m/z-Fächer** (*Bins*) von 0 bis 1.000 Da voraus, jedes also 0,05 Da breit. Es ist eine Klassifikation mit Softmax, keine Regression.
   - **Verlustfunktion:** laut Trainingsskript (`dreams/training/pre_train.sh`) **Focal Loss mit γ = 5**, nicht die reine Kreuzentropie. Focal Loss multipliziert die Kreuzentropie mit $(1 - p_t)^{\gamma}$, wobei $p_t$ die Wahrscheinlichkeit des richtigen Fachs ist. Leicht vorhersagbare Peaks zählen dadurch im Training kaum noch, schwierige fast voll. Das hat Folgen für unsere Bits (siehe 5.5).
2. **Retentionsreihenfolge** (Gewicht 0,2): Zwei Spektren aus derselben LC-MS/MS-Messung. Das Modell sagt voraus, welches Molekül zuerst aus der Chromatographiesäule kam.

### 5.4 Verfügbarkeit: Welche Datei wir brauchen

- **Code:** [github.com/pluskal-lab/DreaMS](https://github.com/pluskal-lab/DreaMS), MIT-Lizenz.
- **Gewichte:** auf [Zenodo](https://zenodo.org/records/10997887) (Lizenz CC BY 4.0) und [Hugging Face](https://huggingface.co/roman-bushuiev/DreaMS) (`roman-bushuiev/DreaMS`):

| Datei | Größe | Inhalt |
|---|---|---|
| **`ssl_model.ckpt`** | ≈ 1,4 GB | Pretraining-Checkpoint **mit** dem Vorhersagekopf für maskierte Peaks (`ff_out`). **Die Datei, die PeakPerplexity braucht.** |
| `embedding_model.ckpt` | ≈ 1,2 GB | Kontrastiv nachtrainiertes Einbettungsmodell, ohne Peak-Kopf |
| `embedding_model_massspecgym.ckpt` | ≈ 1,2 GB | Variante des Einbettungsmodells (laut Name für MassSpecGym) |
| `DreaMS_embedding_model_torchscript.pt` | 468 MB | Einbettungsmodell als TorchScript, ohne Peak-Kopf |

- **Größe:** 468 MB entsprechen ziemlich genau 116 Mio. Parametern × 4 Byte (float32). Die `.ckpt`-Dateien sind etwa dreimal so groß, vermutlich weil sie zusätzlich die Optimizer-Zustände aus dem Training enthalten. Das ist beim ersten Laden zu prüfen. Für den ONNX-Export zählen nur die Gewichte: grob ein halbes Gigabyte in float32, quantisiert deutlich weniger.
- **Stolperstein beim Laden:** Die bequeme Schnittstelle der DreaMS-Bibliothek (`PreTrainedModel.from_ckpt` in `dreams/api.py`, darauf bauen z. B. die Einbettungsfunktionen auf) **entfernt den Vorhersagekopf standardmäßig**. Die Funktion `remove_unused_backbone_parameters` löscht `ff_out`, `mz_masking_loss` und `ro_out`. Für PeakPerplexity muss der Checkpoint deshalb entweder direkt über die Modellklasse geladen werden (`DreaMS.load_from_checkpoint`) oder mit `remove_unused_backbone_parameters=False`.

### 5.5 Warum DreaMS so gut passt, und wo es hakt

**Passt:** Der Kopf der maskierten Peak-Vorhersage gibt bereits eine **normierte Verteilung über m/z-Fächer** aus. Für jeden Peak lässt sich $p(\text{richtiges Fach} \mid \text{Rest})$ also direkt ablesen. Für Stufe 1 ist **kein neues Training nötig**.

**Hakt:**
- **Die Wahrscheinlichkeiten sind nicht kalibriert.** Weil mit Focal Loss (γ = 5) statt reiner Kreuzentropie trainiert wurde, sind die Softmax-Ausgaben keine Maximum-Likelihood-Schätzung mehr. Focal Loss belohnt hohe Sicherheit bei leichten Fällen kaum, erwartet hatten wir deshalb zu vorsichtige Wahrscheinlichkeiten. **Der erste Lauf (8.3) zeigt das Gegenteil, aber nur schwach:** T* = 1,15, das Modell ist also leicht zu selbstsicher, und die Kalibrierung senkt die mittleren Bits nur von 8,89 auf 8,82. Folgen:
  - Für eine **Rangfolge** (welches Spektrum ist verdächtiger als ein anderes?) ist das vermutlich unkritisch.
  - Die **absoluten Bits** sind aber keine echte Informationsmenge, und die Brücke zur Kompression gilt nur näherungsweise.
  - Abhilfe: nachträglich kalibrieren (siehe Stufe 1) oder den Kopf später mit reiner Kreuzentropie nachtrainieren.
- **Nur m/z wird vorhergesagt.** Die Intensität ist Eingabe, nicht Ziel. Die PLL misst also: *Liegen die Peaks an plausiblen Stellen?*, nicht: *Sind die Intensitäten plausibel?*
- **Auflösung 0,05 Da.** Die Bits hängen von der Fächerbreite ab. Fehler unterhalb dieser Auflösung sind unsichtbar.
- **Trainingsbereich:** positiver Modus, Ladung 1, ≤ 1.000 Da, höchstens 60 Peaks. Spektren außerhalb davon (z. B. negativer Modus) sind für das Modell fremd und würden fälschlich als verdächtig gelten. Sie müssen ausgeschlossen oder getrennt behandelt werden.
- **Maskierung proportional zur Intensität:** Schwache Peaks wurden im Training selten maskiert, die Vorhersagen für sie sind vermutlich weniger verlässlich.

---

## 6. Der Ansatz von PeakPerplexity

### Stufe 1: Ist das Spektrum für sich plausibel?

Für ein Spektrum mit Peaks $(m_i, I_i)$, $i = 1, \dots, n$:

$$b_i = -\log_2 p_\theta\left(\mathrm{bin}(m_i) \mid S \text{ mit maskiertem Peak } i\right)$$

Daraus mehrere Kennzahlen:

| Kennzahl | Formel | Findet |
|---|---|---|
| **Bits pro Peak** | $\bar b = \frac{1}{n}\sum_i b_i$ | allgemein ungewöhnliche Spektren |
| **Perplexität** | $2^{\bar b}$ | dasselbe, anschaulicher |
| **Maximum** | $\max_i b_i$ | einzelne absurde Peaks |
| **Peak-Karte** | alle $b_i$ | *welche* Peaks stören, zur Visualisierung |

**Orientierungswert:** Ein Modell, das nichts gelernt hat und alle 20.000 Fächer für gleich wahrscheinlich hält, braucht $\log_2 20000 \approx 14{,}3$ Bits pro Peak. Echte Spektren sollten deutlich darunter liegen.

**Technische Feinheit:** DreaMS hat im Training 30 % der Peaks gleichzeitig verdeckt gesehen, nicht einen einzelnen. Alternativ zur klassischen PLL kann man daher mehrfach zufällige 30-%-Teilmengen maskieren und die Überraschung je Peak mitteln (Monte-Carlo-Schätzung), um näher an der Trainingssituation zu bleiben.

**Normierung und Kalibrierung:** Bits pro Peak statt Summe, damit lange Spektren nicht automatisch schlechter abschneiden. Zusätzlich die Werte nach Peakzahl, Präkursormasse, Instrument und Kollisionsenergie kalibrieren, z. B. als Perzentil innerhalb vergleichbarer Spektren.

**Wahrscheinlichkeiten kalibrieren (wegen Focal Loss, siehe 5.5):** Am einfachsten mit *Temperature Scaling*. Die Logits $z$ des Kopfes werden durch eine einzige Temperatur $T$ geteilt, $p_T = \mathrm{softmax}(z / T)$. $T$ wird so gewählt, dass die mittlere negative Log-Likelihood auf einem Satz sauberer, zurückgehaltener Spektren minimal wird. Das kostet kein neues Training, ändert die Rangfolge der Fächer nicht und macht die Bits deutlich aussagekräftiger.

**Laden:** `ssl_model.ckpt` direkt über die Modellklasse laden, damit der Kopf `ff_out` erhalten bleibt (siehe 5.4).

**Findet:** Rauschen, chimäre Spektren, Artefakte, kaputte Exporte.

### Stufe 2: Passt das Spektrum zur angegebenen Struktur?

Ein sauberes Spektrum, das unter der **falschen Struktur** gespeichert ist, sieht für Stufe 1 völlig normal aus. Dafür braucht es ein Signal, das die Struktur einbezieht:

- **FLARE-Score:** Bewertet, wie gut eine Struktur ein Spektrum erklärt (Peak-zu-Atom-Ähnlichkeit), siehe [FLARE.Net](https://github.com/Agredo/FLARE.Net) und [FLARE.onnx](https://github.com/Agredo/FLARE.onnx).
- Optional: **vorhergesagter vs. gemessener CCS-Wert** (Ionenmobilität), siehe [CCSPredict.Net](https://github.com/Agredo/CCSPredict.Net).

Die Kombination beider Achsen ergibt eine einfache Einteilung:

|  | **passt zur Struktur** | **passt nicht zur Struktur** |
|---|---|---|
| **Spektrum plausibel** | ✅ in Ordnung | ⚠️ Verdacht auf falsche Annotation |
| **Spektrum unplausibel** | ⚠️ Rauschen, Struktur vermutlich trotzdem richtig | ❌ Kandidat zum Aussortieren |

Diese Kombination aus „Spektrum allein“ und „Spektrum gegeben Struktur“ ist der eigenständige Teil dieses Projekts.

### Stufe 3: Echte Likelihood (später)

- DreaMS um einen **autoregressiven Kopf** erweitern oder hybrid weitertrainieren (Abschnitt 4.3).
- Reihenfolge entweder fest (z. B. nach m/z, oder vom Präkursor abwärts, passend zu Neutralverlusten) oder **XLNet-artig über zufällige Reihenfolgen**.
- Gewinn: echte, normierte Bits pro Spektrum in **einem** Durchlauf statt einem pro Peak.
- Nebenprodukt: ein echter **neuronaler Kompressor für Spektralbibliotheken**. Damit lässt sich die Idee aus Abschnitt 3 sehr anschaulich demonstrieren.

---

## 7. Offene Fragen, Risiken und Validierung

### 7.1 Offene Design-Fragen

- **Reihenfolge** für das autoregressive Ziel: fest oder permutiert?
- **Tokenisierung von m/z:** Fächer wie bei DreaMS, zweistufig (ganzzahliger Anteil + Massendefekt) oder relativ zum Vorgänger bzw. Präkursor (Neutralverluste)?
- **Intensitäten** mitmodellieren (diskretisiert) oder weglassen?
- **Aggregation:** Mittelwert, Maximum, Verteilung, oder eine Kombination?
- **Rechenaufwand** der PLL: Batching aller Einzelmaskierungen eines Spektrums in einem Durchlauf.

### 7.2 Risiken

1. **Neuheit ist nicht dasselbe wie Fehler.** DreaMS kennt vor allem *typische* Spektren. Seltene, aber korrekte Spektren (ungewöhnliche Substanzklassen) werden ebenfalls überraschend sein. Gegenmaßnahme: Auswertung getrennt nach Substanzklasse und nach Nähe zu den Trainingsdaten.
2. **Falsche Annotationen** sind mit Stufe 1 unsichtbar, nur Stufe 2 adressiert sie.
3. **Kalibrierung:** Ohne Normierung misst der Score vor allem Peakzahl, Masse und Gerätetyp.
4. **Trainingsbereich von DreaMS** (positiver Modus, ≤ 1.000 Da, ≤ 60 Peaks): Alles außerhalb muss gesondert behandelt werden.
5. **Kalibrierung der Wahrscheinlichkeiten:** Durch das Training mit Focal Loss sind die absoluten Bits ohne Nachkalibrierung nur bedingt aussagekräftig.
6. **Neuheit des Ansatzes** ist bisher nur durch eine kurze, gezielte Recherche gestützt, nicht durch eine vollständige Literaturrecherche.

### 7.3 Stand der Forschung (kurze Recherche)

- **Nicht gefunden:** eine Kombination aus maskierter und autoregressiver bzw. kompressionsbasierter Likelihood zur Qualitätsprüfung von MS/MS-Spektren.
- **Vorhanden, als Bausteine:**
  - Selbstüberwachte Spektrenmodelle: DreaMS (maskiert), dIon.
  - Rekonstruktions-Score als Anomalie-Maß: Sprachverarbeitung, Teilchenphysik.
  - Likelihood-Modelle für Spektren gegeben ein Peptid: Proteomik.
  - Bibliotheks-Bereinigung heute: überwiegend **regelbasiert** (matchms-Pipeline, Spectraverse, STRIKER für Metadaten).

### 7.4 Validierung

- **Absichtlich Fehler einbauen** und prüfen, ob der Score sie findet:
  - Rauschpeaks hinzufügen,
  - zwei Spektren mischen (chimär),
  - Strukturen zwischen Einträgen vertauschen (Test für Stufe 2),
  - Präkursormasse verschieben.
- **Gegen einfache Baselines antreten:** spektrale Entropie, Filter der matchms-Pipeline, Peakzahl, einfache Rauschschätzer. PeakPerplexity muss besser sein, sonst lohnt es sich nicht.
- **Metriken:** ROC-AUC und PR-AUC für die Erkennung der eingebauten Fehler.
- **Realitätscheck:** die auffälligsten Einträge aus GNPS und MassBank von Hand sichten.

---

## 8. Umsetzung und nächste Schritte

### 8.1 Technischer Weg

1. **Forschung in Python:** DreaMS (PyTorch) laden, PLL berechnen, Benchmark mit eingebauten Fehlern.
2. **Export nach ONNX** nach dem Muster von [FLARE.onnx](https://github.com/Agredo/FLARE.onnx): exportieren, numerisch gegen das Original prüfen, optional quantisieren.
3. **PeakPerplexity.Net:** .NET-Bibliothek und Kommandozeilenwerkzeug, das MGF-Dateien einliest, pro Spektrum Bits, Perplexität und Peak-Karte ausgibt und einen Bericht erzeugt.
4. **Visualisierung:** überraschende Peaks im Spektrum farbig markieren (SciPlot), Strukturen mit [MolDraw.Net](https://github.com/Agredo/MolDraw.Net).

### 8.2 Erste Experimente (GitHub Action)

Die Stufe 1 läuft als GitHub Action [`.github/workflows/dreams-pll.yml`](.github/workflows/dreams-pll.yml), bei jedem Push auf `scripts/` oder von Hand über *Run workflow*:

1. installiert DreaMS (fester Commit) mit CPU-PyTorch,
2. lädt `ssl_model.ckpt` von Hugging Face sowie Spektren (DreaMS-Beispiele und MassBank),
3. [`scripts/inspect_checkpoint.py`](scripts/inspect_checkpoint.py): prüft, was im Checkpoint steckt (Trainingseinstellungen, Kopf `ff_out`, Optimizer-Zustände),
4. [`scripts/score_spectra.py`](scripts/score_spectra.py): berechnet Bits pro Peak (Einzelmaskierung und MC-30), passt die Temperatur an und vergleicht saubere mit absichtlich gestörten Spektren (Rauschpeaks, chimär, falsche Präkursormasse, zufällige m/z), jeweils gegen spektrale Entropie und Peakzahl,
5. schreibt die Ergebnisse nach [`results/`](results/) (`summary.md`, `checkpoint.md`, `scores.csv`, `peaks.csv`).

### 8.3 Erste Ergebnisse (Lauf vom 7. Dezember 2026)

Details in [`results/summary.md`](results/summary.md). Stichprobe: 120 saubere MassBank-Spektren (60 zur Kalibrierung, 60 zur Auswertung) plus je 60 gestörte Varianten. Die Stichprobe ist klein, die AUC-Werte sind daher nur grob (etwa ± 0,1).

| Frage | Ergebnis |
|---|---|
| Checkpoint wie erwartet? | Ja: 116,1 Mio. Parameter (464 MB), davon 20,5 Mio. im Kopf `ff_out`; die Optimizer-Zustände (928 MB) erklären die 1,4 GB; `mask_mz_hot`, Focal Loss γ = 5, Fächer 0,05 Da, 30 % Maskierung |
| Wie überrascht ist das Modell von sauberen Spektren? | ≈ 9–10 Bits pro Peak statt 14,3 ohne Wissen. Es hat also gelernt, trifft das exakte 0,05-Da-Fach aber nur in ≈ 5 % der Fälle |
| Erkennt es eingefügte Rauschpeaks? | **Ja, auf Peak-Ebene gut:** 16,5 statt 9,5 Bits, ROC-AUC 0,91. Auf Spektrum-Ebene AUC 0,73, besser als spektrale Entropie (0,61) und Peakzahl (0,60) |
| Erkennt es chimäre Spektren? | **Nein** (AUC 0,49): Fragmente eines zweiten echten Moleküls wirken genauso plausibel. Das war erwartet, dafür braucht es Stufe 2 |
| Erkennt es eine falsche Präkursormasse? | Kaum (AUC 0,58) |
| Sanity-Check zufällige m/z | Bestanden (AUC 0,90, 13,8 Bits pro Peak) |
| Temperatur-Kalibrierung | T* = 1,15, kaum Effekt |

**Auffälligste „saubere“ Bibliotheksspektren:**
- Ein echter Fehler: Ein b-Alanin-Spektrum (Präkursor m/z 90,0) enthält einen Peak bei m/z 499,7, also weit über dem Präkursor, und dazu ungewöhnliche Werte wie 16,4 und 30,2.
- Neuheit statt Fehler: Mehrere Spektren mit vielen sehr kleinen Bruchstücken unter m/z ≈ 45 (z. B. 31,0, 36,0, 38,0). Diese Peaks bekommt das Modell fast ans Ende seiner Rangliste. Vermutlich kommen solche kleinen Massen in den Trainingsdaten selten vor, weil viele Geräte erst ab etwa m/z 50 messen. Das ist eine Hypothese und noch nicht geprüft.

**Folgerungen für den nächsten Lauf:**
- Tolerantere Bewertung: die Wahrscheinlichkeit über ± 0,1 Da (± 2 Fächer) summieren, damit kleine Massenabweichungen nicht wie grobe Fehler zählen.
- Peaks unter m/z 50 getrennt ausweisen statt mitzuzählen.
- Größere Stichprobe, damit die AUC-Werte belastbar werden.

### 8.4 Nächste Schritte

1. `ssl_model.ckpt` laden, ohne den Kopf zu entfernen. Die gespeicherten Trainingsparameter prüfen (`train_objective = mask_mz_hot`, `focal_loss_gamma = 5`, `hot_mz_bin_size = 0.05`) und nachsehen, ob Optimizer-Zustände enthalten sind.
2. Die PLL für einen kleinen MassBank-Ausschnitt berechnen, mit und ohne Temperature Scaling.
3. Benchmark mit eingebauten Fehlern bauen.
4. Gegen die Baselines vergleichen.
5. FLARE-Score als Stufe 2 dazunehmen.
6. Erst wenn das trägt: autoregressiver Kopf bzw. hybrides Training (Stufe 3).

---

## Glossar

| Begriff | Bedeutung |
|---|---|
| **m/z** | Masse-zu-Ladung-Verhältnis eines Ions, die „Position“ eines Peaks |
| **Peak** | Ein Signal im Spektrum: m/z und Intensität |
| **MS/MS** | Tandem-Massenspektrometrie: Ion auswählen, zerlegen, Bruchstücke messen |
| **Präkursor** | Das ausgewählte Ion, bevor es zerlegt wird |
| **Neutralverlust** | Massendifferenz zwischen zwei Peaks, entspricht einem abgespaltenen ungeladenen Stück |
| **Chimäres Spektrum** | Mischung der Bruchstücke zweier Moleküle |
| **Spektralbibliothek** | Sammlung von Referenzspektren mit bekannter Struktur |
| **Token** | Ein Baustein, den ein Modell verarbeitet (Wort, Wortteil, hier: Peak) |
| **Transformer / Attention** | Modellbauart, bei der jedes Element alle anderen gewichtet betrachtet |
| **Selbstüberwachtes Lernen** | Training ohne Beschriftung, die Aufgabe steckt in den Daten selbst |
| **Maskiertes Modell** | Lernt, verdeckte Bausteine aus dem Rest zu ergänzen (Lückentext) |
| **Autoregressives Modell** | Lernt, den nächsten Baustein aus den vorherigen vorherzusagen |
| **Embedding** | Ein Zahlenvektor, der den Inhalt (hier: ein Spektrum) zusammenfasst |
| **Surprisal** | Überraschung in Bits: $-\log_2 p$ |
| **Log-Likelihood** | Summe der logarithmierten Wahrscheinlichkeiten aller Bausteine |
| **Pseudo-Log-Likelihood** | Ersatz dafür bei maskierten Modellen: jeden Baustein einzeln verdecken und aufsummieren |
| **Perplexität** | $2^{\text{Bits pro Baustein}}$, „zwischen wie vielen Möglichkeiten musste geraten werden?“ |
| **Arithmetische Kodierung** | Kompressionsverfahren, das mit Wahrscheinlichkeiten eines Modells fast optimal packt |
| **Focal Loss** | Abgewandelte Kreuzentropie, die leichte Fälle im Training heruntergewichtet; verzerrt die ausgegebenen Wahrscheinlichkeiten |
| **Kalibrierung** | Wahrscheinlichkeiten eines Modells so anpassen, dass sie der tatsächlichen Trefferhäufigkeit entsprechen |
| **Temperature Scaling** | Einfachste Kalibrierung: alle Logits durch eine gelernte Zahl $T$ teilen |

---

## Quellen

**Kompression und Bewertung mit Sprachmodellen**
- [Language Modeling Is Compression](https://arxiv.org/abs/2309.10668) (Delétang et al.)
- [Masked Language Model Scoring](https://aclanthology.org/2020.acl-main.240.pdf) (Salazar et al., ACL 2020)
- [Event Tokenization and Masked-Token Prediction for Anomaly Detection at the Large Hadron Collider](https://arxiv.org/abs/2509.26218)

**Massenspektrometrie und maschinelles Lernen**
- [Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS](https://doi.org/10.1038/s41587-025-02663-3) (Nature Biotechnology), [Code](https://github.com/pluskal-lab/DreaMS), [Dokumentation](https://dreams-docs.readthedocs.io/)
- [dIon: Fragmentation-Based Invariance for Self-Supervised Learning of Tandem Mass Spectra](https://arxiv.org/abs/2610.06282)
- [Learning Concave Conditional Likelihood Models for Improved Analysis of Tandem Mass Spectra](https://arxiv.org/abs/1909.02136)
- [Spectral entropy outperforms MS/MS dot product similarity for small-molecule compound identification](https://www.nature.com/articles/s41592-021-01331-z) (Nature Methods)

**Bereinigung von Spektralbibliotheken**
- [Reproducible MS/MS library cleaning pipeline in matchms](https://jcheminf.biomedcentral.com/articles/10.1186/s13321-024-00878-1)
- [Comprehensive Curation and Harmonization of Small-Molecule MS/MS Libraries in Spectraverse](https://pubs.acs.org/ancham/article/98/5/3934/5076608/Comprehensive-Curation-and-Harmonization-of-Small)
- [STRIKER: a spectral metadata repairing tool](https://link.springer.com/article/10.1186/s13321-026-01150-4)

**Training und Kalibrierung**
- [Focal Loss for Dense Object Detection](https://arxiv.org/abs/1708.02002) (Lin et al., 2017)
- [On Calibration of Modern Neural Networks](https://arxiv.org/abs/1706.04599) (Guo et al., 2017): Temperature Scaling

**Hybride Trainingsziele (Sprachmodelle)**
- XLNet (Yang et al., 2019), GLM (Du et al., 2022), UL2 (Tay et al., 2022)

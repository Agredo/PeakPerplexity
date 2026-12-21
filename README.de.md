# PeakPerplexity

[English](README.md) · **Deutsch**

**Wie überrascht ist ein KI-Modell von einem Massenspektrum?**

PeakPerplexity misst, wie *plausibel* ein Tandem-Massenspektrum (MS/MS) für ein Modell ist, das Millionen echter Spektren gesehen hat. Ziel ist es, Spektralbibliotheken automatisch auf verrauschte, kaputte oder falsch zugeordnete Einträge zu prüfen.

### Ergebnisse auf einen Blick

**Kurz gesagt:** Die Idee funktioniert im Prinzip, aber anders als erhofft. Die „Überraschung“ des Modells erkennt unplausible Peaks durchaus, doch beim Bereinigen von Spektren bringt sie kaum mehr als die Peak-Intensität, und bereinigte Spektren werden in der Bibliothekssuche nicht öfter gefunden. Seit Lauf 13 findet eine Regel ganz ohne Modell (Intensität über dem schwächsten Peak des Spektrums plus Chemie aus m/z) echtes Rauschen sogar besser als Intensität + Bits; seit Lauf 14 steckt sie im .NET-Werkzeug (`clean --rule v2`) und hat die Bibliothekssuche in keinem von 15 Vergleichen verschlechtert. Am nützlichsten haben sich einfache Prüfungen erwiesen, die gar kein Modell brauchen: Sie finden echte Fehler selbst in kuratierten Bibliotheken, und fast alle ihre Befunde haben sich bei der Prüfung von Hand bestätigt.

| Frage | Antwort | Wo |
|---|---|---|
| Erkennt das Modell eingefügte Rauschpeaks? | **Ja**, viel besser als klassische Maße: AUC 0,91, spektrale Entropie 0,59 | [Lauf 2](#714-lauf-2-7-dezember-2026) |
| Erkennt es echtes Rauschen (Peaks, die sich in Wiederholungsmessungen nicht wiederfinden)? | **Nur wenig besser als die Intensität allein:** AUC 0,81 → 0,85 | [Bereinigungsregel](#711-bereinigungsregel-v1-intensität--bits-8-dezember-2026) |
| Verbessert die Bereinigung die Bibliothekssuche? | **Kaum, mit dem üblichen Kosinus.** Die schwächsten Peaks zu entfernen leistet so viel wie Regel v1 (Lauf 9). Regel v2 ohne Modell ist nie schlechter als rohe Spektren, in allen 15 Vergleichen besser als v1 und schlägt in 2 das Entfernen ebenso vieler schwächster Peaks; Gewinne nur dort, wo jeder Peak zählt (binär, Entropie) | [Lauf 9](#76-lauf-9-hilft-die-bereinigung-bei-der-bibliothekssuche-10-dezember-2026), [Lauf 14](#71-lauf-14-regel-v2-in-net-und-in-der-bibliothekssuche-21-dezember-2026-neuester-stand) |
| Weist das Modell auf fehlerhafte Spektren in ganzen Bibliotheken hin? | **Als Hinweis, ja:** Wo es zehn und mehr starke Peaks markiert, passt der Präkursor 126-mal so oft nicht zur angegebenen Verbindung | [Lauf 8](#77-lauf-8-die-ganze-massbank-bibliothek-und-eine-prüfliste-9-dezember-2026) |
| Findet Stufe 2 (FLARE: passt das Spektrum zu seiner Struktur?) falsche Strukturen? | **Grob falsche teilweise** (37 % bei 5 % Fehlalarmen), ähnliche kaum (11 %); chimäre Spektren kaum | [Lauf 10a](#75-lauf-10-stufe-2-passt-das-spektrum-zur-angegebenen-struktur-10-dezember-2026) |
| Wirken beide Stufen zusammen besser als eine? | **Nein.** Gegen Spektren derselben Verbindung aus anderen Laboren fügt Stufe 1 der Stufe 2 nichts hinzu | [Lauf 10b](#75-lauf-10-stufe-2-passt-das-spektrum-zur-angegebenen-struktur-10-dezember-2026) |
| Ist das neuere maskierte Modell UltraMS besser als DreaMS? | **Es sagt Peaks viel besser vorher, findet Rauschen aber nicht besser:** Echte Peaks kosten 3 statt 9 Bits; eingefügte Rauschpeaks AUC 0,94 statt 0,95, echtes Rauschen zusammen mit der Intensität 0,84 statt 0,85. Neu: Es funktioniert auch im Negativmodus (0,90 und 0,86), den DreaMS nicht bewerten kann. ONNX-Modelle (FP16, INT8, INT4) als [Release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1) | [Lauf 11](#74-lauf-11-ultrams-statt-dreams-15-dezember-2026) |
| Helfen die beiden anderen UltraMS-Modelle (MoNA, Search)? | **Bei der Bibliothekssuche, mit großem Vorbehalt:** In der offenen Suche (ohne Präkursor-Filter) findet Search die richtige Verbindung deutlich öfter als der Cosinus (78 % statt 61 % innerhalb von MassBank); mit Präkursor-Filter hilft MoNA zwischen den Bibliotheken (+9 Punkte). Beide wurden aber auf öffentlichen Bibliotheken trainiert, die diese Spektren enthalten; für Bits bringen sie nichts | [Lauf 12](#73-lauf-12-die-beiden-ultrams-embedding-modelle-15-dezember-2026) |
| Findet das Modell echtes Rauschen besser als Zahlen ohne Modell? | **Nein.** Die Intensität über dem schwächsten Peak des Spektrums plus Chemie allein aus m/z (Massendefekt, mögliche Verluste, Verbindungen zwischen Peaks) schlagen Intensität + Bits: AUC 0,87 statt 0,83 (MassBank), 0,88 statt 0,83 (GNPS); die Bits bringen obendrauf höchstens 0,006. Die Chemie gibt auch ein erstes Signal für chimäre Spektren (0,64–0,68, Bits 0,51–0,53), aber nur für eine zufällige zweite Verbindung | [Lauf 13](#72-lauf-13-rauschen-ohne-modell-16-dezember-2026) |
| Was findet echte Fehler am besten? | **Prüfungen ohne Modell:** Präkursor gegen Verbindung und Addukt, Feld für die exakte Masse, starke Peaks weit über dem Präkursor, Intensität bei Massen, die kein Fragment haben kann. Von Hand bestätigt: 123 von 125 Präkursor-Befunden in MassBank, 718 von 949 Spektren in GNPS; von 26 in Lauf 10 vorgeschlagenen Spektren 24 | [Lauf 8](#77-lauf-8-die-ganze-massbank-bibliothek-und-eine-prüfliste-9-dezember-2026), [Lauf 10b](#75-lauf-10-stufe-2-passt-das-spektrum-zur-angegebenen-struktur-10-dezember-2026) |

**Was das für das Projekt bedeutet:**
- **Das Ziel verschiebt sich vom Bereinigen zur Qualitätskontrolle.** Der ursprüngliche Plan war, mit dem Modell Rauschen zu entfernen. Das funktioniert, aber die Intensität allein leistet fast dasselbe, eine Regel ohne Modell leistet mehr (Lauf 13), und die Bibliothekssuche wird nicht besser. Der eigentliche Nutzen liegt darin, fehlerhafte *Einträge* zu finden: falsche Präkursoren, falsche exakte Massen, Rauschspektren, Spektren unter einer anderen Verbindung.
- **Das nützlichste Ergebnis ist `peakperplexity check`** (.NET, ohne Modell, etwa 4 Sekunden für ganz MassBank). Es schreibt einen Bericht je Beiträger für Kuratoren ([MassBank](results/review/check_massbank.md), [GNPS](results/review/check_gnps.md)). Unter seinen Befunden: 6.166 MassBank-Einträge mit der mittleren Molmasse im Feld für die exakte Masse und 1.084 MassBank-Spektren mit mindestens 10 % ihrer Intensität bei unmöglichen Massen.
- **Die Modelle sind eine optionale Ergänzung, nicht der Kern.**
  - DreaMS (Stufe 1) markiert unplausible starke Peaks.
  - FLARE (Stufe 2) weist auf Spektren hin, die unter einer anderen Verbindung gespeichert sind, deren Massen aber trotzdem passen. Das kann keine Prüfung ohne Strukturmodell sehen.
  - Beide liefern geordnete Listen zum Anschauen, keine Urteile.
  - UltraMS (Lauf 11) kann DreaMS dort vertreten, wo DreaMS nicht einsetzbar ist: im Negativmodus und bei m/z bis 2.000. Im Positivmodus ist es nicht besser.
  - Zum Bereinigen wird das Modell nicht mehr gebraucht: Regel v2 (Lauf 13) nutzt nur Intensität, Rauschboden und Chemie aus m/z. Seit Lauf 14 in .NET (`clean --rule v2`); in der Bibliothekssuche ist sie nie schlechter als rohe Spektren und besser als v1.
- **Die Kompressionsidee ist halb bestätigt.** Ein gelerntes Modell misst Plausibilität viel besser als klassische Maße, reicht aber weder für eine genaue Qualitätsnote noch zum Bereinigen. Eine echte Likelihood (ein autoregressives statt eines maskierten Modells) wurde nicht getestet. Auch ein weit besseres maskiertes Modell (UltraMS, Lauf 11) findet Rauschen nicht besser; die Grenze scheint also eher in der Aufgabe zu liegen als im Modell: Schwache echte Peaks und Rauschen sehen sich ähnlich. Lauf 13 korrigiert das zum Teil: Zahlen ohne Modell erreichen 0,87–0,89; ein guter Teil der Grenze lag also darin, worauf der Score schaut, nicht in der Aufgabe.
- **Sinnvolle nächste Schritte:** die bestätigten Befunde an MassBank und GNPS melden, die NuGet-Pakete veröffentlichen, erklärte Intensität und FLARE in `check` einbauen und Regel v2 (seit Lauf 14 in .NET) im Negativmodus und gegen Spectral Denoising prüfen. Weiter: eine Grundwahrheit aus Rohdaten und ein Diskriminator statt eines Vorhersagers ([Abschnitt 6](#über-die-überraschung-hinaus-drei-ideen-nach-lauf-13-noch-nicht-getestet)).

> **Status:** Proof of Concept, bisher 14 Läufe. Die Stufen 1 und 2 laufen als GitHub Actions auf öffentlichen MassBank-, GNPS- und MassSpecGym-Daten; die Ergebnisse werden nach jedem Lauf hier ergänzt ([Abschnitt 7](#7-ergebnisse)). Neuester Stand:
> - Eingefügte Rauschpeaks in kuratierten Spektren werden mit AUC 0,91 gefunden (spektrale Entropie: 0,59), einzelne Rauschpeaks mit 0,95.
> - Bei **echtem** Rauschen (Peaks, die nur in einer von mehreren Wiederholungsmessungen vorkommen) erreicht die Intensität allein 0,81, Intensität + Bits 0,85.
> - Daraus eine Bereinigungsregel ([Abschnitt 7.11](#711-bereinigungsregel-v1-intensität--bits-8-dezember-2026)): Sie entfernt etwa die Hälfte der nicht reproduzierbaren Peaks (alte Regel: 18 %) bei 6,5 % der reproduzierbaren. Angepasst überwiegend an QTOF-Daten.
> - Geprüft an 274 Replikatgruppen, die sie nie gesehen hatte, aus MassBank und erstmals aus GNPS ([Abschnitt 7.10](#710-lauf-5-hält-die-bereinigungsregel-auf-neuen-daten-9-dezember-2026)): Ihre Rangfolge hält (AUC 0,83, so gut wie eine an diesen Daten angepasste Regel), aber in rohen GNPS-Spektren sind schwache Peaks öfter echt, dort passt eine höhere Schwelle. Starke Peaks (ab 5 %) werden jetzt nur noch markiert, nie entfernt.
> - Lauf 7 hat die ganze GNPS-Kernbibliothek bewertet (12.194 Spektren, [Abschnitt 7.8](#78-lauf-7-die-ganze-gnps-kernbibliothek-9-dezember-2026)): Mit der Einstellung für rohe Bibliotheken entfernt `clean` ein Viertel der Peaks (2,4 % der Intensität), und 3.991 Spektren enthalten starke, aber unplausible Peaks; die extremen Fälle sehen nach falschen oder verunreinigten Spektren aus.
> - Lauf 8 hat die ganze MassBank-Bibliothek bewertet (63.117 Spektren, [Abschnitt 7.7](#77-lauf-8-die-ganze-massbank-bibliothek-und-eine-prüfliste-9-dezember-2026)). Zwei Prüfungen, die das Modell nicht benutzen, bestätigen die Markierungen: Wo das Modell zehn oder mehr starke Peaks markiert, passt die Präkursor-m/z 126-mal so oft nicht zur angegebenen Verbindung wie in unmarkierten MassBank-Spektren, und starke Peaks weit über dem Präkursor sind 62-mal so häufig. Daraus eine [Prüfliste](results/review/review_list.csv) mit 415 Spektren für Kuratoren und eine [Liste mit 7.125 Befunden in den Metadaten](results/review/metadata_issues.csv), z. B. 6.166 MassBank-Einträge mit der mittleren Molmasse im Feld für die exakte Masse.
> - **Lauf 9: Für die Bibliothekssuche fügt das Modell der Intensität nichts hinzu** ([Abschnitt 7.6](#76-lauf-9-hilft-die-bereinigung-bei-der-bibliothekssuche-10-dezember-2026)). Mit Kosinus- und Entropie-Ähnlichkeit steht die richtige Verbindung mit und ohne `clean` gleich oft auf Platz 1 (innerhalb eines halben Prozentpunkts), in MassBank, in GNPS und über beide hinweg, mit und ohne Präkursor-Filter. Wo jeder Peak zählt (binäre Ähnlichkeit) und rohe GNPS-Spektren beteiligt sind, hilft die Bereinigung der Bibliotheksseite, in der offenen Suche um bis zu 4,4 Punkte, aber gleich viele der schwächsten Peaks zu entfernen hilft genauso. Der Wert des Modells liegt in den Markierungen starker Peaks und vor allem in den Prüfungen ohne Modell.
> - Seit Lauf 6 ist die Bewertung etwa achtmal schneller (mehrere verdeckte Peaks pro Durchlauf), bei gleicher Qualität ([Abschnitt 7.9](#79-lauf-6-achtmal-schneller-9-dezember-2026)).
> - **Lauf 10: Stufe 2, passt das Spektrum zur angegebenen Struktur?** ([Abschnitt 7.5](#75-lauf-10-stufe-2-passt-das-spektrum-zur-angegebenen-struktur-10-dezember-2026)) [FLARE](https://github.com/Agredo/FLARE.Net) ordnet die angegebene Struktur unter Kandidaten mit derselben Summenformel ein. Auf Molekülen, die es nie gesehen hat, erkennt es bei 5 % Fehlalarmen 37 % der zufälligen falschen Strukturen, aber nur 11 % der ähnlichen. In MassBank und GNPS, geprüft gegen Spektren derselben Verbindung von anderen Beiträgern bei ähnlicher Energie, sind FLAREs Markierungen unter Spektren, die zu keinem davon passen, 4-mal so häufig; Stufe 1 fügt der Stufe 2 aber nichts hinzu. Eine neue Prüfung ohne Modell, die Intensität bei Massen, die kein Fragment der Verbindung haben kann, ist dort 160-mal so häufig und gehört jetzt zu `check`. Von 26 vorgeschlagenen und von Hand geprüften Spektren zeigen 24 ein echtes oder sehr wahrscheinliches Problem, 13 davon sehr wahrscheinlich eine andere Verbindung, deren Präkursor trotzdem passt.
> - **Lauf 11: UltraMS statt DreaMS?** ([Abschnitt 7.4](#74-lauf-11-ultrams-statt-dreams-15-dezember-2026)) [UltraMS](https://github.com/Dsadd4/UltraMS) ist ein neueres, größeres maskiertes Modell, trainiert auf 160 Millionen Spektren beider Ionenmodi. Als ONNX exportiert (FP16 412 MB, INT8 210 MB, INT4 137 MB, [Release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1)) und auf denselben 7.913 Spektren geprüft wie DreaMS: Es sagt echte Peaks viel besser vorher (3,1 statt 9,0 Bits pro Peak), findet Rauschen aber nicht besser (eingefügte Rauschpeaks AUC 0,94 statt 0,95, echtes Rauschen zusammen mit der Intensität 0,84 statt 0,85, verrauschte Spektren deutlich schlechter). Neu: Es funktioniert auch im Negativmodus (eingefügtes Rauschen 0,90, echtes Rauschen 0,86 mit Intensität), den DreaMS nicht bewerten kann. In .NET mit denselben Zahlen wie in Python.
> - **Lauf 12: die beiden UltraMS-Embedding-Modelle** ([Abschnitt 7.3](#73-lauf-12-die-beiden-ultrams-embedding-modelle-15-dezember-2026)). MoNA contrastive und Search liefern einen Vektor pro Spektrum für die Ähnlichkeitssuche; als ONNX exportiert (FP16, INT8, INT4) und in .NET. In der Bibliothekssuche aus Lauf 9 findet Search in der offenen Suche die richtige Verbindung viel öfter als der Cosinus (+14 bis +18 Punkte), MoNA hilft mit Präkursor-Filter zwischen MassBank und GNPS (+4 bis +9 Punkte). Beide wurden auf öffentlichen Bibliotheken trainiert, die diese Spektren enthalten; der Gewinn kann also zum Teil Erinnerung sein. Ein fairer Test braucht ungesehene Spektren.
> - **Lauf 13: Rauschen ohne Modell?** ([Abschnitt 7.2](#72-lauf-13-rauschen-ohne-modell-16-dezember-2026)). Eine Handvoll Zahlen, allein aus den Peaks berechnet (Intensität über dem schwächsten Peak des Spektrums; Massendefekt gegenüber dem des Präkursors, mögliche Verluste, Verbindungen über häufige Neutralverluste und Isotope), gegen die DreaMS-Bits auf der Replikat-Grundwahrheit der Läufe 4 und 5. Eine logistische Regel darauf, ganz ohne Modell (Kandidat für Regel v2), erreicht auf Gruppen, an die sie nicht angepasst wurde, AUC 0,87 (MassBank) und 0,88 (GNPS), gegen 0,83 und 0,83 für Intensität + Bits; die Bits bringen obendrauf höchstens 0,006. Die stärkste einzelne Zahl ist die Intensität über dem Boden. Bei eingefügten Peaks ist die Chemie so gut wie die Bits und gibt ein erstes Signal für chimäre Spektren (mit einer zufälligen zweiten Verbindung). Nahe an Spectral Denoising (Kong et al. 2025), hier ohne Summenformel. Seit Lauf 14 in .NET.
> - **Lauf 14: Regel v2 in .NET und in der Bibliothekssuche** ([Abschnitt 7.1](#71-lauf-14-regel-v2-in-net-und-in-der-bibliothekssuche-21-dezember-2026-neuester-stand)). `peakperplexity clean --rule v2` bereinigt ganz ohne Modell und liefert dieselben Zahlen wie Python (auf 10⁻¹⁵). In der Bibliothekssuche aus Lauf 9 (dieselben Abfragen) ist clean v2 in keiner von 15 Kombinationen aus Experiment und Maß schlechter als rohe Spektren, in 7 besser und in allen 15 besser als clean v1 (deutlich in 8). Gegen das Entfernen ebenso vieler schwächster Peaks gewinnt es 2 und verliert keine (v1: keine und 2). Mit der üblichen Kosinus-Suche und Präkursor-Filter ändert sich nichts; die Gewinne kommen dort, wo jeder Peak zählt (binärer Kosinus, Entropie mit rohen GNPS-Spektren).
> - Chimäre Spektren erkennen weder das Modell noch Stufe 2 (Lauf 10); bei falschen Präkursoren hilft eine einfache Massenprüfung gegen die angegebene Verbindung (Lauf 8).
> - **Neu:** Die Prüfungen ohne Modell gibt es auch in .NET, seit Lauf 10 auch die Intensität bei unmöglichen Massen. `peakperplexity check` liest jede MGF- oder MSP-Bibliothek und braucht kein Modell; ganz MassBank (rund 80.000 Spektren) dauert 3 bis 4 Sekunden. Die Ergebnisse stimmen bei 100 % der MassBank- und 99,9 % der GNPS-Spektren mit der Python-Referenz überein. Mit `--report` schreibt es einen Bericht für Kuratoren ([MassBank](results/review/check_massbank.md), [GNPS](results/review/check_gnps.md)); mit `--model` kommen die Markierungen des Modells und die Prüfliste dazu. Bibliothek und Werkzeug werden als NuGet-Pakete gebaut, aber noch nicht veröffentlicht ([Abschnitt 9.2](#92-onnx-modelle-und-net)).
> - Das Modell läuft über ONNX in **.NET** (8 und 4 Bit, 73–117 MB) mit denselben Zahlen wie in Python ([Abschnitt 9.2](#92-onnx-modelle-und-net)); die Modelle gibt es als [Release](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2). Seit Lauf 11 auch UltraMS (137–412 MB, [Release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1)).

![Ein Bibliotheksspektrum vor und nach dem Einfügen zufälliger Rauschpeaks. Jeder Peak ist danach eingefärbt, wie überraschend er für das Modell ist; die eingefügten Peaks (▼) sind deutlich dunkler.](results/run2/figures/example_noise.png)

*Jede Linie ist ein Peak, eingefärbt danach, wie überrascht das Modell von ihm ist (hell = erwartet, dunkel = überraschend). Unten: dasselbe Spektrum mit eingefügten Zufallspeaks (▼). Das Modell weiß nicht, welche Peaks eingefügt wurden, und findet die meisten davon trotzdem überraschend. Das ist ein typischer Fall aus Lauf 2, kein ausgesuchter.*

### Wie dieses Dokument aufgebaut ist

Der Text beginnt ganz einfach und wird Schritt für Schritt technischer. Man kann jederzeit aufhören zu lesen und hat trotzdem verstanden, worum es geht.

| Teil | Für wen | Inhalt |
|---|---|---|
| [1. Die Idee in einfachen Worten](#1-die-idee-in-einfachen-worten) | alle | Worum es geht, ganz ohne Fachbegriffe |
| [2. Die Grundlagen beider Welten](#2-die-grundlagen-beider-welten) | Einsteiger aus Chemie *oder* Informatik | Massenspektrometrie und Sprachmodelle in je fünf Minuten |
| [3. Vorhersage ist Kompression](#3-vorhersage-ist-kompression) | Interessierte | Wahrscheinlichkeit, Bits, arithmetische Kodierung |
| [4. Zwei Arten, ein Modell zu trainieren](#4-zwei-arten-ein-modell-zu-trainieren) | Interessierte | Maskiert, autoregressiv und beides zusammen |
| [5. Das Ausgangsmodell: DreaMS](#5-das-ausgangsmodell-dreams) | Fachleute | Daten, Architektur, Trainingsziele |
| [6. Der Ansatz von PeakPerplexity](#6-der-ansatz-von-peakperplexity) | Fachleute | Die drei Stufen mit Formeln, und Ideen darüber hinaus |
| [7. Ergebnisse](#7-ergebnisse) | alle | Was erkannt wurde und was nicht, mit Beispielspektren |
| [8. Offene Fragen, Risiken, Validierung](#8-offene-fragen-risiken-und-validierung) | Fachleute | Was schiefgehen kann und wie wir es prüfen |
| [9. Umsetzung und Fahrplan](#9-umsetzung-und-fahrplan) | Entwickler | Python, GitHub Actions, ONNX, .NET |
| [Glossar](#glossar) · [Quellen](#quellen) · [Lizenz](#lizenz) | alle | Begriffe, Literatur, Lizenz |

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

- **Größe (in Lauf 1 bestätigt):** 116,1 Mio. Parameter (464 MB in float32), davon 20,5 Mio. im Kopf `ff_out`. Der Rest der 1,4 GB sind **Optimizer-Zustände** aus dem Training (928 MB). Für den ONNX-Export zählen nur die Gewichte: grob ein halbes Gigabyte in float32, quantisiert deutlich weniger.
- **Stolperstein beim Laden:** Die bequeme Schnittstelle der DreaMS-Bibliothek (`PreTrainedModel.from_ckpt` in `dreams/api.py`, darauf bauen z. B. die Einbettungsfunktionen auf) **entfernt den Vorhersagekopf standardmäßig**: `remove_unused_backbone_parameters` löscht `ff_out`, `mz_masking_loss` und `ro_out`. PeakPerplexity lädt den Checkpoint deshalb direkt über die Modellklasse (`DreaMS.load_from_checkpoint`).

### 5.5 Warum DreaMS so gut passt, und wo es hakt

**Passt:** Der Kopf der maskierten Peak-Vorhersage gibt bereits eine **normierte Verteilung über m/z-Fächer** aus. Für jeden Peak lässt sich $p(\text{richtiges Fach} \mid \text{Rest})$ also direkt ablesen. Für Stufe 1 ist **kein neues Training nötig**.

**Hakt:**
- **Die Wahrscheinlichkeiten sind von der Konstruktion her nicht kalibriert.** Weil mit Focal Loss (γ = 5) statt reiner Kreuzentropie trainiert wurde, sind die Softmax-Ausgaben keine Maximum-Likelihood-Schätzung mehr. Erwartet hatten wir zu vorsichtige Wahrscheinlichkeiten. **Lauf 1 zeigt das Gegenteil, aber nur schwach:** Die beste Temperatur ist T* = 1,15, das Modell ist also leicht zu selbstsicher, und die Kalibrierung senkt die mittleren Bits nur von 8,89 auf 8,82. In der Praxis spielt das kaum eine Rolle.
- **Nur m/z wird vorhergesagt.** Die Intensität ist Eingabe, nicht Ziel. Die PLL misst also: *Liegen die Peaks an plausiblen Stellen?*, nicht: *Sind die Intensitäten plausibel?*
- **Auflösung 0,05 Da.** Die Bits hängen von der Fächerbreite ab; schon kleine Massenabweichungen zählen als Fehltreffer. Seit Lauf 2 ist eine tolerante Bewertung (± 0,1 Da) der Haupt-Score, sie ändert die Ergebnisse aber kaum (Abschnitt 7).
- **Trainingsbereich:** positiver Modus, Ladung 1, ≤ 1.000 Da, höchstens 60 Peaks. Spektren außerhalb davon (z. B. negativer Modus) sind für das Modell fremd und würden fälschlich als verdächtig gelten. Sie müssen ausgeschlossen oder getrennt behandelt werden.
- **Maskierung proportional zur Intensität:** Schwache Peaks wurden im Training selten maskiert, die Vorhersagen für sie sind vermutlich weniger verlässlich.
- **Kleine Bruchstücke:** Peaks unter m/z 50 sind ein blinder Fleck (Abschnitt 7).
- **Ungewohnte Geräte:** Spektren von Triple-Quadrupolen (Nominalmasse) sind deutlich überraschender als solche von QTOF- oder Orbitrap-Geräten (Abschnitt 7).

### 5.6 Ein zweites Modell: UltraMS (Lauf 11)

[UltraMS](https://github.com/Dsadd4/UltraMS) (Preprint, November 2026) ist ein neueres Modell derselben Art: ein Transformer-Encoder, der gelernt hat, indem er Peaks verdeckt und ihr m/z errät. Laut den Autoren errät es verdeckte Peaks weit öfter richtig als DreaMS. Lauf 11 prüft, ob es dadurch das bessere Modell für Stufe 1 ist.

| | DreaMS | UltraMS |
|---|---|---|
| Trainingsspektren | GeMS-A10 (aus MassIVE/GNPS), positiver Modus | 160,6 Millionen aus MassIVE/GNPS, beide Ionenmodi |
| Größe | 7 Schichten, 116 Mio. Parameter | 16 Schichten, 208 Mio. Parameter |
| m/z-Bereich, Peaks pro Fenster | bis 1.000, 60 Peaks | bis 2.000, 150 Peaks |
| Verdeckte Peaks im Training | 30 %, ausgewählt proportional zur Intensität | 15 %, zufällig ausgewählt |
| Was das Modell von einem verdeckten Peak sieht | seine Intensität, nicht sein m/z; Peaks als Menge ohne Positionen | weder m/z noch Intensität, aber seine Position: Die Peaks sind nach m/z sortiert und tragen Positions-Embeddings, das Modell weiß also, zwischen welchen zwei Peaks der verdeckte liegt |
| Vorhersage | eine Verteilung über 20.000 Klassen zu 0,05 Da | grob nach fein: 10-Da-Intervall (200 Klassen), dann 1-Da-Intervall (10), dann 0,1-Da-Schritt (10) |
| Lizenz | Gewichte CC BY 4.0 | Code und Gewichte Apache 2.0 |

**Bits aus UltraMS.** Die feineren Stufen werden gegeben das gröbere Intervall vorhergesagt; im Training war das in der Hälfte der Fälle das wahre Intervall. Bedingt man auf die wahren Intervalle, ergibt die Kettenregel eine echte Verteilung über 20.000 Blätter zu 0,1 Da:

$$b_i = -\log_2\left[p_\theta(\ell_0) \cdot p_\theta(\ell_1 \mid \ell_0) \cdot p_\theta(\ell_2 \mid \ell_0, \ell_1)\right]$$

Blindes Raten kostet wieder $\log_2 20000 \approx 14{,}3$ Bits; tolerante Bits summieren das wahre Blatt und seine beiden Nachbarn (± 0,1 Da). Der veröffentlichte Checkpoint `UltraMS-Unsupervised` enthält diese Köpfe noch, obwohl das UltraMS-Paket selbst nur die Embeddings nutzt. Beim Bewerten wird pro Durchlauf jeder siebte Peak (nach m/z) verdeckt, nahe an den 15 % aus dem Training; ein Peak pro Durchlauf ergibt dieselben Bits (r = 0,99). Jeder verdeckte Peak wird auf (0, 0) gesetzt, wie im Training.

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

**So umgesetzt seit Lauf 2:**
- **Tolerante Bits:** $b_i^{\pm} = -\log_2 \sum_{|k - \mathrm{bin}(m_i)| \le 2} p_\theta(k \mid \dots)$, also die Wahrscheinlichkeit innerhalb von ± 0,1 Da. Blindes Raten kostet dann $\log_2 4000 \approx 12{,}0$ Bits.
- **Haupt-Score:** mittlere tolerante Bits über alle Peaks mit m/z ≥ 50; Peaks unter m/z 50 werden getrennt ausgewiesen.
- **Jeder Peak wird bewertet:** Spektren mit mehr als 60 Peaks werden in Fenster aufgeteilt: die 30 stärksten Peaks als gemeinsamer Kontext plus je 30 weitere Peaks pro Fenster.
- **Der Basispeak wird nicht bewertet**, so wie DreaMS ihn auch im Training nie maskiert hat.
- **Mit UltraMS (Lauf 11):** Bits aus drei Stufen nach der Kettenregel ([Abschnitt 5.6](#56-ein-zweites-modell-ultrams-lauf-11)), Fenster aus den 75 stärksten Peaks plus 75 weiteren, der Basispeak wird mitbewertet; Vergleiche mit DreaMS verwenden die Peaks, die beide bewertet haben.

**Normierung und Kalibrierung:** Bits pro Peak statt Summe, damit lange Spektren nicht automatisch schlechter abschneiden. Zusätzlich lassen sich die Werte nach Peakzahl, Präkursormasse, Instrument und Kollisionsenergie kalibrieren, z. B. als Perzentil innerhalb vergleichbarer Spektren.

**Wahrscheinlichkeiten kalibrieren:** Am einfachsten mit *Temperature Scaling*. Die Logits $z$ des Kopfes werden durch eine einzige Temperatur $T$ geteilt, $p_T = \mathrm{softmax}(z / T)$, und $T$ wird so gewählt, dass die mittlere negative Log-Likelihood auf zurückgehaltenen sauberen Spektren minimal wird. Laut Lauf 1 ist das unnötig (T* = 1,15, kaum Effekt).

**Findet:** Rauschen, Artefakte, Zufallspeaks. Ergebnisse in [Abschnitt 7](#7-ergebnisse).

### Stufe 2: Passt das Spektrum zur angegebenen Struktur?

Ein sauberes Spektrum, das unter der **falschen Struktur** gespeichert ist, sieht für Stufe 1 völlig normal aus. Dafür braucht es ein Signal, das die Struktur einbezieht:

- **FLARE-Score:** Bewertet, wie gut eine Struktur ein Spektrum erklärt (Peak-zu-Atom-Ähnlichkeit), siehe [FLARE.Net](https://github.com/Agredo/FLARE.Net) und [FLARE.onnx](https://github.com/Agredo/FLARE.onnx).
- Optional: **vorhergesagter vs. gemessener CCS-Wert** (Ionenmobilität), siehe [CCSPredict.Net](https://github.com/Agredo/CCSPredict.Net).

Die Kombination beider Achsen ergibt eine einfache Einteilung:

|  | **passt zur Struktur** | **passt nicht zur Struktur** |
|---|---|---|
| **Spektrum plausibel** | ✅ in Ordnung | ⚠️ Verdacht auf falsche Annotation |
| **Spektrum unplausibel** | ⚠️ Rauschen, Struktur vermutlich trotzdem richtig | ❌ Kandidat zum Aussortieren |

Diese Kombination aus „Spektrum allein“ und „Spektrum gegeben Struktur“ ist der eigenständige Teil dieses Projekts. Lauf 10 prüft sie ([Abschnitt 7.5](#75-lauf-10-stufe-2-passt-das-spektrum-zur-angegebenen-struktur-10-dezember-2026)):

- **Umsetzung:** FLAREs Werte sind nur innerhalb eines Spektrums vergleichbar, deshalb nutzt Stufe 2 das *Perzentil* der angegebenen Struktur unter Kandidatenstrukturen mit derselben Summenformel. Die erklärte Intensität (der Anteil der Intensität, den Teilformeln der angegebenen Summenformel erklären) dient als zweites Signal ohne Modell.
- **Ergebnis:** Gegen Spektren derselben Verbindung von anderen Beiträgern bei ähnlicher Energie markiert Stufe 2 (FLARE) Spektren, die zu keinem davon passen, 4-mal so oft wie übereinstimmende; Stufe 1 fügt dem aber nichts hinzu (12,3 % abweichende Spektren mit beiden Markierungen, 11,4 % nur mit Stufe 2, 2,9 % ohne). Grob falsche Strukturen werden gefunden, ähnliche und chimäre Spektren kaum. Die stärksten Signale sind zwei Prüfungen ohne Modell: erklärte Intensität und Intensität bei unmöglichen Massen.

### Stufe 3: Echte Likelihood (später)

- DreaMS um einen **autoregressiven Kopf** erweitern oder hybrid weitertrainieren (Abschnitt 4.3).
- Reihenfolge entweder fest (z. B. nach m/z, oder vom Präkursor abwärts, passend zu Neutralverlusten) oder **XLNet-artig über zufällige Reihenfolgen**.
- Gewinn: echte, normierte Bits pro Spektrum in **einem** Durchlauf statt einem pro Peak.
- Nebenprodukt: ein echter **neuronaler Kompressor für Spektralbibliotheken**. Damit lässt sich die Idee aus Abschnitt 3 sehr anschaulich demonstrieren.

### Über die Überraschung hinaus: drei Ideen (nach Lauf 13, noch nicht getestet)

Die Läufe 4 bis 13 zeigen in dieselbe Richtung. Fehler finden **Konsistenzprüfungen** zwischen unabhängigen Quellen: das Spektrum gegen seine Metadaten, gegen die Chemie, gegen andere Labore. Die Überraschung eines einzelnen allgemeinen Modells misst vor allem, wie *typisch* ein Spektrum ist, nicht ob es *stimmt*. Lauf 13 ergänzt: Zahlen ohne Modell (Rauschboden, Massendefekt, mögliche Verluste) finden echtes Rauschen besser als die Bits ([Abschnitt 7.2](#72-lauf-13-rauschen-ohne-modell-16-dezember-2026)). Daraus folgen drei Ideen; keine ist bisher getestet.

**Idee 1: ein Diskriminator statt eines Vorhersagers (ELECTRA für Spektren).**
- **Warum.** DreaMS und UltraMS haben gelernt *vorherzusagen*, wo ein verdeckter Peak liegt, als Verteilung über Tausende m/z-Bins. Lauf 11 hat gezeigt: Viel besser vorherzusagen findet Rauschen nicht besser. Fehler zu finden ist eine andere Aufgabe: zu entscheiden, ob ein Peak zu diesem Spektrum und diesem Eintrag *gehört*.
- **Das Vorbild aus der Sprachverarbeitung.** ELECTRA (Clark et al., 2020) ersetzt einige Tokens durch plausible, die ein kleines maskiertes Modell (der *Generator*) vorschlägt, und trainiert ein zweites Netz (den *Diskriminator*) darauf, für jedes Token zu sagen, ob es echt oder ersetzt ist. Bei gleicher Rechenzeit lernt es besser als maskiertes Modellieren, weil jedes Token ein Trainingssignal liefert, nicht nur die 15 %, die verdeckt waren.
- **Für Spektren:**
  - *Generator:* DreaMS oder UltraMS, schon als ONNX exportiert, schlagen für verdeckte Stellen plausible Peaks vor. Die Fälschungen sind dann nicht zufällig, anders als die leichten Rauschpeaks der Läufe 1 bis 4.
  - *Weitere Negativbeispiele* aus den echten Fehlerarten, die in den Läufen 8 und 10 von Hand gefunden wurden:
    - Fragmente einer zweiten Verbindung im Isolationsfenster (Ko-Isolation);
    - der Präkursor des M+1-Isotops oder eines anderen Addukts;
    - die mittlere statt der monoisotopischen Masse;
    - verschobene Massen, ein Isomer, die falsche Ladung.
  - *Eingabe:* die Peaks plus die Metadaten (Präkursor-m/z, Addukt, Formel oder Struktur, Kollisionsenergie, Gerät).
  - *Ausgabe, in einem Durchlauf:* p(fremd) je Peak und p(inkonsistent) je Eintrag.
  - Damit würden Stufe 1, Stufe 2 und die Prüfungen von `check` in einem Modell zusammenfinden, trainiert am Katalog echter Fehler.
- **Verwandte Arbeiten.** Für MALDI-TOF-Spektren wurde ein Transformer als Peak-Diskriminator vortrainiert, mit Peaks, die zwischen Spektren vertauscht wurden (Maldi Transformer, De Waele et al. 2025). Für die Qualitätskontrolle von MS/MS-Spektren haben wir das nicht gefunden (kurze Recherche).
- **Risiken und Aufwand.**
  - Der Diskriminator kann die Eigenheiten des Generators lernen statt echter Fehler; deshalb die echten Fehlerarten als Negativbeispiele.
  - Bewertet werden muss er an dem, was es schon gibt: der Replikat-Grundwahrheit (Läufe 4, 5), den realistischen chimären Spektren aus Lauf 10a und der Evidenz aus Lauf 10b.
  - Ein Diskriminator kann klein sein (einige Millionen Parameter), das Training braucht aber eine GPU oder einen langen CPU-Lauf.

**Idee 2: eine bessere Grundwahrheit aus Rohdaten.**
- **Singleton heißt nicht Rauschen.** Lauf 4 hat 5.514 „uneindeutige“ Peaks, gefunden in einigen, aber weniger als der Hälfte der anderen Replikate: Schwache echte Peaks werden zufällig gefunden. Ein Modell mit latenten Klassen würde die Labels korrigieren: Ein echter Peak hat eine Nachweiswahrscheinlichkeit, die von seiner Intensität abhängt, Rauschen wiederholt sich nicht. Es würde auch schätzen, wie hoch eine AUC überhaupt werden kann.
- **Rohdaten auf MassIVE liefern Labels für Millionen Peaks**, auch von Orbitrap-Geräten und aus rohen Spektren (Fahrplan Punkt 14):
  - *Verdünnungsreihen:* Echte Fragmente werden zusammen mit dem Präkursor schwächer, Rauschen nicht. Kong et al. (2025) haben mit 240 Standards in 13 Verdünnungsstufen verglichen.
  - *Ko-Elution:* Ein echtes Fragment folgt dem Chromatogramm seines Präkursors. MS2Purifier (Xing et al. 2021) korreliert beide aus DIA-Daten, DNMS2Purifier (Zhao et al. 2023) über die Proben einer Studie hinweg.
  - *Präkursor-Reinheit aus dem MS1-Scan:* der Anteil des gewählten Präkursors an der Intensität im Isolationsfenster (msPurity, Lawson et al. 2017). Ein kostenloses Label für chimäre Spektren.
  - *Absolute Intensitäten und Rauschniveaus* aus den Rohdateien: das echte Signal-Rausch-Verhältnis, für das die „Intensität über dem Boden“ aus Lauf 13 nur ein Ersatz ist.

**Idee 3: ein Likelihood-Verhältnis statt roher Bits (Kompression, korrigiert).**
- **Das Problem:** Neuheit ist nicht Fehler ([Abschnitt 8.2](#82-risiken)). Carotinoide, Triple-Quadrupole und Fragmente unter m/z 50 wirken verdächtig, weil sie selten sind, nicht weil sie falsch sind.
- **Bekannt aus Bildmodellen:** Serrà et al. (2020) haben gezeigt, dass die Likelihood generativer Modelle davon dominiert wird, wie komplex die Eingabe ist. Ihre Korrektur zieht die Länge ab, die ein gewöhnlicher Kompressor für dieselbe Eingabe braucht; das ergibt ein Likelihood-Verhältnis.
- **Für Spektren:** Score = Bits(DreaMS) − Bits(ein einfaches Hintergrundmodell), z. B. ein Massendefekt-Prior je Gerät und m/z-Bereich. Was nur überrascht, weil es selten ist, überrascht beide Modelle und hebt sich auf. Das bewahrt die Kompressionsidee aus [Abschnitt 3](#3-vorhersage-ist-kompression) und lässt sich auf den gespeicherten Peaks ohne neuen Modelllauf testen.
- **Passt dazu: vier Felder je Peak statt je Spektrum.** Ein Peak, der allgemein plausibel ist (Bits oder Chemie), aber von der angegebenen Struktur nicht erklärt wird (Teilformeln, Fragmentierungsbaum), weist auf eine mitisolierte Verbindung hin. Das ist die Fehlerart, die die Stufen 1 und 2 bisher kaum gefunden haben.

---

## 7. Ergebnisse

Die Ergebnisse werden nach jedem Lauf hier ergänzt. Die Rohzahlen je Lauf liegen in `results/run*/` (`summary.md`, `scores.csv`, `peaks.csv`, Abbildungen). Die Beschriftungen in den Abbildungen sind englisch.

**So liest man die Beispielspektren:** Jede senkrechte Linie ist ein Peak, ihre Höhe ist die relative Intensität. Die Farbe zeigt, wie überrascht das Modell von diesem Peak ist: hellblau = erwartet, dunkelblau = überraschend, grau = Basispeak (nicht bewertet, wie im DreaMS-Training). Zahlen über Peaks sind ihre Bits; über der Markierung „no knowledge“ an der Farbskala (14,3 Bits exakt in Lauf 1, 12,0 Bits tolerant ab Lauf 2) liegt das Modell schlechter als blindes Raten. ▼ markiert Peaks, die wir absichtlich eingefügt haben. Der graue Bereich ist m/z unter 50. Beispielspektren für eingebaute Fehler zeigen immer den *typischen* Fall: das Spektrum, dessen Trennung dem Median über alle Spektren am nächsten liegt.

### 7.1 Lauf 14: Regel v2 in .NET und in der Bibliothekssuche (21. Dezember 2026, neuester Stand)

Lauf 13 hat Regel v2 als Kandidaten in Python hinterlassen. Lauf 14 portiert sie nach .NET und wiederholt mit ihr die Bibliothekssuche aus Lauf 9. Details: [`results/run14/summary.md`](results/run14/summary.md); Skripte: [`rule_v2.py`](scripts/rule_v2.py), [`search_benchmark.py`](scripts/search_benchmark.py) (Option `--rule-v2`).

**In .NET: `peakperplexity clean <Bibliothek> --rule v2 --out cleaned.mgf`, ohne Modell.**
- **Dieselben Entscheidungen wie clean v1.1:** Ein Peak mit m/z ≥ 50 wird entfernt, wenn p(Rauschen) über `--max-noise` liegt (Standard 0,5); Peaks ab 5 % werden nur markiert (`--strong`); der Basispeak wird nie entfernt.
- **Wie im Training** nutzen die Merkmale höchstens die 200 intensivsten Peaks; der schwächere Rest wird entfernt (Grund `cap`).
- **Dieselben Zahlen wie Python:**
  - Auf 13 Testspektren (1.151 Peaks, eines davon mit 400 Peaks für die Kappung) stimmen die Merkmale auf 4·10⁻¹⁶ und p(Rauschen) auf 2·10⁻¹⁶ überein, alle Entscheidungen sind gleich; das Massendefekt-Band ist identisch.
  - Python hat eine einzige Implementierung ([`rule_v2.py`](scripts/rule_v2.py)), die jetzt auch Lauf 13 nutzt (seine Ergebnisse sind unverändert); jeder Lauf 14 prüft, dass die .NET-Testvektoren noch aktuell sind.
- **Schnell:** die fünf DreaMS-Beispielspektren in 0,2 s (mit dem DreaMS-Modell: 0,7 s).
- Pakete 0.3.0. Bereich wie beim Anpassen: Positivmodus, Ladung 1, m/z ≤ 1000.

**In der Bibliothekssuche.** Die Abfragen und Bibliotheken aus Lauf 9, mit denselben Schwellen (0,5 für MassBank, 0,9 für GNPS).
- **Wie viel jede Regel entfernt:**
  - MassBank: clean v2 11,8 % der Peaks, clean v1 14,1 %;
  - GNPS: v2 31,3 %, v1 25,6 %;
  - beide Regeln entfernen dieselben 161.866 (MassBank) und 181.882 (GNPS) Peaks.
- **Die Kontrollen** entfernen so viele Peaks wie v2: die schwächsten oder zufällige.

*Änderung der identifizierten Abfragen gegenüber rohen Spektren (Prozentpunkte). Letzte Spalte: v2 gegen das Entfernen ebenso vieler schwächster Peaks, auf denselben Abfragen. **Fett:** Das 95-%-Intervall schließt null aus (Bootstrap über die Abfragen).*

| Experiment | Maß | Rohe Spektren | Clean v1 (Modell) | Clean v2 (ohne Modell) | v2 gegen ebenso viele schwächste |
|---|---|---|---|---|---|
| MassBank zwischen Laboren | Kosinus | 88,40 % | −0,10 | +0,02 | **+0,08** |
| | Entropie | 89,35 % | −0,20 | +0,05 | +0,07 |
| | binär | 88,55 % | −0,25 | +0,23 | −0,03 |
| GNPS gegen MassBank | Kosinus | 84,08 % | −0,09 | +0,09 | 0,00 |
| | Entropie | 86,39 % | +0,44 | **+0,75** | **+0,75** |
| | binär | 80,37 % | **+1,25** | **+2,83** | −0,47 |
| MassBank gegen GNPS | Kosinus | 86,70 % | −0,18 | −0,02 | +0,07 |
| | Entropie | 88,52 % | −0,25 | +0,12 | +0,03 |
| | binär | 85,23 % | **+0,70** | **+1,72** | +0,13 |
| MassBank zwischen Laboren, offene Suche | Kosinus | 59,37 % | **−0,40** | −0,07 | −0,07 |
| | binär | 58,37 % | −0,37 | **+1,43** | +0,20 |
| GNPS gegen MassBank, offene Suche | Kosinus | 53,07 % | +0,10 | **+0,43** | +0,27 |
| | binär | 46,07 % | **+4,37** | **+6,17** | −0,60 |
| MassBank gegen GNPS, offene Suche | Kosinus | 46,50 % | −0,27 | +0,13 | +0,07 |
| | binär | 40,17 % | **+1,90** | **+3,07** | −0,30 |

*6.000 Abfragen je Experiment mit Präkursor-Filter (3.210 für GNPS gegen MassBank), 3.000 in der offenen Suche; dieselben Abfragen wie in Lauf 9, dessen Ergebnisse für rohe Spektren und v1 Lauf 14 exakt wiederholt.*

![Änderung der identifizierten Abfragen gegenüber rohen Spektren je Variante (v1, ebenso viele schwächste Peaks wie v1, v1 nur auf der Bibliotheksseite, v2, ebenso viele schwächste oder zufällige Peaks wie v2, v2 nur auf der Bibliotheksseite), mit 95-%-Intervallen, für die sechs Experimente](results/run14/figures/search.png)

- **Nie schlechter als rohe Spektren.** Clean v2 verliert in keiner der 15 Kombinationen aus Experiment und Maß Abfragen und gewinnt in 7. Clean v1 gewinnt in 4 und verliert in einer (offene Suche innerhalb von MassBank, −0,40 Punkte).
- **In allen 15 besser als v1**, um +0,12 bis +1,80 Punkte auf denselben Abfragen. Das 95-%-Intervall liegt in 8 davon über null und berührt null in 2 weiteren.
- **Die Frage aus Lauf 9: Wählt die Regel bessere Peaks als das Entfernen ebenso vieler schwächster?**
  - v2 ist in 2 von 15 besser (MassBank zwischen Laboren mit Kosinus, +0,08; GNPS gegen MassBank mit Entropie, +0,75) und in keiner schlechter;
  - v1 ist in keiner besser und in 2 schlechter (binärer Kosinus, −0,84 und −0,87).
- **Mit dem üblichen Kosinus und Präkursor-Filter ändert sich nichts** (−0,02 bis +0,09 Punkte). Die großen Gewinne gibt es dort, wo jeder Peak zählt (binärer Kosinus, und Entropie mit rohen GNPS-Abfragen), und dort kommen sie vor allem vom Entfernen schwacher Peaks an sich.

**Was das bedeutet.**
- **Zum Bereinigen ist Regel v2 der bessere Standard, und sie braucht kein Modell.** Sie ist nie schlechter als rohe Spektren, besser als v1 und mindestens so gut wie das Entfernen der schwächsten Peaks.
- **Das Fazit aus Lauf 9 bleibt, etwas abgeschwächt.** Das meiste, was Bereinigen bringt, kommt vom Entfernen schwacher Peaks. V2 ist die erste Regel, deren Auswahl der Peaks dem etwas hinzufügt, aber nur wenig. In der üblichen Kosinus-Suche werden auch mit Bereinigung nicht mehr Verbindungen identifiziert.

**Grenzen.**
- Jeder Vergleich hat sein eigenes Intervall. Bei 15 Kombinationen und mehreren Vergleichen je Kombination können ein oder zwei Intervalle, die null ausschließen, Zufall sein; die zwei Fälle, in denen v2 die Kontrolle mit den schwächsten Peaks schlägt, sind der unsicherste Teil.
- Dieselben Daten wie in Lauf 9: hohe Auflösung, Positivmodus, die 200 stärksten Peaks je Spektrum; für GNPS die Schwelle 0,9, bei der v2 mehr entfernt als v1. Bei rohen GNPS-Spektren ist die Kalibrierung von v2 wieder am schwächsten (Lauf 13).
- Negativmodus und m/z über 1000 nicht getestet; v2 ist weiterhin nur an den MassBank-Gruppen aus Lauf 4 angepasst, überwiegend QTOF.

### 7.2 Lauf 13: Rauschen ohne Modell? (16. Dezember 2026)

Die Läufe 4, 5 und 11 haben eine Frage offen gelassen. Bei echtem Rauschen bringen die Bits nur wenig über die Intensität hinaus, und ein weit besserer Vorhersager (UltraMS) ändert daran nichts. Liegt die Grenze in der Aufgabe oder darin, worauf der Score schaut? Lauf 13 bildet aus den gespeicherten Peaks der Läufe 4 und 5 eine Handvoll Zahlen, die gar kein Modell brauchen, und stellt sie auf genau denselben Peaks den DreaMS-Bits gegenüber. Es lief kein Modell; das Skript braucht auf einem kostenlosen Rechner etwa 2 Minuten. Details: [`results/run13/summary.md`](results/run13/summary.md); Skript: [`scripts/noise_features.py`](scripts/noise_features.py).

**Die Merkmale.** Sie nutzen nur m/z, relative Intensität und die Präkursor-m/z; keine Summenformel, keine Struktur.
- **Intensität über dem Boden:** log10 der Intensität des Peaks über dem schwächsten Peak desselben Spektrums. Die relative Intensität misst einen Peak am Basispeak. Ob ein schwacher Peak echt ist, hängt aber von seinem Abstand zum Rauschniveau ab, und der schwächste Peak, den ein Spektrum behält, ist ein grober Ersatz für dieses Niveau.
- **Chemie aus m/z:**
  - der Massendefekt gegenüber dem des Präkursors, skaliert mit m/z (ein Fragment behält einen Teil der Atome des Präkursors, sein Massendefekt ist daher ungefähr proportional);
  - ob der Verlust zum Präkursor für eine neutrale Summenformel möglich ist: sein Abstand zum Band der Massendefekte, die plausible CHNOPS-Formeln bei dieser Nominalmasse haben;
  - der Anteil der Massendifferenzen unter 150 Da zu schwereren Peaks, die keine neutrale Formel haben kann;
  - Verbindungen zu anderen Peaks über 25 häufige Neutralverluste (H2O, NH3, CO, CO2, Hexose …) und 13C-Isotopenpartner.
- **Zwei Modelle:**
  - eine logistische Regel auf zehn dieser Merkmale, ohne Bits (**Kandidat für Regel v2**, eine Formel wie Regel v1, die .NET berechnen kann; Koeffizienten in [`rule_v2_candidate.json`](results/run13/rule_v2_candidate.json));
  - Gradient Boosting auf allen Merkmalen, um zu sehen, wie viel sie höchstens tragen.
  
  Beide wurden auf den MassBank-Gruppen aus Lauf 4 angepasst und unverändert auf den Gruppen aus Lauf 5 getestet, wie in Lauf 5.

**Echtes Rauschen: Replikatgruppen.**

| Merkmale | MassBank, neue Gruppen: AUC | GNPS: AUC | Gefundene Singletons bei 5 % der reproduzierbaren Peaks (MassBank / GNPS) |
|---|---|---|---|
| Intensität allein | 0,79 | 0,77 | 20 % / 15 % |
| Intensität + DreaMS-Bits (Regel v1, auf denselben Peaks neu angepasst) | 0,83 | 0,83 | 39 % / 34 % |
| Intensität + Intensität über dem Boden (ohne Modell) | 0,83 | 0,85 | 24 % / 31 % |
| **Kandidat Regel v2: Intensität, Boden und Chemie (ohne Modell)** | **0,87** | **0,88** | **44 % / 38 %** |
| Kandidat Regel v2 + DreaMS-Bits | 0,88 | 0,88 | 47 % / 39 % |
| Gradient Boosting, ohne Modell | 0,89 | 0,86 | 47 % / 35 % |
| Gradient Boosting + DreaMS-Bits | 0,89 | 0,86 | 49 % / 38 % |

*Getestet auf den 243 MassBank-Gruppen (6.849 Singletons, 24.288 reproduzierbare Peaks) und 31 GNPS-Gruppen (3.729 und 9.398) aus Lauf 5, an die die Regeln nicht angepasst wurden. Singletons und reproduzierbare Peaks wie in den Läufen 4 und 5; bewertete Peaks mit m/z ≥ 50.*

![Links und Mitte: entfernte Singleton-Peaks gegen entfernte reproduzierbare Peaks, für die Intensität allein, Regel v1, den Kandidaten für Regel v2 und Gradient Boosting, auf den MassBank- und GNPS-Gruppen aus Lauf 5. Rechts: AUC bei gleicher Intensität für die Bits allein, Regel v1 und den Kandidaten für Regel v2](results/run13/figures/replicates.png)

- **Ganz ohne Modell schlägt der Kandidat für Regel v2 Intensität + Bits:**
  - MassBank: +0,038 AUC (95-%-Intervall +0,029 bis +0,047, Gruppen neu gezogen);
  - GNPS: +0,044 (+0,016 bis +0,072).
- **Die Bits bringen obendrauf fast nichts:** +0,006 auf MassBank (+0,003 bis +0,008), +0,004 auf GNPS (−0,001 bis +0,011).
- **Das stärkste einzelne Merkmal ist die Intensität über dem Boden.** Sie im Boosting-Modell zu vertauschen kostet 0,14 AUC, die Intensität relativ zum Basispeak 0,05, den Massendefekt 0,016. Zusammen mit der Intensität leistet der Boden allein so viel wie die Bits (0,83 und 0,85 gegen 0,83 und 0,83).
- **Bei gleicher Intensität ist der Unterschied am größten**, und genau dort fallen die Entscheidungen beim Bereinigen (MassBank):
  - unter 1 %: 0,78 (Bits allein 0,70, Regel v1 0,73);
  - 1–5 %: 0,83 (0,69 und 0,74).
- **Nach Gerät (MassBank):** QTOF 0,87 (Regel v1: 0,84), Orbitrap 0,85 (0,82). Die 4 GNPS-Orbitrap-Gruppen (97 Singletons) sind zu wenige für ein Urteil (0,65 gegen 0,68).
- **Kalibrierung, wie bei Regel v1 in Lauf 5:** Auf MassBank bedeutet p(Rauschen) ungefähr, was es sagt (0,9–1,0: 93 % Singletons); auf GNPS überschätzt es das Rauschen (0,9–1,0: 70 %). Rohe Bibliotheken brauchen wieder eine höhere Schwelle.

**Eingefügte Peaks (synthetisch, Lauf 4).** Die Chemie-Merkmale allein, ohne Intensität, gegen die Bits; eingefügte und ursprüngliche Peaks in denselben Spektren.

| Daten | Eingefügt | DreaMS-Bits | Chemie ohne Position (ohne Modell) | Chemie + Bits |
|---|---|---|---|---|
| MassBank | Rauschpeaks | 0,95 | 0,96 | 0,98 |
| MassBank | schwache Rauschpeaks (0,5–3 %) | 0,94 | 0,96 | 0,97 |
| MassBank | chimär | 0,51 | **0,66** | 0,69 |
| GNPS | Rauschpeaks | 0,85 | 0,85 | 0,91 |
| GNPS | schwache Rauschpeaks | 0,88 | 0,86 | 0,92 |
| GNPS | chimär | 0,53 | **0,68** | 0,74 |
| GNPS gold | Rauschpeaks | 0,78 | 0,79 | 0,84 |
| GNPS gold | schwache Rauschpeaks | 0,86 | 0,79 | 0,90 |
| GNPS gold | chimär | 0,53 | **0,64** | 0,72 |

*Gradient Boosting auf den Chemie-Merkmalen, zweifache Kreuzvalidierung nach Ausgangsspektrum. „Ohne Position“: ohne die m/z relativ zum Präkursor, die in diesen chimären Spektren die eingefügten Peaks teilweise verrät (alle liegen unter dem ersten Präkursor; die Position allein erreicht 0,57 bis 0,69).*

![ROC-AUC von DreaMS-Bits, Chemie ohne Position und beidem, für eingefügte Rauschpeaks, schwache Rauschpeaks und chimäre Spektren in MassBank, GNPS und GNPS gold](results/run13/figures/added_peaks.png)

- **Zufällige Rauschpeaks:** Die Chemie ist so gut wie die Bits, zusammen sind sie auf rohen GNPS-Spektren besser (0,91 statt 0,85). Das ist aber der leichte Fall: Eine zufällige m/z hat einen zufälligen Massendefekt, den jede Massendefekt-Prüfung erkennt (wie schon in den Läufen 1 und 2 angemerkt).
- **Chimäre Spektren: zum ersten Mal ein Signal** (0,64 bis 0,68; Bits 0,51 bis 0,53). Die Fragmente einer zweiten Verbindung passen nicht zum Massendefekt der ersten. Vorbehalt: Die zweite Verbindung ist hier eine *zufällige* Bibliotheksverbindung. Eine zusammen mit dem Präkursor isolierte Verbindung liegt innerhalb von etwa 1 Da und hat oft einen ähnlichen Massendefekt; die realistischen chimären Spektren aus Lauf 10a sind der fairere Test und wurden nicht wiederholt.

**Was das bedeutet.**
- **Die Grenze der Stufe 1 liegt großenteils in den Merkmalen, nicht in der Aufgabe.** Die Obergrenze von 0,85 aus den Läufen 4, 5 und 11 rückt mit Zahlen ohne Modell auf 0,87–0,89. Die DreaMS-Bits tragen vor allem, was der Rauschboden und explizite Chemie (Massendefekt, mögliche Verluste, Verbindungen) direkt sagen.
- **Zum Bereinigen wird das Modell nicht mehr gebraucht.** Der Kandidat für Regel v2 ist eine Formel über Zahlen, die .NET so schnell berechnen kann wie `check`. Seit Lauf 14 steckt er in .NET: `clean --rule v2`.
- **Die Chemie ist nicht neu.** Spectral Denoising (Kong et al., Fiehn-Labor, *Nature Methods* 2025) entfernt elektronisches Rauschen über die Intensität und chemisches Rauschen, indem es prüft, ob der Verlust zum Präkursor eine plausible Summenformel hat, mit der Formel der Verbindung. Lauf 13 ist eine Variante ohne Formel und der erste Vergleich mit einem gelernten Modell auf der Replikat-Grundwahrheit dieses Projekts. Spectral Denoising selbst sollte ein Vergleichsmaß werden.
- **Was den Modellen bleibt:** die Markierungen starker Peaks (Lauf 8), Stufe 2 (Lauf 10), der Negativmodus (Lauf 11) und die Suche (Lauf 12). Und als Quelle plausibler Fälschungen für einen Diskriminator ([Abschnitt 6](#6-der-ansatz-von-peakperplexity)).

**Grenzen.**
- Angepasst an überwiegend QTOF-Gruppen aus MassBank; die GNPS-Grundwahrheit ist klein (31 Gruppen, 4 davon Orbitrap). Nur Positivmodus und Ladung 1.
- Die Intensität über dem Boden hängt davon ab, wie eine Bibliothek schwache Peaks abschneidet (MassBank-Beiträger nutzen unterschiedliche Schwellen). Rohdaten mit absoluten Intensitäten und Rauschniveaus würden das echte Signal-Rausch-Verhältnis messen.
- Das CHNOPS-Band lässt Halogene weg: Verluste wie HCl gelten als unmöglich. Die angepassten Modelle lernen darum herum, eine harte Regel täte das nicht.
- Seit Lauf 14 in .NET (`clean --rule v2`), im Negativmodus nicht getestet.

### 7.3 Lauf 12: die beiden UltraMS-Embedding-Modelle (15. Dezember 2026)

Neben dem Unsupervised-Modell aus [Lauf 11](#74-lauf-11-ultrams-statt-dreams-15-dezember-2026) gibt es von UltraMS zwei Checkpoints, die für Spektrenähnlichkeit weiter trainiert wurden: **MoNA contrastive** (Spektren desselben Moleküls aus der MoNA-Bibliothek zusammengezogen; 1.024 Zahlen pro Spektrum, höchstens 100 Peaks) und **Search** (Training von Spektrum zu Spektrum für die UltraAtlas-Suche der Autoren; 512 Zahlen, 150 Peaks). Beide machen aus einem Spektrum einen Vektor; zwei Spektren werden über den Cosinus ihrer Vektoren verglichen. Lauf 12 exportiert sie nach ONNX und fragt, was sie PeakPerplexity bringen: als Peak-Modelle (Bits) und beim Finden der Verbindung eines Spektrums in einer Bibliothek, dem Aufbau aus [Lauf 9](#76-lauf-9-hilft-die-bereinigung-bei-der-bibliothekssuche-10-dezember-2026). Alle 75.311 Spektren der Läufe 7 und 8 einzubetten dauerte auf 20 kostenlosen Rechnern 10 bis 20 Minuten. Details: [`results/run12/summary.md`](results/run12/summary.md), ONNX-Prüfungen in [`onnx/results_ultrams_embed/`](onnx/results_ultrams_embed/); Skripte: [`export_ultrams_embed.py`](onnx/export_ultrams_embed.py), [`embed_library.py`](scripts/embed_library.py), [`embed_search.py`](scripts/embed_search.py).

**Als Peak-Modelle: nichts Neues.** Beide Checkpoints enthalten noch funktionierende Köpfe für verdeckte Peaks, sind aber etwas schlechter als das Unsupervised-Modell: 2,8 und 2,9 statt 2,5 Bits pro Peak, eingefügte Rauschpeaks AUC 0,935 und 0,927 statt 0,944.

**Für die Bibliothekssuche: ein Modell je Aufgabe.** Anteil der Anfragen mit der richtigen Verbindung auf Platz 1 (dieselben Anfragen wie in Lauf 9):

| Versuch | Cosinus (Peaks) | Entropie (Peaks) | MoNA | Search | Unsupervised (zum Vergleich) |
|---|---|---|---|---|---|
| MassBank über Labore, Präkursor ± 0,02 Da (6.000 Anfragen) | 88,9 % | **90,0 %** | 88,3 % | 85,3 % | 74,2 % |
| GNPS gegen MassBank, Präkursor (228) | 65,4 % | 63,6 % | **74,1 %** | 65,8 % | 55,3 % |
| MassBank gegen GNPS, Präkursor (1.392) | 90,3 % | 91,5 % | **93,9 %** | 88,6 % | 84,7 % |
| MassBank über Labore, offene Suche (3.000) | 60,5 %* | – | 55,4 % | **78,1 %** | 36,1 % |
| GNPS gegen MassBank, offene Suche (267) | 34,1 %* | – | 39,3 % | **50,9 %** | 8,6 % |
| MassBank gegen GNPS, offene Suche (1.483) | 67,6 %* | – | 62,9 % | **82,1 %** | 16,7 % |

*\* Cosinus auf 0,02-Da-Klassen, wie in Lauf 9.*

- **Offene Suche** (jedes Bibliotheksspektrum ist Kandidat, wie bei falschem Präkursor oder für verwandte Verbindungen): Search findet die richtige Verbindung 14 bis 18 Punkte öfter als der Cosinus. Es trennt auch die richtige Verbindung besser von der besten falschen (AUC 0,76 statt 0,60 innerhalb von MassBank, 0,81 statt 0,65 von MassBank zu GNPS).
- **Mit Präkursor-Filter** hilft MoNA zwischen den Bibliotheken (+8,8 Punkte GNPS gegen MassBank, +3,6 in die andere Richtung); innerhalb von MassBank ist es so gut wie der Cosinus, die Entropie-Ähnlichkeit liegt dort knapp vorn. Search ist mit Präkursor-Filter nicht besser (−3,6 bis +0,4 Punkte).
- **Der Unsupervised-Vektor ist dafür nicht gemacht** (6 bis 51 Punkte hinter dem Cosinus): Nur die weiter trainierten Modelle tragen die Identität der Verbindung.
- **Großer Vorbehalt: Die Modelle könnten diese Spektren schon gesehen haben.** MoNA enthält MassBank, und das Search-Modell wurde auf öffentlichen Bibliotheken trainiert, die MassBank, GNPS und andere zusammenführen. Ein Teil des Gewinns kann Erinnerung sein. Für die Qualitätskontrolle zählt das doppelt: Ein Modell, das die Bezeichnungen einer Bibliothek gelernt hat, zieht ein falsch bezeichnetes Spektrum eher zu seiner angegebenen, falschen Verbindung und kann so genau die Fehler verdecken, die PeakPerplexity sucht. Ein fairer Test braucht Spektren, die die Modelle nicht gesehen haben, z. B. Einträge, die nach ihrem Training zu MassBank hinzukamen.

![Anteil der Anfragen mit der richtigen Verbindung auf Platz 1, je Versuch: Cosinus und Entropie-Ähnlichkeit auf den Peaks gegen die drei UltraMS-Embeddings](results/run12/figures/search_embeddings.png)

**ONNX und .NET.** Beide Modelle als FP16 (410 MB), INT8 (210 MB) und INT4 (137 MB). Gegen PyTorch: FP16 Cosinus 1,00000, INT8 mindestens 0,9998 mit demselben nächsten Nachbarn für jedes Prüfspektrum, INT4 mindestens 0,98. Ein Embedding dauert 0,08 bis 0,09 s pro Spektrum (INT8, GitHub-Rechner). In .NET berechnet `UltraMsEmbedder` dieselben Vektoren wie Python (größte Abweichung 0,000005).

**Was das bedeutet:**
- **Für Stufe 1 (Bits) bleibt das Unsupervised-Modell das richtige UltraMS-Modell.**
- **Search ist das stärkste Werkzeug für die offene Suche, MoNA für die Suche mit Präkursor zwischen Bibliotheken.** Beide kommen für eine Prüfung „ähnelt dieses Spektrum den anderen Spektren seiner Verbindung?“ in Frage, aber erst nach einem Test auf Spektren, die sie nicht gesehen haben.

### 7.4 Lauf 11: UltraMS statt DreaMS? (15. Dezember 2026)

DreaMS findet eingefügtes Rauschen gut, echtes Rauschen aber kaum besser als die Intensität allein. Liegt das am Modell? [UltraMS](#56-ein-zweites-modell-ultrams-lauf-11) ist neuer, doppelt so groß, auf 160 Millionen Spektren beider Ionenmodi trainiert und errät verdeckte Peaks laut seinen Autoren weit öfter richtig. Wäre das Modell die Grenze, müsste UltraMS Rauschen besser finden. Lauf 11 prüft das auf genau den Spektren, die DreaMS in den Läufen 4 und 5 bewertet hat (7.913 Spektren, Peak für Peak gepaart), dazu 3.139 neue MassBank-Spektren im Negativmodus. Nichts wurde neu trainiert; Export und Prüfung dauerten 7 Minuten, das Bewerten 20 kostenlose Rechner je etwa 10 Minuten. Details: [`results/run11/summary.md`](results/run11/summary.md), ONNX-Prüfung [`onnx/results_ultrams/verification.md`](onnx/results_ultrams/verification.md); Skripte: [`ultrams_ref.py`](scripts/ultrams_ref.py), [`export_ultrams.py`](onnx/export_ultrams.py), [`ultrams_compare.py`](scripts/ultrams_compare.py).

**UltraMS kennt Spektren viel besser.** Ein verdeckter echter Peak kostet es im Mittel 3,1 Bits statt 9,0 bei DreaMS (dieselben Peaks der 500 sauberen MassBank-Spektren). Bei 44 % der Peaks ist der wahre 0,1-Da-Schritt auf allen drei Stufen seine erste Wahl. Allerdings bekommen auch die eingefügten Rauschpeaks weniger Bits (9,5 statt 16,9): UltraMS findet auch für zufällige Peaks plausible Stellen. Die Überlappung der beiden Gruppen, und damit die Trennung, bleibt etwa gleich.

![Bits der ursprünglichen und der eingefügten Peaks in den 500 verrauschten MassBank-Spektren, dieselben Peaks für beide Modelle. Mit UltraMS kostet jeder Peak viel weniger Bits, auch die eingefügten; die beiden Gruppen überlappen etwa so stark wie bei DreaMS.](results/run11/figures/bits_distribution.png)

**Rauschen findet es aber nicht besser.** ROC-AUC, dieselben Spektren und Peaks für beide Modelle:

| Test | DreaMS | UltraMS | ohne Modell |
|---|---|---|---|
| MassBank: eingefügte Rauschpeaks gegen ursprüngliche Peaks | **0,95** | 0,94 | – |
| MassBank: verrauschtes gegen sauberes Spektrum (überraschendster Peak) | **0,91** | 0,84 | 0,59 (Entropie) |
| GNPS: verrauschtes gegen sauberes Spektrum (überraschendster Peak) | **0,75** | 0,59 | 0,55 (Entropie) |
| MassBank-Replikate: Einzelgänger, Bits allein | **0,74** | 0,71 | – |
| MassBank-Replikate: Einzelgänger, Intensität + Bits | **0,85** | 0,84 | 0,81 (Intensität) |
| GNPS-Replikate: Einzelgänger, Intensität + Bits | 0,83 | **0,86** | 0,78 (Intensität) |
| Intensität + beide Modelle (MassBank- / GNPS-Replikate) | 0,86 / 0,87 | | |

- **Auf Peak-Ebene sind beide gleich, auf Spektrum-Ebene ist DreaMS klar besser**, am deutlichsten bei rohen GNPS-Spektren (0,75 gegen 0,59). In sauberen Spektren ist der überraschendste Peak für UltraMS oft so überraschend wie ein eingefügter. Die DreaMS-Werte stammen aus den Läufen 4 und 5 (ein verdeckter Peak pro Durchlauf); mit drei pro Durchlauf, dem Standard seit Lauf 6, war DreaMS gleich gut oder besser.
- **Bei den GNPS-Replikaten ist UltraMS besser** (Bits allein 0,83 gegen 0,79). UltraMS wurde auf GNPS/MassIVE-Daten trainiert; ob es diese Spektren schon gesehen hat, ließ sich nicht prüfen.
- **Die beiden Modelle stimmen nur zum Teil überein** (Korrelation der Bits 0,48). Zusammen gewinnen sie etwa 0,01 gegenüber dem besseren Modell allein: zu wenig für ein zweites Modell in der Praxis.
- **Geprüft und ausgeschlossen:** UltraMS weiß, zwischen welchen zwei Peaks ein verdeckter liegt, und seine Bits steigen mit dieser Lücke (Korrelation etwa 0,5; DreaMS: etwa 0). Diese Information herauszurechnen verbessert die Erkennung nicht.

![ROC-AUC von DreaMS und UltraMS auf denselben Spektren, für eingefügtes Rauschen, verrauschte Spektren und die Replikatgruppen; gestrichelt: das beste Maß ohne Modell](results/run11/figures/auc_comparison.png)

**Neu: Negativmodus.** DreaMS wurde nur im Positivmodus trainiert und kann die 25.401 brauchbaren Negativmodus-Spektren in MassBank (29 % der brauchbaren) nicht bewerten. UltraMS kann es, fast so gut wie im Positivmodus:

| Test (MassBank) | Positivmodus | Negativmodus |
|---|---|---|
| Eingefügte Rauschpeaks gegen ursprüngliche Peaks | 0,94 | 0,90 |
| Verrauschtes gegen sauberes Spektrum (überraschendster Peak) | 0,84 | 0,80 |
| Echtes Rauschen (Replikatgruppen): Intensität allein | 0,81 | 0,81 |
| Echtes Rauschen: Intensität + UltraMS-Bits | 0,84 | 0,86 (314 Gruppen, 8.327 Einzelgänger) |

**ONNX und .NET.** Drei Varianten, veröffentlicht als [Release `ultrams-onnx-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1): FP16 412 MB (mittlere Abweichung von PyTorch 0,001 Bits), INT8 210 MB (0,04 Bits), INT4 137 MB (0,26 Bits); die Rauscherkennung bleibt gleich (0,944–0,945). Verkleinert werden nur die Gewichte, gerechnet wird in float32. PeakPerplexity.Net erkennt das Modell an seinen Eingaben; .NET und Python stimmen auf 0,00002 Bits überein (48 Tests). UltraMS braucht auf einem GitHub-Rechner etwa 1 s pro Spektrum, doppelt so lang wie DreaMS mit drei Durchläufen.

**Was das bedeutet:**
- **Ein besserer Vorhersager ist kein besserer Rauschdetektor.** UltraMS kennt Spektren viel besser als DreaMS, findet Rauschen aber nicht besser. Die Grenze der Stufe 1 scheint weniger im Modell als in der Aufgabe zu liegen: Schwache echte Peaks und Rauschen sehen sich ähnlich, und die Intensität trägt den größten Teil des Signals.
- **UltraMS lohnt sich für das, was DreaMS nicht kann:** Negativmodus und m/z bis 2.000. Im Positivmodus bleibt DreaMS der Standard: gleich gut oder besser, doppelt so schnell, halb so groß, und die Bereinigungsregel ist auf DreaMS angepasst.
- **Noch offen:** eine Bereinigungsregel auf UltraMS-Bits (nötig für `clean` im Negativmodus).

### 7.5 Lauf 10: Stufe 2, passt das Spektrum zur angegebenen Struktur? (10. Dezember 2026)

Stufe 1 fragt, ob ein Spektrum für sich allein plausibel ist. Stufe 2 fragt, ob es zu der Struktur passt, unter der es gespeichert ist: die zweite Achse der Vierfeldertafel in [Abschnitt 6](#6-der-ansatz-von-peakperplexity). Lauf 10 prüft Stufe 2 und ihre Kombination mit Stufe 1. Nichts wurde neu trainiert; beide Teile liefen auf kostenlosen Rechnern (15 und 19 Minuten). Details: [`results/stage2/summary.md`](results/stage2/summary.md) (10a), [`results/stage2_library/summary.md`](results/stage2_library/summary.md) (10b), [Prüfung von Hand](results/stage2_library/hand_check.md); Skripte: [`flare_ref.py`](scripts/flare_ref.py), [`stage2_benchmark.py`](scripts/stage2_benchmark.py), [`stage2_library.py`](scripts/stage2_library.py).

**Zwei Signale für Stufe 2:**
- **FLARE** ([FLARE.Net](https://github.com/Agredo/FLARE.Net), INT8-Modell, 7 MB) bewertet, wie gut die Atome einer Struktur die Peaks erklären.
  - Seine Werte sind nur innerhalb eines Spektrums vergleichbar. Das Signal ist deshalb ein *Rang*: das Perzentil der angegebenen Struktur unter bis zu 255 Kandidatenstrukturen mit derselben Summenformel (die Formel-Kandidaten von MassSpecGym, nur andere Grundgerüste).
  - Die hier verwendete Python-Portierung liefert die Referenzergebnisse von FLARE.Net: identische Eingaben bei 40 von 40 Spektren, Werte innerhalb der INT8-Toleranz, 40 von 40 Mal derselbe beste Kandidat.
- **Erklärte Intensität**, ohne Modell: der Anteil der Intensität, den Teilformeln der angegebenen Summenformel samt Addukt erklären können (10 ppm, Fragmente ± ein Wasserstoff, 13C-Isotopenpeaks). Das ist die beste von 24 Einstellungen, auf der Hälfte der Daten gewählt und auf der anderen Hälfte bestätigt. Fragmente einer zweiten, mit isolierten Verbindung sollten sich meist nicht erklären lassen.

**Ein fairer Test.** FLARE wurde auf dem Trainingsteil von [MassSpecGym](https://github.com/pluskal-lab/MassSpecGym) trainiert, der großteils aus MassBank, MoNA und GNPS stammt. Dessen Testteil ist von jedem Trainingsmolekül mindestens 10 Strukturänderungen entfernt. Lauf 10a prüft deshalb auf dem Testteil; eine Stichprobe aus dem Trainingsteil zeigt, wie viel besser FLARE auf Spektren aussieht, die es kennt.

**Lauf 10a: eingebaute Fehler in MassSpecGym** (3.000 Spektren aus dem Testteil, 1.500 aus dem Trainingsteil; jedes behält Summenformel, Addukt und Präkursor):

| Eingebauter Fehler | Signal | Unbekannte Moleküle: AUC | Erkannt bei 5 % Fehlalarmen | Bekannte Moleküle: AUC | Erkannt |
|---|---|---|---|---|---|
| falsche Struktur: zufälliger Kandidat mit derselben Formel | FLARE-Perzentil | 0,85 | 37 % | 0,97 | 82 % |
| falsche Struktur: der Kandidat, der der richtigen am ähnlichsten ist (Median-Tanimoto 0,62) | FLARE-Perzentil | 0,65 | 11 % | 0,77 | 21 % |
| chimäres Spektrum: zweite Verbindung bei 25 / 50 / 100 % | erklärte Intensität | 0,73 / 0,74 / 0,76 | 10 / 19 / 29 % | – | – |
| chimäres Spektrum: zweite Verbindung bei 25 / 50 / 100 % | FLARE-Perzentil der richtigen Struktur | 0,57 / 0,58 / 0,59 | 8 / 9 / 10 % | – | – |

*Chimär: Die Peaks einer zweiten Verbindung mit höchstens 1 Da entferntem Präkursor und anderer Formel werden beigemischt, ihr Basispeak bei 25, 50 oder 100 % des Basispeaks der ersten (1.966 Paare). AUC-Intervalle: [Zusammenfassung](results/stage2/summary.md).*

![FLARE-Perzentil der richtigen Struktur, einer zufälligen falschen und der ähnlichsten falschen Struktur, für Moleküle, die FLARE nicht kennt und die es kennt](results/stage2/figures/wrong_structure.png)

![Erklärte Intensität und FLARE-Perzentil für saubere und chimäre Spektren](results/stage2/figures/chimeric.png)

- **FLARE findet grob falsche Strukturen, ähnliche kaum.**
  - Die richtige Struktur steht bei 22,8 % der unbekannten Spektren auf Platz 1 von etwa 255 Kandidaten, ungefähr das, was die FLARE-Autoren berichten.
  - Eine zufällige falsche Struktur wird in 37 % der Fälle erkannt.
  - Eine Struktur, die der richtigen ähnelt, wird nur in 11 % der Fälle erkannt. Das ist die typische echte Verwechslung, etwa ein Stellungsisomer.
- **Auf Spektren, die es kennt, sieht FLARE viel besser aus:** 82 % statt 37 %. Auf MassBank und GNPS, die großteils in seinen Trainingsdaten stecken, wird es also besser aussehen, als es ist.
- **Chimäre Spektren bleiben schwer.**
  - FLARE ignoriert Peaks, die die Formel nicht erklären kann, und bemerkt sie deshalb kaum.
  - Die erklärte Intensität erkennt 10 bis 29 %, über m/z 500 fast keine (4,5 % bei der zweiten Verbindung mit 50 %): Die Teilformeln einer größeren Formel erklären die meisten fremden Peaks zufällig mit.
  - Eine engere Toleranz (3 oder 5 ppm) hilft nicht, weil sie richtige Spektren mit Massenfehlern über 5 ppm unter die Schwelle drückt.

**Lauf 10b: MassBank und GNPS, gegen unabhängige Belege.**
- **Bewertet:** 55.701 hochauflösende Spektren, deren Präkursor zu Summenformel und Addukt passt (51.663 aus MassBank, 4.038 aus GNPS), mit vier Signalen:
  - FLARE gegen bis zu 128 Kandidaten mit derselben Formel (Stufe 2);
  - erklärte Intensität (ohne Modell);
  - Intensität bei Massen, die kein Fragment der Verbindung haben kann (ohne Modell; neu in `check`, [Abschnitt 9.2](#92-onnx-modelle-und-net));
  - die Markierungen von Stufe 1 aus den Läufen 7 und 8 (mindestens ein starker Peak markiert).
- **Schwellen:** 5 % Fehlalarme auf richtigen, unbekannten Spektren (Lauf 10a); für unmögliche Massen 10 % der Intensität.
- **Belege ganz ohne Modell:** die Spektren derselben Verbindung mit demselben Addukt von *anderen* Beiträgern bei *ähnlicher Kollisionsenergie* (höchstens Faktor 2 auseinander; normierte Energien in eV umgerechnet; Ionenfallen-CID ausgelassen).
  - Ein Spektrum *stimmt überein*, wenn sein bester Kosinus zu mindestens zwei solchen Spektren mindestens 0,7 beträgt (20.215 Spektren).
  - Es *passt zu keinem*, wenn der beste Kosinus unter 0,3 liegt (837 Spektren).

| Signal | AUC: passt zu keinem gegen stimmt überein | Markiert unter übereinstimmenden Spektren | Markiert unter Spektren, die zu keinem passen |
|---|---|---|---|
| Intensität bei unmöglichen Massen (ohne Modell) | 0,64 | 0,1 % | **17,9 %** |
| erklärte Intensität (ohne Modell) | 0,68 | 2,8 % | **29,9 %** |
| FLARE-Perzentil (Stufe 2) | 0,65 | 0,7 % | 3,1 % |
| vom Modell markierte starke Peaks (Stufe 1) | 0,57 | 20,0 % | 31,8 % |

| Stufe 1: Spektrum plausibel? | Stufe 2: passt zur Struktur? | Spektren | Mit unabhängigem Beleg | Davon passt zu keinem anderen Beiträger |
|---|---|---|---|---|
| plausibel | passt | 41.762 | 18.916 | 2,9 % |
| plausibel | passt nicht | 570 | 149 | 11,4 % |
| unplausibel | passt | 13.036 | 5.052 | 5,1 % |
| unplausibel | passt nicht | 333 | 73 | 12,3 % |

![Anteil der Spektren, die zu keinem Spektrum derselben Verbindung von anderen Beiträgern bei ähnlicher Energie passen, je Feld aus Stufe 1 × Stufe 2](results/stage2_library/figures/four_fields.png)

- **Die Prüfungen ohne Modell sind die stärksten Signale.**
  - Die Intensität bei unmöglichen Massen markiert 0,1 % der Spektren, die mit anderen Beiträgern übereinstimmen, und 17,9 % derer, die zu keinem passen, also etwa 160-mal so oft.
  - Die erklärte Intensität markiert 10-mal so oft (2,8 % gegen 29,9 %).
- **FLARE liefert ein schwächeres Signal:** 4-mal so oft (0,7 % gegen 3,1 %). Bei Verbindungen außerhalb seiner Trainingsdaten gibt es keine Anreicherung (2,4 % gegen 2,4 %, allerdings nur 41 Spektren, die zu keinem passen). Ein Teil seines Signals auf diesen Bibliotheken kommt also vielleicht aus dem, was es kennt.
- **Die Kombination mit Stufe 1 bringt nichts.**
  - Spektren, die beide Stufen markieren, passen etwa so oft zu keinem anderen Beiträger wie Spektren, die nur Stufe 2 markiert (12,3 % und 11,4 %, gegen 2,9 % ohne Markierung).
  - Stufe 1 allein ergibt 5,1 %.
  - In einer ersten Fassung, ohne Abgleich der Energien, sah die Kombination besser aus (30,7 % gegen 5,9 %). Das meiste davon kam von unterschiedlichen Kollisionsenergien, die Spektren auch für Stufe 1 unplausibel wirken lassen.
- **Nur bei ähnlicher Energie zu vergleichen ist wichtig:** Es beseitigt 64 % der scheinbaren Abweichungen (2.302 → 837).
- **Von Hand geprüft:** die 26 Spektren, die FLARE am niedrigsten einstuft und die bei ähnlicher Energie zu keinem anderen Beiträger passen, alle aus MassBank ([Prüfung von Hand](results/stage2_library/hand_check.md)).
  - 24 zeigen ein echtes oder sehr wahrscheinliches Problem:
    - 13 gehören sehr wahrscheinlich zu einer anderen Verbindung, etwa Phenylbutazon und Simazin eines Beiträgers und Dodecylamin eines anderen (unten). Ihr Präkursor passt, deshalb können die Prüfungen aus Lauf 8 sie nicht sehen.
    - 4 Tyramin-Spektren haben keinen Präkursor, nur ein fremdes Ion.
    - 7 sind Rauschspektren oder haben verschobene Massen.
  - 2 sind unklar. Kein Fehlalarm durch Kollisionsenergien ist übrig.

![Zwei markierte Bibliotheksspektren (oben) gegen das Spektrum derselben Verbindung eines anderen Beiträgers bei ähnlicher Energie (unten)](results/stage2_library/figures/examples.png)

*Links: Phenylbutazon bei 40 eV von zwei Beiträgern, beide QTOF. Die beiden Spektren teilen kein Fragment (Kosinus 0,02); FLARE stuft die angegebene Struktur unter etwa 95 % der Kandidaten ein. Rechts: „Dodecylamin“ zeigt eine Reihe von Iminium-Ionen (CnH2n+2N+, Basispeak 114,13), wie sie ein sekundäres oder tertiäres Amin gäbe; das primäre Amin ergibt Alkylkationen (43,05, 57,07, 71,09). Blaue Peaks lassen sich durch die Formel erklären; die Formel allein kann diese Fälle also nicht unterscheiden.*

**Was das bedeutet.**
- Um fehlerhafte Bibliotheksspektren zu finden, wirken die billigen Prüfungen ohne Modell am besten. Die Intensität bei unmöglichen Massen ist sehr spezifisch und gehört jetzt zu `check` (.NET); die erklärte Intensität findet mehr.
- FLARE ergänzt, was keine Prüfung ohne Strukturmodell sehen kann: Spektren, die unter einer anderen Verbindung gespeichert sind, deren Präkursor und Massen aber trotzdem passen. Als Filter ist es schwach. Es liefert eine geordnete Liste zum Anschauen, kein Urteil.
- Die Idee der Vierfeldertafel (Stufe 1 × Stufe 2) hält den unabhängigen Belegen nicht stand: Hier fügt Stufe 1 der Stufe 2 nichts hinzu.

**Grenzen.**
- „Passt zu keinem“ umfasst auch andere Geräte und Energieskalen; die Umrechnung normierter Energien ist nur ungefähr.
- FLARE kennt die meisten Verbindungen der Bibliotheken; außerhalb seiner Trainingsdaten sind die Belege dünn (41 Spektren).
- Die Kandidaten stammen über MassSpecGym aus PubChem, nicht aus den Verbindungen, die eine Bibliothek tatsächlich verwechseln könnte.
- Die Schwellen stammen aus MassSpecGym (Orbitrap und QTOF, [M+H]+ und [M+Na]+).
- Stufe 2 und die erklärte Intensität sind noch nicht in .NET: FLARE.Net gibt es, aber `check` bräuchte eine kompakte Datei mit Kandidaten je Summenformel.

### 7.6 Lauf 9: Hilft die Bereinigung bei der Bibliothekssuche? (10. Dezember 2026)

Die entscheidende praktische Frage für `clean`: Wird die richtige Verbindung öfter gefunden, wenn die Spektren bereinigt sind? Lauf 9 braucht keinen neuen Modelllauf. Er nutzt die Bits aus den Läufen 7 und 8 und dauerte je Teil etwa 15 Minuten auf einem kostenlosen Rechner. Details: [`results/search/summary.md`](results/search/summary.md); Skript: [`scripts/search_benchmark.py`](scripts/search_benchmark.py).

- **Suche:**
  - Mit Präkursor-Filter: Eine Anfrage wird mit allen Bibliotheksspektren verglichen, deren Präkursor höchstens 0,02 Da entfernt liegt.
  - Offene Suche: Jedes Bibliotheksspektrum ist Kandidat (Spektren in Fenster von 0,02 Da eingeteilt).
  - Eine Anfrage gilt als erkannt, wenn die richtige Verbindung (erster Block des InChIKey) auf Platz 1 steht. Nur hochauflösende Spektren, und nur Anfragen, deren Verbindung in der Bibliothek ist.
- **Drei Ähnlichkeitsmaße:**
  - Kosinus der Wurzel der Intensitäten;
  - Entropie-Ähnlichkeit (Li et al. 2021);
  - binärer Kosinus, bei dem jeder Peak gleich zählt (wie beim Zählen übereinstimmender Peaks).
- **Drei Paarungen:**
  - MassBank über Labore hinweg: jedes Spektrum gegen die Spektren der *anderen* Beiträger;
  - GNPS-Spektren als Anfragen gegen MassBank;
  - MassBank-Spektren gegen GNPS als (rohe) Bibliothek.
- **Varianten:**
  - roh;
  - `clean` mit dem Modell (`--max-noise` 0,5 für MassBank, 0,9 für GNPS);
  - pro Spektrum gleich viele Peaks entfernt, aber die *schwächsten* (nur Intensität);
  - gleich viele zufällig entfernt;
  - `clean` nur auf einer Seite.

| Suche | Paarung | Maß | Erkannt, roh | `clean` (Modell) | Gleich viele schwächste Peaks entfernt | Gleich viele zufällige Peaks entfernt |
|---|---|---|---|---|---|---|
| mit Präkursor-Filter | MassBank über Labore hinweg (6.000) | Kosinus / Entropie / binär | 88,4 / 89,3 / 88,5 % | −0,1 / −0,2 / −0,3 | −0,1 / −0,3 / −0,1 | −0,6 / −0,7 / −1,0 |
| mit Präkursor-Filter | GNPS gegen MassBank (3.210) | Kosinus / Entropie / binär | 84,1 / 86,4 / 80,4 % | −0,1 / +0,4 / **+1,3** | −0,2 / +0,5 / **+2,1** | −0,9 / −1,9 / −0,7 |
| mit Präkursor-Filter | MassBank gegen GNPS (6.000) | Kosinus / Entropie / binär | 86,7 / 88,5 / 85,2 % | −0,2 / −0,3 / **+0,7** | −0,2 / −0,3 / **+0,8** | −0,9 / −0,9 / −0,5 |
| offen | MassBank über Labore hinweg (3.000) | Kosinus / binär | 59,4 / 58,4 % | −0,4 / −0,4 | −0,3 / +0,5 | −1,5 / −3,1 |
| offen | GNPS gegen MassBank (3.000) | Kosinus / binär | 53,1 / 46,1 % | +0,1 / **+4,4** | +0,2 / **+5,0** | −1,9 / −4,2 |
| offen | MassBank gegen GNPS (3.000) | Kosinus / binär | 46,5 / 40,2 % | −0,3 / **+1,9** | −0,1 / **+2,1** | −1,5 / −1,7 |

*Änderungen in Prozentpunkten gegenüber roh; Zahl der Anfragen in Klammern. Fett: Das 95-%-Bootstrap-Intervall schließt null aus und die Änderung ist positiv. Intervalle in der Abbildung und den Details.*

![Änderung der erkannten Anfragen gegenüber rohen Spektren, je Variante, Paarung und Maß, mit 95-%-Intervallen](results/search/figures/search.png)

- **Mit den üblichen Maßen: nein.** Mit Kosinus- und Entropie-Ähnlichkeit ändert die Bereinigung nicht, wie oft die richtige Verbindung auf Platz 1 steht: Alle Änderungen liegen innerhalb eines halben Prozentpunkts, im kuratierten MassBank, im rohen GNPS und über beide hinweg, mit und ohne Präkursor-Filter.
- **Wo jeder Peak zählt und rohe Spektren beteiligt sind, hilft die Bereinigung.** Mit binärem Kosinus und GNPS auf einer der beiden Seiten gewinnt die Bereinigung 0,7 bis 4,4 Punkte, am meisten in der offenen Suche (GNPS-Anfragen gegen MassBank: 46,1 % → 50,5 %). Der Gewinn kommt aus der Bereinigung der *Bibliothek*: Nur die Anfragen zu bereinigen hilft nicht, weil das alle Werte einer Anfrage gleichermaßen senkt.
- **Aber das Modell ist nicht besser als die Intensität.** Gleich viele der *schwächsten* Peaks zu entfernen bringt überall genauso viel oder etwas mehr. Für die Suche fügen die Bits einer Intensitätsschwelle nichts hinzu.
- **Die entfernten Peaks sind die richtigen.** Gleich viele Peaks zufällig zu entfernen kostet 0,5 bis 4 Punkte; beide Verfahren nehmen also Peaks weg, die weniger zählen als durchschnittliche.

**Was das bedeutet.**
- Für die Suche mit den üblichen Maßen braucht man `clean` nicht.
- Für Verfahren, die Peaks zählen (binäre Ähnlichkeit, Mindestzahl übereinstimmender Peaks wie in molekularen Netzwerken), hilft die Bereinigung, wenn rohe Spektren wie aus GNPS beteiligt sind. Das Entfernen der schwächsten Peaks ist aber genauso gut und braucht kein Modell.
- Der Wert des Modells liegt woanders: in den Markierungen starker, unplausibler Peaks (Lauf 8). Die Prüfungen ohne Modell sind bisher der nützlichste Teil.

**Grenzen.**
- 6.000 zufällig gewählte Anfragen je Paarung mit Präkursor-Filter (bei GNPS alle 3.210 erkennbaren), 3.000 in der offenen Suche.
- Anfragen derselben Verbindung bei mehreren Kollisionsenergien sind nicht unabhängig.
- Schwellen wie in Lauf 5 empfohlen; molekulare Netzwerke selbst (modifizierter Kosinus zwischen verschiedenen Verbindungen) wurden nicht geprüft.

### 7.7 Lauf 8: die ganze MassBank-Bibliothek und eine Prüfliste (9. Dezember 2026)

Lauf 8 macht für MassBank, was Lauf 7 für GNPS gemacht hat: jedes brauchbare Spektrum (63.117 von 118.839 Einträgen; positiver Modus, Ladung 1, Präkursor-m/z ≤ 1.000), 1.992.415 Peaks, drei Durchläufe pro Fenster, 20 parallele Jobs, insgesamt 28 Minuten (0,35 s pro Spektrum). Danach stellt ein neues Skript beide Bibliotheken nebeneinander, mit zwei Prüfungen, die **das Modell gar nicht benutzen**. So lässt sich sehen, ob die Markierungen auf echte Fehler zeigen. Details: [`results/run8/library/summary.md`](results/run8/library/summary.md) und [`results/review/summary.md`](results/review/summary.md); Skripte: [`scripts/library_report.py`](scripts/library_report.py), [`scripts/review_list.py`](scripts/review_list.py).

| `--max-noise 0.9` | GNPS-Kernbibliothek (Lauf 7) | MassBank (Lauf 8) |
|---|---|---|
| Spektren | 12.194 | 63.117 |
| Entfernte Peaks | 25,6 % | 5,5 % |
| Ihr Anteil an der Gesamtintensität | 2,4 % | 0,4 % |
| Starke Peaks (ab 5 %) zur Prüfung markiert | 7,8 % (in 3.991 Spektren) | 4,0 % (in 16.556 Spektren) |
| Spektren mit einem Peak mehr als 1 Da über dem Präkursor | 58 % | 8,7 % |

- **MassBank ist kuratiert, und das sieht man.** Es gibt überhaupt keine Peaks unter 0,1 % (MassBank speichert Intensitäten von 1 bis 999), das mittlere Spektrum verliert nichts, und Peaks über dem Präkursor sind selten. Orbitrap- und QTOF-Spektren verlieren 2,4 % bzw. 4,0 % ihrer Peaks.
- **Nicht für Triple-Quadrupole.** Ihre Spektren verlieren 32 % ihrer Peaks, und die Spitze der Liste „meistes Rauschen“ besteht nur aus solchen Spektren (z. B. Atropin, 21 von 22 Peaks). Wie in Lauf 5 festgestellt: Für sie ist die Regel nicht gemacht.

![Links: Anteil der entfernten Peaks pro MassBank-Spektrum (--max-noise 0.9), nach Geräteklasse. Rechts: Anteil der entfernten oder markierten Peaks, nach relativer Intensität](results/run8/library/figures/library_overview.png)

**Sind markierte Spektren wirklich fehlerhaft? Zwei Prüfungen ohne Modell.**

1. **Passt die Präkursor-m/z zur angegebenen Verbindung und zum Addukt?**
   - Die erwartete m/z kommt aus der Summenformel, sonst aus der Struktur (SMILES/InChI, über RDKit), plus dem Addukt (aus dem Eintrag, bei GNPS vom Ende des Namens).
   - Die Toleranz ist 0,03 Da + 30 ppm, bzw. 0,6 Da bei niedrig auflösenden Geräten und bei Präkursoren mit höchstens einer Nachkommastelle. Die Ladung ergibt sich aus dem Addukt ([M+2H] ist doppelt geladen); Angaben aus dem negativen Modus werden übersprungen.
   - Nicht als Fehler gezählt: der M+2- oder M+4-Isotopenpeak bei Verbindungen mit Chlor oder Brom (oft mit Absicht gewählt), ein dauerhaftes Kation mit der Angabe [M+H]+, und eine markierte Verbindung (z. B. d5), deren Summenformel die Markierung nicht enthält. Diese werden getrennt aufgelistet.
2. **Gibt es einen starken Peak (ab 5 %) mehr als 10 Da über dem Präkursor?** So ein Peak kann kein Fragment dieses Präkursors sein.

| Vom Modell markierte starke Peaks | GNPS: Spektren | Präkursor-m/z passt nicht | starker Peak weit über dem Präkursor | MassBank: Spektren | Präkursor-m/z passt nicht | starker Peak weit über dem Präkursor |
|---|---|---|---|---|---|---|
| keine | 8.203 | 4,1 % | 1,3 % | 46.561 | 0,07 % | 0,18 % |
| 1–9 | 3.693 | 8,2 % | 8,4 % | 16.474 | 0,41 % | 2,7 % |
| 10 oder mehr | 298 | 11,9 % | 46,3 % | 82 | 9,3 % | 11,0 % |

*Die Präkursor-Prüfung braucht eine Summenformel oder Struktur und ein lesbares Addukt; das gilt für 74 % der GNPS-Spektren und 96 % der MassBank-Spektren.*

![Anteil der Spektren, die die zwei Prüfungen ohne Modell nicht bestehen, nach Zahl der vom Modell markierten starken Peaks; links GNPS, rechts MassBank](results/review/figures/review_checks.png)

- **Ja, die Markierungen zeigen auf echte Probleme.** Spektren mit zehn oder mehr markierten starken Peaks fallen bei den unabhängigen Prüfungen viel öfter durch:
  - in MassBank 126-mal so oft beim Präkursor und 62-mal so oft bei Peaks weit darüber;
  - in GNPS 2,9- und 36-mal so oft.
  
  Das Modell hat die angegebene Verbindung und das Addukt nie gesehen.
- **Aber nicht alle.** Die meisten markierten Spektren bestehen beide Prüfungen. Sie können trotzdem falsch sein (eine falsche Verbindung mit passender Masse) oder einfach ungewöhnlich: Carotinoide wie Lycopin haben 20 bis 26 markierte Peaks und bestehen beide Prüfungen.
- **Und viele Fehler in den Metadaten übersieht das Modell.** Von den Präkursor-Fehlern liegen in GNPS 258 von 480 und in MassBank 33 von 105 in Spektren ganz ohne Markierung. Das passt zu den Läufen 1 bis 4, in denen falsche Präkursoren nicht erkannt wurden; dafür ist die Massenprüfung das richtige Werkzeug.

**Die Prüfliste** ([`results/review/review_list.csv`](results/review/review_list.csv)) enthält 415 Spektren (GNPS 333, MassBank 82). Jedes hat mindestens einen markierten starken Peak und entweder zwei übereinstimmende Signale oder zehn oder mehr markierte Peaks. 198 haben zwei oder mehr Signale. Beispiele:

- **GNPS, falsche oder verunreinigte Spektren:**
  - *Linarin* (CCMSLIB00010012058) und *Vanillinsäure* (CCMSLIB00010012057): Der Präkursor passt, aber 101 bzw. 85 starke Peaks sind markiert, und 81 bzw. 150 starke Peaks liegen weit über dem Präkursor (Abbildung unten, Mitte).
  - *Scytophycin B* (CCMSLIB00000424861): Der Präkursor m/z 770,486 liegt 50 Da unter dem erwarteten [M+H]+ (820,521), und 45 starke Peaks sind markiert (Abbildung unten, oben).
- **MassBank:**
  - 54 Glykan-Spektren der Universität Fukuyama geben Präkursoren an, die etwa 149 Da über dem [M+H]+ ihrer Summenformel liegen (z. B. 863 statt 714,3). Das sieht nach einer Derivatisierung aus, die in Summenformel und Struktur fehlt.
  - Ein Cluster-Ion von *L-Asparaginsäure* ([2M+2Na−3H]⁺, MSBNK-mFam-MC21_000750) hat 25 markierte starke Peaks bis m/z 930, weit über seinem Präkursor bei 309.

![Drei Spektren aus dem GNPS-Teil der Prüfliste: Präkursor passt nicht (oben; gestrichelt: angegebener Präkursor, strichpunktiert: aus Verbindung und Addukt erwartet), viele starke Peaks über dem Präkursor (Mitte), nur viele markierte Peaks (unten)](results/review/figures/review_examples_gnps_library.png)

![Drei Spektren aus dem MassBank-Teil der Prüfliste: Glykan mit einem Präkursor 149 Da über seiner Summenformel (oben), Asparaginsäure-Cluster mit starken Peaks weit über dem Präkursor (Mitte), Lycopin mit vielen markierten Peaks, aber ohne weiteres Signal (unten)](results/review/figures/review_examples_massbank_library.png)

**Befunde in den Metadaten aller Spektren, markiert oder nicht** ([`results/review/metadata_issues.csv`](results/review/metadata_issues.csv), 7.125 Zeilen). Sie stammen allein aus der Massenprüfung; die Spektren selbst können in Ordnung sein.

| | GNPS | MassBank |
|---|---|---|
| Präkursor-m/z passt nicht zu Verbindung und Addukt | 399 | 88 |
| Präkursor-m/z passt stattdessen zu einem anderen üblichen Addukt (z. B. [M+NH4]+ statt [M+H]+) | 76 | 17 |
| M+1-Isotopenpeak als Präkursor | 5 | 0 |
| Dauerhaftes Kation mit der Angabe [M+H]+ (passt zu [M]+) | 344 | 10 |
| Markierte Verbindung, Markierung fehlt in der Summenformel | 0 | 10 |
| Feld für die exakte Masse passt nicht zur Summenformel | nicht angegeben | 6.176 |
| *Nicht gezählt: M+2/M+4-Isotopenpeak einer Cl/Br-Verbindung als Präkursor* | *38* | *21* |

- **MassBank:**
  - **Feld für die exakte Masse.** 6.166 Einträge, fast alle von RIKEN (4.483) und RIKEN ReSpect (1.673), speichern dort die mittlere Molmasse. Gelsenicin zum Beispiel hat dort 326,396 statt 326,163. Für die Spektren ist das harmlos, aber jedes Werkzeug, das aus diesem Feld eine m/z berechnet, liegt 0,1 bis 0,6 Da daneben.
  - **Falsches Addukt.** Pestizid-Spektren von Waters sind als [M+H]+ angegeben, ihre Präkursoren passen aber zu [M+NH4]+ (Phenmedipham: 318,2; [M+NH4]+ 318,1; [M+H]+ 301,1).
  - **Präkursor um eins zu hoch.** Triple-Quadrupol-Spektren der Keio-Universität geben ganzzahlige Präkursoren um eins zu hoch an (Carnitin 163, [M+H]+ 162,1).
  - **Präkursor einer anderen Verbindung.** Sieben *Desoxyguanosin*-Spektren der Eawag haben ihren Präkursor bei 186,091, obwohl [M+H]+ bei 268,104 liegt.
- **GNPS:** Ein Spektrum der Gold-Bibliothek namens *4-Aminobutanoat* (GABA, CCMSLIB00005884701) hat seinen Präkursor bei m/z 104,107, der m/z von Cholin, nicht von GABA (104,071). Das Spektrum ist überwiegend Cholin (mit seinem Fragment bei 60,081) plus schwache GABA-Ionen: Beide wurden zusammen isoliert.

**Prüfung von Hand** ([`results/review/hand_check.md`](results/review/hand_check.md), [`hand_check.csv`](results/review/hand_check.csv), [`scripts/hand_check.py`](scripts/hand_check.py)). Danach wurde jeder MassBank-Befund im Eintrag angesehen (angegebener Präkursor, Präkursor-Typ, Summenformel, Struktur, Peaks). GNPS-Befunde wurden nach Regeln sortiert, die vorher von Hand an Beispielen geprüft wurden, bei einigen Spektren auch auf der GNPS-Seite des Spektrums.

- **Die Befunde in den Metadaten halten.** In MassBank sind 123 der 125 Präkursor-Befunde aus dem Eintrag eindeutig; 2 bleiben plausibel (eine mögliche Kalibrierverschiebung, eine Abweichung von 0,095 Da). Alle 6.176 Befunde zur exakten Masse halten. In GNPS sind 718 der 949 Spektren mit Befunden bestätigt.
- **Die Prüfliste hält, wo zwei Signale übereinstimmen.** Von ihren 198 Spektren mit zwei oder mehr Signalen sind 122 bestätigt und 75 plausibel. Für die 215 Spektren mit nur den Markierungen des Modells gibt es keinen unabhängigen Beleg (z. B. die Carotinoide).
- **Die Prüfung von Hand hat die Massenprüfung korrigiert.** Die erste Fassung behandelte [M+2H] und [M+H+Na] als einfach geladen und las einige Angaben wie „M+H-H20“ falsch; nach der Korrektur sanken die GNPS-Präkursor-Befunde von 506 auf 480.
- **Und sie hat manche Markierungen erklärt.** 22 Peptid-Spektren in GNPS sind als [M+H]+ angegeben, ihr Präkursor ist aber zwei- oder dreifach geladen. Die Peaks über ihrem Präkursor sind gewöhnliche Fragmente; dort zeigen die Markierungen des Modells auf die falsche Ladung in den Metadaten, nicht auf Rauschen.
- **Starke Peaks über dem Präkursor** sind in 55 GNPS- und 6 MassBank-Spektren eindeutig unmöglich als Fragmente (z. B. das [M+Na]+, das zusammen mit dem [M+H]+ eines Lipids isoliert wurde). In 89 weiteren GNPS-Spektren sind sie nur dann unmöglich, wenn der Präkursor einfach geladen ist, was die Metadaten nicht belegen.

**Grenzen.**

- *Bestätigt* heißt: Die Unstimmigkeit ist aus dem Eintrag oder den Peaks eindeutig, nicht, dass der richtige Wert bekannt ist.
- Die Massenprüfung ist nur so gut wie die Metadaten, die sie lesen kann. Sie kann 26 % der GNPS-Spektren nicht prüfen (keine brauchbare Struktur oder kein Addukt), und Cluster-Ionen wie [2M+…] überspringt sie.
- Den Betreibern der Bibliotheken wurde noch nichts gemeldet. Entwürfe für MassBank (GitHub-Issues) und GNPS gibt es, sie liegen aber nicht in diesem Repository und sind nicht verschickt.

**In .NET:** Beide Prüfungen ohne Modell gibt es als `peakperplexity check` ([Abschnitt 9.2](#92-onnx-modelle-und-net)), mit einem Bericht je Bibliothek für Kuratoren: [MassBank](results/review/check_massbank.md) und [GNPS](results/review/check_gnps.md), Befunde nach Quelle gruppiert.

### 7.8 Lauf 7: die ganze GNPS-Kernbibliothek (9. Dezember 2026)

Der erste Lauf über eine ganze Bibliothek: jedes verwendbare Spektrum der GNPS-Kernbibliothek (12.194 von 16.032; positiver Modus, Ladung 1, Präkursor-m/z ≤ 1.000), 1.306.703 Peaks, bewertet mit drei Durchläufen pro Fenster. 20 parallele Jobs auf GitHub, 0,77 s pro Spektrum, kein Zeitlimit überschritten. Details: [`results/run7/library/summary.md`](results/run7/library/summary.md); eine Zeile pro Spektrum, mit dem, was `clean` entfernen und markieren würde: [`results/run7/library/spectra.csv`](results/run7/library/spectra.csv). Skript: [`scripts/library_report.py`](scripts/library_report.py).

| | Standard (`--max-noise 0.5`) | `--max-noise 0.9` (empfohlen für rohe Bibliotheken, Lauf 5) |
|---|---|---|
| Entfernte Peaks | 54,1 % | 25,6 % |
| Ihr Anteil an der Gesamtintensität | 4,5 % | 2,4 % |
| Zur Prüfung markierte starke Peaks (ab 5 %) | 15.445 in 3.991 Spektren | 15.445 in 3.991 Spektren |

![Links: Anteil entfernter Peaks pro Spektrum (--max-noise 0.9), nach Geräteklasse. Rechts: Anteil entfernter oder markierter Peaks, nach relativer Intensität](results/run7/library/figures/library_overview.png)

- **Entfernt wird vor allem der schwache Untergrund.** Mit 0,9: 69 % der Peaks unter 0,1 % Intensität, 20 % der Peaks zwischen 0,1 und 1 %, 10 % zwischen 1 und 5 %, und nie ein starker Peak. Das ist ein Viertel aller Peaks, aber nur 2,4 % der Intensität. Die Hälfte der Spektren verliert höchstens 10,7 % ihrer Peaks; Orbitrap-Spektren verlieren 29,7 % aller Peaks, QTOF-Spektren 21,7 %, Ionenfallen 36,8 %.
- **Starke, aber unplausible Peaks.** 15.445 starke Peaks (7,8 % aller starken Peaks) werden zur Prüfung markiert. Ein einzelner markierter Peak sagt wenig: In Lauf 5 waren die meisten davon reproduzierbar. Dutzende in einem Spektrum deuten dagegen auf ein falsches oder verunreinigtes Spektrum. Die extremen Fälle: *Linarin* (Präkursor m/z 593) mit 200 Peaks, 101 davon markiert, viele zwischen m/z 600 und 1.000, weit über seinem Präkursor (Abbildung unten, unten); *Vanillinsäure*, ein Molekül von 168 Da, mit 200 Peaks, 85 davon markiert; ein Spektrum namens *test1*.
- **Peaks über dem Präkursor** sind in GNPS häufig: 7.093 der 12.194 Spektren haben einen Peak mehr als 1 Da darüber (Isotope, Rauschen, andere Substanzen). Von den 298 Spektren mit mindestens zehn markierten starken Peaks haben 70 % einen (alle Spektren: 58 %).

![Drei Spektren aus der GNPS-Kernbibliothek: ein typisches (oben), das mit dem größten Rauschanteil (Mitte; 26 von 28 Peaks entfernt, alle unter 0,5 %) und das mit den meisten markierten Peaks (unten: Linarin, 101 starke Peaks markiert, viele über dem Präkursor)](results/run7/library/figures/library_examples.png)

**Grenzen.** Ob jedes markierte Spektrum wirklich fehlerhaft ist, wurde nicht einzeln geprüft; *markiert* heißt *hier hinsehen*, nicht *falsch*. Die Schwellen stammen aus MassBank und der kleinen echten Wahrheit für GNPS aus Lauf 5.

**Als Nächstes:** dasselbe für MassBank (63.117 verwendbare Spektren) und ein genauerer Blick auf die Spektren mit den meisten markierten Peaks. Beides erledigt in Lauf 8 ([Abschnitt 7.7](#77-lauf-8-die-ganze-massbank-bibliothek-und-eine-prüfliste-9-dezember-2026)).

### 7.9 Lauf 6: achtmal schneller (9. Dezember 2026)

Bisher brauchte jeder Peak einen eigenen Durchlauf durch das Modell: Peak verdecken, Modell raten lassen, nächster Peak. Ein Spektrum mit 30 Peaks kostete 30 Durchläufe (4,2 s pro Spektrum auf einem GitHub-Rechner). DreaMS wurde anders trainiert: Es hat etwa 30 % der Peaks gleichzeitig verdeckt. Lauf 6 prüft, ob die Bewertung das auch kann, also mehrere Peaks pro Durchlauf verdecken und ihre Bits alle aus diesem einen Durchlauf nehmen. Details: [`results/run6/speed_check/summary.md`](results/run6/speed_check/summary.md), Skript: [`scripts/speed_check.py`](scripts/speed_check.py).

**Wie die Peaks gruppiert werden.** Im Modus *i3* werden die Peaks eines Fensters nach m/z sortiert, und jeder dritte Peak wird im selben Durchlauf verdeckt (Peaks 1, 4, 7 … im ersten Durchlauf, 2, 5, 8 … im zweiten, 3, 6, 9 … im dritten). Benachbarte Peaks wie Isotope werden so nie gemeinsam verdeckt, und jeder Durchlauf verdeckt etwa ein Drittel der Peaks, wie im Training. Außerdem getestet: zwei und vier Gruppen (*i2*, *i4*) und drei zufällige Gruppen (*r3*). Alle Modi liefen auf denselben 1.969 Spektren: einer kleineren Mischung aus dem synthetischen Test (150 MassBank- und 60 GNPS-Spektren, jeweils mit ihren verfälschten Kopien) und Replikatgruppen (149 MassBank, 31 GNPS).

| Modus | Zeit pro Spektrum | Schneller um | Größter Verlust an ROC-AUC (10 Tests) | Gleiche Entscheidung von `clean` (MassBank- / GNPS-Replikate) |
|---|---|---|---|---|
| ein verdeckter Peak pro Durchlauf (bisher) | 4,21 s | – | – | – |
| i2 | 0,38 s | 11,1× | 0,002 | 96,6 % / 97,1 % |
| **i3 (neuer Standard)** | 0,53 s | 8,0× | 0,001 | 97,1 % / 97,7 % |
| i4 | 0,67 s | 6,3× | 0,003 | 97,6 % / 98,0 % |
| r3 (zufällig) | 0,53 s | 8,0× | 0,003 | 97,1 % / 97,6 % |

| ROC-AUC | Ein verdeckter Peak pro Durchlauf | i3 |
|---|---|---|
| MassBank: eingefügte Rauschpeaks | 0,950 | 0,955 |
| MassBank: schwache eingefügte Rauschpeaks | 0,944 | 0,944 |
| GNPS: eingefügte Rauschpeaks | 0,836 | 0,835 |
| MassBank-Replikate: Einzelgänger (Regel v1) | 0,829 | 0,829 |
| GNPS-Replikate: Einzelgänger (Regel v1) | 0,832 | 0,834 |
| GNPS: verrauschte Spektren (überraschendster Peak) | 0,735 | 0,831 |

- **Alle vier Modi sind so gut wie die Referenz.** Keine ROC-AUC sinkt um mehr als 0,003, manche steigen sogar leicht.
- **Peak für Peak unterscheiden sich die Zahlen** (i3: mittlere Abweichung 0,87 Bits, Korrelation 0,95), in beide Richtungen, mit einer leichten Verschiebung zu weniger Bits (im Mittel −0,31 Bits). Die Rangfolge bleibt gleich, und `clean` trifft für 97 % der Peaks dieselbe Entscheidung. Ein möglicher Grund für die Verschiebung: Ein Drittel der Peaks zu verdecken ist näher am Training als nur einen.
- **Warum i3 und nicht der schnellste Modus i2:** i3 verdeckt pro Durchlauf etwa ein Drittel der Peaks, wie im Training, und bleibt Peak für Peak näher an der Referenz (Korrelation 0,95 gegen 0,92). i2 wäre noch einmal 1,4-mal schneller.
- **Eine Überraschung:** Bei den rohen GNPS-Spektren wird der Score auf Spektrum-Ebene (der überraschendste Peak) deutlich besser (0,74 → 0,83). Warum, ist noch nicht untersucht.

![Links: Änderung der ROC-AUC gegenüber einem verdeckten Peak pro Durchlauf, für vier Tests und vier Modi; der schattierte Bereich ist ± 0,01. Rechts: Bits pro Peak, Modus i3 gegen die Referenz](results/run6/speed_check/figures/speed_check.png)

**In .NET (Modelle v2).** Der ONNX-Graph nimmt jetzt mehrere verdeckte Positionen pro Zeile (`mask_pos [batch, masks]`); mit einer Position pro Zeile rechnet er genau dasselbe wie die Modelle v1. Geprüft wie v1 ([`onnx/results/verification.md`](onnx/results/verification.md)): gleiche Größen und Genauigkeit (INT8: 117 MB, mittlere Abweichung von PyTorch 0,04 Bits mit einem und mit drei Durchläufen), und .NET stimmt in beiden Modi mit Python-ONNX-Runtime auf 10⁻¹⁴ Bits überein. Auf den fünf DreaMS-Beispielspektren braucht das Kommandozeilenwerkzeug 1,2 s statt 6,2 s; Python-ONNX-Runtime auf 165 Spektren 0,66 s statt 3,29 s pro Spektrum (INT8) und 0,35 s statt 2,62 s (INT4). `--passes 3` ist der neue Standard; mit Modellen v1 fällt das Werkzeug auf einen verdeckten Peak pro Durchlauf zurück. Download: Release [`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2).

**Als Nächstes:** eine ganze Bibliothek bewerten (zuerst die GNPS-Kernbibliothek, dann MassBank) und ansehen, was PeakPerplexity dort findet.

### 7.10 Lauf 5: Hält die Bereinigungsregel auf neuen Daten? (9. Dezember 2026)

Regel v1 wurde an den Replikatgruppen aus Lauf 4 angepasst. Lauf 5 prüft sie unverändert an Replikatgruppen, die sie nie gesehen hat: an den 243 übrigen MassBank-Gruppen (die Geräteklassen kamen im Budget abwechselnd dran: 173 QTOF, 61 Orbitrap, 9 Triple-Quadrupol) und zum ersten Mal an Replikatgruppen aus GNPS. Der synthetische Test wurde weggelassen. Details: [`results/run5/rule_check/summary.md`](results/run5/rule_check/summary.md), [`results/run5/summary.md`](results/run5/summary.md), Skript: [`scripts/rule_check.py`](scripts/rule_check.py).

**Wie die GNPS-Gruppen zustande kamen.** GNPS hat kein Feld für die Kollisionsenergie, aber viele Namen enthalten sie (*TYRAMINE - 20.0 eV M+H*). Eine erste Fassung von Lauf 5 hat das übersehen: 69 ihrer 95 GNPS-Gruppen mischten Energien (20, 30, 40 eV …), sodass Peaks, die nur bei einer Energie entstehen, als Rauschen zählten. Diese Fassung wurde verworfen; die Energie wird jetzt aus dem Namen gelesen. Übrig bleiben 31 GNPS-Gruppen (27 QTOF, 4 Orbitrap; 121 Spektren), meist rohe Spektren mit bis zu 200 Peaks.

| | MassBank (neue Gruppen) | GNPS |
|---|---|---|
| Gruppen | 243 | 31 |
| Reproduzierbare / Einzelgänger-Peaks | 24.288 / 6.849 | 9.398 / 3.729 |
| AUC Intensität allein | 0,79 | 0,78 |
| AUC Bits allein | 0,73 | 0,79 |
| **AUC Regel v1, unverändert** | **0,83** | **0,83** |
| AUC einer an diesen Daten angepassten Regel (kreuzvalidiert) | 0,83 | 0,83 |
| Einzelgänger unter den Peaks unter 0,1 % / 0,1–0,3 % | keine unter 0,1 % / 64 % | 55 % / 36 % |
| `clean` (Standard): entfernte Einzelgänger / reproduzierbare Peaks | 46,9 % / 8,3 % | 88,3 % / 41,8 % |
| … entfernte reproduzierbare *Intensität* | 0,9 % | 2,6 % |
| `clean --max-noise 0.9`: entfernte Einzelgänger / reproduzierbare Peaks | 21,0 % / 1,6 % | 60,8 % / 14,1 % |

- **Die Rangfolge hält.** Auf beiden neuen Datensätzen trennt Regel v1 Einzelgänger und reproduzierbare Peaks so gut wie eine Regel, die an genau diesen Daten angepasst wurde (AUC 0,83 in beiden Fällen, bei MassBank und bei GNPS). Das gilt auch je Gerät (QTOF 0,84 gegen 0,84, Orbitrap 0,82 gegen 0,81). Eine eigene Regel je Gerät ist nicht nötig.
- **Was nicht übertragbar ist, ist die Bedeutung der Wahrscheinlichkeit.** Auf den neuen MassBank-Gruppen bedeutet p(Rauschen) ungefähr, was es sagt (von den Peaks mit p(Rauschen) zwischen 0,9 und 1,0 sind 89 % Einzelgänger). In GNPS sind schwache Peaks viel öfter echt: Von den Peaks unter 0,1 % Intensität (die es in MassBank nicht gibt) sind 45 % reproduzierbar, und zwischen 0,1 und 0,3 % sind nur 36 % Einzelgänger (MassBank: 64 %). Der Standard entfernt deshalb 41,8 % der reproduzierbaren GNPS-Peaks. Sie sind winzig und tragen 2,6 % der reproduzierbaren Intensität, aber sie sind echt.
- **Orbitrap, ein milderer Fall:** Von den Orbitrap-Peaks in MassBank mit p(Rauschen) über 0,8 sind 54 % Einzelgänger (QTOF 87 %).

![Neue MassBank-Gruppen. Links: Anteil entfernter Einzelgänger gegen Anteil entfernter reproduzierbarer Peaks, für Regel v1, Intensität allein und Bits allein, mit drei Einstellungen von clean. Rechts: vorhergesagtes p(Rauschen) gegen den beobachteten Anteil an Einzelgängern, für QTOF und Orbitrap](results/run5/rule_check/figures/rule_check_massbank_replicates.png)

![GNPS-Gruppen, dieselben Diagramme: Die Rangfolge hält (links), aber p(Rauschen) überschätzt das Rauschen (rechts)](results/run5/rule_check/figures/rule_check_gnps_replicates.png)

**Starke Peaks werden jetzt nur noch markiert (`clean` v1.1).** In den 542 Gruppen aus Lauf 4 und 5 hätte Regel v1 385 Peaks mit mindestens 5 % relativer Intensität entfernt. 358 davon waren reproduzierbar, nur 27 Einzelgänger. Seit v1.1 behält `clean` solche Peaks und kann sie zur Prüfung auflisten (`--review`). Das ändert kaum, wie viel Rauschen entfernt wird (neue MassBank-Gruppen: 47,0 % → 46,9 % der Einzelgänger), senkt aber die entfernte reproduzierbare Intensität von 2,8 % auf 0,9 % (GNPS: von 5,3 % auf 2,6 %).

**Welche Einstellung für welche Daten** (Lauf 5, nur neue Gruppen)

| Daten | Einstellung | Entfernte Einzelgänger | Entfernte reproduzierbare Peaks (ihre Intensität) |
|---|---|---|---|
| Kuratierte QTOF-Spektren (wie MassBank) | Standard (`--max-noise 0.5`) | 46 % | 7,2 % (1,0 %) |
| Orbitrap-Spektren | `--max-noise 0.7` | 47 % | 9,2 % (0,4 %) |
| Rohe Bibliotheken mit vielen sehr schwachen Peaks (wie GNPS) | `--max-noise 0.9` | 61 % | 14,1 % (1,3 %) |
| Triple-Quadrupol | `clean` nicht verwenden (die Bits tragen keine Information) | – | – |

**Grenzen**
- Die echte Wahrheit für GNPS ist klein: 31 Gruppen, davon nur 4 Orbitrap. Rohe Orbitrap-Spektren sind damit praktisch ungeprüft.
- *Reproduzierbar* heißt nicht *richtig*: Eine Verunreinigung, die in jeder Wiederholung steckt, zählt als reproduzierbar. Wiederholungen decken nur zufälliges Rauschen auf, keine systematischen Fehler.

**Als Nächstes:** eine größere echte Wahrheit für rohe Spektren (andere Bibliotheken mit technischen Wiederholungen, vor allem Orbitrap); schneller bewerten.

### 7.11 Bereinigungsregel v1: Intensität + Bits (8. Dezember 2026)

*Nachtrag nach Lauf 5 ([Abschnitt 7.10](#710-lauf-5-hält-die-bereinigungsregel-auf-neuen-daten-9-dezember-2026)): Die Regel hält auf neuen Daten; seit `clean` v1.1 werden Peaks ab 5 % Intensität nur noch markiert, nie entfernt.*

Lauf 4 hat gezeigt, dass Intensität und Bits zusammen echtes Rauschen am besten trennen. Dieser Schritt macht daraus eine Regel für `clean`, allein aus den Zahlen von Lauf 4 (kein neuer Bewertungslauf). Details: [`results/cleaning_rule/summary.md`](results/cleaning_rule/summary.md), Skript: [`scripts/cleaning_rule.py`](scripts/cleaning_rule.py).

**Die Regel.** Ein logistisches Modell, angepasst an die 32.648 gelabelten Peaks der 268 Replikatgruppen, gibt jedem Peak eine Rauschwahrscheinlichkeit:

```
p(Rauschen) = 1 / (1 + e^(−z)),   z = −9,03 − 2,72 · log10(relative Intensität) + 0,28 · Bits (exakt)
```

In Worten: Bei einem zehnmal schwächeren Peak ist die Chance (Odds), dass er Rauschen ist, 15-mal so hoch; jedes zusätzliche Bit Überraschung erhöht sie um ein Drittel. Etwa 10 Bits mehr Überraschung wiegen so viel wie ein zehnmal schwächerer Peak. Relative Intensitäten unter 0,1 % zählen als 0,1 %, der kleinste Wert in den MassBank-Daten.

**`clean` entfernt jetzt einen Peak, wenn p(Rauschen) > 0,5 ist oder seine Bits über 14,3 liegen** (schlechter als blindes Raten, die alte Regel). Der zweite Teil ist nötig, weil die Replikatdaten fast keine starken Rauschpeaks enthalten (11 Einzelgänger über 20 % Intensität). Der angepasste Teil entfernt deshalb nie einen starken Peak, egal wie unplausibel er ist.

![Links: Anteil entfernter Einzelgänger gegen Anteil entfernter reproduzierbarer Peaks, für die Regel, die Intensität allein und die Bits allein. Rechts: reproduzierbare und Einzelgänger-Peaks in der Ebene aus Intensität und Bits, mit dem Bereich, den das neue clean entfernt](results/cleaning_rule/figures/cleaning_rule.png)

| Kriterium (echtes Rauschen in den Replikaten, kreuzvalidiert) | Entfernte Einzelgänger | Entfernte reproduzierbare Peaks |
|---|---|---|
| Altes `clean`: Bits > 14,3 | 17,6 % | 1,7 % |
| Relative Intensität < 0,5 % | 22,7 % | 2,5 % |
| Relative Intensität < 1 % | 68,8 % | 24,3 % |
| p(Rauschen) > 0,7 | 28,5 % | 1,5 % |
| p(Rauschen) > 0,7 oder Bits > 14,3 | 31,7 % | 2,8 % |
| **Neues `clean`: p(Rauschen) > 0,5 oder Bits > 14,3** | **48,9 %** | **6,5 %** |

- **Die Bits bringen viel.** Zum gleichen Preis (5 % der reproduzierbaren Peaks entfernt) erwischt die Regel 47 % der Einzelgänger, die Intensität allein 31 %, die Bits allein 28 %.
- **Im Vergleich zum alten `clean`:** Mit p(Rauschen) > 0,7 entfernt die Regel weniger reproduzierbare Peaks (1,5 % gegen 1,7 %) und trotzdem 1,6-mal so viele Einzelgänger. Der Standard 0,5 entfernt knapp die Hälfte der Einzelgänger bei 6,5 % der reproduzierbaren Peaks.
- **Die Wahrscheinlichkeiten sind kalibriert** (auf diesen Daten): Von den Peaks mit p(Rauschen) zwischen 0,5 und 0,6 sind 54 % Einzelgänger, zwischen 0,9 und 1,0 sind es 94 %.

![Ein typisches Replikatspektrum vor dem Bereinigen: entfernte Peaks orange, Peaks, die in keiner anderen Wiederholung vorkommen, eingekreist](results/cleaning_rule/figures/cleaning_example.png)

*Ein typischer Fall (das Spektrum, dessen Anteile entfernter Einzelgänger und entfernter reproduzierbarer Peaks den Gesamtwerten am nächsten liegen): Das neue `clean` entfernt 6 von 46 Peaks, 5 davon Einzelgänger. 5 der 10 Einzelgänger bleiben; 1 von 27 reproduzierbaren Peaks wird entfernt.*

**Wo die Regel über ihre Daten hinausgeht**

| | MassBank | GNPS | GNPS gold |
|---|---|---|---|
| Peaks unter 0,1 % Intensität | 0 % | 26 % | 40 % |
| Saubere Spektren, vom alten `clean` entfernte Peaks | 5,6 % | 23,6 % | 30,4 % |
| Saubere Spektren, vom neuen `clean` entfernte Peaks | 22,4 % | 53,9 % | 69,8 % |
| Entfernte eingefügte Rauschpeaks: alt → neu | 73 → 83 % | 74 → 90 % | 65 → 91 % |
| Entfernte eingefügte *schwache* Rauschpeaks: alt → neu | 68 → 75 % | 73 → 80 % | 68 → 76 % |

- **Überwiegend QTOF.** 200 der 268 Gruppen stammen von QTOF-Geräten (AUC der Regel 0,86). Bei Orbitrap-Spektren (57 Gruppen) entfernt die Regel 54 % der Einzelgänger, aber auch 17 % der reproduzierbaren Peaks; mit `--max-noise 0.7` sind es 36 % und 10 %. Der Grund: Orbitrap-Spektren enthalten viel mehr schwache echte Bruchstücke (18 % ihrer reproduzierbaren Peaks liegen unter 0,5 % Intensität, bei QTOF-Spektren 1 %). Bei Triple-Quadrupolen (11 Gruppen) tragen die Bits keine Information (AUC 0,50), und `clean` entfernt mehr reproduzierbare Peaks (15 %) als Einzelgänger (3 %); dort sollte es nicht verwendet werden.
- **Praktisch ist die Regel ein Intensitätsschnitt, den die Bits verschieben.** In den MassBank-Spektren liegen die 22,4 %, die sie entfernt, nahe am Anteil der Einzelgänger in den Replikatdaten (25 %). In den rohen GNPS-Spektren entfernt sie mehr als die Hälfte der Peaks, weil 26–40 % davon schwächer sind als alles in den MassBank-Daten. Ob das richtig ist, lässt sich ohne echte Wahrheit für GNPS nicht prüfen.
- **Bei eingefügten Peaks ist die Regel allein schlechter als die Bits allein** (MassBank: AUC 0,73 gegen 0,95): Die eingefügten Peaks haben absichtlich die Intensitäten echter Peaks bekommen. Echtes Rauschen ist anders: Es ist schwach. Deshalb kombiniert `clean` beides.

**Als Nächstes**
- Echte Wahrheit über MassBank-QTOF hinaus: Replikatgruppen aus GNPS und aus Orbitrap-Daten, um die Regel zu prüfen und bei Bedarf je Gerät neu anzupassen.
- Schneller bewerten (mehrere maskierte Peaks pro Durchlauf).

### 7.12 Lauf 4 (8. Dezember 2026)

**Was neu war**
- **Strengere Replikatgruppen:** Die Wiederholungen einer Gruppe müssen einander ähneln (Cosinus ≥ 0,7; Mitglieder darunter werden nacheinander entfernt). 268 Gruppen, 1.092 Spektren, 24.541 reproduzierbare und 8.107 Einzelgänger-Peaks (m/z ≥ 50).
- **Exakte Bits** sind jetzt der Haupt-Score für Entscheidungen über einzelne Peaks.
- **GNPS auf Peak-Ebene**, dazu eine kuratierte Teilmenge **„GNPS gold“** (200 Spektren mit der besten Bibliotheksqualität).
- **Höchstens 200 Peaks pro Spektrum** (die intensivsten), und die Jobs werden nach ihrer Zahl an Fenstern verteilt. Alle 6.791 Spektren wurden bewertet, kein Rechner lief ins Zeitlimit (4,4 s pro Spektrum). Details: [`results/run4/summary.md`](results/run4/summary.md).

**Echtes Rauschen: Die Bits helfen, schlagen die Intensität allein aber nicht mehr**

![Links: Überraschung reproduzierbarer gegen Einzelgänger-Peaks. Rechts: Trennung bei gleicher Intensität](results/run4/figures/replicate_peaks.png)

| Score (ROC-AUC Einzelgänger gegen reproduzierbar) | Lauf 3 | Lauf 4, strengere Gruppen |
|---|---|---|
| PeakPerplexity-Bits, exaktes Fach | 0,80 | 0,74 |
| PeakPerplexity-Bits, tolerant (± 0,1 Da) | 0,75 | 0,70 |
| Intensität allein (schwächer = verdächtiger) | 0,73 | 0,81 |
| Modell nur mit Intensität (5-fache Kreuzvalidierung nach Gruppen) | 0,73 | 0,80 |
| Modell mit Intensität + Bits (5-fache Kreuzvalidierung nach Gruppen) | 0,80 | **0,85** |

- **Die strengeren Gruppen verändern das Bild.** Wenn die Wiederholungen wirklich übereinstimmen, sind fast alle Einzelgänger schwache Peaks: 5.574 von 8.107 liegen unter 1 % Intensität, nur 11 über 20 %. Die Intensität allein wird dadurch stärker (0,73 → 0,81), die Bits allein schwächer (0,80 → 0,74).
- **Was in beiden Läufen gilt: Bits + Intensität schlagen die Intensität allein** (Lauf 3: 0,73 → 0,80, Lauf 4: 0,80 → 0,85). Bei gleicher Intensität trennen die Bits weiterhin (0,70 unter 1 % Intensität, 0,71 bei 1–5 %), also genau dort, wo Entscheidungen beim Bereinigen fallen. Über 5 % gibt es zu wenige Einzelgänger für eine Aussage (137 und 11).
- **Folgerung:** Eine Bereinigungsregel sollte Intensität und Bits kombinieren statt einer festen Bits-Schwelle ([Fahrplan](#93-fahrplan)).
- **Nach Gerät:** QTOF/TOF 0,74, Orbitrap/FT 0,64, Triple-Quadrupol 0,50 (kein Signal, wie in Lauf 3).

![Drei Wiederholungsspektren von Voacristin, die einander gut gleichen; Peaks, die in keiner anderen Wiederholung vorkommen, sind eingekreist](results/run4/figures/replicate_example.png)

*Mit den strengeren Gruppen sehen die Wiederholungen gleich aus (vgl. Procyanidin B1 in Lauf 3). Die eingekreisten Einzelgänger sind alle kleine Peaks; deshalb trennt die Intensität allein schon gut.*

**GNPS auf Peak-Ebene: funktioniert trotz roher Spektren**

| | MassBank | GNPS | GNPS gold |
|---|---|---|---|
| Spektrum-Ebene, Rauschpeaks (Max-Score) | **0,91** | 0,75 | 0,68 |
| Spektrum-Ebene, schwache Rauschpeaks (Max-Score) | 0,88 | 0,65 | 0,63 |
| Peak-Ebene, Rauschpeaks (exakte Bits) | **0,95** | 0,85 | 0,78 |
| Peak-Ebene, schwache Rauschpeaks (exakte Bits) | 0,94 | **0,88** | 0,86 |
| Median-AUC innerhalb eines Spektrums, schwache Rauschpeaks | 0,97 | 0,92 | 0,89 |
| Peak-Ebene, chimär | 0,51 | 0,53 | 0,53 |
| Saubere Spektren: Median der Peakzahl | 17 | 96 | 109 |
| Saubere Spektren mit einem Peak > 1 Da über dem Präkursor | 8 % | 60 % | 66 % |

*ROC-AUC. Die spektrale Entropie erreicht bei Rauschpeaks und schwachen Rauschpeaks in allen drei Datensätzen nur 0,54–0,59.*

- **MassBank bestätigt Lauf 2 und 3.**
- **GNPS:** auf Spektrum-Ebene etwas besser als in Lauf 3 (0,75 gegen 0,69), auf Peak-Ebene klar brauchbar. Bei rohen Spektren ist der Score ein **Peak-Filter**, kein Spektrum-Filter.
- **„GNPS gold“ ist nicht sauberer.** Die Spektren haben noch mehr Peaks und häufiger Peaks über dem Präkursor. Das Label bewertet die *Annotation* (stimmt die Struktur?), nicht die Qualität des Spektrums.

![GNPS: Überraschung echter gegen eingefügte Peaks (tolerante Bits; exakte Bits trennen etwas besser, siehe Tabelle)](results/run4/figures/peak_level_gnps.png)

**Weiterhin nicht erkannt:** chimäre Spektren (Peak-Ebene 0,51–0,53) und falsche Präkursor-m/z (höchstens 0,58). Beides braucht Stufe 2.

**Als Nächstes**
- Eine Bereinigungsregel aus Intensität + Bits, angepasst an den Replikatdaten, in Python und .NET.
- Schneller bewerten: mehrere Peaks pro Durchlauf maskieren, wie im Training, und das Ergebnis gegen die bisherige Referenz mit einem Peak pro Durchlauf prüfen.

### 7.13 Lauf 3 (8. Dezember 2026)

**Was neu war**
- **Echte Wahrheit.** MassBank-Replikatgruppen: Spektren derselben Substanz (volle InChIKey) mit gleichem Addukt, Gerätetyp, gleicher Kollisionsenergie und gleichem Beitragenden, exakte Dubletten entfernt. Ein Peak gilt als **reproduzierbar**, wenn er in mindestens der Hälfte der anderen Wiederholungen vorkommt, als **Einzelgänger**, wenn er in keiner vorkommt (Toleranz 0,01 Da + 10 ppm, 0,3 Da bei niedrig auflösenden Geräten). 183 Gruppen, 710 Spektren, 14.272 reproduzierbare und 7.054 Einzelgänger-Peaks (m/z ≥ 50).
- **Zweiter Datensatz:** die GNPS-Bibliothek (12.194 nutzbare Spektren), 250 saubere Spektren mit je fünf gestörten Kopien, wie bei MassBank.
- **Kalibrierung je Datensatz und Geräteklasse** (robuster z-Wert gegenüber den sauberen Spektren derselben Klasse) und ein **Top-3-Score** (Mittel der drei überraschendsten Peaks).
- **Abdeckung:** Einer von 10 Rechnern lief in das Zeitlimit von 150 Minuten, weil manche GNPS-Spektren Tausende Peaks haben. 90 % der Jobs wurden bewertet (4.750 Spektren). Die Jobs wurden reihum verteilt, die fehlenden 10 % sind also ein Querschnitt über alle Bedingungen. Details: [`results/run3/summary.md`](results/run3/summary.md).

**Echtes Rauschen: Peaks, die nur in einer Wiederholung vorkommen**

![Links: Überraschung reproduzierbarer gegen Einzelgänger-Peaks. Rechts: Trennung bei gleicher Intensität](results/run3/figures/replicate_peaks.png)

| Score | ROC-AUC Einzelgänger gegen reproduzierbar |
|---|---|
| PeakPerplexity-Bits, exaktes Fach | **0,80** |
| PeakPerplexity-Bits, tolerant (± 0,1 Da) | 0,75 |
| Intensität allein (schwächer = verdächtiger) | 0,73 |
| Modell nur mit Intensität (5-fache Kreuzvalidierung nach Gruppen) | 0,73 |
| Modell mit Intensität + Bits (5-fache Kreuzvalidierung nach Gruppen) | **0,80** |

- **Der Score findet echtes Rauschen, nicht nur selbstgemachtes:** Peaks, die nur in einer Wiederholung auftauchen, sind deutlich überraschender. Innerhalb eines einzelnen Spektrums liegt die Trennung im Median bei 0,77.
- **Er ist mehr als ein Intensitätsdetektor:** Einzelgänger sind meist schwache Peaks, deshalb erreicht die Intensität allein schon 0,73. Bei *gleicher* Intensität trennen die Bits aber weiterhin (0,71–0,79 in allen vier Intensitätsbereichen), und mit den Bits zusätzlich zur Intensität steigt die kreuzvalidierte AUC von 0,73 auf 0,80.
- **Exakt schlägt tolerant auf Peak-Ebene** (0,80 gegen 0,75; bei eingefügten Rauschpeaks in MassBank 0,95 gegen 0,92): Echte Bruchstücke liegen genau an der richtigen Masse, das exakte Fach trägt also Information. Für Entscheidungen über einzelne Peaks sind exakte Bits die bessere Wahl.
- **Nicht bei Triple-Quadrupolen** (AUC 0,49, 283 Peaks): Nominalmassen-Daten enthalten zu wenig Masseninformation.
- **Einschränkung: Die Wahrheit selbst ist nicht perfekt.** Im Beispiel unten ist Wiederholung 1 kaum fragmentiert, Wiederholung 2 und 3 dagegen gut. Einige „Einzelgänger“ sind daher echte Bruchstücke, die in den anderen Wiederholungen einfach nicht auftauchen. Nächster Schritt: nur Gruppen zulassen, deren Wiederholungen einander ähneln.

![Drei Wiederholungsspektren von Procyanidin B1; Peaks, die in keiner anderen Wiederholung vorkommen, sind eingekreist](results/run3/figures/replicate_example.png)

**Zweiter Datensatz GNPS: deutlich schwächer, weil GNPS-Spektren nicht sauber sind**

| Fehlerart | MassBank: Mittel | MassBank: Max | GNPS: Mittel | GNPS: Max | GNPS: spektrale Entropie |
|---|---|---|---|---|---|
| + Rauschpeaks | 0,80 | **0,91** | 0,59 | 0,69 | 0,55 |
| + schwache Rauschpeaks (0,5–3 %) | 0,77 | 0,88 | 0,57 | 0,60 | 0,56 |
| Chimär | 0,57 | 0,71 | 0,55 | 0,60 | 0,64 |
| Falsche Präkursormasse | 0,58 | 0,57 | 0,49 | 0,42 | 0,49 |
| Zufällige m/z (Extremfall) | 0,97 | 0,84 | 0,76 | 0,34 | 0,51 |

*ROC-AUC pro Spektrum, sauber gegen gestört. MassBank bestätigt Lauf 2.*

- **Warum GNPS so anders ist:** Die Spektren der GNPS-Bibliothek sind größtenteils roh. Im Median 96 Peaks pro Spektrum (MassBank: 18), die Hälfte hat mehr als 100, das größte 25.684; 142 der 227 „sauberen“ (63 %) haben Peaks über dem Präkursor. Die „saubere“ Referenz ist also schon verrauscht: Ihr überraschendster Peak liegt im Median bei 17 Bits, bei MassBank bei 11,4. Ein paar zusätzliche Rauschpeaks ändern daran wenig.
- **Auf Peak-Ebene funktioniert es trotzdem:** Innerhalb eines GNPS-Spektrums sind eingefügte Rauschpeaks überraschender als die echten (Trennung im Median 0,83, schwaches Rauschen 0,89). Bei rohen Spektren ist die sinnvolle Frage also *welche Peaks raus müssen*, nicht *ist dieses Spektrum schlecht*.
- **Die Kalibrierung je Geräteklasse brachte nichts** (MassBank 0,80 → 0,81, GNPS 0,59 → 0,59). Der **Top-3-Score** verhält sich wie das Maximum.

![ROC-Kurven für GNPS: sauber gegen verrauscht und sauber gegen schwach verrauscht](results/run3/figures/roc_noise_gnps.png)

![Ein GNPS-Bibliotheksspektrum (Diacylglycerin, Natrium-Addukt) mit vielen Peaks weit über dem Präkursor; das Modell gibt ihnen 20 Bits und mehr](results/run3/figures/example_library_error_gnps.png)

![Saubere Spektren nach Datensatz und Geräteklasse](results/run3/figures/by_instrument.png)

**Als Nächstes: Lauf 4**
- Strengere Replikatgruppen (die Wiederholungen müssen einander ähneln) und exakte Bits für Entscheidungen auf Peak-Ebene.
- GNPS auf Peak-Ebene auswerten und eine kuratierte Teilmenge ergänzen.
- Die Peakzahl pro Spektrum begrenzen und die Rechner gleichmäßig auslasten, damit keiner ins Zeitlimit läuft.
- Danach der ONNX-Export für .NET.

### 7.14 Lauf 2 (7. Dezember 2026)

**Was sich gegenüber Lauf 1 geändert hat**
- **Mehr Daten:** 500 saubere MassBank-Spektren (nur NIST-Format) statt 120, jedes mit fünf gestörten Kopien, dazu die 5 DreaMS-Beispiele: 3.005 Spektren und 117.601 bewertete Peaks, gerechnet auf 6 GitHub-Rechnern parallel (2,6 s pro Spektrum). Details: [`results/run2/summary.md`](results/run2/summary.md).
- **Jeder Peak wird bewertet:** 62 der 500 Spektren haben mehr als 60 Peaks (bis zu 582); sie werden in Fenster aufgeteilt.
- **Haupt-Score:** tolerante Bits (± 0,1 Da), gemittelt über Peaks mit m/z ≥ 50.
- **Neue Fehlerart:** schwache Rauschpeaks mit nur 0,5–3 % des Basispeaks.
- **Aufschlüsselung nach Gerätetyp.** MC-30 und Temperature Scaling entfallen.

![Boxplots der mittleren Bits pro Peak je Spektrum für saubere und gestörte Spektren, Lauf 2](results/run2/figures/distribution.png)

**Trennung sauberer und gestörter Spektren (ROC-AUC; 1,0 = perfekt, 0,5 = Zufall)**

| Fehlerart | PeakPerplexity: mittlere Bits/Peak | PeakPerplexity: überraschendster Peak (Max-Bits) | Spektrale Entropie | Peakzahl | Eingefügte gegen echte Peaks (Peak-Ebene) |
|---|---|---|---|---|---|
| + Rauschpeaks | 0,80 | **0,91** | 0,59 | 0,60 | 0,92 |
| + schwache Rauschpeaks (0,5–3 %) | 0,76 | 0,88 | 0,55 | 0,60 | 0,91 |
| Chimär (2 Moleküle) | 0,56 | 0,70 | 0,71 | 0,74 | 0,52 |
| Falsche Präkursormasse | 0,58 | 0,56 | 0,50 | 0,50 | – |
| Zufällige m/z (Extremfall) | 0,97 | 0,84 | 0,50 | 0,50 | – |

**Was erkannt wurde: Rauschen, auch schwaches**

![ROC-Kurven für saubere gegen verrauschte und saubere gegen schwach verrauschte Spektren](results/run2/figures/roc_noise.png)

- Der **überraschendste Peak** eines Spektrums trennt Spektren mit eingefügtem Rauschen von sauberen mit **AUC 0,91** (schwaches Rauschen: 0,88), weit vor der spektralen Entropie (0,59 bzw. 0,55).
- Innerhalb eines typischen Spektrums liegen die eingefügten Peaks vor den echten: Trennung im Median 0,96 (schwaches Rauschen: 0,94); in 88 % (84 %) der Spektren liegt sie über 0,8.
- **Erfolgskriterium** (AUC > 0,9, klar besser als spektrale Entropie): **für normales Rauschen mit dem Max-Score erreicht, für schwaches Rauschen noch nicht (0,88) und mit dem Mittelwert auch nicht (0,80).**
- Zwei Einschränkungen: Das Maximum wächst mit der Zahl der Peaks (die Peakzahl allein erreicht aber nur 0,60), und unsere Rauschpeaks liegen an zufälligen Stellen. Das ist ein leichter Fall: Echtes Rauschen (Verunreinigungen, Isotopenpeaks, elektronische Spitzen) kann plausibler aussehen. Lauf 3 prüft echtes Rauschen.

![Ein sauberes Spektrum und dasselbe Spektrum mit schwachen Rauschpeaks bei 0,5–3 % Intensität; die eingefügten Peaks sind dunkel](results/run2/figures/example_noise_weak.png)

![Histogramme der Überraschung einzelner Peaks in Lauf 2: eingefügte Rauschpeaks sind deutlich überraschender, Bruchstücke eines zweiten Moleküls nicht](results/run2/figures/peak_level.png)

**Was nicht erkannt wurde: chimäre Spektren und falsche Präkursoren**

- Bruchstücke eines zweiten Moleküls sind genauso plausibel wie die echten (Peak-Ebene 0,52). Spektrale Entropie und Peakzahl schneiden hier besser ab (0,71 und 0,74), aber nur, weil ein chimäres Spektrum einfach mehr Peaks hat. Dafür braucht es Stufe 2.
- Eine falsche Präkursormasse fällt kaum auf (0,58).

![Ein sauberes Spektrum und seine chimäre Version, Lauf 2](results/run2/figures/example_chimeric.png)

**Was die Änderungen gebracht haben**
- Ohne die Peaks unter m/z 50 steigt die Trennung bei Rauschen von 0,74 auf 0,80 (gleicher Lauf, gleiche Spektren).
- Die tolerante Bewertung (± 0,1 Da) spielt kaum eine Rolle: 0,79 exakt gegen 0,80 tolerant.

**Wo das Modell unsicher ist (saubere Spektren)**
- **Höhere Massen:** Das richtige Fach ist bei m/z 50–100 für 26 % der Peaks unter den 10 besten Tipps des Modells, über m/z 400 nur für 7 %; die Bits steigen von 7,3 auf 9,7.
- **Schwache echte Peaks:** 8,5 Bits unter 1 % Intensität gegen 6,8 Bits über 20 %. Echte schwache Peaks sind also schon etwas überraschend, das macht schwaches Rauschen schwerer erkennbar.
- **Unter m/z 50:** im Mittel 24 Bits, nie unter den 10 besten Tipps.

![Ein kleines Molekül, dessen Bruchstücke unter m/z 50 für das Modell sehr überraschend sind](results/run2/figures/example_low_mass.png)

**Neuheit gegen Fehler: Der Gerätetyp spielt eine Rolle**

![Mittlere Bits pro Peak sauberer Spektren nach Gerätetyp](results/run2/figures/by_instrument.png)

Saubere Spektren von Triple-Quadrupolen (LC-ESI-QQ, Nominalmasse) kosten im Mittel 8,8 Bits pro Peak, solche von QTOF- und Orbitrap-Geräten (QTOF, QFT, ITFT) 7,2–7,5. Ein Teil dessen, was der Score misst, ist also „ungewohntes Gerät“ und nicht „Fehler“. Scores müssen innerhalb eines Gerätetyps verglichen werden.

**Echte Probleme in MassBank**

![Ein L-Serin-Spektrum aus MassBank mit unplausiblen Peaks, zwei davon über dem Präkursor](results/run2/figures/example_library_error.png)

- **L-Serin** (Q Exactive, MassBank-Eintrag MSBNK-mFam-MC20_001692): Der Basispeak bei m/z 60,045 ist ein plausibles Serin-Bruchstück, aber die neun übrigen Peaks haben Nachkommastellen, die für Bruchstücke von Serin unmöglich sind (z. B. m/z 81,28 und 92,52), und zwei davon liegen über dem Präkursor (113,78 und 119,45). Das sieht nach elektronischem Rauschen aus. Ehrlich gesagt: Eine Massendefekt-Regel hätte das auch gefunden.
- **Glycyrrhizin** (Triple-Quadrupol, Kollisionsenergie 10): Das Spektrum enthält im Wesentlichen nur den unzerlegten Präkursor und seine Isotope in Nominalmasse. Eher ein Spektrum mit wenig Information als ein Fehler.
- 40 der 500 sauberen Spektren haben einen Peak mehr als 1 Da über dem Präkursor; das sind vermutlich meist Isotopenpeaks des Präkursors, keine Fehler.

**Als Nächstes: Lauf 3**
- **Echte Wahrheit:** Wiederholungsspektren derselben Substanz mit gleichem Gerät und gleicher Kollisionsenergie in MassBank. Peaks, die in allen Wiederholungen vorkommen, sind echt; Einzelgänger sind wahrscheinlich Rauschen. So wird der Score an echtem Rauschen geprüft statt an selbstgemachtem.
- **Kalibrierung je Gerätetyp** (Perzentil innerhalb vergleichbarer Spektren).
- **Kombinierter Score:** z. B. der Mittelwert der drei überraschendsten Peaks, zwischen „Mittelwert“ und „Maximum“.
- **GNPS** als zweiter Datensatz.

### 7.15 Lauf 1 (7. Dezember 2026): erster Test der Stufe 1

**Aufbau.** 120 saubere MassBank-Spektren (60 zur Kalibrierung, 60 zur Auswertung) plus je 60 gestörte Kopien pro Fehlerart, dazu die 5 DreaMS-Beispielspektren. Gerechnet auf einem GitHub-CPU-Rechner, 3,1 s pro Spektrum. Details: [`results/run1/summary.md`](results/run1/summary.md). Die Stichprobe ist klein, die AUC-Werte sind daher nur grob (etwa ± 0,1).

**Absichtlich eingebaute Fehler:**
- **+ Rauschpeaks:** Zufallspeaks zwischen m/z 50 und dem Präkursor, mit Intensitäten aus den eigenen Peaks des Spektrums, damit man sie nicht schon an der Intensität erkennt.
- **chimär:** Die Bruchstücke einer zweiten, zufälligen Bibliothekssubstanz untergemischt (Ko-Isolation).
- **falsche Präkursormasse:** Die Präkursormasse eines anderen Spektrums, die noch über allen Bruchstücken liegt.
- **zufällige m/z (Extremfall):** Jeder Peak an eine zufällige Stelle verschoben. Ein Plausibilitätstest.

**Überblick: ein Wert pro Spektrum**

![Boxplots der mittleren Bits pro Peak für saubere und gestörte Spektren](results/run1/figures/distribution.png)

| Frage | Ergebnis |
|---|---|
| Wie überrascht ist das Modell von sauberen Spektren? | ≈ 9–10 Bits pro Peak statt 14,3 ohne Wissen. Es hat also gelernt, trifft das exakte 0,05-Da-Fach aber nur in ≈ 5 % der Fälle |
| Erkennt es eingefügte Rauschpeaks? | **Ja, auf Peak-Ebene:** 16,5 statt 9,5 Bits, AUC 0,91 (0,95 oberhalb m/z 50). Innerhalb eines einzelnen Spektrums liegt die Trennung im Median bei 0,96. **Auf Spektrum-Ebene** AUC 0,73 (0,80 ohne Peaks unter m/z 50), besser als spektrale Entropie (0,61) und Peakzahl (0,60) |
| Auch schwache Rauschpeaks? | **Ja:** Selbst eingefügte Peaks unter 5 % relativer Intensität werden erkannt (AUC 0,88), solange sie unter den 60 stärksten Peaks sind |
| Erkennt es chimäre Spektren? | **Nein** (AUC 0,49): Bruchstücke eines zweiten echten Moleküls wirken genauso plausibel. Das war erwartet, dafür ist Stufe 2 gedacht |
| Erkennt es eine falsche Präkursormasse? | Kaum (AUC 0,58) |
| Plausibilitätstest zufällige m/z | Bestanden (AUC 0,90; 0,97 ohne Peaks unter m/z 50) |
| Bringt Kalibrierung etwas? | Nein: T* = 1,15, mittlere Bits 8,89 → 8,82 |

**Was erkannt wurde: eingefügte Rauschpeaks**

Ein typischer Fall aus Lauf 1 (das Beispiel, das dem Median über alle Spektren am nächsten liegt):

![Lauf 1: ein Bibliotheksspektrum vor und nach dem Einfügen von Rauschpeaks](results/run1/figures/example_noise.png)

Der Blick auf die Peak-Ebene über alle Spektren:

![Histogramme der Überraschung einzelner Peaks: echte gegen eingefügte Peaks, für Rauschen und für chimäre Spektren](results/run1/figures/peak_level.png)

*Links: eingefügte Rauschpeaks (orange) sind deutlich überraschender als die echten Peaks (blau). Rechts: Bruchstücke eines zweiten Moleküls sind genauso unauffällig wie die echten.*

![ROC-Kurven: PeakPerplexity gegen spektrale Entropie und Peakzahl, saubere gegen verrauschte Spektren](results/run1/figures/roc_noise.png)

**Was nicht erkannt wurde: chimäre Spektren**

![Ein Bibliotheksspektrum und seine chimäre Version; die untergemischten Bruchstücke eines zweiten Moleküls sind nicht überraschender](results/run1/figures/example_chimeric.png)

*Die ▼-Peaks stammen von einem anderen Molekül, aber jeder für sich ist ein chemisch plausibles Bruchstück. Ein Modell, das nur das Spektrum sieht, kann nicht wissen, dass sie zum falschen Molekül gehören.*

**Ein echter Fehler in der Bibliothek**

Unter den auffälligsten „sauberen“ Bibliotheksspektren ist ein echter Fehler: ein β-Alanin-Spektrum (Präkursor m/z 90,0) mit einem Peak bei m/z 499,7, weit über dem Präkursor, und dazu ungewöhnlichen Werten wie 16,4 und 30,2. Ehrlich gesagt: Diesen Fall hätte auch eine einfache Regel („keine Bruchstücke über dem Präkursor“) gefunden.

![b-Ala-Spektrum aus MassBank mit einem Peak weit über dem Präkursor](results/run1/figures/example_library_error.png)

**Ein blinder Fleck: kleine Bruchstücke unter m/z 50**

Peaks unter m/z 50 kosten im Mittel 25 Bits, mehr als blindes Raten (14,3), und keiner davon war unter den 10 besten Tipps des Modells. Mehrere der „verdächtigsten“ sauberen Spektren sind nur deshalb verdächtig. Unsere Hypothese (noch nicht geprüft): Solche kleinen Massen sind in den Trainingsdaten selten, weil viele Geräte erst ab etwa m/z 50 messen. Das ist **Neuheit, kein Fehler**.

![Imazamox-Spektrum mit vielen kleinen Bruchstücken unter m/z 50, die das Modell sehr überraschend findet](results/run1/figures/example_low_mass.png)

**Weitere Beobachtungen**
- Bei höheren Massen ist das Modell schwächer: Unter seinen 10 besten Tipps liegt das richtige Fach bei m/z 50–100 in 29 % der Fälle, bei 100–200 in 21 %, über 200 nur in 8 %.
- 4 von 120 sauberen Spektren liegen über 14,3 Bits pro Peak: Dort ist sich das Modell sicher und liegt daneben.
- Lauf 1 hat beide MassBank-Dateien gelesen (NIST- und RIKEN-Format), die vermutlich dieselben Einträge doppelt enthalten. Ab Lauf 2 wird nur noch das NIST-Format verwendet.

**Folgerungen für Lauf 2**
- Peaks unter m/z 50 getrennt ausweisen statt mitzuzählen.
- Tolerante Bewertung: die Wahrscheinlichkeit über ± 0,1 Da (± 2 Fächer) summieren, damit kleine Massenabweichungen nicht wie grobe Fehler zählen.
- Spektren mit mehr als 60 Peaks in Fenster aufteilen, damit jeder Peak bewertet wird.
- Ein eigener Test mit schwachen Rauschpeaks.
- Eine größere Stichprobe und eine Aufschlüsselung nach Gerätetyp (Neuheit gegen Fehler).
- MC-30 und Temperature Scaling weglassen: in Lauf 1 ohne relevanten Effekt.

---

## 8. Offene Fragen, Risiken und Validierung

### 8.1 Offene Design-Fragen

- **Reihenfolge** für das autoregressive Ziel: fest oder permutiert?
- **Tokenisierung von m/z:** Fächer wie bei DreaMS, zweistufig (ganzzahliger Anteil + Massendefekt) oder relativ zum Vorgänger bzw. Präkursor (Neutralverluste)?
- **Intensitäten** mitmodellieren (diskretisiert) oder weglassen?
- **Aggregation:** Mittelwert, Maximum, Verteilung, oder eine Kombination?
- **Rechenaufwand** der PLL: alle Einzelmaskierungen eines Spektrums in einem Durchlauf bündeln (seit Lauf 1 umgesetzt).

### 8.2 Risiken

1. **Neuheit ist nicht dasselbe wie Fehler.** DreaMS kennt vor allem *typische* Spektren. Seltene, aber korrekte Spektren (ungewöhnliche Substanzklassen, kleine Bruchstücke, andere Geräte) werden ebenfalls überraschend sein. Lauf 1 zeigt das für Bruchstücke unter m/z 50, Lauf 2 für Spektren von Triple-Quadrupolen. Gegenmaßnahme: Auswertung getrennt nach Substanzklasse, Gerät und Nähe zu den Trainingsdaten.
2. **Falsche Annotationen** sind mit Stufe 1 unsichtbar, nur Stufe 2 adressiert sie (durch den Chimär-Test in Lauf 1 bestätigt).
3. **Kalibrierung:** Ohne Normierung misst der Score vor allem Peakzahl, Masse und Gerätetyp.
4. **Trainingsbereich von DreaMS** (positiver Modus, ≤ 1.000 Da, ≤ 60 Peaks): Alles außerhalb muss gesondert behandelt werden.
5. **Neuheit des Ansatzes** ist bisher nur durch eine kurze, gezielte Recherche gestützt, nicht durch eine vollständige Literaturrecherche.

### 8.3 Stand der Forschung (kurze Recherche)

- **Nicht gefunden:** eine Kombination aus maskierter und autoregressiver bzw. kompressionsbasierter Likelihood zur Qualitätsprüfung von MS/MS-Spektren.
- **Vorhanden, als Bausteine:**
  - Selbstüberwachte Spektrenmodelle: DreaMS (maskiert), dIon.
  - Rekonstruktions-Score als Anomalie-Maß: Sprachverarbeitung, Teilchenphysik.
  - Likelihood-Modelle für Spektren gegeben ein Peptid: Proteomik.
  - Bibliotheks-Bereinigung heute: überwiegend **regelbasiert** (matchms-Pipeline, Spectraverse, STRIKER für Metadaten).
  - Entrauschen mit Chemie und Chromatographie (nach Lauf 13 gefunden): **Spectral Denoising** (Kong et al. 2025: elektronisches Rauschen über die Intensität, chemisches über plausible Verluste zum Präkursor, mit der Summenformel), **MS2Purifier** und **DNMS2Purifier** (Ko-Elution von Fragment und Präkursor, Korrelation über Proben), **msPurity** (Präkursor-Reinheit im Isolationsfenster). Lauf 13 ist eine Variante des ersten ohne Summenformel.
  - Diskriminatives Vortraining (ELECTRA) auf Spektren: nur für MALDI-TOF (Maldi Transformer), nicht für die Qualitätskontrolle von MS/MS-Spektren.

### 8.4 Validierung

- **Erfolgskriterium für den Proof of Concept:** Verrauschte Spektren werden auf Spektrum-Ebene mit **AUC > 0,9** von sauberen getrennt, **klar besser als die spektrale Entropie**, und das auf mehr als einem Datensatz (MassBank und GNPS). Stand nach Lauf 4: erfüllt bei kuratierten MassBank-Spektren (0,91 mit dem Max-Score für eingefügtes Rauschen, Entropie 0,59; 0,88 für schwaches Rauschen). Nicht erfüllt bei den rohen GNPS-Spektren auf Spektrum-Ebene (0,75 und 0,65), auf Peak-Ebene erreichen sie aber 0,85 und 0,88. Bei echtem Rauschen aus Wiederholungen sind die Bits allein (0,74) schwächer als die Intensität allein (0,81), zusammen erreichen sie 0,85.
- **Eingebaute Fehler** (seit Lauf 1): Rauschpeaks, schwache Rauschpeaks (seit Lauf 2), chimäre Spektren, vertauschte Präkursoren, zufällige m/z.
- **Echte Wahrheit** (seit Lauf 3, strenger seit Lauf 4, GNPS seit Lauf 5): MassBank enthält für viele Stoffe mehrere Spektren unter gleichen Bedingungen. Peaks, die in den meisten Wiederholungen auftauchen, sind echt; Einzelgänger sind wahrscheinlich Rauschen. So wird der Score an echtem Rauschen geprüft statt an selbstgemachtem. Rohdaten auf MassIVE mit wiederholten Messungen desselben Präkursors wären eine noch sauberere Quelle.
- **Neuheit gegen Fehler** (geplant): korrekte Spektren seltener Substanzklassen und Geräte mit den gestörten vergleichen.
- **Vergleichsmaße:** spektrale Entropie, Filter der matchms-Pipeline, Peakzahl, einfache Rauschschätzer; seit Lauf 13 eine Regel ohne Modell (Intensität über dem Boden + Chemie aus m/z). Geplant: Spectral Denoising (Kong et al. 2025).
- **Metriken:** ROC-AUC und PR-AUC; die auffälligsten Einträge aus GNPS und MassBank von Hand sichten (erledigt in Lauf 8).
- **Praktischer Nutzen** (seit Lauf 9): Wird die richtige Verbindung nach der Bereinigung öfter gefunden? Mit den üblichen Ähnlichkeitsmaßen nicht; mit Maßen, die Peaks zählen, und rohen GNPS-Spektren ja, aber eine Intensitätsschwelle leistet dasselbe ([Abschnitt 7.6](#76-lauf-9-hilft-die-bereinigung-bei-der-bibliothekssuche-10-dezember-2026)).

---

## 9. Umsetzung und Fahrplan

### 9.1 Was es gibt

| Datei | Zweck |
|---|---|
| [`.github/workflows/dreams-pll.yml`](.github/workflows/dreams-pll.yml) | GitHub Action: installiert DreaMS (fester Commit) mit CPU-PyTorch, lädt `ssl_model.ckpt` und die Spektren, führt die Skripte aus und committet die Ergebnisse |
| [`scripts/inspect_checkpoint.py`](scripts/inspect_checkpoint.py) | Prüft, was im Checkpoint steckt (Trainingseinstellungen, Kopf `ff_out`, Optimizer-Zustände) |
| [`scripts/prepare_jobs.py`](scripts/prepare_jobs.py) | Baut die Jobliste: Test mit eingebauten Fehlern auf MassBank und GNPS, MassBank-Replikatgruppen mit Labels je Peak |
| [`scripts/score_spectra.py`](scripts/score_spectra.py) | Bits pro Peak (exakt und tolerant), Fenster für große Spektren; läuft parallel in Shards |
| [`scripts/summarize.py`](scripts/summarize.py) | Führt die Shards zusammen, berechnet alle AUCs und Aufschlüsselungen, schreibt `summary.md` |
| [`scripts/pp_data.py`](scripts/pp_data.py) | MGF/MSP-Parser, Störungen, ROC-AUC (nur numpy) |
| [`scripts/make_figures.py`](scripts/make_figures.py) | Beispielspektren und Diagramme für diese README (ohne Modell) |
| [`scripts/cleaning_rule.py`](scripts/cleaning_rule.py) | Passt die Bereinigungsregel (Intensität + Bits) an die Replikatdaten an, prüft sie und schreibt die Koeffizienten für .NET |
| [`scripts/rule_check.py`](scripts/rule_check.py) | Prüft die Bereinigungsregel unverändert an den Replikatgruppen eines späteren Laufs (läuft seit Lauf 5 im Workflow mit) |
| [`scripts/speed_check.py`](scripts/speed_check.py) | Vergleicht die Bewertung mit mehreren verdeckten Peaks pro Durchlauf mit einem pro Durchlauf (Lauf 6) |
| [`scripts/library_report.py`](scripts/library_report.py) | Bericht über eine ganze Bibliothek: was `clean` entfernt und markiert, Listen auffälliger Spektren, Abbildungen (Lauf 7) |
| [`scripts/review_list.py`](scripts/review_list.py) | Prüfliste für Kuratoren: verbindet die Markierungen des Modells mit zwei Prüfungen ohne Modell (Präkursor-m/z gegen Verbindung und Addukt, starke Peaks weit über dem Präkursor); listet auch Befunde in den Metadaten (Lauf 8). Python-Referenz für die Prüfung auf Intensität bei unmöglichen Massen (Lauf 10) |
| [`scripts/hand_check.py`](scripts/hand_check.py) | Prüfung von Hand für Prüfliste und Befunde in den Metadaten: die Notizen zu jedem angesehenen MassBank-Eintrag und die Regeln für GNPS (Lauf 8) |
| [`.github/workflows/review.yml`](.github/workflows/review.yml) | GitHub Action: baut die Prüfliste aus den gespeicherten Bibliotheksläufen ohne Modell neu und vergleicht `peakperplexity check` (.NET) mit Python (wenige Minuten) |
| [`scripts/check_vectors.py`](scripts/check_vectors.py) | Testvektoren für die .NET-Bibliotheksprüfungen aus der Python-Referenz (RDKit) |
| [`scripts/compare_dotnet_check.py`](scripts/compare_dotnet_check.py) | Vergleicht `peakperplexity check` auf ganzen Bibliotheken mit der Python-Referenz |
| [`scripts/search_benchmark.py`](scripts/search_benchmark.py) | Bibliothekssuche mit und ohne Bereinigung: mit Präkursor-Filter und offen, Kosinus-, Entropie- und binäre Ähnlichkeit, Kontrollen über Intensität und Zufall (Lauf 9); mit `--rule-v2` auch clean v2 und seine Kontrollen, verglichen auf denselben Abfragen (Lauf 14) |
| [`.github/workflows/search.yml`](.github/workflows/search.yml) | GitHub Action: führt den Suchvergleich auf den eingecheckten Bibliotheksläufen aus, ohne Modell (etwa 15 Minuten) |
| [`scripts/flare_ref.py`](scripts/flare_ref.py) | FLARE in Python (Vorverarbeitung, Molekülmerkmale, Bewertung über ONNX), geprüft gegen die Referenzdaten von FLARE.Net; erklärte Intensität (Stufe 2) |
| [`scripts/stage2_benchmark.py`](scripts/stage2_benchmark.py) | Lauf 10a: in MassSpecGym eingebaute falsche Strukturen und chimäre Spektren, Testteil gegen Trainingsteil |
| [`scripts/stage2_library.py`](scripts/stage2_library.py) | Lauf 10b: Stufe 2 auf MassBank und GNPS, gegen die Spektren anderer Beiträger, Vierfeldertafel mit Stufe 1 |
| [`scripts/stage2_examples.py`](scripts/stage2_examples.py) | Lauf 10b: Beispielabbildung (markiertes Spektrum gegen das Spektrum derselben Verbindung eines anderen Beiträgers) |
| [`.github/workflows/stage2.yml`](.github/workflows/stage2.yml), [`stage2-library.yml`](.github/workflows/stage2-library.yml) | GitHub Actions für Lauf 10a und 10b: laden MassSpecGym und das FLARE-INT8-Modell (7 MB), kein DreaMS-Modell nötig (15 und 19 Minuten) |
| [`results/`](results/) | Ein Ordner pro Lauf mit Zusammenfassung, CSV-Dateien und Abbildungen; [`results/cleaning_rule/`](results/cleaning_rule/) für die Bereinigungsregel |
| [`.github/workflows/onnx-dotnet.yml`](.github/workflows/onnx-dotnet.yml) | GitHub Action: ONNX-Export und Prüfung, danach .NET-Tests und ein Probelauf des Kommandozeilenwerkzeugs |
| [`.github/workflows/dotnet.yml`](.github/workflows/dotnet.yml) | GitHub Action: .NET-Tests und Kommandozeilenwerkzeug mit den veröffentlichten Modellen (wenige Minuten, ohne Export); läuft auf jedem Branch, der den .NET-Code ändert |
| [`onnx/export_onnx.py`](onnx/export_onnx.py) | Exportiert DreaMS mit dem Kopf für maskierte Peaks nach ONNX, quantisiert, vergleicht mit PyTorch und schreibt Testvektoren für .NET |
| [`onnx/results/`](onnx/results/) | Prüfbericht ([`verification.md`](onnx/results/verification.md)) und .NET-Bericht ([`dotnet.md`](onnx/results/dotnet.md)) |
| [`dotnet/src/PeakPerplexity/`](dotnet/src/PeakPerplexity/) | **PeakPerplexity.Net**: .NET-11-Bibliothek (MGF/MSP-Leser, Vorverarbeitung, Bewertung mit ONNX Runtime (DreaMS oder UltraMS), UltraMS-Embeddings (`UltraMsEmbedder`), Bereinigungsregel, Bibliotheksprüfungen ohne Modell in `Checks/`) |
| [`dotnet/src/PeakPerplexity.Cli/`](dotnet/src/PeakPerplexity.Cli/) | Kommandozeilenwerkzeug `peakperplexity` (`check`, `score`, `clean`); `check --report` schreibt den Markdown-Bericht für Kuratoren ([`CheckReport.cs`](dotnet/src/PeakPerplexity.Cli/CheckReport.cs)); gepackt als .NET-Tool `PeakPerplexity.Tool` |
| [`dotnet/README.md`](dotnet/README.md) | Readme der beiden NuGet-Pakete (englisch): Installation, Befehle, Beispiel für die Bibliothek |
| [`dotnet/tests/`](dotnet/tests/) | xUnit-Tests gegen Testvektoren aus Python |
| [`.github/workflows/release-onnx.yml`](.github/workflows/release-onnx.yml) | Veröffentlicht die Modelle eines Export-Laufs als GitHub-Release (Einstellungen in [`.github/release-notes/release.env`](.github/release-notes/release.env)) |
| [`scripts/ultrams_ref.py`](scripts/ultrams_ref.py) | Lauf 11: UltraMS-Bits (Blätter, Fenster, Durchläufe, Kettenregel), dieselbe Pipeline auf PyTorch und auf ONNX Runtime |
| [`onnx/export_ultrams.py`](onnx/export_ultrams.py) | Lauf 11: exportiert UltraMS mit seinen Köpfen für verdeckte Peaks nach ONNX (INT8, INT4), vergleicht mit PyTorch, schreibt Testvektoren für .NET; Bericht in [`onnx/results_ultrams/`](onnx/results_ultrams/) |
| [`scripts/ultrams_jobs.py`](scripts/ultrams_jobs.py), [`score_ultrams.py`](scripts/score_ultrams.py), [`ultrams_compare.py`](scripts/ultrams_compare.py) | Lauf 11: die Spektren der Läufe 4 und 5 plus MassBank-Spektren im Negativmodus nachbauen, mit dem INT8-Modell bewerten, mit DreaMS vergleichen |
| [`onnx/export_ultrams_embed.py`](onnx/export_ultrams_embed.py) | Lauf 12: exportiert die UltraMS-Embedding-Modelle (MoNA, Search; Unsupervised zum Vergleich) nach ONNX (FP16, INT8, INT4), vergleicht mit PyTorch, prüft ihre Köpfe für verdeckte Peaks; Bericht in [`onnx/results_ultrams_embed/`](onnx/results_ultrams_embed/) |
| [`scripts/embed_library.py`](scripts/embed_library.py), [`embed_search.py`](scripts/embed_search.py) | Lauf 12: die Bibliotheksspektren der Läufe 7 und 8 einbetten, Bibliothekssuche wie in Lauf 9 mit den Embeddings |
| [`.github/workflows/ultrams-embed.yml`](.github/workflows/ultrams-embed.yml) | GitHub Action für Lauf 12: die drei Modelle exportieren, auf 20 kostenlosen Rechnern einbetten, suchen, Ergebnisse committen |
| [`.github/workflows/ultrams.yml`](.github/workflows/ultrams.yml) | GitHub Action für Lauf 11: UltraMS von Hugging Face laden, exportieren und prüfen, auf 20 kostenlosen Rechnern bewerten, Ergebnisse committen |
| [`scripts/noise_features.py`](scripts/noise_features.py) | Lauf 13: Zahlen ohne Modell (Intensität über dem Boden des Spektrums; Massendefekt, mögliche Verluste, Verbindungen über Neutralverluste und Isotope aus m/z) gegen die DreaMS-Bits, auf der Replikat-Grundwahrheit der Läufe 4 und 5 und den eingefügten Peaks aus Lauf 4; schreibt den Kandidaten für Regel v2 ([`rule_v2_candidate.json`](results/run13/rule_v2_candidate.json)) |
| [`.github/workflows/noise-features.yml`](.github/workflows/noise-features.yml) | GitHub Action für Lauf 13: kein Modell, kein Download, etwa 2 Minuten; läuft auf jedem Branch, der das Skript ändert, und committet die Ergebnisse dort |
| [`scripts/rule_v2.py`](scripts/rule_v2.py) | Regel v2 ohne Modell: Massendefekt-Band, Merkmale, p(Rauschen) und Entscheidungen, eine Implementierung für die Läufe 13 und 14; schreibt und prüft die .NET-Testvektoren |
| [`.github/workflows/rule-v2.yml`](.github/workflows/rule-v2.yml) | GitHub Action für Lauf 14: prüft die .NET-Testvektoren, dann die Bibliothekssuche aus Lauf 9 mit clean v2 und seinen Kontrollen (etwa 10 Minuten); läuft auf jedem Branch, der Regel v2 oder das Suchskript ändert |

### 9.2 ONNX-Modelle und .NET

DreaMS mit seinem Kopf für maskierte Peaks wird nach ONNX exportiert (Eingabe: bis zu 61 Peaks inkl. Präkursor-Token und die Positionen der maskierten Peaks; Ausgabe: Log-Wahrscheinlichkeiten über die 20.000 m/z-Fächer für jeden maskierten Peak; seit den Modellen v2 mehrere pro Zeile). Um Platz zu sparen, werden **nur Varianten mit höchstens 8 Bit pro Gewicht behalten**; das float32-Modell (464 MB) entsteht nur vorübergehend für den Vergleich.

| Variante | Größe | Zeit pro Spektrum (CPU) | Mittlere Abweichung von PyTorch (Bits) | 99. Perzentil | Pearson r | AUC Rauscherkennung |
|---|---|---|---|---|---|---|
| PyTorch (Referenz) | – | 3,26 s | 0 | 0 | 1 | 0,953 |
| **INT8** | 117 MB | 3,30 s | **0,04** | 0,18 | 0,9999 | 0,953 |
| FP8 (E4M3) | 117 MB | 3,37 s | 0,12 | 0,47 | 0,9995 | 0,954 |
| **INT4** | 73 MB | 2,78 s | 0,49 | 2,03 | 0,991 | 0,953 |
| *INT8 dynamisch (verworfen)* | 117 MB | 1,48 s | 4,28 | 12,49 | 0,558 | 0,613 |

*165 Spektren (5 DreaMS-Beispiele, 80 MassBank-Spektren, dieselben 80 mit eingefügten Rauschpeaks), 5.496 Peaks. Details: [`onnx/results/verification.md`](onnx/results/verification.md).*

- **Nur die Gewichte werden quantisiert**, gerechnet wird weiter in float32. Auch die Aktivierungen zu quantisieren (INT8 dynamisch) wäre doppelt so schnell, aber die Werte zerfallen (AUC 0,61).
- **Empfehlung:** INT8 als Standard (am nächsten an PyTorch), INT4, wenn es auf die Größe ankommt: Die Rauscherkennung bleibt gleich, einzelne Peaks weichen im Mittel um ein halbes Bit ab. FP8 ist so groß wie INT8, aber ungenauer.
- **Die .NET-Portierung rechnet dieselben Zahlen wie Python:** Fenster, Masken und Präkursor-Token sind identisch, die Bits stimmen mit Python-ONNX-Runtime auf 0,0001 Bits überein (auf demselben Rechner exakt), und die Bereinigungsregel auf 10⁻⁹ (Regel v2: 10⁻¹⁵, Entscheidungen identisch). 62 Tests (19 davon für UltraMS, 4 für Regel v2) laufen bei jedem Workflow-Lauf mit.
- **ONNX Runtime 1.31** (dieselbe Version wie FLARE.Net) seit dem 10. Dezember 2026. Neuere ONNX-Runtime-Versionen (geprüft: 1.31 und 1.32) verschmelzen die INT8-Gewichte mit der folgenden Matrixmultiplikation und runden dann auch die Zwischenwerte auf 8 Bit: bis zu 0,5 Bits Abweichung. PeakPerplexity.Net schaltet diese Verschmelzung ab (`session.disable_quant_qdq = 1`); damit bleiben die Bits auf 0,00002 bei der Referenz, und es ist sogar etwas schneller. Wer das INT8-Modell anderswo mit einer aktuellen ONNX Runtime lädt, sollte dasselbe tun. Das INT4-Modell ist nicht betroffen.
- **Tempo:** mit einem verdeckten Peak pro Durchlauf etwa 3,5 s pro Spektrum auf einem GitHub-Rechner; mit Modellen v2 und `--passes 3` (Standard) etwa 5- bis 8-mal schneller ([Abschnitt 7.9](#79-lauf-6-achtmal-schneller-9-dezember-2026)).

```bash
# Bits pro Spektrum (und optional pro Peak) als CSV; drei Durchläufe pro Fenster (Standard, Modelle v2)
peakperplexity score library.mgf --model peakperplexity-dreams-int8.onnx --out scores.csv --peaks peaks.csv

# ein verdeckter Peak pro Durchlauf (die Referenz, langsamer; der einzige Modus der Modelle v1)
peakperplexity score library.mgf --model peakperplexity-dreams-int8.onnx --out scores.csv --passes 1

# Peaks entfernen, die wahrscheinlich Rauschen sind (p(Rauschen) > 0,5) oder überraschender als blindes Raten (14,3 Bits)
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf

# Orbitrap-Spektren, rohe Bibliotheken mit vielen sehr schwachen Peaks (z. B. GNPS); zur Prüfung markierte starke Peaks auflisten
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-noise 0.7
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-noise 0.9 --review review.csv

# nur nach Bits (wie vor Regel v1); starke Peaks ebenfalls entfernen (wie in Regel v1)
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --max-noise off
peakperplexity clean library.mgf --model peakperplexity-dreams-int8.onnx --out cleaned.mgf --strong off

# Regel v2 (Läufe 13 und 14): ohne Modell; dieselben --max-noise und --strong; höchstens die 200 intensivsten Peaks bleiben
peakperplexity clean library.mgf --rule v2 --out cleaned.mgf
peakperplexity clean library.mgf --rule v2 --out cleaned.mgf --max-noise 0.9 --review review.csv
```

Peaks ab 5 % relativer Intensität werden nie entfernt, nur markiert (`--strong`, seit v1.1). Welches `--max-noise` zu welchen Daten passt, steht in [Abschnitt 7.10](#710-lauf-5-hält-die-bereinigungsregel-auf-neuen-daten-9-dezember-2026). Die Peak-CSV von `score` enthält außerdem die Rauschwahrscheinlichkeit und die Entscheidung (`noise`, `bits`, `review` oder `keep`).

**Prüfungen ohne Modell (`check`).** Die Prüfungen aus den Läufen 8 und 10 brauchen weder das Modell noch eine Chemie-Bibliothek:

```bash
# eine Zeile pro Spektrum mit Befund (--all: jedes Spektrum); kein --model nötig
peakperplexity check library.msp --out findings.csv
```

- **Was geprüft wird:**
  - ob die Präkursor-m/z zur angegebenen Verbindung und zum Addukt passt (Masse aus der Summenformel, sonst aus InChI oder SMILES; die Ladung ergibt sich aus dem Addukt; Cl/Br-Isotopenpeaks gelten als passend);
  - ob das Feld für die exakte Masse zur Summenformel passt;
  - ob starke Peaks (ab 5 %) mehr als 10 Da über dem Präkursor liegen;
  - wie viel der Intensität bei Massen liegt, die kein Fragment der angegebenen Verbindung haben kann (seit Lauf 10). Jedes Element verschiebt die Masse um einen festen Betrag von einer ganzen Zahl weg, seinen Massendefekt (H +0,0078, N +0,0031, O −0,0051, Cl −0,031 …). Ein Fragment behält einen Teil der Atome, also liegt sein Defekt zwischen der Summe aller negativen und der Summe aller positiven Defekte der Verbindung, plus dem Addukt-Ion (± 0,012 für ein Wasserstoffatom und ein Isotop, 20 ppm für die Messung). Ein Befund ab 10 % der Intensität; nur hochauflösende, einfach geladene Spektren mit Peak-m/z auf mehr als zwei Nachkommastellen. Solche Peaks sind Rauschen, Ionen einer zweiten, mit isolierten Verbindung oder verschobene m/z-Werte. MassBank: 1.084 von 71.057 beurteilbaren Spektren (1,5 %; 873 davon von mFam); GNPS: 1.631 von 9.269 (17,6 %). Gegen die Spektren anderer Beiträger (Lauf 10b) ist sie sehr spezifisch: Sie markiert 0,1 % der übereinstimmenden Spektren und 17,9 % derer, die zu keinem passen.
- **Zu jedem Befund** steht in der CSV, was stattdessen passen würde (ein anderes Addukt, das M+1-Isotop, [M]+ bei einem dauerhaften Kation) und was die Peaks zeigen: ein Ion am angegebenen Präkursor, an der erwarteten m/z, an beiden oder an keinem.
- **Dieselben Ergebnisse wie Python.** .NET liest Summenformeln, InChI (Ladungs-, Protonen- und Isotopenschicht) und SMILES mit einem eigenen kleinen Leser. Auf den Spektren der Läufe 7 und 8 stimmt es bei 100 % von MassBank (63.117 Spektren) und 99,9 % von GNPS (12.194; [Details](results/review/dotnet_check.md)) mit der Python-Referenz (RDKit) überein; der Anteil bei unmöglichen Massen bei 100 % und 99,93 %. Die 12 Abweichungen in GNPS sind Strukturen, die RDKit nicht oder anders liest, z. B. ein InChI eines Kations ohne Ladungsschicht.
- **Schnell:** alle 79.649 MS2-Spektren im positiven Modus von MassBank in 3 bis 4 Sekunden auf einem GitHub-Rechner.
- **Getestet** mit Vektoren aus Python ([`scripts/check_vectors.py`](scripts/check_vectors.py)) bei jedem .NET-Workflow-Lauf und auf beiden ganzen Bibliotheken in [`review.yml`](.github/workflows/review.yml).

**Bericht für Kuratoren und Prüfliste.** `--report` schreibt zusätzlich einen Markdown-Bericht, den man ohne die CSV lesen kann:

```bash
# Bericht: Übersicht, Befunde nach Quelle, Beispiele je Art von Befund
peakperplexity check library.msp --out findings.csv --report report.md

# mit Modell: auch die starken Peaks, die es markiert (clean v1.1), und die Prüfliste
peakperplexity check library.msp --out findings.csv --report report.md --model peakperplexity-dreams-int8.onnx --max-noise 0.9
```

- **Der Bericht** (englisch) enthält eine Übersichtstabelle, eine Tabelle nach Quelle (MassBank-Beiträger, sonst Einreicher oder PI eines Eintrags), bis zu 25 Beispiele je Art von Präkursor-Befund, die Befunde zur exakten Masse nach Quelle, die Spektren mit starken Peaks weit über dem Präkursor und eine kurze Beschreibung jeder Prüfung. Berichte zu den zwei ganzen Bibliotheken, geschrieben von [`review.yml`](.github/workflows/review.yml): [MassBank](results/review/check_massbank.md) (79.649 Spektren geprüft; 358 Präkursor-Befunde, 8.043 Befunde zur exakten Masse, 600 Spektren mit starken Peaks weit über dem Präkursor) und [GNPS](results/review/check_gnps.md) (13.681 geprüft; 1.202 Präkursor-Befunde, 780 mit starken Peaks weit darüber). Jeder Befund heißt *hier hinschauen*, nicht *falsch*; wie viele sich bei der Prüfung von Hand bestätigt haben, steht in [Abschnitt 7.7](#77-lauf-8-die-ganze-massbank-bibliothek-und-eine-prüfliste-9-dezember-2026).
- **Mit `--model`** bekommt die CSV drei weitere Spalten: die Zahl der starken Peaks, die das Modell markiert (`flagged_strong_peaks`), die Zahl der übereinstimmenden Signale und ob das Spektrum auf der Prüfliste steht (mindestens ein markierter Peak und zwei Signale, oder zehn und mehr markierte Peaks, wie in Lauf 8). Das Modell ist optional; ohne es bleibt `check` eine reine Prüfung von Metadaten und Peaks.

**NuGet-Pakete.** Bibliothek und Werkzeug werden bei jedem .NET-Workflow-Lauf gepackt: `PeakPerplexity.Net` (die Bibliothek, etwa 50 KB) und `PeakPerplexity.Tool` (das Kommandozeilenwerkzeug als .NET-Tool, etwa 106 MB, weil es ONNX Runtime für Windows, Linux und macOS mitbringt). Der Workflow installiert das gepackte Werkzeug und führt damit `check` als Test aus. Die Pakete liegen 30 Tage als Workflow-Artefakt bereit und sind **noch nicht** auf nuget.org veröffentlicht; die Modelle sind nie Teil eines Pakets. Nach der Veröffentlichung:

```bash
dotnet tool install -g PeakPerplexity.Tool
peakperplexity check library.msp --out findings.csv --report report.md
```

**UltraMS (Lauf 11).** Auf dieselbe Weise aus dem Hugging-Face-Checkpoint `dsadd4/UltraMS-Unsupervised` exportiert, mit FP16 statt einer float32-Datei als genauer Variante (Eingaben: Peaks, Aufmerksamkeitsmaske, Präkursor-m/z, Positionen und Blätter der verdeckten Peaks; Ausgaben: Log-Wahrscheinlichkeiten der drei Stufen). In INT8 und INT4 bleiben die m/z-Codebücher float32.

| Variante | Größe | Mittlere Abweichung von PyTorch (Bits) | 99. Perzentil | Pearson r | AUC Rauscherkennung |
|---|---|---|---|---|---|
| PyTorch (Referenz) | – | 0 | 0 | 1 | 0,944 |
| FP16 | 412 MB | 0,001 | 0,003 | 1,0000 | 0,944 |
| **INT8** | 210 MB | **0,04** | 0,21 | 0,9998 | 0,945 |
| **INT4** | 137 MB | 0,26 | 1,23 | 0,994 | 0,945 |

*125 Spektren (5 DreaMS-Beispiele, 30 MassBank-Spektren im Positiv- und 30 im Negativmodus, dieselben 60 mit eingefügten Rauschpeaks), 7 Durchläufe pro Fenster. Details: [`onnx/results_ultrams/verification.md`](onnx/results_ultrams/verification.md).*

`--model` nimmt beide Modelle; PeakPerplexity.Net erkennt sie an ihren Eingaben. Mit UltraMS nimmt `score` auch Spektren im Negativmodus und m/z bis 2.000 und verwendet 7 Durchläufe pro Fenster. `clean` und `check --model` brauchen weiter DreaMS, weil die Bereinigungsregel auf DreaMS-Bits angepasst ist. .NET und Python stimmen auf 0,00002 Bits überein.

```bash
peakperplexity score negativmodus.msp --model peakperplexity-ultrams-int8.onnx --out scores.csv --peaks peaks.csv
```

**UltraMS-Embedding-Modelle (Lauf 12).** MoNA contrastive und Search als `peakperplexity-ultrams-{mona|search}-{fp16|int8|int4}.onnx` (Eingaben: Peaks, Aufmerksamkeitsmaske, Präkursor-m/z; Ausgabe: `embedding`). In .NET:

```csharp
using var search = new UltraMsEmbedder("peakperplexity-ultrams-search-int8.onnx");
float[]? a = search.Embed(spectrumA), b = search.Embed(spectrumB);   // Länge 1
double similarity = UltraMsEmbedder.Cosine(a!, b!);
```

Bisher ein Workflow-Artefakt von [`ultrams-embed`](.github/workflows/ultrams-embed.yml) (14 Tage aufbewahrt), kein Release; abgeleitet aus den UltraMS-Gewichten (Apache 2.0).

**Woher die UltraMS-Modelle kommen:** FP16, INT8 und INT4 aus dem Release [`ultrams-onnx-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1), mit SHA-256-Prüfsummen, einer Beschreibung der Ein- und Ausgaben und dem Lizenztext (Apache 2.0). **Empfehlung:** INT8 als Standard, FP16, wenn die Bits möglichst genau PyTorch entsprechen sollen (0,001 Bits), INT4, wenn es auf die Größe ankommt. Selbst bauen: mit dem Workflow [`ultrams`](.github/workflows/ultrams.yml) oder lokal mit `python onnx/export_ultrams.py --ckpt model.pt --massbank <msp> --examples <mgf>`. Sie sind aus den UltraMS-Gewichten abgeleitet (Li et al., Apache 2.0) und stehen unter derselben Lizenz.

**Woher die Modelle kommen:** INT8 und INT4 gibt es zum Herunterladen im Release [`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2), mit SHA-256-Prüfsummen und einer Beschreibung der Ein- und Ausgaben (mehrere verdeckte Peaks pro Durchlauf, Lauf 6). Das ältere Release [`onnx-models-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v1) verdeckt einen Peak pro Durchlauf und funktioniert weiter mit `--passes 1`. FP8 wird nicht veröffentlicht (so groß wie INT8, aber ungenauer). Selbst bauen: mit dem Workflow `onnx-dotnet` oder lokal mit `python onnx/export_onnx.py --ckpt ssl_model.ckpt --massbank <msp> --examples <mgf>`. Die Modelle sind aus den DreaMS-Gewichten abgeleitet (Bushuiev et al., CC BY 4.0) und stehen unter derselben Lizenz.

### 9.3 Fahrplan

1. ✅ `ssl_model.ckpt` mit Kopf laden und die gespeicherten Trainingseinstellungen prüfen (Lauf 1).
2. ✅ Bits pro Peak für MassBank-Spektren, Test mit eingebauten Fehlern, Vergleichsmaße (Lauf 1).
3. ✅ Lauf 2: tolerante Bewertung, Peaks unter m/z 50 getrennt, Fenster für Spektren mit mehr als 60 Peaks, Test mit schwachem Rauschen, 500 Spektren, Aufschlüsselung nach Gerät.
4. ✅ Lauf 3: echte Wahrheit aus Wiederholungsspektren, Kalibrierung je Geräteklasse, Top-3-Score, GNPS als zweiter Datensatz.
5. ✅ Lauf 4: strengere Replikatgruppen, exakte Bits auf Peak-Ebene, GNPS auf Peak-Ebene und eine kuratierte Teilmenge, Peak-Obergrenze und gleichmäßig ausgelastete Rechner.
6. ✅ **.NET:** DreaMS mit Kopf als ONNX (INT8, FP8, INT4, gegen PyTorch geprüft, nach dem Muster von [FLARE.onnx](https://github.com/Agredo/FLARE.onnx)) und **PeakPerplexity.Net** mit Kommandozeilenwerkzeug (`score`, `clean`).
7. ✅ ONNX-Modelle veröffentlicht: Release [`onnx-models-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v1) (INT8, INT4), seit Lauf 6 [`onnx-models-v2`](https://github.com/Agredo/PeakPerplexity/releases/tag/onnx-models-v2).
8. ✅ Bereinigungsregel v1 aus Intensität + Bits, angepasst an den Replikatdaten aus Lauf 4, eingebaut in `clean` (.NET).
9. ✅ Lauf 5: Bereinigungsregel an 243 neuen MassBank-Gruppen und 31 GNPS-Gruppen geprüft; die Rangfolge hält, keine Regel je Gerät nötig; `clean` v1.1 markiert starke Peaks nur noch; empfohlene Schwellen je Art von Daten.
10. ✅ Lauf 6: mehrere verdeckte Peaks pro Durchlauf, etwa achtmal schneller bei gleicher Qualität; ONNX-Modelle v2 und `--passes` in .NET.
11. ✅ Ganze Bibliotheken bewerten: GNPS-Kernbibliothek (Lauf 7), MassBank (Lauf 8); Prüfliste für Kuratoren, kontrolliert mit zwei Tests ohne Modell. Von Hand geprüft: Die Befunde in den Metadaten und die Spektren mit zwei übereinstimmenden Signalen halten. Als Nächstes: den Betreibern beider Bibliotheken melden (Entwürfe gibt es, nicht verschickt).
12. ✅ Die Prüfungen ohne Modell in .NET: `peakperplexity check`, dieselben Ergebnisse wie Python.
13. ✅ Lauf 9: Findet eine bereinigte Bibliothek mehr Verbindungen richtig? Mit Kosinus- und Entropie-Ähnlichkeit nicht, mit und ohne Präkursor-Filter. Mit binärer Ähnlichkeit und rohen GNPS-Spektren hilft die Bereinigung (offene Suche bis +4,4 Punkte), aber das Entfernen der schwächsten Peaks hilft genauso: Das Modell fügt der Intensität nichts hinzu. Noch nicht geprüft: Analogsuche, molekulare Netzwerke.
14. Größere echte Wahrheit für rohe Spektren, vor allem Orbitrap (andere Bibliotheken mit technischen Wiederholungen).
15. ◐ NuGet-Pakete `PeakPerplexity.Net` und `PeakPerplexity.Tool` (0.3.0): bei jedem .NET-Workflow-Lauf gebaut und getestet, noch nicht veröffentlicht. Noch offen: Peak-Karten mit [MolDraw.Net](https://github.com/Agredo/MolDraw.Net).
16. Neuheit gegen Fehler: seltene Substanzklassen.
17. ✅ Lauf 10: FLARE als Stufe 2 und die Kombination mit Stufe 1, auf MassSpecGym (unbekannte Moleküle) und auf MassBank und GNPS gegen die Spektren anderer Beiträger. Grob falsche Strukturen werden gefunden, ähnliche und chimäre Spektren kaum; gegen Spektren anderer Beiträger bei ähnlicher Energie reichert FLARE abweichende Spektren um das 4-Fache an, und Stufe 1 fügt dem nichts hinzu. Neue Prüfung ohne Modell: Intensität bei unmöglichen Massen (in `check`). Noch offen: Stufe 2 und erklärte Intensität in .NET (kompakte Kandidatendatei je Summenformel).
18. ✅ Lauf 11: UltraMS als zweites Modell für Stufe 1, als ONNX (INT8, INT4) und in .NET. Es sagt Peaks viel besser vorher, findet Rauschen aber nicht besser als DreaMS; neu ist der Negativmodus. Modelle veröffentlicht als Release [`ultrams-onnx-v1`](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1) (FP16, INT8, INT4). Noch offen: eine Bereinigungsregel auf UltraMS-Bits.
19. ✅ Lauf 12: die UltraMS-Embedding-Modelle (MoNA, Search) als ONNX und in .NET. Search ist in der offenen Suche viel besser als der Cosinus, MoNA zwischen Bibliotheken mit Präkursor-Filter; beide könnten die Testspektren gesehen haben. Noch offen: ein Test auf Spektren, die sie nicht gesehen haben, und damit eine Prüfung „ähnelt dieses Spektrum den anderen Spektren seiner Verbindung?“.
20. Erst wenn das alles trägt: autoregressiver Kopf bzw. hybrides Training (Stufe 3).
21. ✅ Lauf 13: Zahlen ohne Modell (Intensität über dem Boden des Spektrums, Chemie aus m/z) gegen die DreaMS-Bits. Bei echtem Rauschen schlägt eine logistische Regel darauf (Kandidat für Regel v2) Intensität + Bits (AUC 0,87 / 0,88 statt 0,83 / 0,83 auf ungesehenen MassBank- und GNPS-Gruppen); die Bits bringen höchstens 0,006. Erstes Signal für chimäre Spektren (zufällige zweite Verbindung).
22. ◐ Regel v2 in .NET und in der Bibliothekssuche ([Lauf 14](#71-lauf-14-regel-v2-in-net-und-in-der-bibliothekssuche-21-dezember-2026-neuester-stand)): ✅ `clean --rule v2` ohne Modell, identisch mit Python; ✅ in der Bibliothekssuche nie schlechter als rohe Spektren und besser als v1. Noch offen: Negativmodus, Spectral Denoising als Vergleichsmaß.
23. Grundwahrheit aus Rohdaten: Verdünnungsreihen, Ko-Elution, Präkursor-Reinheit, absolute Intensitäten und Rauschniveaus (zusammen mit Punkt 14; [Abschnitt 6](#über-die-überraschung-hinaus-drei-ideen-nach-lauf-13-noch-nicht-getestet)).
24. Ein Diskriminator statt eines Vorhersagers (ELECTRA für Spektren), mit DreaMS oder UltraMS als Generator und den echten Fehlerarten aus den Läufen 8 und 10 als Negativbeispielen.
25. Likelihood-Verhältnis: Bits minus ein einfaches Hintergrundmodell, für Neuheit vs. Fehler (zusammen mit Punkt 16); vier Felder je Peak für chimäre Spektren.

---

## Glossar

| Begriff | Bedeutung |
|---|---|
| **m/z** | Masse-zu-Ladung-Verhältnis eines Ions, die „Position“ eines Peaks |
| **Peak** | Ein Signal im Spektrum: m/z und Intensität |
| **MS/MS** | Tandem-Massenspektrometrie: Ion auswählen, zerlegen, Bruchstücke messen |
| **Präkursor** | Das ausgewählte Ion, bevor es zerlegt wird |
| **Basispeak** | Der intensivste Peak eines Spektrums (relative Intensität 1,0) |
| **Massendefekt** | Differenz zwischen exakter und nächster ganzer Masse (z. B. H +0,0078, O −0,0051); er hängt von den Elementen ab und verrät daher, welche Summenformeln eine Masse haben kann |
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
| **Diskriminator** | Ein Modell, das entscheidet, ob eine Eingabe (hier: ein Peak) echt ist oder ersetzt wurde, statt sie vorherzusagen |
| **Likelihood-Verhältnis** | Wahrscheinlichkeit unter einem Modell geteilt durch die unter einem anderen; hebt auf, was beide ungewöhnlich finden |
| **ROC-AUC** | Wahrscheinlichkeit, dass ein zufällig gewähltes schlechtes Beispiel einen höheren Score bekommt als ein zufällig gewähltes gutes; 1,0 = perfekt, 0,5 = Zufall |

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

**Daten**
- [MassBank-data Releases](https://github.com/MassBank/MassBank-data/releases) (in den Läufen verwendete Spektren)
- [MassSpecGym: A benchmark for the discovery and identification of molecules](https://arxiv.org/abs/2410.23326) (Bushuiev et al., NeurIPS 2024), [Daten](https://huggingface.co/datasets/roman-bushuiev/MassSpecGym) (Lauf 10)

**Stufe 2**
- [FLARE: Fine-grained Learning for Alignment of spectra-molecule REpresentation Enhances Metabolite Annotation](https://www.biorxiv.org/content/10.64898/2026.01.27.702086v1) (bioRxiv 2026), [Demo](https://huggingface.co/spaces/HassounLab/FLARE); .NET-Portierung [FLARE.Net](https://github.com/Agredo/FLARE.Net), ONNX-Modelle [FLARE.onnx](https://github.com/Agredo/FLARE.onnx)

**Zweites Modell für Stufe 1 (Lauf 11)**
- [Deciphering Molecular Language for Spectral Interpretation with a Foundation Model Pretrained on Repository-Wide Metabolomics Data](https://www.biorxiv.org/content/10.64898/2026.11.14.766667v1) (UltraMS, bioRxiv 2026), [Code](https://github.com/Dsadd4/UltraMS), [Modell](https://huggingface.co/dsadd4/UltraMS-Unsupervised)

**Training und Kalibrierung**
- [Focal Loss for Dense Object Detection](https://arxiv.org/abs/1708.02002) (Lin et al., 2017)
- [On Calibration of Modern Neural Networks](https://arxiv.org/abs/1706.04599) (Guo et al., 2017): Temperature Scaling

**Hybride Trainingsziele (Sprachmodelle)**
- XLNet (Yang et al., 2019), GLM (Du et al., 2022), UL2 (Tay et al., 2022)

**Lauf 13 und die Ideen in Abschnitt 6**
- [Denoising Search doubles the number of metabolite and exposome annotations in human plasma using an Orbitrap Astral mass spectrometer](https://doi.org/10.1038/s41592-025-02646-x) (Kong et al., *Nature Methods* 2025): Spectral Denoising
- [Recognizing Contamination Fragment Ions in Liquid Chromatography–Tandem Mass Spectrometry Data](https://pubs.acs.org/doi/10.1021/jasms.0c00478) (Xing et al., *JASMS* 2021): MS2Purifier
- [De Novo Cleaning of Chimeric MS/MS Spectra for LC-MS/MS-Based Metabolomics](https://doi.org/10.1021/acs.analchem.3c00736) (Zhao et al., *Analytical Chemistry* 2023): DNMS2Purifier
- [msPurity: Automated Evaluation of Precursor Ion Purity for Mass Spectrometry-Based Fragmentation in Metabolomics](https://doi.org/10.1021/acs.analchem.6b04358) (Lawson et al., *Analytical Chemistry* 2017)
- [ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators](https://arxiv.org/abs/2003.10555) (Clark et al., ICLR 2020)
- [Pre-trained Maldi Transformers improve MALDI-TOF MS-based prediction](https://doi.org/10.1016/j.compbiomed.2025.109695) (De Waele et al., *Computers in Biology and Medicine* 2025)
- [Input complexity and out-of-distribution detection with likelihood-based generative models](https://arxiv.org/abs/1909.11480) (Serrà et al., ICLR 2020)

## Lizenz

- **Code** (Python-Skripte, Workflows, die .NET-Bibliothek und das Kommandozeilenwerkzeug): [MIT](LICENSE).
- **ONNX-Modelle:** abgeleitet von den DreaMS-Gewichten (Bushuiev et al.) und wie diese unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) verbreitet. Sie fallen nicht unter die MIT-Lizenz und sind nicht Teil der NuGet-Pakete. Die UltraMS-Modelle ([Release](https://github.com/Agredo/PeakPerplexity/releases/tag/ultrams-onnx-v1), Lauf 11) sind aus den UltraMS-Gewichten (Li et al.) abgeleitet und stehen wie diese unter [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
- **Spektren und Metadaten** in `results/` und in den Abbildungen stammen aus MassBank und GNPS und bleiben unter den Lizenzen dieser Bibliotheken.

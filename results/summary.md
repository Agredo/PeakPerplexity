# PeakPerplexity: erster Lauf mit DreaMS

- Spektren: 60 Kalibrierung, 60 Auswertung, 5 DreaMS-Beispiele, 365 bewertet (von 365)
- Quelle: `MassBank_NISTformat` (63117 im DreaMS-Bereich), `MassBank_RIKENformat` (60402 im DreaMS-Bereich), `example_5_spectra` (5 im DreaMS-Bereich)
- Rechenzeit: 3.08 s pro Spektrum auf CPU
- Referenz: ein Modell ohne Wissen bräuchte log2(20.000) = **14.29 Bits pro Peak**

## Bits pro Peak je Bedingung

| Bedingung | n | Bits/Peak (T=1) | Bits/Peak (T*) | Perplexität (Median) | Max-Bits (Median) | Top-1-Treffer | MC-30 Bits/Peak |
|---|---|---|---|---|---|---|---|
| Sauber (Kalibrierung) | 60 | 9.01 | 8.94 | 461.6 | 14.10 | 6 % | 9.10 |
| Sauber (Auswertung) | 60 | 9.84 | 9.65 | 496.7 | 14.46 | 5 % | 9.57 |
| DreaMS-Beispiele | 5 | 10.35 | 10.16 | 1439.3 | 25.09 | 7 % | 9.70 |
| + Rauschpeaks | 60 | 11.55 | 11.20 | 2577.7 | 23.05 | 3 % | 11.79 |
| Chimär (2 Moleküle) | 60 | 9.62 | 9.44 | 629.3 | 17.84 | 4 % | 9.76 |
| Falsche Präkursormasse | 60 | 10.58 | 10.37 | 1021.2 | 15.79 | 4 % | 10.51 |
| Zufällige m/z (Extremfall) | 60 | 13.75 | 13.36 | 10948.4 | 17.79 | 0 % | 14.51 |

## Trennschärfe: sauber vs. gestört (ROC-AUC)

1,0 = perfekt getrennt, 0,5 = Zufall. Spektrale Entropie und Peakzahl sind die einfachen Vergleichsmaße.

| Störung | Bits/Peak | Bits/Peak (T*) | Max-Bits | MC-30 | Spektrale Entropie | Peakzahl |
|---|---|---|---|---|---|---|
| + Rauschpeaks | 0.73 | 0.73 | 0.77 | 0.75 | 0.61 | 0.60 |
| Chimär (2 Moleküle) | 0.49 | 0.49 | 0.65 | 0.53 | 0.76 | 0.76 |
| Falsche Präkursormasse | 0.58 | 0.59 | 0.58 | 0.59 | 0.50 | 0.50 |
| Zufällige m/z (Extremfall) | 0.90 | 0.91 | 0.67 | 0.91 | 0.50 | 0.50 |

## Peak-Ebene: sind eingefügte Peaks überraschender als echte?

| Störung | echte Peaks (Bits, Mittel) | eingefügte Peaks (Bits, Mittel) | ROC-AUC |
|---|---|---|---|
| + Rauschpeaks | 9.52 (1241) | 16.48 (364) | 0.91 |
| Chimär (2 Moleküle) | 9.81 (1225) | 8.93 (1077) | 0.47 |
| Zufällige m/z (Extremfall) | – (0) | 13.16 (1337) | – |

## Temperatur-Kalibrierung

- Beste Temperatur auf den Kalibrierungsspektren: **T* = 1.15**
- Mittlere Bits pro Peak dort: 8.89 bei T = 1, 8.82 bei T*
- T* > 1 heißt: das Modell ist zu selbstsicher; T* < 1: zu vorsichtig (erwartet wegen Focal Loss).

## Auffälligste saubere Bibliotheksspektren (Kandidaten zum Ansehen)

| Spektrum | Name | Präkursor | Peaks | Bits/Peak | Max-Bits |
|---|---|---|---|---|---|
| `MassBank_RIKENformat:14028` | Triisopropanolamine | 192.1594 | 10 | 27.58 | 35.02 |
| `MassBank_NISTformat:MSBNK-Keio_Univ-KO002081` | b-Ala | 90.0 | 8 | 19.52 | 30.34 |
| `MassBank_NISTformat:MSBNK-BAFG-CSL23111016353` | 5-Aminosalicylic acid | 154.0499 | 21 | 16.42 | 37.44 |
| `MassBank_RIKENformat:22922` | 2-Hydroxyatrazine | 198.135 | 7 | 15.84 | 23.80 |
| `MassBank_NISTformat:MSBNK-NAIST-KNA00207` | Acetyl-CoA | 405.57 | 53 | 14.15 | 20.69 |
| `MassBank_NISTformat:MSBNK-Keio_Univ-KO002878` | Ethionine | 164.0 | 7 | 14.03 | 18.32 |
| `MassBank_NISTformat:MSBNK-MSSJ-MSJ00486` | Tyramine | 138.0913 | 34 | 13.99 | 35.46 |
| `MassBank_RIKENformat:87575` | Apramycin sulfate | 540.0 | 21 | 13.26 | 17.41 |

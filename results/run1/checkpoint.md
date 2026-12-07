## Checkpoint `ssl_model.ckpt`

| Frage | Ergebnis |
|---|---|
| Dateigröße | 1392.7 MB |
| Parameter (state_dict) | 116.1 Mio. (464.2 MB) |
| davon Vorhersagekopf `ff_out` | 20.5 Mio. |
| Kopf `ff_out` vorhanden | ja |
| Optimizer-Zustände enthalten | ja (928.4 MB) |
| Trainingsschritte | Epoche 6, Schritt 71500 |
| `train_objective` | 'mask_mz_hot' |
| `focal_loss_gamma` | 5.0 |
| `hot_mz_bin_size` | 0.05 |
| `frac_masks` | 0.3 |
| `mask_intens_strategy` | 'intens_p' |
| `max_peaks_n` | 60 |

<details><summary>Parameter je Modul</summary>

| Modul | Parameter |
|---|---|
| `transformer_encoder` | 88,111,104 |
| `ff_out` | 20,500,000 |
| `ff_fourier` | 7,432,148 |
| `fourier_enc` | 11,994 |
| `ro_out` | 2,048 |
| `ff_peak` | 132 |

</details>

# Recorded results

These CSVs contain the aggregate values from the existing figures and notebook, rounded to the precision shown there. Individual runs from the multi-seed comparison are unavailable. Blank metric fields indicate values absent from the recorded figures and notebook summary.

| File | Contents |
|---|---|
| [early_stopped_metrics.csv](early_stopped_metrics.csv) | Initial runs at seed 42 (XGBoost 3.3.0). Experiment B's autoencoder is shared by B1 and B2. |
| [destination_port_comparison.csv](destination_port_comparison.csv) | Fixed-round means (XGBoost 3.4.1, CPU). A uses seeds 42, 1 and 2 at 200 rounds. B1 and B2 use seeds 42, 1, 2, 3 and 4 at 300 rounds. |
| [known_attack_confusion_matrix.csv](known_attack_confusion_matrix.csv) | Experiment A's 13-class XGBoost confusion matrix, excluding Heartbleed. Rows are true classes and columns are predicted classes. |

Recall and false-positive rates are percentages on a 0 to 100 scale. Macro-F1 is on a 0 to 1 scale. The matrix contains flow counts.

The [notebook](../network.ipynb) writes fresh evaluation metrics and per-seed comparison results to `data/results/` when executed.

# Network intrusion detection

This project tests how well machine learning intrusion detectors generalise to attacks they have never seen. It compares an XGBoost classifier with an autoencoder trained on benign flows using the improved CICIDS2017 dataset. The experiments and training pipeline are in [network.ipynb](network.ipynb).

![XGBoost port scan recall was 99.4% with a related attack in training and 0.9% without it.](figures/port-scan-recall.svg)

In the initial runs, removing Thursday's related internal port scan from training and validation reduced XGBoost's recall on Friday's port scan from **99.4% to 0.9%**. This suggests that detecting unfamiliar port scans depends heavily on the similarity of the training traffic.

## Experiments

![Experiment A splits each day and class into 59.5% training, 10.5% validation and 30% testing. Experiment B uses Monday to Thursday for training and validation (85% and 15%) and Friday for testing.](figures/experiment-splits.svg)

- **A** uses later flows from known attack campaigns to test multiclass classification.
- **B1** uses Monday to Thursday for training and validation, then tests on Friday's unseen attack labels (DDoS, port scan and botnet). Related scanning and flooding traffic remains in training.
- **B2** also excludes Thursday's related internal port scan from training and validation.

IP addresses, flow IDs and source ports are removed. Feature selection and preprocessing use training rows. Both B branches use the same Friday test set and a 1% false-positive target on benign validation traffic. The autoencoder's weights are trained on benign flows, with preprocessing fitted on all training flows. B1 and B2 share the autoencoder and preprocessing fitted on B1.

## Results

The initial experiments used seed 42 and XGBoost 3.3.0 with early stopping. Recall measures the share of attack flows detected, regardless of the predicted class. FPR is the share of benign test flows flagged as attacks.

| Model | Experiment | Recall | FPR |
|---|---|---:|---:|
| XGBoost | A | 99.78% | 0.08% |
| XGBoost | B1 | 99.33% | 1.74% |
| XGBoost | B2 | 51.48% | 1.52% |
| Autoencoder | A | 43.30% | 1.64% |
| Autoencoder | B1/B2 (shared) | 33.85% | 1.42% |

XGBoost achieved a macro-F1 of 0.917 across 13 classes (including benign) in Experiment A. In Experiment B, both XGBoost branches detected nearly all DDoS flows, while every detector missed most botnet flows. The realised false-positive rates on Friday exceeded the 1% validation target.

<details>
<summary>Detailed results</summary>

![Friday recall by attack type](figures/unseen-attack-recall.svg)

![Experiment A XGBoost confusion matrix showing raw flow counts and row-normalised colour](figures/known-attack-confusion-matrix.svg)

![Overall attack detection recall by experiment](figures/recall-by-experiment.svg)

![False-positive rate and detection recall](figures/false-positive-recall.svg)

</details>

## Destination port comparison

XGBoost was retrained on identical rows with and without destination port, using fixed training lengths and matching seeds for both settings.

![Mean recall with and without destination port after 300 boosting rounds.](figures/destination-port-recall.svg)

Across five seeds at 300 rounds, removing destination port barely changes the B1-B2 port scan gap. Botnet recall is more sensitive to the port, falling from 96.9% to 0% in B2. All 736 labelled botnet flows use destination port 8080, so the port can act as a shortcut.

<details>
<summary>False-positive rates and macro-F1</summary>

![Destination port comparison of realised false-positive rate and Experiment A macro-F1](figures/destination-port-metrics.svg)

</details>

The [notebook](network.ipynb) contains the detailed results and limitations for the comparison. The [results directory](results/) contains the displayed aggregate metrics and confusion matrix in CSV format, at the precision shown in the figures. The destination port CSV contains means across seeds.

## Setup

Use Python 3.12 and run these commands from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Download the [improved CICIDS2017 dataset](https://intrusion-detection.distrinet-research.be/CNS2022/Datasets/CICIDS2017_improved.zip) from the CNS 2022 release and extract `monday.csv` through `friday.csv` into `data/cicids2017_improved/`. See the [dataset's project page](https://intrusion-detection.distrinet-research.be/CNS2022/index.html) for provenance and citation details.

## Running

Open the notebook and run all cells in order.

```bash
jupyter lab network.ipynb
```

To repeat the destination port comparison, install XGBoost 3.4.1 before launching Jupyter. Keep `DROP_DST_PORT = False` and set `RUN_PORT_COMPARISON = True` in the notebook's last cell.

```bash
python -m pip install xgboost==3.4.1
```

The notebook also supports command-line execution.

```bash
jupyter nbconvert --to notebook --execute network.ipynb --output-dir data/results --ExecutePreprocessor.timeout=-1
```

The dataset has about 2.1 million rows and needs substantial memory. A GPU speeds up the main training runs. The destination port comparison runs on CPU. Generated splits and results are written to `data/splits/` and `data/results/`, including per-seed results from the optional comparison.

## Verification

GitHub Actions runs both notebook configurations on a small synthetic dataset for each pull request and push to `main`. Apply the `full-data` label to a pull request to run the full dataset, or start Notebook CI from the Actions tab with `full_data` enabled. The full run can take considerably longer on the CPU runner. Executed notebooks and results are available as workflow artifacts.

After installing the dependencies in the virtual environment, run these commands to verify both configurations locally with the full dataset.

```bash
python -m pip check
python -m ipykernel install --sys-prefix --name network-intrusion
python scripts/verify_notebook.py --experiment main --full-data

python -m pip install xgboost==3.4.1
python -m pip check
python scripts/verify_notebook.py --experiment port --full-data
```

Omit `--full-data` for the quicker synthetic-data checks. The verification script saves outputs to `data/verification/`.

## Limitations

The main results come from a single seed. Botnet recall varies substantially between runs, and B2's port scan recall is much higher at 100 rounds than at 300 rounds. The dataset covers one week of scripted traffic on a small testbed, limiting how far these findings generalise to real networks.

The direct dependencies are pinned for a repeatable setup. Only the XGBoost versions of the recorded runs are documented. Results can vary with software and hardware.

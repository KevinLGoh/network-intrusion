# Network intrusion detection

This project tests whether a machine learning intrusion detector learns attack behaviour or mostly recognises attacks it has already seen. It uses the improved CICIDS2017 dataset, an XGBoost classifier and an autoencoder trained only on benign traffic. The whole pipeline lives in one notebook, `network.ipynb`.

## Does the model generalise to unseen port scans?

![Horizontal bar chart comparing 99.4% port scan recall with a related training attack (B1) and 0.9% without it (B2).](figures/port-scan-recall.svg)

Removing Thursday's related internal port scan from training reduced XGBoost's recall on Friday's port scan from **99.4% to 0.9%**, a drop of 98.5 percentage points. Both branches use the same Friday test set and a 1% false-positive target on validation traffic. The result suggests that the detector relies heavily on having seen similar scanning behaviour during training.

## Experiments

Each attack in CICIDS2017 ran once, on one day, so a single split can't test both known and unseen attacks. The notebook runs two experiments instead.

![Experiment A splits flows within each day and class chronologically into 59.5% training, 10.5% validation and 30% testing. Experiment B uses the first 85% of flows in each day and class from Monday to Thursday for training, the last 15% for validation and all of Friday for testing.](figures/experiment-splits.svg)

Experiment A tests on later flows from known attack campaigns. Experiment B tests on Friday's port scan, DDoS and botnet campaigns, which never appear in training. Branch B1 keeps Thursday's related internal port scan in training, and B2 removes it.

IP addresses and flow IDs are dropped so the model can't memorise the attackers. Feature selection and scaling use training rows only, and the Experiment B thresholds are fixed on benign validation traffic at a 1% false-positive target before the test set is used.

## Results

![Grouped bar chart comparing XGBoost B1, XGBoost B2 and the autoencoder on DDoS, port scan and botnet traffic.](figures/unseen-attack-recall.svg)

XGBoost detected nearly all DDoS flows in both branches. Every detector missed most botnet traffic. The autoencoder detected more port scans than B2, but its overall recall was lower than both XGBoost branches.

![Experiment A XGBoost confusion matrix showing raw flow counts, shaded by the proportion of each true class. Slow DoS attacks are frequently confused with one another and with benign traffic.](figures/known-attack-confusion-matrix.svg)

XGBoost achieved a macro-F1 of 0.917 on known attacks. Slow HTTP attacks were its weakest classes, with many Slowhttptest flows classified as Slowloris or benign. Heartbleed is excluded from the matrix because too few flows support reliable per-class reporting.

![Bar chart of overall attack detection recall for XGBoost and the autoencoder in Experiments A, B1 and B2.](figures/recall-by-experiment.svg)

Recall here measures whether an attack flow was flagged, regardless of the predicted attack family. The same Experiment B autoencoder is used in B1 and B2 because both have the same benign training pool.

![Scatter plot of realised false-positive rate against overall attack recall for XGBoost and the autoencoder in Experiments A and B.](figures/false-positive-recall.svg)

XGBoost's false-positive rate was 0.08% on known attacks, rising to 1.74% in B1 and 1.52% in B2. The models in Experiment B all exceeded the 1% false-positive target set on validation traffic, showing how the operating point can shift when benign traffic changes.

The figures use the recorded results from the project report (Tables 1 and 3 and Appendix B).

## Setup

Use Python 3.11 or 3.12, and run these from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Download the [improved CICIDS2017 dataset](https://intrusion-detection.distrinet-research.be/CNS2022/Datasets/CICIDS2017_improved.zip) from the CNS 2022 release. Use this version, not the original CICIDS2017 CSVs. Extract it and put the five daily files in `data/cicids2017_improved/`.

- monday.csv
- tuesday.csv
- wednesday.csv
- thursday.csv
- friday.csv

The raw data isn't included in this repository. See [the dataset's project page](https://intrusion-detection.distrinet-research.be/CNS2022/index.html) for provenance and citation details.

## Running

Open the notebook and run all cells in order.

```bash
jupyter lab network.ipynb
```

You can also run it from the command line.

```bash
jupyter nbconvert --to notebook --execute network.ipynb --output-dir data/results --ExecutePreprocessor.timeout=-1
```

The table has about 2.1 million rows, so you'll need a fair amount of RAM, and a GPU speeds up training. The notebook writes the frozen splits to `data/splits/` and the results to `data/results/`.

## Limitations

The results come from a single seed with fixed hyperparameters. CICIDS2017 is one week of scripted traffic on a small testbed, so the numbers show how the detectors compare on this benchmark, not how they would perform on a real network.

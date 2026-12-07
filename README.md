# Network intrusion detection

Machine learning experiments on the improved CICIDS2017 dataset using XGBoost and a PyTorch autoencoder. The notebook compares campaign-aware chronological splits with a held-out Friday evaluation, including a branch that excludes related attack traffic from training.

## Setup

Use Python 3.11 or 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Download [CICIDS2017 improved](https://intrusion-detection.distrinet-research.be/CNS2022/Datasets/CICIDS2017_improved.zip) from the CNS 2022 research release. Extract the archive and place the five files directly under `data/cicids2017_improved/`:

- monday.csv
- tuesday.csv
- wednesday.csv
- thursday.csv
- friday.csv

Use the improved dataset, not the original CICIDS2017 CSV release. Raw data is not included. See [the research project](https://intrusion-detection.distrinet-research.be/CNS2022/index.html) for dataset provenance and citation information.

```bash
jupyter lab network.ipynb
```

Run all cells in order, or execute from the repository root:

```bash
jupyter nbconvert --to notebook --execute network.ipynb --output executed.ipynb --ExecutePreprocessor.timeout=-1
```

A GPU and sufficient RAM for the full dataset are recommended. Split records and results are generated under `data/splits/` and `data/results/`.

## Validation status

The notebook format and Python syntax have been checked. Full training and evaluation have not been rerun against the public dataset. Dependency ranges are proposed rather than a tested lockfile. The original modelling code is retained; saved notebook outputs have been cleared for privacy.

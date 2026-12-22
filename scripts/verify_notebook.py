"""Execute the notebook on synthetic or full data and validate its outputs."""

import argparse
import csv
import math
import random
import shutil
import tempfile
import urllib.request
from datetime import datetime, timedelta
from importlib.metadata import version
from itertools import product
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/cicids2017_improved"
DATASET_URL = "https://intrusion-detection.distrinet-research.be/CNS2022/Datasets/CICIDS2017_improved.zip"
CAMPAIGNS = {
    "monday": ("BENIGN",),
    "tuesday": ("BENIGN", "FTP-PATATOR", "SSH-PATATOR"),
    "wednesday": (
        "BENIGN", "DOS HULK", "DOS GOLDENEYE", "DOS SLOWLORIS", "DOS SLOWHTTPTEST", "HEARTBLEED",
    ),
    "thursday": (
        "BENIGN", "WEB ATTACK - BRUTE FORCE", "WEB ATTACK - XSS", "WEB ATTACK - SQL INJECTION",
        "INFILTRATION", "INFILTRATION - PORTSCAN",
    ),
    "friday": ("BENIGN", "PORTSCAN", "DDOS", "BOTNET"),
}


def create_fixture(directory: Path) -> None:
    """Generate small, deterministic campaigns with enough flows for each split."""
    directory.mkdir(parents=True)
    rng = random.Random(42)
    flow_id = 0
    for day_index, (day, labels) in enumerate(CAMPAIGNS.items()):
        rows = []
        for campaign_index, label in enumerate(labels):
            count = 11 if label == "HEARTBLEED" else 60
            for offset in range(count):
                flow_id += 1
                timestamp = datetime(2017, 7, 3) + timedelta(
                    days=day_index, hours=campaign_index, seconds=offset
                )
                packets = rng.randint(1, 100)
                rows.append({
                    "id": flow_id,
                    "Flow ID": f"flow-{flow_id}",
                    "Src IP": "192.0.2.1",
                    "Dst IP": "198.51.100.1",
                    "Src Port": rng.randint(49152, 65535),
                    "Dst Port": 8080 if label == "BOTNET" else rng.choice([21, 22, 80, 443, 50000]),
                    "Protocol": rng.choice([1, 6, 17]),
                    "Timestamp": timestamp.isoformat(sep=" "),
                    "Flow Duration": flow_id * 100,
                    "Flow Bytes/s": rng.lognormvariate(3, 1),
                    "Flow Packets/s": rng.uniform(1, 1000),
                    "Total Fwd Packet": packets,
                    "Subflow Fwd Packets": packets,
                    "Fwd URG Flags": 0,
                    "Bwd URG Flags": 0,
                    "URG Flag Count": 0,
                    "Attempted Category": -1,
                    "Label": label,
                })
        with (directory / f"{day}.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def prepare_full_data(directory: Path) -> None:
    if all((DATASET / f"{day}.csv").is_file() for day in CAMPAIGNS):
        directory.symlink_to(DATASET, target_is_directory=True)
        return

    directory.mkdir(parents=True)
    archive = directory.parent / "cicids2017.zip"
    with urllib.request.urlopen(DATASET_URL, timeout=120) as response, archive.open("wb") as file:
        shutil.copyfileobj(response, file)
    with ZipFile(archive) as dataset:
        for day in CAMPAIGNS:
            name = f"{day}.csv"
            matches = [entry for entry in dataset.namelist() if Path(entry).name == name]
            if len(matches) != 1:
                raise ValueError(f"Expected one {name} in the dataset archive")
            with dataset.open(matches[0]) as source, (directory / name).open("wb") as output:
                shutil.copyfileobj(source, output)


def verify_dependencies(experiment: str) -> None:
    pins = dict(line.split("==") for line in (ROOT / "requirements.txt").read_text().splitlines())
    if experiment == "port":
        pins["xgboost"] = "3.4.1"
    for package, expected in pins.items():
        installed = version(package).split("+", maxsplit=1)[0]
        if installed != expected:
            raise RuntimeError(f"{package} {installed} is installed, expected {expected}")


def check_metrics(results: Path, experiment: str) -> None:
    def read_csv(name: str) -> list[dict[str, str]]:
        with (results / name).open(newline="") as file:
            return list(csv.DictReader(file))

    def check_rates(rows: list[dict[str, str]], fields: tuple[str, ...]) -> None:
        for row in rows:
            for field in fields:
                value = float(row[field])
                assert math.isfinite(value) and 0 <= value <= 1, (field, value)

    a = read_csv("experiment_a_test.csv")
    b = read_csv("experiment_b_test.csv")
    assert [row["model"] for row in a] == ["gbm"]
    assert sorted(row["model"] for row in b) == ["autoencoder", "gbm_b1", "gbm_b2"]
    check_rates(a, ("val_macro_f1", "test_macro_f1", "test_weighted_f1", "type_I_err", "type_II_err"))
    check_rates(b, ("recall@1%FPR", "realised_FPR", "recall_DDoS", "recall_Portscan", "recall_Botnet"))

    if experiment == "port":
        comparison = read_csv("port_comparison.csv")
        arms = ("port", "no port")
        expected = set(product(("A",), arms, (42, 1, 2), (200,)))
        expected.update(product(("B1", "B2"), arms, (42, 1, 2, 3, 4), (100, 200, 300)))
        actual = {(row["model"], row["arm"], int(row["seed"]), int(row["rounds"])) for row in comparison}
        assert len(comparison) == len(expected) and actual == expected
        check_rates([row for row in comparison if row["model"] == "A"], ("macro_f1", "FPR"))
        check_rates(
            [row for row in comparison if row["model"] != "A"],
            ("FPR", "recall_DDoS", "recall_Portscan", "recall_Botnet"),
        )


def main() -> None:
    import nbformat
    from nbclient import NotebookClient

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", choices=("main", "port"), default="main")
    parser.add_argument("--full-data", action="store_true")
    args = parser.parse_args()

    verify_dependencies(args.experiment)
    notebook = nbformat.read(ROOT / "network.ipynb", as_version=4)
    nbformat.validate(notebook)
    if args.experiment == "port":
        comparison = next(cell for cell in notebook.cells if cell.id == "port-comparison-1")
        assert "RUN_PORT_COMPARISON = False" in comparison.source
        comparison.source = comparison.source.replace("RUN_PORT_COMPARISON = False", "RUN_PORT_COMPARISON = True", 1)

    mode = "full" if args.full_data else "smoke"
    output_root = ROOT / "data/verification" / mode / args.experiment
    output_root.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="run-", dir=output_root))
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        dataset = work / "data/cicids2017_improved"
        dataset.parent.mkdir()
        if args.full_data:
            prepare_full_data(dataset)
        else:
            create_fixture(dataset)

        results = work / "data/results"
        try:
            NotebookClient(
                notebook, timeout=None, kernel_name="network-intrusion",
                resources={"metadata": {"path": str(work)}},
            ).execute()
            check_metrics(results, args.experiment)
        finally:
            nbformat.write(notebook, output / "network.ipynb")
            if results.is_dir():
                shutil.copytree(results, output, dirs_exist_ok=True)

    print(f"Verified {mode} {args.experiment} notebook and metrics in {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

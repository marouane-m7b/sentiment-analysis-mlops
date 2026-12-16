from pathlib import Path

import pytest

from sentiment_analysis.config import BaselineConfig, load_config
from sentiment_analysis.training import train_baseline

CONFIG_FILE = Path(__file__).resolve().parents[2] / "configs" / "baseline.toml"


@pytest.fixture
def training_config(tmp_path: Path) -> BaselineConfig:
    config = CONFIG_FILE.read_text(encoding="utf-8")
    config_path = tmp_path / "baseline.toml"
    for default, filename in (
        ("data/raw/sentiment.csv", "examples.csv"),
        ("models/baseline.joblib", "baseline.joblib"),
        ("reports/baseline-metrics.json", "metrics.json"),
    ):
        config = config.replace(default, (tmp_path / filename).as_posix())
    config_path.write_text(config, encoding="utf-8")
    return load_config(config_path)


@pytest.fixture
def sample_config(training_config: BaselineConfig) -> BaselineConfig:
    rows = ["text,sentiment"]
    for index in range(8):
        rows.extend(
            [
                f"Excellent enjoyable movie favor{index},positive",
                f"Awful boring movie avoid{index},negative",
            ]
        )
    training_config.paths.dataset.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return training_config


@pytest.fixture
def artifact_path(sample_config: BaselineConfig) -> Path:
    train_baseline(sample_config)
    return sample_config.paths.model

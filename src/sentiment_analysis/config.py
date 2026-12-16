"""Typed configuration for a baseline training run."""

import tomllib
from pathlib import Path
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

PositiveInt = Annotated[int, Field(gt=0)]
NonEmptyStr = Annotated[str, Field(min_length=1)]


class ConfigSection(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)


class TrainingPaths(ConfigSection):
    dataset: Path
    model: Path
    metrics: Path

    @model_validator(mode="after")
    def distinct_paths(self) -> Self:
        if len({path.resolve() for path in (self.dataset, self.model, self.metrics)}) != 3:
            raise ValueError("Dataset, model and metrics paths must be distinct")
        return self


class DatasetConfig(ConfigSection):
    text_column: NonEmptyStr
    label_column: NonEmptyStr
    split_column: NonEmptyStr = "split"

    @model_validator(mode="after")
    def distinct_columns(self) -> Self:
        if len({self.text_column, self.label_column, self.split_column}) != 3:
            raise ValueError("Text, label and split columns must be distinct")
        return self


class TrainingConfig(ConfigSection):
    seed: Annotated[int, Field(ge=0, le=2**32 - 1)]
    test_size: Annotated[float, Field(gt=0, lt=1)]
    max_features: PositiveInt
    ngram_range: tuple[PositiveInt, PositiveInt]
    max_iter: PositiveInt
    regularization: Annotated[float, Field(gt=0, allow_inf_nan=False)]
    model_version: NonEmptyStr

    @model_validator(mode="after")
    def ordered_ngram_range(self) -> Self:
        lower, upper = self.ngram_range
        if lower > upper:
            raise ValueError("ngram_range must be ordered from shortest to longest")
        return self


class BaselineConfig(ConfigSection):
    paths: TrainingPaths
    dataset: DatasetConfig
    training: TrainingConfig


def load_config(path: Path) -> BaselineConfig:
    """Read TOML. Relative data and output paths use the working directory."""
    with path.open("rb") as config_file:
        return BaselineConfig.model_validate(tomllib.load(config_file))

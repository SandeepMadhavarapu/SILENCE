import sys
import tomllib
from pathlib import Path

from silence_mapper import __version__

ROOT = Path(__file__).resolve().parents[1]
CFG = tomllib.loads((ROOT / "configs/study.toml").read_text(encoding="utf8"))


def test_layout():
    assert sys.version_info >= (3, 11)
    assert __version__ == CFG["study"]["version"]
    for folder in ("data/raw", "data/interim", "data/processed", "docs",
                   "configs", "notebooks", "reports"):
        assert (ROOT / folder).is_dir()


def test_guardrails():
    assert CFG["labels"]["depth_unit"] == "mm"
    assert CFG["labels"]["exclude_unknown_availability"] is True
    assert CFG["labels"]["require_full_window"] is True
    assert CFG["evaluation"]["allow_random_row_splits"] is False
    assert CFG["data_readiness"]["acquisition_authorized"] is False
    assert all(flag is False for flag in CFG["model_policy"].values())


def test_gate_consistency():
    gate = CFG["feasibility"]
    evaluation = CFG["evaluation"]
    assert gate["minimum_candidates_per_informative_storm"] > evaluation["budget_k"]
    assert gate["minimum_screening_gain"] < evaluation["minimum_meaningful_gain"]
    assert gate["minimum_confirmation_storms"] + gate[
        "minimum_informative_development_storms"
    ] <= gate["minimum_storms"]

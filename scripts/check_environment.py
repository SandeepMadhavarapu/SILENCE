"""Verify the local installation without accessing research data."""

import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

from silence_mapper.tracking import configure_local_tracking


def main():
    root = Path(__file__).resolve().parents[1]
    if sys.prefix == sys.base_prefix or sys.version_info < (3, 11):
        raise RuntimeError("Python 3.11+ virtual environment required")
    config = tomllib.loads((root / "configs/study.toml").read_text(encoding="utf8"))
    if config["data_readiness"]["acquisition_authorized"] is not False:
        raise RuntimeError("Acquisition must be disabled")
    print("Python", sys.version, sys.prefix)
    for package in ("silence-mapper", "pytest", "ruff", "pre-commit",
                    "dvc", "mlflow", "tzdata"):
        print(package, version(package))
    if not (root / ".dvc/config").is_file():
        raise RuntimeError("DVC missing")
    uri = configure_local_tracking(root)
    if not uri.startswith("sqlite:///") or not (root / ".local/mlflow.db").is_file():
        raise RuntimeError("Local SQLite tracking missing")
    print("Tracking", uri)
    print("DVC initialized. Acquisition disabled. No model run.")


if __name__ == "__main__":
    main()

"""Local SQLite tracking only."""

import os
from pathlib import Path


def configure_local_tracking(root: Path) -> str:
    os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"
    os.environ["DO_NOT_TRACK"] = "true"
    import mlflow
    from mlflow.tracking import MlflowClient

    local = root.resolve() / ".local"
    artifacts = local / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    uri = "sqlite:///" + (local / "mlflow.db").as_posix()
    mlflow.set_tracking_uri(uri)
    client = MlflowClient(tracking_uri=uri)
    name = "silence-environment"
    if client.get_experiment_by_name(name) is None:
        client.create_experiment(name, artifact_location=artifacts.as_uri())
    return uri

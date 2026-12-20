from silence_mapper.tracking import configure_local_tracking


def test_local_tracking(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOW_DISABLE_TELEMETRY", "true")
    monkeypatch.setenv("DO_NOT_TRACK", "true")
    import mlflow
    from mlflow.tracking import MlflowClient

    old = mlflow.get_tracking_uri()
    try:
        uri = configure_local_tracking(tmp_path)
        assert uri.startswith("sqlite:///")
        assert mlflow.get_tracking_uri() == uri
        assert (tmp_path / ".local/mlflow.db").is_file()
        client = MlflowClient(tracking_uri=uri)
        first = client.get_experiment_by_name("silence-environment")
        assert first is not None
        assert first.artifact_location.startswith("file:")
        assert configure_local_tracking(tmp_path) == uri
        second = client.get_experiment_by_name("silence-environment")
        assert first.experiment_id == second.experiment_id
    finally:
        mlflow.set_tracking_uri(old)

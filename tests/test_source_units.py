"""Synthetic fixtures only. No API or experimental results."""

import tomllib
from pathlib import Path

import pytest

from lab.source_units import (
    NY,
    PRIMARY_MM,
    SENSITIVITY_MM,
    floodnet_utc,
    inches_to_mm,
    normalize_event,
    request_ambiguous,
    request_interval,
    request_utc,
    straddles,
)


@pytest.mark.parametrize(
    ("raw", "mm", "four", "twelve"),
    [("1", 25.4, False, False), ("3.999", 101.5746, False, False),
     (4, 101.6, True, False), (12, 304.8, True, True)],
)
def test_event_ingress(raw, mm, four, twelve):
    row = dict(sensor_id="fixture", max_depth_inches=raw,
               flood_start_time="2023-09-29T12:00:00",
               flood_end_time="2023-09-29T13:00:00")
    event = normalize_event(row)
    assert event["max_depth_mm"] == mm
    assert event["event_ge_4in"] is four
    assert event["event_ge_12in"] is twelve
    with pytest.raises(ValueError):
        normalize_event({**row, "depth_mm": raw})


@pytest.mark.parametrize("raw", [-1, None, True, "NaN", "Infinity", ""])
def test_invalid_inches(raw):
    with pytest.raises(ValueError):
        inches_to_mm(raw)


def test_study_thresholds():
    config = Path(__file__).resolve().parents[1] / "configs/study.toml"
    labels = tomllib.loads(config.read_text(encoding="utf8"))["labels"]
    assert PRIMARY_MM == labels["depth_threshold_mm"] == inches_to_mm(4)
    assert SENSITIVITY_MM == labels["sensitivity_threshold_mm"] == inches_to_mm(12)


def test_fall_overlap():
    stamp = "2023-11-05T01:30:00"
    with pytest.raises(ValueError, match="Ambiguous"):
        request_utc(stamp, assumed_zone=NY)
    for fold, hour in [(0, "05"), (1, "06")]:
        instant = request_utc(stamp, assumed_zone=NY, fold=fold)
        assert instant.isoformat() == f"2023-11-05T{hour}:30:00+00:00"
    assert floodnet_utc(stamp).isoformat() == "2023-11-05T01:30:00+00:00"


@pytest.mark.parametrize("fold", [None, 0, 1])
def test_spring_gap(fold):
    stamp = "2023-03-12T02:30:00"
    with pytest.raises(ValueError, match="Nonexistent"):
        request_utc(stamp, assumed_zone=NY, fold=fold)
    assert floodnet_utc(stamp).hour == 2


def test_explicit_source_contract():
    with pytest.raises(ValueError, match="America/New_York"):
        request_utc("2023-09-29T08:00:00", assumed_zone="UTC")
    assert request_utc("2023-09-29T08:00:00") == floodnet_utc("2023-09-29T12:00:00")
    with pytest.raises(ValueError, match="offset"):
        floodnet_utc("2023-09-29T12:00:00Z")
    assert request_utc("2023-09-29T08:00:00", assumed_zone=NY) == floodnet_utc(
        "2023-09-29T12:00:00"
    )


def test_pipeline_boundary_and_quarantine():
    from lab.data import synthetic
    from lab.run import prepare

    raw = synthetic()
    ids = raw.index[raw.status == "complete"][:4]
    raw.loc[ids, "depth"] = [100, 101.6, 304.79, 304.8]
    default = prepare(raw)
    assert default.loc[ids, "y"].tolist() == [0, 1, 1, 1]
    assert prepare(raw, threshold_mm=SENSITIVITY_MM).loc[ids, "y"].tolist() == [
        0, 0, 0, 1
    ]
    assert set(default.storm).isdisjoint(raw.storm.unique()[-5:])


def test_ambiguous_hour_kept_unless_boundary_straddled():
    from datetime import datetime, timezone
    utc = timezone.utc
    assert request_ambiguous("2023-11-05T01:00:00")
    assert request_ambiguous("2023-11-05T01:59:59")
    assert not request_ambiguous("2023-11-05T00:59:59")
    assert not request_ambiguous("2023-11-05T02:00:00")
    lo, hi, flag = request_interval("2023-11-05T01:30:00")
    assert flag and (hi - lo).total_seconds() == 3600
    # Storm window far away from the ambiguous hour: record is unambiguous for it.
    assert not straddles(lo, hi, datetime(2023, 11, 4, tzinfo=utc), datetime(2023, 11, 6, tzinfo=utc))
    # Window boundary falls between the two possible instants: must be flagged.
    assert straddles(lo, hi, datetime(2023, 11, 5, 6, tzinfo=utc), datetime(2023, 11, 6, tzinfo=utc))
    lo, hi, flag = request_interval("2023-09-29T08:00:00")
    assert not flag and lo == hi


def test_synthetic_has_no_deprecation_warning():
    import warnings

    from lab.data import synthetic
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        synthetic()


def test_app_export_and_run_share_one_path():
    import inspect

    import lab.app as app
    import lab.export as export
    import lab.run as run
    from lab.paths import report_dir
    assert app.root == report_dir("SYNTHETIC", "storm")
    assert "report_dir('SYNTHETIC','storm')" in inspect.getsource(export)
    assert "report_dir(label,args.mode)" in inspect.getsource(run)

"""Synthetic fixtures only."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from silence_mapper.contracts import (
    FeatureProvenance,
    classify_verified_window,
    depth_to_mm,
    require_utc,
    validate_feature_provenance,
    validate_storm_split,
)


@pytest.mark.parametrize(("value", "unit", "mm"), [
    (10, "cm", 100), (0.1, "m", 100), (1, "in", 25.4), (5, "mm", 5)
])
def test_units(value, unit, mm):
    assert depth_to_mm(value, unit) == pytest.approx(mm)


@pytest.mark.parametrize(("value", "unit"), [
    (-1, "mm"), (float("nan"), "cm"), (float("inf"), "m"), (1, "unknown")
])
def test_invalid(value, unit):
    with pytest.raises(ValueError):
        depth_to_mm(value, unit)


def test_naive():
    with pytest.raises(ValueError):
        require_utc(datetime(2024, 1, 1))


@pytest.mark.parametrize(("month", "hour"), [(7, 16), (1, 17)])
def test_timezone(month, hour):
    local = datetime(2024, month, 1, 12, tzinfo=ZoneInfo("America/New_York"))
    assert require_utc(local) == datetime(2024, month, 1, hour, tzinfo=UTC)


def test_dst_fold():
    first = datetime(2024, 11, 3, 1, 30, tzinfo=ZoneInfo("America/New_York"))
    assert (require_utc(first.replace(fold=1)) - require_utc(first)).total_seconds() == 3600


@pytest.mark.parametrize(("depth", "online", "expected"), [
    (0, False, None), (150, False, None), (None, True, None),
    (0, True, 0), (99.9, True, 0), (100, True, 1), (100.1, True, 1)
])
def test_window(depth, online, expected):
    assert classify_verified_window(
        maximum_depth_mm=depth, complete_verified_coverage=online, threshold_mm=100
    ) == expected


@pytest.mark.parametrize(("sources", "complete", "outcome"), [
    (["A"], True, False), (["B", " A "], True, False),
    ([], False, False), ([], True, True)
])
def test_feature_leaks(sources, complete, outcome):
    feature = FeatureProvenance("average", frozenset(sources), complete, outcome)
    with pytest.raises(ValueError):
        validate_feature_provenance("A", [feature])


def test_independent_feature():
    validate_feature_provenance("A", [FeatureProvenance("rain", frozenset(), True)])


@pytest.mark.parametrize("train", [[], ["a", "b"], [" b "]])
def test_bad_split(train):
    with pytest.raises(ValueError):
        validate_storm_split(train, ["b"])


def test_good_split():
    validate_storm_split(["a"], ["b"])

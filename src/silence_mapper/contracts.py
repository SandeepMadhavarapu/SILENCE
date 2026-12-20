"""Internal contracts. These names are independent of provider schemas."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from math import isfinite


@dataclass(frozen=True)
class FeatureProvenance:
    name: str
    source_sensor_ids: frozenset[str]
    provenance_complete: bool
    uses_outcomes: bool = False


def require_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timezone-aware datetime required")
    return value.astimezone(UTC)


def depth_to_mm(value: float, unit: str) -> float:
    factors = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4}
    if unit not in factors:
        raise ValueError("Unsupported depth unit")
    if isinstance(value, bool) or not isfinite(value) or value < 0:
        raise ValueError("Depth must be finite and nonnegative")
    result = value * factors[unit]
    if not isfinite(result):
        raise ValueError("Depth conversion overflow")
    return result


def classify_verified_window(
    *,
    maximum_depth_mm: float | None,
    complete_verified_coverage: bool,
    threshold_mm: float,
) -> int | None:
    if isinstance(threshold_mm, bool) or not isfinite(threshold_mm) or threshold_mm <= 0:
        raise ValueError("Invalid threshold")
    if complete_verified_coverage is not True or maximum_depth_mm is None:
        return None
    return int(depth_to_mm(maximum_depth_mm, "mm") >= threshold_mm)


def validate_feature_provenance(
    target_sensor_id: str, features: Iterable[FeatureProvenance]
) -> None:
    target = target_sensor_id.strip()
    names: set[str] = set()
    if not target:
        raise ValueError("Missing target")
    for feature in features:
        name = feature.name.strip()
        if not name or name in names:
            raise ValueError("Missing or duplicate name")
        names.add(name)
        sources = {item.strip() for item in feature.source_sensor_ids}
        if feature.provenance_complete is not True or "" in sources:
            raise ValueError("Incomplete provenance")
        if feature.uses_outcomes is not False:
            raise ValueError("Outcome-derived feature")
        if target in sources:
            raise ValueError("Target sensor leakage")
    if not names:
        raise ValueError("Empty manifest")


def validate_storm_split(
    train_storm_ids: Iterable[str], test_storm_ids: Iterable[str]
) -> None:
    train = {item.strip() for item in train_storm_ids}
    test = {item.strip() for item in test_storm_ids}
    if not train or not test or "" in train | test:
        raise ValueError("Invalid storm groups")
    if train & test:
        raise ValueError("Storm leakage")

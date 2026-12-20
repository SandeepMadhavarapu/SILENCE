"""Source-specific boundaries. No event summary certifies uptime."""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from math import isfinite
from zoneinfo import ZoneInfo

PRIMARY_MM = 101.6
SENSITIVITY_MM = 304.8
NY = "America/New_York"


def inches_to_mm(raw):
    try:
        inches = Decimal(str(raw))
    except InvalidOperation as exc:
        raise ValueError("Invalid inch depth") from exc
    if not inches.is_finite() or inches < 0:
        raise ValueError("Invalid inch depth")
    # Decimal avoids float(12) * 25.4 rounding below 304.8.
    mm = float(inches * Decimal("25.4"))
    if not isfinite(mm):
        raise ValueError("Depth overflow")
    return mm


def _floating(value):
    if not isinstance(value, str) or len(value.strip()) < 16:
        raise ValueError("Expected a floating date and time")
    dt = datetime.fromisoformat(value.strip())
    if dt.tzinfo is not None:
        raise ValueError("Unexpected source offset: review schema")
    return dt


def floodnet_utc(value):
    """Only for aq7i-eu5q event start/end, documented GMT."""
    return _floating(value).replace(tzinfo=UTC)


def request_utc(value, *, assumed_zone=NY, fold=None):
    """NYC 311 created_date -> UTC.

    The zone is empirically verified as America/New_York wall-clock time (see
    docs/step-1.md: 0 records in the 2023-03-12 spring-forward gap). Pass an
    explicit fold only for the repeated fall-back hour.
    """
    if assumed_zone != NY:
        raise ValueError("311 created_date is America/New_York wall-clock time")
    wall = _floating(value)
    zone = ZoneInfo(NY)
    valid = {}
    for side in (0, 1):
        instant = wall.replace(tzinfo=zone, fold=side).astimezone(UTC)
        back = instant.astimezone(zone)
        if back.replace(tzinfo=None) == wall and back.fold == side:
            valid[side] = instant
    if not valid:
        raise ValueError("Nonexistent local time: spring-forward gap")
    if fold is None and len(valid) > 1:
        raise ValueError("Ambiguous local time: fall-back overlap")
    if fold is not None and (type(fold) is not int or fold not in valid):
        raise ValueError("Invalid fold")
    return valid[0 if fold is None else fold]


def request_ambiguous(value):
    """True when a 311 wall-clock time falls in the repeated fall-back hour."""
    try:
        request_utc(value)
    except ValueError as exc:
        if "Ambiguous" in str(exc):
            return True
        raise
    return False


def request_interval(value):
    """(earliest, latest) possible UTC instant plus an ambiguity flag.

    Ambiguous fall-back records are kept. A record only becomes a problem if
    a storm window boundary falls between its two possible instants
    (see straddles()).
    """
    if request_ambiguous(value):
        return request_utc(value, fold=0), request_utc(value, fold=1), True
    t = request_utc(value)
    return t, t, False


def straddles(earliest, latest, start, end):
    """True if the request could be inside OR outside [start, end)."""
    inside_early = start <= earliest < end
    inside_late = start <= latest < end
    return inside_early != inside_late


def normalize_event(row):
    """Event-level evidence only. Never assign an entire peak to a partial overlap."""
    if "max_depth_inches" not in row or "depth_mm" in row or "max_depth_mm" in row:
        raise ValueError("Require original max_depth_inches only")
    start = floodnet_utc(row["flood_start_time"])
    end = floodnet_utc(row["flood_end_time"])
    if end < start:
        raise ValueError("Reversed event interval")
    depth = inches_to_mm(row["max_depth_inches"])
    return dict(sensor_id=row["sensor_id"], start=start, end=end,
                max_depth_mm=depth, event_ge_4in=depth >= PRIMARY_MM,
                event_ge_12in=depth >= SENSITIVITY_MM)

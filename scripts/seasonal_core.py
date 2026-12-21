"""Shared seasonal event resolver backed by config/seasonal_events.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config" / "seasonal_events.json"


@dataclass(frozen=True)
class ScheduleSegment:
    start: date
    end: date
    event: dict[str, Any]

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def local_today(config: dict[str, Any]) -> date:
    offset_hours = int(config["meta"].get("utc_offset_hours", 8))
    tz = timezone(timedelta(hours=offset_hours))
    return datetime.now(tz).date()


def easter_sunday(year: int) -> date:
    """Compute Gregorian Easter Sunday using the Meeus/Jones/Butcher algorithm."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def nth_weekday_of_month(year: int, month: int, weekday: int, occurrence: int) -> date:
    """Return the Nth occurrence of weekday (0=Mon .. 6=Sun) in a month."""
    first = date(year, month, 1)
    delta = (weekday - first.weekday()) % 7
    day = 1 + delta + (occurrence - 1) * 7
    return date(year, month, day)


def _parse_mmdd(year: int, mmdd: str) -> date:
    month, day = (int(part) for part in mmdd.split("-"))
    return date(year, month, day)


def _event_matches_date(event: dict[str, Any], target: date) -> bool:
    rule = event["rule"]
    rule_type = rule["type"]

    if rule_type == "fallback":
        return True

    if rule_type == "fixed":
        start_mmdd = rule["start_mmdd"]
        end_mmdd = rule["end_mmdd"]
        mmdd = target.strftime("%m-%d")
        if start_mmdd <= end_mmdd:
            return start_mmdd <= mmdd <= end_mmdd
        # Wraps across year boundary (e.g., 12-30 .. 01-03).
        return mmdd >= start_mmdd or mmdd <= end_mmdd

    if rule_type == "movable_map":
        # ceiling: explicit annual map covers 2026-2030; extend ranges or add astronomical solver for 2031+.
        span = rule["ranges"].get(str(target.year))
        if not span:
            return False
        start = date.fromisoformat(span[0])
        end = date.fromisoformat(span[1])
        return start <= target <= end

    if rule_type == "easter_window":
        anchor = easter_sunday(target.year)
        start = anchor + timedelta(days=int(rule["start_offset_days"]))
        end = anchor + timedelta(days=int(rule["end_offset_days"]))
        return start <= target <= end

    if rule_type == "nth_weekday":
        start = nth_weekday_of_month(
            target.year,
            int(rule["month"]),
            int(rule["weekday"]),
            int(rule["occurrence"]),
        )
        end = start + timedelta(days=int(rule["end_offset_days"]))
        return start <= target <= end

    raise ValueError(f"Unsupported rule type: {rule_type!r}")


def get_event_by_id(config: dict[str, Any], event_id: str) -> dict[str, Any]:
    for event in config["events"]:
        if event["id"] == event_id:
            return event
    raise KeyError(f"Unknown event id: {event_id!r}")


def resolve_event(config: dict[str, Any], target: date) -> dict[str, Any]:
    matches = [ev for ev in config["events"] if _event_matches_date(ev, target)]
    if not matches:
        return get_event_by_id(config, config["meta"]["default_event_id"])
    matches.sort(key=lambda ev: (-int(ev["priority"]), ev["id"]))
    return matches[0]


def build_schedule(config: dict[str, Any], start: date, end: date) -> list[ScheduleSegment]:
    """Return contiguous day-by-day resolved schedule segments for [start, end]."""
    if end < start:
        raise ValueError("end date must be >= start date")
    segments: list[ScheduleSegment] = []
    cursor = start
    current_event = resolve_event(config, cursor)
    seg_start = cursor

    while cursor < end:
        cursor += timedelta(days=1)
        ev = resolve_event(config, cursor)
        if ev["id"] != current_event["id"]:
            segments.append(ScheduleSegment(seg_start, cursor - timedelta(days=1), current_event))
            current_event = ev
            seg_start = cursor
    segments.append(ScheduleSegment(seg_start, end, current_event))
    return segments


def find_next_transition(
    config: dict[str, Any],
    target: date,
    current_event_id: str | None = None,
    max_lookahead_days: int = 370,
) -> tuple[date, dict[str, Any]]:
    """Find the first date after target where the active event changes."""
    active_id = current_event_id or resolve_event(config, target)["id"]
    for offset in range(1, max_lookahead_days + 1):
        candidate = target + timedelta(days=offset)
        ev = resolve_event(config, candidate)
        if ev["id"] != active_id:
            return candidate, ev
    raise RuntimeError("No event transition found within lookahead window")


def active_span_for_date(config: dict[str, Any], target: date, event_id: str) -> tuple[date, date]:
    """Compute the contiguous [start, end] span containing target for event_id."""
    start = target
    for _ in range(370):
        prev = start - timedelta(days=1)
        if resolve_event(config, prev)["id"] != event_id:
            break
        start = prev

    end = target
    for _ in range(370):
        nxt = end + timedelta(days=1)
        if resolve_event(config, nxt)["id"] != event_id:
            break
        end = nxt
    return start, end


def event_dates_for_year(event: dict[str, Any], year: int) -> list[tuple[date, date]]:
    """Return raw rule date range(s) for a specific calendar year."""
    rule = event["rule"]
    rule_type = rule["type"]

    if rule_type == "fixed":
        s_mmdd = rule["start_mmdd"]
        e_mmdd = rule["end_mmdd"]
        if s_mmdd <= e_mmdd:
            return [(_parse_mmdd(year, s_mmdd), _parse_mmdd(year, e_mmdd))]
        return [
            (date(year, 1, 1), _parse_mmdd(year, e_mmdd)),
            (_parse_mmdd(year, s_mmdd), date(year, 12, 31)),
        ]
    if rule_type == "movable_map":
        span = rule["ranges"].get(str(year))
        if not span:
            return []
        return [(date.fromisoformat(span[0]), date.fromisoformat(span[1]))]
    if rule_type == "easter_window":
        anchor = easter_sunday(year)
        return [(
            anchor + timedelta(days=int(rule["start_offset_days"])),
            anchor + timedelta(days=int(rule["end_offset_days"])),
        )]
    if rule_type == "nth_weekday":
        start = nth_weekday_of_month(
            year,
            int(rule["month"]),
            int(rule["weekday"]),
            int(rule["occurrence"]),
        )
        return [(start, start + timedelta(days=int(rule["end_offset_days"])))]
    return []

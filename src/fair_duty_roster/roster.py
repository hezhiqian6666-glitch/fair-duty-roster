"""Core roster logic.

The tool was born from a real scheduling problem: one fixed staff member
takes a few days off every month, and a small team covers those days in
rotation. Two rules mattered most in practice and shape this module:

* The rotation is *continuous* across the whole period. It never resets
  at a month boundary, so nobody is quietly favoured by the calendar.
* Special duty (for example a holiday shift handled by one named person)
  is an override: it is recorded, but it does not consume a turn in the
  regular rotation.

Everything is deterministic: the same config always produces the same
roster, which makes the output easy to review, diff and defend.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Assignment:
    day: date
    person: str
    kind: str  # "rotation" or "special"
    note: str = ""


@dataclass
class RosterConfig:
    staff: list[str]
    start: date
    end: date
    # Explicit cover dates. If empty, dates are chosen from the monthly quota.
    cover_dates: list[date] = field(default_factory=list)
    # Days to cover per month when cover_dates is empty.
    monthly_quota: int = 0
    # Prefer Saturdays and Sundays when picking quota dates.
    prefer_weekends: bool = True
    # date -> person; overrides the rotation without consuming a turn.
    special_duty: dict[date, str] = field(default_factory=dict)
    # person -> dates they cannot take; the rotation skips them that day.
    unavailable: dict[str, set[date]] = field(default_factory=dict)
    # Where in the staff list the rotation starts.
    rotation_start: int = 0

    def validate(self) -> None:
        if not self.staff:
            raise ValueError("staff must not be empty")
        if len(set(self.staff)) != len(self.staff):
            raise ValueError("staff names must be unique")
        if self.end < self.start:
            raise ValueError("end date is before start date")
        if not self.cover_dates and self.monthly_quota <= 0:
            raise ValueError("set cover_dates or a positive monthly_quota")
        for day, person in self.special_duty.items():
            if not person:
                raise ValueError(f"special duty on {day} has no person")


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def load_config(path: str | Path) -> RosterConfig:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    config = RosterConfig(
        staff=list(data["staff"]),
        start=_parse_date(data["start"]),
        end=_parse_date(data["end"]),
        cover_dates=[_parse_date(d) for d in data.get("cover_dates", [])],
        monthly_quota=int(data.get("monthly_quota", 0)),
        prefer_weekends=bool(data.get("prefer_weekends", True)),
        special_duty={
            _parse_date(d): person
            for d, person in data.get("special_duty", {}).items()
        },
        unavailable={
            person: {_parse_date(d) for d in days}
            for person, days in data.get("unavailable", {}).items()
        },
        rotation_start=int(data.get("rotation_start", 0)),
    )
    config.validate()
    return config


def _month_days(year: int, month: int, start: date, end: date) -> list[date]:
    days = []
    day = max(date(year, month, 1), start)
    while day.month == month and day <= end:
        days.append(day)
        day += timedelta(days=1)
    return days


def pick_quota_dates(config: RosterConfig) -> list[date]:
    """Pick `monthly_quota` cover dates per month, spread across the month.

    Weekend days are preferred when configured. Picks are spread by
    dividing the candidate list into equal slices and taking the first
    candidate of each slice, which keeps cover days from bunching up.
    """
    picked: list[date] = []
    year, month = config.start.year, config.start.month
    while (year, month) <= (config.end.year, config.end.month):
        days = _month_days(year, month, config.start, config.end)
        # Special-duty days already have cover; they do not need a quota slot.
        days = [d for d in days if d not in config.special_duty]
        quota = min(config.monthly_quota, len(days))
        if quota:
            if config.prefer_weekends:
                weekends = [d for d in days if d.weekday() >= 5]
                weekdays = [d for d in days if d.weekday() < 5]
                # Fill from weekends first; only dip into weekdays when
                # the quota is larger than the number of weekend days.
                if len(weekends) >= quota:
                    pool, chosen = weekends, []
                else:
                    pool, chosen = weekdays, list(weekends)
                    quota -= len(weekends)
            else:
                pool, chosen = days, []
            # Spread picks across the pool instead of taking the first days.
            step = len(pool) / quota
            chosen += [pool[int(i * step)] for i in range(quota)]
            picked.extend(sorted(set(chosen)))
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return sorted(picked)


def build_roster(config: RosterConfig) -> list[Assignment]:
    config.validate()
    cover = sorted(set(config.cover_dates)) if config.cover_dates else pick_quota_dates(config)
    cover = [d for d in cover if config.start <= d <= config.end]

    assignments: list[Assignment] = []
    cursor = config.rotation_start % len(config.staff)

    all_days = sorted(set(cover) | {d for d in config.special_duty if config.start <= d <= config.end})
    for day in all_days:
        if day in config.special_duty:
            assignments.append(
                Assignment(day=day, person=config.special_duty[day], kind="special")
            )
            continue
        # Advance to the next person who is available that day. The cursor
        # only moves past people who actually take a turn, so being
        # unavailable once does not cost anyone their place in line.
        for offset in range(len(config.staff)):
            person = config.staff[(cursor + offset) % len(config.staff)]
            if day not in config.unavailable.get(person, set()):
                assignments.append(Assignment(day=day, person=person, kind="rotation"))
                cursor = (cursor + offset + 1) % len(config.staff)
                break
        else:
            raise ValueError(f"no staff member is available on {day}")
    return assignments


def summarize(assignments: list[Assignment], staff: list[str]) -> dict[str, dict[str, int]]:
    summary = {person: {"rotation": 0, "special": 0, "total": 0} for person in staff}
    for item in assignments:
        entry = summary.setdefault(item.person, {"rotation": 0, "special": 0, "total": 0})
        entry[item.kind] = entry.get(item.kind, 0) + 1
        entry["total"] += 1
    return summary

"""Export a roster as CSV, Markdown or an iCalendar (.ics) file."""

from __future__ import annotations

import csv
import io
from datetime import timedelta

from .roster import Assignment


def to_csv(assignments: list[Assignment]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["date", "weekday", "person", "kind", "note"])
    for item in assignments:
        writer.writerow(
            [item.day.isoformat(), item.day.strftime("%a"), item.person, item.kind, item.note]
        )
    return buffer.getvalue()


def to_markdown(assignments: list[Assignment]) -> str:
    lines = ["| Date | Weekday | Person | Kind |", "| --- | --- | --- | --- |"]
    for item in assignments:
        lines.append(
            f"| {item.day.isoformat()} | {item.day.strftime('%a')} | {item.person} | {item.kind} |"
        )
    return "\n".join(lines) + "\n"


def _escape_ics(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def to_ics(assignments: list[Assignment], title: str = "Duty") -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//fair-duty-roster//EN",
        "CALSCALE:GREGORIAN",
    ]
    for item in assignments:
        start = item.day.strftime("%Y%m%d")
        end = (item.day + timedelta(days=1)).strftime("%Y%m%d")
        lines += [
            "BEGIN:VEVENT",
            f"UID:{start}-{_escape_ics(item.person)}@fair-duty-roster",
            f"DTSTART;VALUE=DATE:{start}",
            f"DTEND;VALUE=DATE:{end}",
            f"SUMMARY:{_escape_ics(title)}: {_escape_ics(item.person)}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"

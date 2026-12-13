"""Command line interface: fair-duty-roster --config roster.json --format csv"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .exporters import to_csv, to_ics, to_markdown
from .roster import build_roster, load_config, summarize

EXPORTERS = {"csv": to_csv, "markdown": to_markdown, "ics": to_ics}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fair-duty-roster",
        description="Generate a fair, continuous duty roster from a JSON config.",
    )
    parser.add_argument("--config", required=True, help="path to the JSON config file")
    parser.add_argument(
        "--format", choices=sorted(EXPORTERS), default="csv", help="output format"
    )
    parser.add_argument("--out", help="write to this file instead of stdout")
    parser.add_argument(
        "--summary", action="store_true", help="also print per-person totals to stderr"
    )
    args = parser.parse_args(argv)

    config = load_config(args.config)
    assignments = build_roster(config)
    text = EXPORTERS[args.format](assignments)

    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="")
    else:
        sys.stdout.write(text)

    if args.summary:
        for person, counts in summarize(assignments, config.staff).items():
            print(
                f"{person}: total={counts['total']} "
                f"(rotation={counts['rotation']}, special={counts['special']})",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

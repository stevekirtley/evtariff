#!/usr/bin/env python3
"""Roll the year-in-title copy over on New Year's Day, based on today's date.

Reads year.config.json, which lists, per file, the exact strings that carry
the year as a label ("Best Octopus Go Alternative 2026"). From the rollover
date every listed string is rewritten with the new year; before it, with the
old one, so the state can be tested in both directions. Dated facts, tariff
names and data tables are never listed and never touched. Safe to run
repeatedly: it is a no-op when the files already match the required state.

Usage:
  python3 scripts/apply-year.py                 # decide from today's date
  python3 scripts/apply-year.py --state after   # force a state (before|after|auto)
  python3 scripts/apply-year.py --check         # report drift, change nothing (exit 1 if drifted)
  python3 scripts/apply-year.py --date 2027-01-01
"""

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "year.config.json"


def today_in(tz_name):
    if ZoneInfo is None:
        return date.today()
    return datetime.now(ZoneInfo(tz_name)).date()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", choices=["auto", "before", "after"], default="auto")
    ap.add_argument("--date", help="Pretend today is this ISO date (for testing)")
    ap.add_argument("--check", action="store_true", help="Report only; make no changes")
    args = ap.parse_args()

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    roll = cfg["rollover"]
    old_year, new_year = roll["from_year"], roll["to_year"]

    today = date.fromisoformat(args.date) if args.date else today_in(roll["timezone"])
    if args.state == "auto":
        rolled = today >= date.fromisoformat(roll["on"])
    else:
        rolled = args.state == "after"

    print(f"Date {today} ({roll['timezone']}) -> year label {new_year if rolled else old_year}")

    changed, problems = [], []
    for name, strings in cfg["strings"].items():
        path = ROOT / name
        original = text = path.read_text(encoding="utf-8")
        for before in strings:
            if old_year not in before:
                problems.append(f"{name}: {before[:60]!r} does not contain {old_year}")
                continue
            after = before.replace(old_year, new_year)
            want, other = (after, before) if rolled else (before, after)
            if want in text:
                if other in text:
                    problems.append(f"{name}: both years present for {want[:60]!r}")
                continue
            if other in text:
                text = text.replace(other, want)
            else:
                problems.append(f"{name}: no match for {other[:70]!r}")
        if text != original:
            changed.append(name)
            if not args.check:
                path.write_text(text, encoding="utf-8")

    if problems:
        print("\nPROBLEMS:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        return 2

    if args.check:
        print("Needs updating: " + (", ".join(changed) if changed else "nothing"))
        return 1 if changed else 0

    print("Updated: " + (", ".join(changed) if changed else "nothing (already correct)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

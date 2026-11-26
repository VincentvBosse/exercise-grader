#!/usr/bin/env python3
"""Validate NOTES.md and the Zeitbedarf entry for a submission.

Usage::

    validate_notes.py <submission_dir>

Checks:

  1. ``<submission_dir>/NOTES.md`` exists.
  2. ``NOTES.md`` contains exactly one ``Zeitbedarf: <number> h`` line.

Exits ``0`` when both checks pass, ``1`` otherwise. All messages go to
stdout (the framework captures them as the step's ``logs``); nothing is
written that would interfere with the ``GraderResult`` stdout contract.

Course-specific script: validates ``NOTES.md`` and the Zeitbedarf entry
only. The group-exercise member list and the HTTP student lookup from the
old 2025ws-eidp ``validate_notes`` were intentionally dropped. Performs no
network access and reads no secrets.
"""

from __future__ import annotations

import os
import re
import sys

# Matches "Zeitbedarf: 3.5 h", "Zeitbedarf: 3 h", "Zeitbedarf: 3,5 h".
ZEITBEDARF_RE = re.compile(r"Zeitbedarf: *(\d+[,.]?\d*) *h")

ZEITBEDARF_HINT = (
    "Make sure you have the following expression somewhere in your "
    "'NOTES.md':\n"
    "'Zeitbedarf: X.X h' where X.X is a float representing the hours you "
    "spent\n"
    "  (e.g. 'Zeitbedarf: 3.5 h' means you spent 3 h 30 m on the exercise)."
)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_notes.py <submission_dir>")
        return 1

    submission = sys.argv[1]
    notes_path = os.path.join(submission, "NOTES.md")

    if not os.path.isfile(notes_path):
        print(
            f"Could not find the 'NOTES.md' file for this exercise in your "
            f"repository ({notes_path}).\n"
            "Please submit a 'NOTES.md' in the required format."
        )
        return 1

    with open(notes_path, encoding="utf-8") as f:
        content = f.read()

    matches = ZEITBEDARF_RE.findall(content)
    if not matches:
        print(
            "Could not find a valid expression for the time you spent on "
            "this exercise.\n" + ZEITBEDARF_HINT
        )
        return 1
    if len(matches) > 1:
        print(
            "Found multiple valid expressions for the time you spent on "
            "this exercise.\n" + ZEITBEDARF_HINT
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

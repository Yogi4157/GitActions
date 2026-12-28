#!/usr/bin/env python3
"""Convert user lifecycle CSV records into normalized JSON for Ansible."""

import csv
import json
import re
import sys
from pathlib import Path


def parse_groups(raw: str) -> list[str]:
    """Split single or multi-group values separated by comma, semicolon, or pipe."""
    return [g.strip() for g in re.split(r"[,;|]", raw) if g.strip()]


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: csv_to_json.py <path-to-users.csv>", file=sys.stderr)
        sys.exit(2)

    csv_path = Path(sys.argv[1])
    if not csv_path.is_file():
        print(f"ERROR: CSV file not found: {csv_path}", file=sys.stderr)
        sys.exit(1)

    records = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            clean = {(k or "").strip(): (v or "").strip() for k, v in row.items()}
            clean["groups_list"] = parse_groups(clean.get("groups", ""))
            records.append(clean)

    print(json.dumps(records))


if __name__ == "__main__":
    main()

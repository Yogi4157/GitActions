#!/usr/bin/env python3
"""Validate data/users.csv schema, lifecycle values, multi-group names, and SSH public keys."""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "data" / "users.csv"

REQUIRED_FIELDS = {
    "username",
    "full_name",
    "state",
    "groups",
    "sudo_profile",
    "login_shell",
    "public_key_file",
}

VALID_STATES = {"present", "disabled", "absent"}
VALID_SUDO_PROFILES = {"none", "linux_admin"}
VALID_SHELLS = {"/bin/bash", "/bin/sh", "/sbin/nologin"}
NAME_PATTERN = re.compile(r"[a-z_][a-z0-9_-]*[$]?")
GROUP_PATTERN = re.compile(r"[a-z_][a-z0-9_-]*")


def main() -> None:
    errors: list[str] = []
    seen_users: set[str] = set()

    if not CSV_FILE.exists():
        print(f"ERROR: CSV file not found: {CSV_FILE}")
        sys.exit(1)

    with CSV_FILE.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)

        if not reader.fieldnames:
            print("ERROR: CSV has no header")
            sys.exit(1)

        missing_fields = REQUIRED_FIELDS - {f.strip() for f in reader.fieldnames if f}
        if missing_fields:
            errors.append(f"Missing CSV columns: {sorted(missing_fields)}")

        for line_number, user in enumerate(reader, start=2):
            username = (user.get("username") or "").strip()
            full_name = (user.get("full_name") or "").strip()
            state = (user.get("state") or "").strip()
            raw_groups = (user.get("groups") or "").strip()
            groups = [g.strip() for g in re.split(r"[,;|]", raw_groups) if g.strip()]
            shell = (user.get("login_shell") or "").strip()
            sudo_profile = (user.get("sudo_profile") or "").strip()
            key_file = (user.get("public_key_file") or "").strip()

            if not NAME_PATTERN.fullmatch(username):
                errors.append(f"Line {line_number}: Invalid username '{username}'")

            if username in seen_users:
                errors.append(f"Line {line_number}: Duplicate username '{username}'")
            seen_users.add(username)

            if state not in VALID_STATES:
                errors.append(f"Line {line_number}: Invalid state '{state}'")

            if not full_name:
                errors.append(f"Line {line_number}: Full name cannot be empty")

            if not groups:
                errors.append(f"Line {line_number}: Groups cannot be empty")
            else:
                for grp in groups:
                    if not GROUP_PATTERN.fullmatch(grp):
                        errors.append(f"Line {line_number}: Invalid group name '{grp}'")

            if shell not in VALID_SHELLS:
                errors.append(f"Line {line_number}: Invalid shell '{shell}'")

            if sudo_profile not in VALID_SUDO_PROFILES:
                errors.append(f"Line {line_number}: Invalid sudo profile '{sudo_profile}'")

            if state in {"present", "disabled"} and not key_file:
                errors.append(f"Line {line_number}: Public key file is required for state '{state}'")

            if key_file:
                key_path = (ROOT / key_file).resolve()
                if not key_path.is_relative_to(ROOT.resolve()):
                    errors.append(f"Line {line_number}: Key path outside repository: '{key_file}'")
                elif not key_path.is_file():
                    errors.append(f"Line {line_number}: Public key file not found: '{key_file}'")
                else:
                    key_content = key_path.read_text(encoding="utf-8").strip()
                    if "PRIVATE KEY" in key_content:
                        errors.append(f"Line {line_number}: Private key material detected in '{key_file}'")
                    elif state in {"present", "disabled"} and not key_content.startswith(
                        ("ssh-ed25519 ", "ssh-rsa ", "ecdsa-sha2-")
                    ):
                        errors.append(f"Line {line_number}: Invalid SSH public key format in '{key_file}'")

    if errors:
        print("CSV validation FAILED:")
        for error in errors:
            print(f" - {error}")
        sys.exit(1)

    print(f"CSV validation PASSED ({len(seen_users)} user record(s) verified)")


if __name__ == "__main__":
    main()

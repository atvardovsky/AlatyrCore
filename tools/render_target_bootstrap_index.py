#!/usr/bin/env python3
"""Render or check the hash-bound compact bootstrap index for a target adapter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bootstrap_index import (
    BOOTSTRAP_INTEGRITY_PATH,
    BOOTSTRAP_PATH,
    build_bundle_from_target,
    render,
)
from target_tool_compat import assert_write_compatible, generated_json_equivalent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--check-exact", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--stdout", action="store_true")
    parser.add_argument(
        "--migration-staging",
        action="store_true",
        help="Allow writes while an explicit target adapter migration is in progress.",
    )
    args = parser.parse_args()

    target = args.target.resolve()
    try:
        bootstrap, integrity = build_bundle_from_target(target)
        expected = render(bootstrap)
        expected_integrity = render(integrity)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2

    output = target / BOOTSTRAP_PATH
    integrity_output = target / BOOTSTRAP_INTEGRITY_PATH
    if args.write or args.check_exact:
        try:
            assert_write_compatible(
                target,
                tool_name="render_target_bootstrap_index.py",
                migration_staging=args.migration_staging,
            )
        except (OSError, ValueError) as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 2
    if args.write:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(expected.encode("utf-8"))
        integrity_output.write_bytes(expected_integrity.encode("utf-8"))
        print(f"Wrote bootstrap index and integrity evidence: {output}")
        return 0
    if args.check or not args.stdout:
        try:
            actual = output.read_bytes()
        except OSError as exc:
            print(f"FAIL: cannot read {output}: {exc}", file=sys.stderr)
            return 1
        matches = actual == expected.encode("utf-8") if args.check_exact else generated_json_equivalent(
            expected, actual.decode("utf-8"))
        if not matches:
            print(f"FAIL: bootstrap index is stale: {output}", file=sys.stderr)
            return 1
        try:
            actual_integrity = integrity_output.read_bytes()
        except OSError as exc:
            print(f"FAIL: cannot read {integrity_output}: {exc}", file=sys.stderr)
            return 1
        matches_integrity = (
            actual_integrity == expected_integrity.encode("utf-8") if args.check_exact
            else generated_json_equivalent(expected_integrity, actual_integrity.decode("utf-8"))
        )
        if not matches_integrity:
            print(f"FAIL: bootstrap integrity is stale: {integrity_output}", file=sys.stderr)
            return 1
        print(f"OK: bootstrap index matches canonical sources: {output}")
        return 0
    print(expected, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

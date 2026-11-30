#!/usr/bin/env python3
"""Render or check the compact recovery entry packet for a target adapter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agent_entry_packet import PACKET_PATH, build_from_target, render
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
        expected = render(build_from_target(target))
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2

    output = target / PACKET_PATH
    if args.write or args.check_exact:
        try:
            assert_write_compatible(
                target,
                tool_name="render_target_entry_packet.py",
                migration_staging=args.migration_staging,
            )
        except (OSError, ValueError) as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 2
    if args.write:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(expected.encode("utf-8"))
        print(f"Wrote agent entry packet: {output}")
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
            print(f"FAIL: agent entry packet is stale: {output}", file=sys.stderr)
            return 1
        print(f"OK: agent entry packet matches canonical sources: {output}")
        return 0
    print(expected, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

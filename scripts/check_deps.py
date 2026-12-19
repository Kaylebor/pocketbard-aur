#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""Verify the archive inventory and require explicit mappings for external ELF libraries."""
import argparse
import json
import subprocess
from pathlib import Path

from native_deps import inspect_archive

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    actual = inspect_archive(args.archive)
    expected = json.loads((ROOT / "native-deps.json").read_text())
    if actual != expected:
        raise SystemExit("Native dependency inventory differs from the archive")
    mapping = json.loads((ROOT / "library-packages.json").read_text())
    unknown = sorted(set(actual["external_needed"]) - mapping.keys())
    if unknown:
        raise SystemExit(f"Unmapped external libraries: {', '.join(unknown)}")
    info = subprocess.check_output(["makepkg", "--printsrcinfo"], cwd=ROOT, text=True)
    declared = {line.split(" = ", 1)[1] for line in info.splitlines()
                if line.strip().startswith("depends = ")}
    required = {mapping[name] for name in actual["external_needed"]}
    missing = sorted(required - declared)
    if missing:
        raise SystemExit(f"Missing package dependencies: {', '.join(missing)}")
    print("Native dependency inventory and declared packages verified")


if __name__ == "__main__":
    main()

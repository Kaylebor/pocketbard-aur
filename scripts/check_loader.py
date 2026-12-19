#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""Check staged ELF dependencies with pax-utils without executing the binaries."""
import argparse
import os
import re
import subprocess
from pathlib import Path


def interpreter(path):
    env = {**os.environ, "LC_ALL": "C"}
    headers = subprocess.check_output(["readelf", "-lW", str(path)], env=env, text=True)
    match = re.search(r"\[Requesting program interpreter: ([^\]]+)\]", headers)
    if not match:
        return None
    loader = Path(match[1])
    if not loader.is_absolute() or not loader.is_file() or not os.access(loader, os.X_OK):
        raise SystemExit(f"Invalid ELF interpreter for {path}: {loader}")
    return loader


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("application", type=Path, help="staged usr/lib/pocketbard directory")
    root = parser.parse_args().application.resolve()
    launcher = root / "bin/pocketbard"
    if not launcher.is_file():
        raise SystemExit("Missing staged launcher")
    files = [launcher]
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file() or path == launcher:
            continue
        with path.open("rb") as stream:
            if stream.read(4) == b"\x7fELF":
                files.append(path)

    executables, libraries = [], []
    for path in files:
        (executables if interpreter(path) else libraries).append(path)
    if launcher not in executables:
        raise SystemExit("Launcher has no ELF interpreter")

    def check(paths, library_path=None):
        if not paths:
            return
        env = os.environ.copy()
        env.pop("LD_LIBRARY_PATH", None)
        if library_path:
            env["LD_LIBRARY_PATH"] = library_path
        result = subprocess.run(["lddtree", *map(str, paths)], env=env,
                                capture_output=True, text=True, check=True)
        missing = [line.strip() for line in result.stdout.splitlines()
                   if "=> None" in line and not line.endswith("(interpreter => None)")]
        if missing:
            raise SystemExit("Unresolved ELF dependencies:\n" + "\n".join(missing))

    # Standalone executables must resolve using their own RUNPATH. The JVM
    # loads its libraries with the runtime directories available to the loader.
    check(executables)
    runtime = root / "lib/runtime/lib"
    check(libraries, f"{runtime}:{runtime / 'server'}")
    print(f"Checked {len(files)} staged ELF files")


if __name__ == "__main__":
    main()

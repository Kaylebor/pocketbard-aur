#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""List ELF dependencies without executing any upstream binaries."""
import argparse
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath


def inspect_archive(archive):
    needed, bundled = set(), set()
    with tempfile.TemporaryDirectory() as temporary, tarfile.open(archive, "r|gz") as tar:
        elf = Path(temporary) / "elf"
        for member in tar:
            if not member.isfile():
                if member.issym():
                    bundled.add(PurePosixPath(member.name).name)
                continue
            stream = tar.extractfile(member)
            if stream is None:
                continue
            with stream:
                magic = stream.read(4)
                if magic != b"\x7fELF":
                    continue
                bundled.add(PurePosixPath(member.name).name)
                with elf.open("wb") as target:
                    target.write(magic)
                    shutil.copyfileobj(stream, target)
            result = subprocess.run(
                ["readelf", "-d", str(elf)], check=True, capture_output=True, text=True
            )
            needed.update(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", result.stdout))
    if not needed:
        raise ValueError("No ELF dependencies found in archive")
    return {"bundled_needed": sorted(needed & bundled),
            "external_needed": sorted(needed - bundled)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect_archive(args.archive), indent=2))

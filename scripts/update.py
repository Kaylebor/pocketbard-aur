#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""Prepare a pinned update from the official desktop download page."""
import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from native_deps import inspect_archive

ROOT = Path(__file__).resolve().parents[1]
PAGE = "https://www.pocketbard.app/download?platform=desktop"
URL = re.compile(
    r"https://downloads\.pocketbard\.app/desktop/releases/v"
    r"(\d+(?:\.\d+)+)-b(\d+)/pocketbard-(\d+(?:\.\d+)+)-(\d+)-linux-amd64\.tar\.gz"
    r"(?=[\"'\s<>?#]|$)"
)


def discover(page):
    matches = set()
    for match in URL.finditer(html.unescape(page)):
        version, build, file_version, file_build = match.groups()
        if version != file_version or build != file_build:
            raise ValueError("Inconsistent version in upstream URL")
        matches.add((version, int(build), match.group(0)))
    if len(matches) != 1:
        raise ValueError(f"Expected one Linux archive URL, found {len(matches)}")
    return matches.pop()


def current(recipe):
    def field(name, pattern):
        found = re.findall(rf"^{name}=({pattern})$", recipe, re.MULTILINE)
        if len(found) != 1:
            raise ValueError(f"Expected one {name} assignment")
        return found[0]
    return field("pkgver", r"\d+(?:\.\d+)+"), int(field("_build", r"\d+"))


def fetch(url, limit):
    request = urllib.request.Request(url, headers={"User-Agent": "pocketbard-aur-updater/1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.geturl().split("/")[2] != url.split("/")[2]:
            raise ValueError("Unexpected redirect host")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Download exceeds size limit")
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    recipe_path = ROOT / "PKGBUILD"
    recipe = recipe_path.read_text()
    old_version, old_build = current(recipe)
    version, build, url = discover(fetch(PAGE, 4_000_000).decode("utf-8"))
    old_key = (tuple(map(int, old_version.split("."))), old_build)
    new_key = (tuple(map(int, version.split("."))), build)
    if new_key < old_key:
        raise ValueError("Upstream version moved backwards; inspect manually")
    changed = new_key > old_key
    print(f"Current {old_version} build {old_build}; upstream {version} build {build}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.write(f"changed={str(changed).lower()}\n")
    if not changed or not args.apply:
        return
    # Keep upstream binaries out of the repository and derive the checksum and
    # dependency inventory from the same downloaded bytes.
    with tempfile.TemporaryDirectory() as temporary:
        archive = Path(temporary) / "upstream.tar.gz"
        archive.write_bytes(fetch(url, 800_000_000))
        with archive.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        inventory = inspect_archive(archive)
    recipe = re.sub(r"^pkgver=.*$", f"pkgver={version}", recipe, flags=re.MULTILINE)
    recipe = re.sub(r"^_build=.*$", f"_build={build}", recipe, flags=re.MULTILINE)
    old_rel = re.search(r"^pkgrel=(\d+)$", recipe, re.MULTILINE)
    if not old_rel:
        raise ValueError("Expected integer pkgrel")
    rel = int(old_rel.group(1)) + 1 if version == old_version else 1
    recipe = re.sub(r"^pkgrel=.*$", f"pkgrel={rel}", recipe, flags=re.MULTILINE)
    recipe, count = re.subn(r"^sha256sums=\('[a-f0-9]{64}'\)$",
                            f"sha256sums=('{digest}')", recipe, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("Expected one SHA-256 checksum")
    # Generate everything before touching the working tree. Replace PKGBUILD
    # last so an interrupted replacement can be retried from the old version.
    with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
        staged = Path(temporary)
        (staged / "PKGBUILD").write_text(recipe)
        (staged / "native-deps.json").write_text(json.dumps(inventory, indent=2) + "\n")
        result = subprocess.run(["makepkg", "--printsrcinfo"], cwd=staged, check=True,
                                capture_output=True, text=True)
        (staged / ".SRCINFO").write_text(result.stdout)
        for name in ("native-deps.json", ".SRCINFO", "PKGBUILD"):
            (staged / name).replace(ROOT / name)


if __name__ == "__main__":
    main()

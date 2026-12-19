#!/usr/bin/env bash
# SPDX-License-Identifier: 0BSD
set -euo pipefail

: "${AUR_PRIVATE_KEY:?Configure the AUR_PRIVATE_KEY environment secret}"
temporary=$(mktemp -d)
trap 'rm -rf "$temporary"' EXIT
umask 077
printf '%s\n' "$AUR_PRIVATE_KEY" > "$temporary/key"
unset AUR_PRIVATE_KEY

# Verify the scanned host key against the fingerprint published by Arch Linux.
ssh-keyscan -T 10 -t ed25519 aur.archlinux.org > "$temporary/known_hosts" 2>/dev/null
fingerprint=$(ssh-keygen -lf "$temporary/known_hosts" -E sha256 | awk '{print $2}')
test "$fingerprint" = 'SHA256:RFzBCUItH9LZS0cKB5UE6ceAYhBD5C8GeOBip8Z11+4'
export GIT_SSH_COMMAND="ssh -i $temporary/key -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$temporary/known_hosts"
git -c init.defaultBranch=master clone ssh://aur@aur.archlinux.org/pocketbard.git "$temporary/aur"

if git -C "$temporary/aur" rev-parse --verify HEAD >/dev/null 2>&1; then
  git -C "$temporary/aur" show HEAD:.SRCINFO > "$temporary/remote-srcinfo"
  python - "$temporary/remote-srcinfo" .SRCINFO <<'PY'
import re
import sys
from pathlib import Path

def version(path):
    text = Path(path).read_text()
    def field(name, pattern):
        matches = re.findall(rf"^\s*{name} = ({pattern})\s*$", text, re.MULTILINE)
        if len(matches) != 1:
            raise SystemExit(f"Cannot determine {name} in {path}")
        return matches[0]
    return tuple(map(int, field("pkgver", r"\d+(?:\.\d+)+").split("."))), int(field("pkgrel", r"\d+"))

remote, local = map(version, sys.argv[1:])
if local < remote:
    raise SystemExit("AUR has a newer version; refusing to publish")
PY
fi

cp PKGBUILD .SRCINFO LICENSE "$temporary/aur/"
git -C "$temporary/aur" add PKGBUILD .SRCINFO LICENSE
if git -C "$temporary/aur" diff --cached --quiet; then
  echo 'AUR already contains these packaging files.'
  exit 0
fi
# A changed recipe must have a newer version than the existing AUR recipe.
if [ -f "$temporary/remote-srcinfo" ]; then
  python - "$temporary/remote-srcinfo" .SRCINFO <<'PY'
import re
import sys
from pathlib import Path

def version(path):
    text = Path(path).read_text()
    ver = re.search(r"^\s*pkgver = ([\d.]+)\s*$", text, re.MULTILINE)
    rel = re.search(r"^\s*pkgrel = (\d+)\s*$", text, re.MULTILINE)
    if not ver or not rel:
        raise SystemExit("Invalid version metadata")
    return tuple(map(int, ver[1].split("."))), int(rel[1])

if version(sys.argv[2]) <= version(sys.argv[1]):
    raise SystemExit("AUR changes require a higher pkgver or pkgrel")
PY
fi
git -C "$temporary/aur" -c user.name='Pocket Bard publisher' \
  -c user.email='pocketbard-publisher@users.noreply.github.com' \
  commit -m 'Update Pocket Bard package'
git -C "$temporary/aur" push origin HEAD:master

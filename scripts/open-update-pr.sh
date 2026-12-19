#!/usr/bin/env bash
# SPDX-License-Identifier: 0BSD
set -euo pipefail
: "${GH_TOKEN:?Configure UPDATE_PR_TOKEN to create PRs that trigger CI}"
version=$(sed -n 's/^pkgver=//p' PKGBUILD)
build=$(sed -n 's/^_build=//p' PKGBUILD)
branch="automation/pocketbard-${version}-${build}"
open_prs=$(gh pr list --head "$branch" --state open --json number --jq 'length')
if [[ "$open_prs" != 0 ]]; then
  echo 'An update PR already exists.'
  exit 0
fi
existing=$(git -c credential.helper='!gh auth git-credential' ls-remote --heads origin "refs/heads/$branch")
if [[ -n "$existing" ]]; then
  echo 'Branch exists without an open PR; inspect it before retrying.' >&2
  exit 1
fi
git switch -c "$branch"
git add PKGBUILD .SRCINFO native-deps.json
git -c user.name='Pocket Bard updater' -c user.email='pocketbard-updater@users.noreply.github.com' \
  commit -m "Update Pocket Bard to ${version} build ${build}"
git -c credential.helper='!gh auth git-credential' push origin "HEAD:refs/heads/$branch"
gh pr create --base "$BASE_BRANCH" --head "$branch" \
  --title "Update Pocket Bard to ${version} build ${build}" \
  --body 'Official Linux archive update. Review the checksum, native dependency inventory, CI results and Codex review before merging.'

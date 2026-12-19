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
  closed_prs=$(gh pr list --head "$branch" --state closed --json number --jq 'length')
  if [[ "$closed_prs" != 0 ]]; then
    echo 'A closed PR exists for this release; inspect it before retrying.' >&2
    exit 1
  fi
  git -c credential.helper='!gh auth git-credential' fetch origin "refs/heads/$branch"
  for file in PKGBUILD .SRCINFO native-deps.json; do
    if ! git show "FETCH_HEAD:$file" | cmp -s - "$file"; then
      echo "Existing branch differs in $file; inspect it before retrying." >&2
      exit 1
    fi
  done
  if ! git diff --quiet FETCH_HEAD -- .; then
    echo 'Existing branch contains other changes; inspect it before retrying.' >&2
    exit 1
  fi
  echo 'Recovering PR creation for the existing matching branch.'
else
  git switch -c "$branch"
  git add PKGBUILD .SRCINFO native-deps.json
  git -c user.name='Pocket Bard updater' -c user.email='pocketbard-updater@users.noreply.github.com' \
    commit -m "Update Pocket Bard to ${version} build ${build}"
  git -c credential.helper='!gh auth git-credential' push origin "HEAD:refs/heads/$branch"
fi
gh pr create --base "$BASE_BRANCH" --head "$branch" \
  --title "Update Pocket Bard to ${version} build ${build}" \
  --body 'Official Linux archive update. Review the checksum, native dependency inventory, CI results and Codex review before merging.'

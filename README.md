# Pocket Bard for Arch Linux

This repository packages the official x86-64 Linux archive for pacman and the
AUR. Pocket Bard is proprietary. The packaging scripts are Zero-Clause BSD
licensed. The application and its content retain their upstream terms.
Codex assisted with development and review of the packaging and workflows.

## Local build

On Arch or an Arch-based distribution, install the package's declared
dependencies and the usual `base-devel` tools, then run:

```bash
makepkg --noconfirm
makepkg --printsrcinfo | diff -u .SRCINFO -
python -m unittest discover -s tests -v
```

The resulting `.pkg.tar.zst` can be installed with `pacman -U` after review.
The package keeps the bundled Java runtime and supplies a desktop entry and
launcher. It does not modify user data during installation.

To check upstream or prepare a local update, run

```bash
python scripts/update.py
python scripts/update.py --apply
```

The second command downloads the archive, updates the checksum and native
dependency inventory, and regenerates `.SRCINFO`. It changes local files only.
It requires Python 3.11+, `makepkg`, and `readelf`. It rejects missing,
ambiguous, inconsistent, or older release links. The download page's link
format is an assumption and may need updating if Pocket Bard changes its site.

## GitHub workflows

- **Check Pocket Bard releases** checks daily and can be run manually. It opens
  one PR per new version/build and leaves existing open PRs untouched.
- **Validate package** builds in an Arch container and checks metadata, tests,
  package layout and the ELF dependency inventory.
- **Codex dependency review** reviews same-repository PRs and posts findings
  to the PR. It has read-only access during analysis. Fork PRs do not receive
  the API credential.
- **Publish validated package to AUR** runs after a successful validation of a
  push to `main`. It publishes only `PKGBUILD`, `.SRCINFO` and `LICENSE`,
  using a non-force push. It refuses to overwrite a newer AUR version or
  publish changed files at the same package version.

New releases only open PRs. Merge a reviewed PR to publish it. Configure
branch protection on `main` to require package validation, Codex review and
human approval. Codex findings are advisory and need human interpretation.
The default branch must be named `main`.

### Setup

1. Push this repository to GitHub with `main` as its default branch.
2. Set the Actions secret `UPDATE_PR_TOKEN` to a fine-grained token scoped to
   this repository with contents and pull requests write access. Using a
   separate token allows the generated PR to trigger normal CI events.
3. Set the Actions secret `OPENAI_API_KEY` for the Codex review action.
   API usage is billed separately from a ChatGPT subscription. A supported
   OpenAI workload identity setup can replace the key with a workflow change.
4. Create an `aur` GitHub environment and set its `AUR_PRIVATE_KEY` secret to
   a dedicated SSH private key registered to the maintainer's AUR account.
   Review the environment's protection settings. The workflow verifies the
   AUR host fingerprint published by Arch Linux. Set the repository variable
   `AUR_PUBLISH_ENABLED` to `true` when ready to publish.
5. Enable the branch protections described above. Run the release check
   manually once and inspect the Actions results.

GitHub Actions must be enabled. Configure GitHub notifications for failed
workflow runs. AUR publication remains unavailable until the account and
secret are configured.

## Dependency checks

`native-deps.json` records ELF `DT_NEEDED` names found in the archive.
`library-packages.json` maps external library names to Arch packages.
CI rejects new unmapped libraries and missing declared packages. It also checks
the staged ELF dependency trees with `lddtree` from `pax-utils`. Review
changes to both files and `PKGBUILD` when upstream adds libraries.

These checks cannot establish runtime compatibility or detect all libraries
loaded with `dlopen`. Test
launch and audio playback on a desktop before approving consequential updates.

The host-key fingerprint comes from
[Arch's AUR announcement](https://archlinux.org/news/aur-migration-new-ssh-hostkeys/).
The upstream terms are available at
[Pocket Bard](https://www.pocketbard.app/terms-of-service.html).

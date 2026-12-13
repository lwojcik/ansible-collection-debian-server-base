# Working in this repository

This is the Ansible collection `lwojcik.debian_server_base`: the first steps on a new Debian server. It supports Debian 13 (trixie) and ansible-core 2.21 or newer. [README.md](README.md) describes how to use the roles.

## Layout

| Path | Contents |
|---|---|
| `roles/inventory` | Questions about a server and its inventory file |
| `roles/connection` | Connection checks, host key, trusted addresses and pre-flight |
| `roles/base` | Upgrade, hostname, timezone, locale and basic packages |
| `roles/admin_user` | The admin user, and retiring the other logins |
| `plugins/filter` | Keeps a user's own settings when the inventory file is rewritten |
| `extensions/molecule/default` | Molecule scenario that tests the roles in a systemd container |
| `tests` | Test scripts |
| `scripts/release.sh` | Releases a new version, configured by `cliff.toml` |

Variables of the roles share the `server_base_` prefix; the inventory keys (`admin_user`, `ssh_port`, ...) do not. Treat renaming or removing a role, variable or inventory key as a breaking change.

## Checks

Install the tools into a virtual environment (CI uses Python 3.13):

```sh
pip install -r requirements-test.txt
```

| Command | Checks | Needs |
|---|---|---|
| `ansible-lint` | Ansible and YAML | |
| `shellcheck --shell=sh .githooks/commit-msg tests/*.sh scripts/*.sh` | Shell scripts | |
| `tests/galaxy_import.sh` | The built collection passes the Galaxy importer | |
| `tests/molecule.sh` | Roles converge, are idempotent and behave as expected | Docker with privileged containers |

Run the first three for any change, and `tests/molecule.sh` when a role or the scenario changes.

## Conventions

- Commit messages and pull request titles follow [Conventional Commits](https://www.conventionalcommits.org/). To check commits locally, run `git config core.hooksPath .githooks`.
- The release and test scripts are POSIX `sh`.
- Tests run in AppVeyor (`.appveyor.yml`), on a Linux virtual machine with Docker. GitHub Actions checks commit messages and pull request titles, and runs releases.
- In `verify.yml`, start the name of each `assert` task with "Assert": those tasks become the test results in AppVeyor.
- The end-to-end run over SSH is `side_effect.yml`, which runs without the JUnit report.

## When changing things

- **The `admin_user` role:** a mistake locks people out. `side_effect.yml` retires the other logins over real SSH; keep it passing.
- **A role variable:** update the role's `defaults/main.yml`, its `meta/argument_specs.yml` and the root `README.md`.
- **Role behaviour:** cover it in `extensions/molecule/default`.
- **A new file that users of the collection do not need:** add it to `build_ignore` in `galaxy.yml`.

## Releasing

Do not edit the version or `CHANGELOG.md` by hand. Run the Release workflow on `main`, from the Actions tab or with `gh workflow run release.yml`. It requires the AppVeyor tests to have passed on that commit. `scripts/release.sh` then picks the version from the commits since the last tag, updates `galaxy.yml`, `README.md` and `CHANGELOG.md`, pushes the commit and tag, creates the GitHub release and publishes to Ansible Galaxy. If it fails, re-run the failed job.

- `feat` bumps the minor version. `fix`, `perf`, `refactor`, `revert` and `docs` bump the patch version. Other types alone do not cause a release.
- A breaking change (`!` or a `BREAKING CHANGE:` footer) bumps the minor version before 1.0.0, and the major version after.
- To preview, run `pip install -r requirements-release.txt`, then `scripts/release.sh --dry-run`.

The workflow needs two repository secrets:

- `GALAXY_API_KEY`, to publish to Ansible Galaxy.
- `RELEASE_TOKEN`, to push the release commit and tag to `main`: a fine-grained personal access token of a repository admin, with read and write access to this repository's contents. The `main` ruleset must list Repository admin as a bypass actor, because the release commit has no status checks yet.

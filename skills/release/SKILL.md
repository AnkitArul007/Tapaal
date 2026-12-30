---
name: release
description: How to cut a new Tapaal release (version bump, changelog, tag, GitHub release). For maintainers.
---

# Cut a release

We use [SemVer](https://semver.org/). On `0.x`, bump **minor** for features/breaking changes, **patch** for fixes.

## One-time setup

- Protect `v*` tags and restrict the GitHub `pypi` environment to release tags. Set
  required reviewers if your organization requires approval before PyPI publication.
- Configure a [PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/)
  for project `tapaal`, the actual GitHub owner and repository, workflow filename
  `release.yml` and environment `pypi`. Use a pending publisher for an unclaimed
  project. The publishing job uses OIDC and needs no PyPI token.
- Allow the repository to write the GHCR package `tapaal` with its GitHub token.
  Check package visibility after the first push so anonymous users can pull it.

## Steps

1. Make sure `main` is green and all PRs for the release are merged.
2. Create a branch `release/vX.Y.Z`.
3. Bump the version in **both** places:
   - `pyproject.toml` → `version = "X.Y.Z"`
   - `src/tapaal/__init__.py` → `__version__ = "X.Y.Z"`
4. Run `uv lock` (updates the project version in the lockfile).
5. In `CHANGELOG.md`, rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD` and add a fresh empty
   `## [Unreleased]` above it. Group entries under Added / Changed / Fixed / Security / Removed.
6. Run the full check: `uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest --cov`.
7. PR titled `chore(release): vX.Y.Z`, get approval, squash-merge.
8. Before tagging, select **Actions → Release → Run workflow** on the merged branch.
   Enter the proposed tag, including `v`. This checks both versions, builds the sdist
   and wheel, imports the installed wheel in isolation, and runs the API import and
   `alembic heads` in AMD64 and ARM64 containers. Manual runs skip all publishing jobs.
   After both architectures pass, tag and push from updated `main`:
   ```bash
   git checkout main && git pull
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```
9. Monitor **Actions → Release**. Only stable `vX.Y.Z` tags matching both versions
   pass the gate. The workflow checks the lockfile, builds a wheel and sdist with
   `uv build`, pushes `ghcr.io/<owner>/tapaal` with `X.Y.Z` and `X.Y` tags, publishes
   the distributions to PyPI, then creates a GitHub Release with generated notes.
   Verify both PyPI files, review the notes and check both image platforms with
   `docker buildx imagetools inspect ghcr.io/<owner>/tapaal:X.Y.Z`.
   If a job fails, fix the configuration and rerun failed jobs. Check PyPI first
   because uploaded filenames cannot be reused. Never move a published tag.
10. Announce in Discussions / socials. 🎉

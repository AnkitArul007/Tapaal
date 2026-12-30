---
name: release
description: How to cut a new Tapaal release (version bump, changelog, tag, GitHub release). For maintainers.
---

# Cut a release

We use [SemVer](https://semver.org/). On `0.x`, bump **minor** for features/breaking changes, **patch** for fixes.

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
8. Tag and push from updated `main`:
   ```bash
   git checkout main && git pull
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```
9. Create a GitHub Release from the tag; paste the CHANGELOG section as notes.
   (Once TASK-010 lands, the tag triggers Docker image + PyPI publishing automatically.)
10. Announce in Discussions / socials. 🎉

# Governance

Tapaal is a community project run by its maintainers. This document explains how decisions are made.

## Roles

| Role | Who | Can do |
|---|---|---|
| **Contributor** | Anyone who opens an issue or PR | Propose changes |
| **Maintainer** | Listed in [MAINTAINERS.md](MAINTAINERS.md) | Review, approve & merge PRs, triage issues, own an area |
| **Project Lead** | Ankit | Tie-breaker vote, release manager, admin of GitHub org & secrets |

## Decision making

1. **Everyday changes** (bug fixes, features within the roadmap, docs): *lazy consensus* —
   a PR with 1 maintainer approval and green CI can be merged.
2. **Security-sensitive changes** (`core/security.py`, `signatures/`, auth, crypto, CI secrets):
   **2 maintainer approvals**.
3. **Significant changes** (new dependency with large surface, public API breaking change, new
   top-level component, changing tech stack): write an **ADR** in [docs/adr/](docs/adr/), open a
   PR, and leave it open for **at least 3 days**. Merged when a majority of maintainers approve
   and no maintainer objects. Disagreements are resolved by discussion; if stuck, a simple
   majority vote among maintainers, with the Project Lead breaking ties.
4. **Governance changes** (this file, license, code of conduct): approval from **all active maintainers**.

## Area owners

Each maintainer owns one area (see [MAINTAINERS.md](MAINTAINERS.md)). Owners are the default
reviewers for their area (enforced via `.github/CODEOWNERS`) and keep that area's backlog healthy.
Owners do not have veto power over other areas.

## Becoming a maintainer

Contributors with a track record (roughly 5+ merged non-trivial PRs and helpful reviews over
2+ months) may be nominated by any maintainer. Approved by majority of maintainers.

## Stepping down / inactivity

Maintainers can step down any time by PR to MAINTAINERS.md. Maintainers inactive for 6 months are
moved to "Emeritus" (with thanks) and can return by asking.

## Releases

The Project Lead (or a delegated maintainer) cuts releases following
[skills/release](skills/release/SKILL.md). We use [Semantic Versioning](https://semver.org/).
While on `0.x`, minor versions may contain breaking changes, which are always noted in the CHANGELOG.

## Code of Conduct

All participants are bound by the [Code of Conduct](CODE_OF_CONDUCT.md).

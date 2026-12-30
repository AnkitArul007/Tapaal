# 0001. Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-12-30
- **Deciders:** Ankit, Rahul, Saket, Anshu, Siddharth

## Context

Five maintainers plus AI coding agents work on this codebase. Without a written record, decisions get
re-litigated and agents can't know *why* things are the way they are.

## Decision

We record significant decisions as ADRs in `docs/adr/`, following Michael Nygard's format.

## Consequences

Slight overhead per big decision; much faster onboarding and fewer repeated debates. Agents are
instructed (AGENTS.md) to read ADRs before proposing architectural changes.

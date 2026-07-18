# CareON Workspace

This directory holds deterministic handoffs that make review decisions inspectable and resumable.

- Do not place raw guideline PDFs, secrets, or patient data here.
- Draft inputs should be copied from `docs/harness/careon/templates/` only when a phase begins.
- Review artifacts use exactly one status: `pass`, `fix`, or `blocked`.
- Later-phase filenames are reserved by `docs/harness/careon/team-spec.md`.


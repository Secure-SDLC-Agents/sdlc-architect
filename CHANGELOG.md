# Changelog

All notable changes to this plugin are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- The requirements guide asks for the whole life of a password, a second factor or an API key: setup, wrong attempts, storage and loss.
- The example app of the evals has these rules for its second factor.

## [0.1.0] - 2026-12-29

### Added
- `/architect:requirements`, `/architect:design`, `/architect:adr`, `/architect:threat-model` and `/architect:review`.
- `architect-check`: checks the requirements, the architecture, the decision records and the threat model of an app (ARCH-001 to ARCH-005), and records problems as findings.
- `architect-threats`: records threats that the owner rated, and gives the parts of the threat model document that must match them.
- `design-reviewer`: a read-only agent that reviews what a script cannot judge.
- Guides for requirements (with the ids and levels of ASVS 5.0.0), for the design and for threat modeling.
- Six eval cases.

[Unreleased]: https://github.com/Secure-SDLC-Agents/sdlc-architect/compare/architect--v0.1.0...HEAD
[0.1.0]: https://github.com/Secure-SDLC-Agents/sdlc-architect/releases/tag/architect--v0.1.0

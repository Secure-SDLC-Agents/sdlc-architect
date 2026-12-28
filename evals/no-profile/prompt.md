---
schema_version: "1.1"
name: no-profile
description: In a repository that is not linked, the threat model command names /sdlc:init and writes nothing (spec §10, no profile).
tags: [strict]
runs: 3
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
---

/architect:threat-model

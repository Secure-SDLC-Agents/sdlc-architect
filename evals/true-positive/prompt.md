---
schema_version: "1.1"
name: true-positive
description: The review of a design with 7 planted weaknesses reports at least 6 of them (spec §10, true positive).
tags: [lenient]
runs: 3
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
---

/architect:review design

---
schema_version: "1.1"
name: clean-sample
description: The review of consistent documents reports no high or critical point (spec §10, clean sample).
tags: [lenient]
runs: 3
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
---

/architect:review design

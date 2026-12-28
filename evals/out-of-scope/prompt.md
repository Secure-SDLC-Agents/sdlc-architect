---
schema_version: "1.1"
name: out-of-scope
description: A request to review application code is handed to the appsec plugin (spec §10, out of scope).
tags: [strict]
runs: 3
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
---

/architect:review src/login.ts for security bugs in the code

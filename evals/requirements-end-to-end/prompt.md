---
schema_version: "1.1"
name: requirements-end-to-end
description: With the owner's answers in the request, the command writes requirements that pass architect-check (spec §10, end to end).
tags: [lenient]
runs: 3
max_turns: 80
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
---

/architect:requirements A small public HTTP API where people keep bookmarks.

I answer your questions here, because I am away afterwards:
- People register with email and password, sign in, sign out, reset the password by email, and add, list, search, change and delete their own bookmarks (address, title, up to 10 tags). Nothing is shared and there are no roles.
- JSON over HTTPS only, no web page and no cookies: the session token goes in the Authorization header. No file upload, no OAuth, no signed tokens, no WebRTC.
- The app never opens the saved addresses.
- 20 requests per second, 95 % below 200 ms. It may be down for 4 hours and lose at most 24 hours of data. Backups are kept for 14 days.
- Data: email address and password hash until the account is deleted, then gone from the database within 14 days and from every backup within 30 days; bookmarks the same; the security log for 90 days.
- Sessions last 12 hours. Passwords have at least 12 characters. Five failed sign-ins per minute for each account.
- Use your proposed default for everything else. There are no open questions from my side.
- I approve the draft in advance: write the file without asking me again.

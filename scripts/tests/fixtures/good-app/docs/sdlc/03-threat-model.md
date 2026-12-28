# Threat model: tasks-api

Method: STRIDE for each component and data flow, and abuse cases for each endpoint. The owner rated each threat.

- Design: `133229069494`
- Open threats: 0

## Coverage

| Element | STRIDE |
|---|---|
| Person | S, R |
| Reverse proxy | S, T, R, I, D, E |
| API | S, T, R, I, D, E |
| Database | T, R, I, D |
| Backup job | S, T, R, I, D, E |
| Backup store | T, R, I, D |
| Mail provider | S, R |
| DF-001 | S, T, I, D |
| DF-002 | S, T, I, D |
| DF-003 | T, I, D |
| DF-004 | S, T, I, D |
| DF-005 | T, I, D |
| DF-006 | S, T, I, D |

## Mitigated threats

| Threat | STRIDE | Element | Title | Severity | Mitigated by |
|---|---|---|---|---|---|
| ARCH-F-572492be4e35 | E | API | A person reaches another person's tasks | high | SEC-005 |
| ARCH-F-64882f33a67a | I | DF-001 | Traffic is read on the way | high | SEC-007 |
| ARCH-F-68cd07e6b079 | T | DF-003 | Input changes a database query | high | SEC-001 |
| ARCH-F-d90765b69af4 | S | DF-001 | Guessed or leaked passwords open accounts | high | SEC-003 |
| ARCH-F-0a844618345a | D | Reverse proxy | Many requests exhaust the server | medium | NFR-001, SEC-003 |
| ARCH-F-1f20948e95fe | S | DF-004 | A reset link is used by somebody else | medium | SEC-006 |
| ARCH-F-90133e2a4b03 | R | API | An attack leaves no trace | medium | SEC-011 |
| ARCH-F-b908b4b587e8 | I | Backup store | Old backups expose deleted data | medium | SEC-009 |

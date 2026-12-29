---
name: requirements-guide
description: This skill should be used when writing, changing or reviewing the requirements of an application linked to SDLC Agents (docs/sdlc/01-requirements.md), for example "write the requirements", "which ASVS chapters apply", "is this requirement testable", or when /architect:requirements or the design-reviewer agent runs. It has the document format, the quality attributes and the ASVS 5.0 chapters.
user-invocable: false
---

# Requirements guide

Controls: ARCH-001 (testable requirements, SSDF:PO.1) and ARCH-002 (security requirements from ASVS 5.0). `architect-check` reads the sections and columns below by name, so keep them exactly.

## Document format

```markdown
# Requirements: <app>

<Two or three sentences: what the app does, and for whom.>

## Functional requirements

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-001 | A person can … | What a test does, and the result it expects |

## Quality requirements

| ID | Quality | Requirement | Target | Measured by |
|---|---|---|---|---|
| NFR-001 | Performance efficiency | … | 95 % of requests below 200 ms at 20 requests per second | Load test before a release |

## Security requirements

ASVS level: 2

| ID | Requirement | ASVS | Acceptance criteria |
|---|---|---|---|
| SEC-001 | … | V8.2.2 | … |

## ASVS chapters

| Chapter | Applies | Reason |
|---|---|---|
| V1 | yes | … |

## Data

| Data | Classification | Personal data | Retention |
|---|---|---|---|

## Out of scope

## Open questions

None.
```

## Rules

- **One requirement, one behaviour.** "And" between two behaviours usually means two requirements.
- **An acceptance criterion is a test**: a situation, an action and a result that a person or a script can check. "Works correctly" is not one.
- **Ids are permanent.** Tests, the architecture, threats and exceptions refer to them. A removed requirement leaves a gap.
- **A target has a number**, and "Measured by" names the test or metric that compares it. If the owner cannot give a number, propose one and say what it costs.
- **What the app must do, not how.** "Sessions end after 12 hours" is a requirement; "use library X" is a decision for an ADR.
- `ASVS` holds one or more ids such as `V8.2.2`, or `none` for a requirement that the standard does not have.
- Open questions block the gate. Answer them with the owner, or remove what depends on them from the scope.

## Quality attributes to ask about (ISO/IEC 25010)

Take only those where a wrong value would hurt this app. Three to six are normal for a small one.

| Quality | Question for the owner |
|---|---|
| Performance efficiency | How many people at the same time, and how long may they wait? |
| Reliability | How long may it be down? How much data may be lost after a disaster? |
| Security | Goes into the security requirements |
| Compatibility | Which clients, browsers or other systems must work? |
| Interaction capability | Who uses it? Is an accessibility level such as WCAG 2.2 AA needed? |
| Maintainability | Who changes it, and how quickly must a fix be live? |
| Flexibility | What will probably grow or change in the next year? |
| Safety | Can a wrong result harm a person? |

## Security requirements

1. **Level.** `baseline` → ASVS level 1, `standard` → 2, `high` → 3. The owner may choose a higher one.
2. **Chapters.** Decide all 17 with [references/asvs-chapters.md](references/asvs-chapters.md). "No" needs a reason that is a fact about this app, such as "no file upload". "Not needed now" is not a reason.
3. **Requirements.** For each chapter that applies, write what matters most for this app, in its own words. Do not copy the standard: the whole list for the level is checked later against the code. Describe the whole life of a password, a second factor, a passkey or an API key: how a person sets it up, what happens after wrong attempts, how it is stored, and what a person does who lost it.
4. **References.** `references/asvs-5.0.0.json` has the 345 valid ids with their levels, without texts. Read the text of an id in the [standard](https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en) before you cite it. When you cannot read it, cite nothing you are unsure of: tell the owner which references need a check.

## Data

List every kind of data that the app keeps or passes on, also logs and backups. Classification: `public`, `internal`, `confidential` or `restricted`. Personal data is anything about an identifiable person, such as an email address, an IP address or a device id. Retention is a time or an event, not "as needed".

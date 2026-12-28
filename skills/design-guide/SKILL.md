---
name: design-guide
description: This skill should be used when writing, changing or reviewing the architecture or a decision record of an application linked to SDLC Agents (docs/sdlc/02-architecture.md, docs/sdlc/adr/), for example "design this app", "draw the data flows", "write an ADR", or when /architect:design, /architect:adr or the design-reviewer agent runs. It has the document formats and the questions to ask of a design.
user-invocable: false
---

# Design guide

Controls: ARCH-003 (components, flows, trust boundaries and requirement coverage) and ARCH-004 (decision records), both SSDF:PW.1. `architect-check` reads the sections and columns below by name, so keep them exactly.

## Architecture document

````markdown
# Architecture: <app>

<Two or three sentences: the shape of the system, and why it is enough.>

```mermaid
flowchart LR
  person([Person]) -->|DF-001| api[API]
  subgraph server[Server]
    api -->|DF-002| db[(Database)]
  end
```

## Components

| Component | Kind | Responsibility | Trust zone |
|---|---|---|---|
| Person | external | … | internet |
| API | process | … | server |
| Database | store | … | server |

## Data flows

| ID | From | To | Data | Protection |
|---|---|---|---|---|
| DF-001 | Person | API | Credentials, tasks | TLS 1.2 or later |

## Requirement coverage

| Requirement | Met by |
|---|---|
| SEC-001, SEC-002 | API: … |
````

- **Kind** is `external`, `process` or `store`. People, other companies' services and the pipeline that deploys the app are components too.
- **Trust zone**: parts that trust each other share a zone. A flow between two zones crosses a trust boundary, and its protection matters most.
- **A flow** has one direction: who starts it. Include the ones that are easy to forget: backups, logs, email, deployment, the maintainer's access, health checks.
- `From` and `To` use the exact component names. The threat model uses the same names and ids.
- **Requirement coverage** lists every `NFR` and `SEC` id. "Met by" names the component and what it does, or the ADR. "The API handles it" is not an answer.
- Write what is decided. Put ideas for later into a section of their own, without components in the tables.

## Decision records

One file for each decision: `docs/sdlc/adr/NNNN-short-title.md`. The format follows [MADR](https://adr.github.io/madr/).

```markdown
# 1. <The decision as a sentence>

- Status: accepted
- Date: <yyyy-mm-dd>

## Context

What makes a decision necessary, with requirement ids.

## Options

- <Option A>: what it costs, what it gives.
- <Option B>: …

## Decision

<Option>, because …

## Consequences

What becomes easier, what becomes harder, and what must be done now.
```

- Record a decision that is expensive to change, that somebody will question later, or that gives up a requirement's easier solution. Do not record the obvious.
- Status: `proposed`, `accepted`, `rejected`, `deprecated` or `superseded by NNNN`. An accepted record is history: write a new one instead of changing the decision.

## Questions to ask of a design

1. What happens when each component is down, slow or full?
2. Who can reach each component from outside, and does every one of them need to be reachable?
3. Which rights does each component have that it does not need? Think of the database role, the cloud role, the file system and the pipeline's token.
4. Where are the secrets, and how do they get there?
5. How is it restored after the server is lost, and has somebody tried it?
6. How does the maintainer find out that something is wrong?
7. Which part could be left out and the requirements would still be met?

## Golden path

For a small app on AWS: one EC2 instance with Docker Compose, behind a proxy that ends TLS, PostgreSQL in a private network, secrets in SSM Parameter Store, access through SSM Session Manager without an open SSH port, encrypted backups in a private S3 bucket, and deployment from GitHub Actions with OIDC instead of stored keys. Leave it when a requirement needs more, and record why.

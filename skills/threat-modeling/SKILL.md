---
name: threat-modeling
description: This skill should be used when finding, rating, recording or reviewing threats of an application linked to SDLC Agents (docs/sdlc/03-threat-model.md), for example "threat model this design", "what can go wrong here", "rate this threat", or when /architect:threat-model or the design-reviewer agent runs. It has the STRIDE questions, abuse cases, the rating scale and the document format.
user-invocable: false
---

# Threat modeling guide

Control: ARCH-005 (SSDF:PW.1). Every component and flow is analysed, and every high threat is mitigated or accepted.

## 1. STRIDE for each component and flow

Ask only the categories that fit the kind of element. For each question, look for what the design says. Silence in the design is an answer too: "not specified".

| | Category | Ask |
|---|---|---|
| S | Spoofing | Can somebody pretend to be this person or component? How is it proved? |
| T | Tampering | Can somebody change the data here or on the way? Who may write? |
| R | Repudiation | If this is misused, can we tell who did it, and is the log out of the attacker's reach? |
| I | Information disclosure | Who can read this, also in logs, backups, errors and caches? |
| D | Denial of service | What is the cheapest request that costs us the most? What fills up? |
| E | Elevation of privilege | What can this do after a takeover? Which rights does it have too many of? |

| Kind | Categories |
|---|---|
| external | S, R |
| process | S, T, R, I, D, E |
| store | T, R, I, D |
| data flow | T, I, D; also S when it crosses a trust boundary |

## 2. Abuse cases for each endpoint

- Another person's id in the address or the body: reads, changes, deletes (IDOR).
- An endpoint for administrators or for internal use, reached from outside.
- Extra fields in the body, such as an owner or a role.
- A thousand requests: guessing, collecting, filling the disk, sending mail to a victim.
- Recovery and invitation links: how long, how often, for whom; and do old sessions end?
- Different answers that reveal whether an account exists.
- An address that the server fetches for the caller (SSRF).

## 3. The parts that are easy to forget

- The pipeline and its rights: what can a changed workflow or a stolen token do?
- The maintainer's way in.
- Backups: who can read them, and can an attacker on the server delete them?
- The cloud role that every process on the server can use.
- Third-party services: what do they learn, and what if they are down or hostile?

## 4. What counts as a threat

- It has an actor, an action and a damage in **this** design: "a signed-in person changes the id and deletes other people's tasks".
- General advice ("use strong encryption") is not a threat.
- Several endpoints with the same cause and the same fix are one threat on the component, not five.
- Something the design prevents is recorded as mitigated when a requirement demands the protection. That requirement is what later phases test.

## 5. Severity

Propose, give the reason, and let the owner decide.

| Severity | Meaning |
|---|---|
| critical | Anybody on the internet can take over the system or read most of the data, without special conditions |
| high | Realistic, and it exposes or changes other people's data, or gives control over a component |
| medium | Needs special conditions or insider access, or the damage is limited to one person or a short outage |
| low | Small damage, or very unlikely |

Raise it for an app on the internet with personal data. Lower it for an internal tool without sensitive data. At the assurance level `standard`, open critical and high threats block the design gate.

## 6. Document format

`architect-check` reads these sections and columns by name.

```markdown
# Threat model: <app>

Method: STRIDE for each component and data flow, and abuse cases for each endpoint. The owner rated each threat.

- Design: `<fingerprint from architect-threats>`
- Open threats: <number from architect-threats>

## Coverage

| Element | STRIDE |
|---|---|
| API | S, T, R, I, D, E |
| DF-001 | S, T, I, D |

## Mitigated threats

| Threat | STRIDE | Element | Title | Severity | Mitigated by |
|---|---|---|---|---|---|
<rows from architect-threats, unchanged>
```

- **Coverage** has every component and every flow, with the letters that were really analysed.
- **Public repository** (`repository.visibility: public`): the document gives only the number of open threats. Their titles, elements and scenarios would help an attacker. They are in `.sdlc/findings/architect.json`, which Git ignores.
- A title describes the problem that is prevented, without steps to attack the app.
- When the component or flow tables change, the fingerprint changes and the check fails. Analyse the changed parts, then copy the new values.

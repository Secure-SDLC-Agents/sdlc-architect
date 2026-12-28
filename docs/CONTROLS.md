# Controls owned by this plugin

`architect-check` decides each control from the documents. What a script cannot judge is the work of the `design-reviewer` agent and the owner. The entries for the catalog in `sdlc-core` come with its next release; until then the findings of this plugin block the gate by their severity.

| ID | Title | Phase | Level | Applies when | Verified by | Enforced in |
|---|---|---|---|---|---|---|
| ARCH-001 | Every requirement has an id and an acceptance criterion, and every quality target can be measured | requirements | baseline | always | architect-check | review:gate |
| ARCH-002 | Security requirements cover every ASVS 5.0 chapter that applies, at the level that fits the app | requirements | baseline | always | architect-check, architect/design-reviewer | review:gate |
| ARCH-003 | The architecture shows components, data flows and trust boundaries, and where each quality and security requirement is met | design | baseline | always | architect-check, architect/design-reviewer | review:gate |
| ARCH-004 | Significant decisions are recorded with their options and consequences | design | standard | always | architect-check | review:gate |
| ARCH-005 | A threat model covers every data flow; every high threat is mitigated or accepted | design | baseline | always | architect-check, architect/design-reviewer, sdlc-gate | review:gate |

## What `architect-check` checks

High problems block the gate at the assurance level `standard`. Medium and low ones fail the control in the check's own result.

| Control | High | Medium |
|---|---|---|
| ARCH-001 | document or table missing | invalid or repeated id, empty cell, target without a number, personal data missing from the data table, open question |
| ARCH-002 | document or table missing, ASVS level too low, chapter not decided, chapter that applies without a requirement | unknown ASVS id, empty cell |
| ARCH-003 | document or table missing, requirement without a place | no diagram, unknown component, kind or requirement, invalid or repeated id, empty cell |
| ARCH-004 | – | no record, missing section, fewer than two options, no valid status, decision still proposed; a wrong file name is low |
| ARCH-005 | document or table missing, component or flow not analysed, design changed since the analysis, mitigation that is not a requirement, number of open threats differs, open threat listed as mitigated or named in a public repository, threat not rated by the owner | STRIDE category missing for the kind of element, unknown element |

# sdlc-architect

Claude Code plugin `architect` of [SDLC Agents](https://github.com/Secure-SDLC-Agents). Before code is written, it gives an application requirements that can be tested, an architecture with its decisions, and a threat model. A script checks the documents, so a gate does not depend on what a model says about its own work.

Design and limits: [spec](https://github.com/Secure-SDLC-Agents/sdlc-hub/blob/main/docs/specs/sdlc-architect.md). Controls: [docs/CONTROLS.md](docs/CONTROLS.md).

## Commands

Only you can start them. Each one shows you a document before it writes it.

| Command | What it does |
|---|---|
| `/architect:requirements` | Asks you about the app and writes `docs/sdlc/01-requirements.md` |
| `/architect:design` | Compares options with you, writes `docs/sdlc/02-architecture.md` and its decision records |
| `/architect:adr "<title>"` | Writes one decision record in `docs/sdlc/adr/` |
| `/architect:threat-model` | Finds threats, rates them with you, writes `docs/sdlc/03-threat-model.md` |
| `/architect:review [requirements\|design]` | Runs the check, then a fresh reviewer that did not write the documents |

A normal order: `/architect:requirements`, `/architect:review`, `/sdlc:gate requirements`, `/architect:design`, `/architect:threat-model`, `/architect:review`, `/sdlc:gate design`.

## Install

Needs Claude Code 2.1.334 or later, Python 3.9 or later, and an app that is linked with `/sdlc:init` ([`sdlc-core`](https://github.com/Secure-SDLC-Agents/sdlc-core)). Run this in the app's folder:

```bash
claude plugin install architect@sdlc-hub --scope project
```

`sdlc` 0.1.0 does not have the ARCH controls in its catalog yet, so its gate does not list them. Problems that `/architect:review` records already block that gate. Later versions of `sdlc` also run `architect-check` in the gate.

## Helpers

Both are Python scripts without dependencies. They print JSON.

| Helper | Use |
|---|---|
| `architect-check [--phase requirements\|design] [--record]` | Checks the documents. Exit code 0: pass, 1: fail, 2: the app is not linked or a file cannot be used. `--record` writes the problems to `.sdlc/findings/architect.json` |
| `architect-threats [--request JSON]` | Lists or records threats. Exit code 1: the request has errors and nothing was recorded |

`architect-check` also runs in CI, for example `python3 <plugin>/scripts/architect_check.py --project .`. Open threats are not in Git, so in CI a threat model with open threats fails the check: only the machine that has them can confirm their number.

## What it does not do

- The check proves form and links: every requirement has a test, every flow was analysed. It does not prove that the content is right. The reviewer and you do that.
- A threat model lists what was found. It never proves that nothing else exists.
- It does not review application code (`sdlc-appsec`), tests (`sdlc-testing`) or pipelines (`sdlc-cicd`).

## Data

Nothing leaves your machine except your normal Claude Code session. In a public repository the committed threat model names only mitigated threats and the number of open ones. Their details stay in `.sdlc/findings/architect.json`, which Git ignores. Keep that file: no other copy exists.

## Develop

```bash
claude plugin validate --strict .
python3 -m unittest discover -s scripts/tests
claude --plugin-dir .
```

**Evals** call a model and count toward your Claude plan, so they run on your machine and never in CI. `strict` cases must pass 3 of 3 runs, `lenient` ones 2 of 3.

```bash
claude plugin eval . --scaffold --ablation none --no-publish --max-cost-usd 15 -j 2 --allow-tools Write Edit "Bash(architect-check *)" "Bash(architect-threats *)" "Bash($PWD/bin/architect-check *)" "Bash($PWD/bin/architect-threats *)"
```

Add `--case <name> --runs 1` to try one case. The scaffolds copy the example app in `scripts/tests/fixtures/good-app`, which the unit tests use too.

## License

Apache-2.0. The file `skills/requirements-guide/references/asvs-5.0.0.json` has requirement ids and levels from the [OWASP ASVS](https://github.com/OWASP/ASVS) 5.0.0, © The OWASP Foundation, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

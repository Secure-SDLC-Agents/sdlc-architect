"""architect-threats: record the threats of a linked app as findings.

Usage: architect-threats [--project DIR] [--request JSON] [--today YYYY-MM-DD]

Without --request it lists the recorded threats. The request is one JSON argument:

  {"threats": [{"stride": "I", "element": "DF-002", "title": "...", "scenario": "...",
                "severity": "high", "rated_by_owner": true,
                "status": "open", "fix": "..."}]}

- `stride`: one letter of S, T, R, I, D, E. `element`: a component name or flow id of the architecture.
- `status`: `open`; `mitigated`, with `mitigated_by`: ids of quality or security requirements in
  docs/sdlc/01-requirements.md; or `not-a-threat`, with `reason`.
- `severity`: critical, high, medium or low. Without `"rated_by_owner": true` it is only a proposal,
  and architect-check reports an open threat as unrated.
- `id`: only to change a recorded threat. Fields that are left out keep their value.

Threats are written to .sdlc/findings/architect.json. Nothing is deleted: a mitigated threat becomes
`fixed`. A request with an error changes nothing.

The report has the parts of docs/sdlc/03-threat-model.md that must match the findings: the design
fingerprint, the rows of the mitigated threats and the number of open threats. It never contains the
scenario of an open threat.

Exit codes: 0 done, 1 the request has errors, 2 not linked, or a file cannot be used.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import architect_docs as docs
from architect_docs import ARCHITECTURE, REQUIREMENTS, Document, FileProblem, NotLinked

STRIDE = {
    "S": "spoofing", "T": "tampering", "R": "repudiation", "I": "information-disclosure", "D": "denial-of-service",
    "E": "elevation-of-privilege",
}
STATUS = {"open": "open", "mitigated": "fixed", "not-a-threat": "false-positive"}
FIELDS = {"id", "stride", "element", "title", "scenario", "severity", "rated_by_owner", "status", "mitigated_by", "reason", "fix"}
LIMITS = {"title": 200, "scenario": 1000, "fix": 2000, "reason": 1000}
THREAT_ID = re.compile(r"ARCH-F-[0-9a-f]{12}")
# Obvious secrets only: a finding never needs one.
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(AKIA|ASIA)[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}|\bsk-[A-Za-z0-9_-]{20,}")
MAX_THREATS = 200


class RequestProblem(Exception):
    pass


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise RequestProblem(message)


def _checked(item: Any, elements: Set[str], required: Set[str], known: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """A valid item of the request, or RequestProblem."""
    _need(isinstance(item, dict), "is not an object")
    unknown = sorted(set(item) - FIELDS)
    _need(not unknown, f"unknown fields: {', '.join(unknown)[:100]}")
    for name, limit in LIMITS.items():
        if name in item:
            value = item[name]
            _need(isinstance(value, str) and bool(value.strip()) and len(value) <= limit, f"{name} must be text of 1 to {limit} characters")
            _need(not re.search(r"[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff]", value), f"{name} contains characters that are not text")
            _need(not SECRET.search(value), f"{name} looks like it contains a secret; describe where it is instead")
    if "id" in item:
        _need(isinstance(item["id"], str) and THREAT_ID.fullmatch(item["id"]) is not None and item["id"] in known, "id is not a recorded threat")
        fixed = sorted({"stride", "element", "title"} & set(item))
        _need(not fixed, f"{', '.join(fixed)} cannot change; close this threat as not-a-threat and record a new one")
    else:
        missing = [name for name in ("stride", "element", "title", "scenario", "severity", "status") if name not in item]
        _need(not missing, f"missing fields: {', '.join(missing)}")
        _need(isinstance(item["stride"], str) and item["stride"] in STRIDE, "stride must be one of S, T, R, I, D, E")
        _need(isinstance(item["element"], str) and item["element"] in elements, f"element is not a component or flow id in {ARCHITECTURE}")
        _need("|" not in item["title"] and "\n" not in item["title"], "title must be one line without '|'")
    if "severity" in item:
        _need(item["severity"] in docs.SEVERITIES[:4], "severity must be critical, high, medium or low")
    if "rated_by_owner" in item:
        _need(isinstance(item["rated_by_owner"], bool), "rated_by_owner must be true or false")
    if "status" in item:
        _need(isinstance(item["status"], str) and item["status"] in STATUS, "status must be open, mitigated or not-a-threat")
    status = item.get("status")
    if status == "mitigated":
        ids = item.get("mitigated_by")
        _need(isinstance(ids, list) and bool(ids) and all(isinstance(name, str) for name in ids), "mitigated_by must list at least one requirement id")
        wrong = sorted(set(ids) - required)
        _need(not wrong, f"mitigated_by: not a quality or security requirement in {REQUIREMENTS}: {', '.join(wrong)[:100]}")
    else:
        _need("mitigated_by" not in item, "mitigated_by belongs to the status mitigated")
    _need((status == "not-a-threat") == ("reason" in item), "reason belongs to the status not-a-threat, which needs one")
    return item


def _finding(item: Dict[str, Any], old: Optional[Dict[str, Any]], today: str) -> Dict[str, Any]:
    if old is None:
        category = STRIDE[item["stride"]]
        rule = f"stride-{category}"
        result: Dict[str, Any] = {
            "id": docs.fingerprint(docs.THREATS, rule, ARCHITECTURE, item["title"], item["element"]),
            "control": "ARCH-005", "severity": item["severity"], "confidence": "medium", "title": item["title"],
            "location": {"path": ARCHITECTURE, "resource": item["element"]}, "evidence": item["scenario"],
            "references": [], "source": {"type": "agent", "name": docs.THREATS, "rule_id": rule, "version": docs.plugin_version()},
            "status": "open", "first_seen": today,
        }
        rated = False
    else:
        result = dict(old)
        rated = docs.UNRATED not in old.get("references", [])
    if "severity" in item and item["severity"] != result["severity"]:
        rated = False  # the owner rated another value
    result["severity"] = item.get("severity", result["severity"])
    rated = item.get("rated_by_owner", rated)
    if "scenario" in item:
        result["evidence"] = item["scenario"]
    if "fix" in item:
        result["remediation"] = item["fix"]
    mitigated_by = [name for name in result.get("references", []) if docs.ID.match(name)]
    if "status" in item:
        result["status"] = STATUS[item["status"]]
        mitigated_by = sorted(set(item.get("mitigated_by", [])))
        if "reason" in item:
            result["evidence"] = item["reason"]
    result["references"] = ["SSDF:PW.1"] + mitigated_by + ([] if rated else [docs.UNRATED])
    return result


def report(project: Path, design: docs.Design, findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    threats = docs.threats_of(findings)
    still_open = [item for item in threats if item["status"] in ("open", "accepted-risk")]
    order = {severity: index for index, severity in enumerate(docs.SEVERITIES)}
    threats.sort(key=lambda item: (order[item["severity"]], item["id"]))
    rows = []
    for item in threats:
        if item["status"] == "fixed":
            letter = next((key for key, name in STRIDE.items() if item["source"].get("rule_id") == f"stride-{name}"), "?")
            by = ", ".join(name for name in item.get("references", []) if docs.ID.match(name))
            rows.append(f"| {item['id']} | {letter} | {item['location'].get('resource', '')} | {item['title']} | {item['severity']} | {by} |")
    return {
        "tool": docs.THREATS, "version": docs.plugin_version(), "file": docs.FINDINGS,
        "document": {
            "design": design.fingerprint,
            "open_threats": len(still_open),
            "mitigated_header": "| Threat | STRIDE | Element | Title | Severity | Mitigated by |",
            "mitigated_rows": rows,
        },
        "open_by_severity": {severity: sum(1 for item in still_open if item["severity"] == severity) for severity in docs.SEVERITIES[:4]},
        "threats": [{
            "id": item["id"], "status": item["status"], "severity": item["severity"], "title": item["title"],
            "element": item["location"].get("resource"), "rated_by_owner": docs.UNRATED not in item.get("references", []),
        } for item in threats],
        "elements": sorted(design.elements),
    }


def run(project: Path, request: Optional[str], today: str) -> Dict[str, Any]:
    docs.read_profile(project)
    text = docs.read_text(project, ARCHITECTURE)
    if text is None:
        raise FileProblem(f"{ARCHITECTURE} not found; run /architect:design first")
    design = docs.read_design(Document(text))
    if not design.flows or not design.components:
        raise FileProblem(f"{ARCHITECTURE} has no component or data flow table; run architect-check")
    findings = docs.read_findings(project)
    if request is None:
        return report(project, design, findings)
    required = {name for name in docs.requirement_ids(Document(docs.read_text(project, REQUIREMENTS) or "")) if not name.startswith("FR-")}
    try:
        data = json.loads(request)
    except (ValueError, RecursionError):
        raise RequestProblem("the request is not valid JSON") from None
    _need(isinstance(data, dict) and set(data) == {"threats"} and isinstance(data["threats"], list), 'the request must be {"threats": [...]}')
    _need(0 < len(data["threats"]) <= MAX_THREATS, f"send 1 to {MAX_THREATS} threats")
    known = {item["id"]: item for item in docs.threats_of(findings)}
    errors, changed = [], {}
    for index, raw in enumerate(data["threats"], 1):
        try:
            item = _checked(raw, design.elements, required, known)
            new = _finding(item, known.get(item.get("id", "")), today)
            _need(new["id"] not in changed, "the same threat is in the request twice")
            _need("id" in item or new["id"] not in known, f"already recorded as {new['id']}; send that id to change it")
            changed[new["id"]] = new
        except RequestProblem as problem:
            errors.append(f"threat {index}: {problem}")
    if errors:
        raise RequestProblem("; ".join(errors[:20]))
    merged = [changed.pop(item["id"], item) for item in findings] + list(changed.values())
    docs.write_findings(project, merged)
    result = report(project, design, merged)
    if not docs.ignored_by_git(project):
        result["warnings"] = [".gitignore does not list .sdlc/findings/; open findings are vulnerability details, so add that line"]
    return result


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="architect-threats", description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--project", type=Path, default=Path("."), help="application repository (default: current folder)")
    parser.add_argument("--request", metavar="JSON", default=None, help="threats to add or change; without it, the recorded ones are listed")
    parser.add_argument("--today", type=date.fromisoformat, default=None, help="date for first_seen (default: today)")
    args = parser.parse_args(argv)
    try:
        result = run(args.project, args.request, (args.today or date.today()).isoformat())
    except RequestProblem as problem:
        print(json.dumps({"tool": docs.THREATS, "error": str(problem), "written": False}, indent=2, ensure_ascii=False))
        return 1
    except (FileProblem, NotLinked, OSError) as problem:
        print(json.dumps({"tool": docs.THREATS, "error": str(problem), "written": False}, indent=2, ensure_ascii=False))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

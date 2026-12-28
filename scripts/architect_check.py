"""architect-check: check the requirements, the architecture and the threat model of a linked app.

Usage: architect-check [--project DIR] [--phase requirements|design] [--record] [--today YYYY-MM-DD]

It checks what a script can prove: ids, links between the documents, missing parts. It does not
judge whether the content is right; the design-reviewer agent and the owner do that.

Controls: ARCH-001 and ARCH-002 in the requirements phase; ARCH-003, ARCH-004 (from assurance level
`standard`) and ARCH-005 are added in the design phase. A control fails when it has a problem.
Without --phase, the current phase in .sdlc/state.yaml decides: `requirements`, or `design` for
every later phase.

Open threats are listed by severity and do not fail ARCH-005 here: `sdlc-gate` blocks on them,
because it knows the assurance policy and the accepted risks.

--record writes the problems to .sdlc/findings/architect.json. A problem that is gone becomes
`fixed`; nothing is deleted, and threats are left alone.

Prints one JSON report. Exit codes: 0 pass, 1 fail, 2 not linked, or a file cannot be used.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Set

import architect_docs as docs
from architect_docs import ADR_FOLDER, ARCHITECTURE, REQUIREMENTS, THREAT_MODEL, Document, FileProblem, NotLinked, Row, Table

ASVS_FILE = docs.ROOT / "skills" / "requirements-guide" / "references" / "asvs-5.0.0.json"
ASVS_ID = re.compile(r"\bV[0-9]{1,2}\.[0-9]{1,2}\.[0-9]{1,2}\b")
CHAPTERS = [f"V{number}" for number in range(1, 18)]
ASVS_LEVEL = {"baseline": 1, "standard": 2, "high": 3}
PHASE_CONTROLS = {"requirements": ["ARCH-001", "ARCH-002"]}
PHASE_CONTROLS["design"] = PHASE_CONTROLS["requirements"] + ["ARCH-003", "ARCH-004", "ARCH-005"]
ADR_NAME = re.compile(r"^[0-9]{4}-[a-z0-9]+(-[a-z0-9]+)*\.md$")
ADR_SECTIONS = ("context", "options", "decision", "consequences")
ADR_STATUS = re.compile(r"^(proposed|accepted|rejected|deprecated|superseded)\b", re.I)
STRIDE = "STRIDE"
MAX_LISTED = 60

REFERENCES = {
    "ARCH-001": ["SSDF:PO.1"], "ARCH-002": ["SSDF:PO.1", "ASVS-5.0"], "ARCH-003": ["SSDF:PW.1"],
    "ARCH-004": ["SSDF:PW.1"], "ARCH-005": ["SSDF:PW.1"],
}
IMPACT = {
    "ARCH-001": "A requirement that cannot be tested cannot be shown to be met.",
    "ARCH-002": "A security topic that nobody considered is usually found by an attacker or after an incident.",
    "ARCH-003": "Reviewers and later phases rely on the architecture to know what needs protection, and where.",
    "ARCH-004": "Without the reasons, a later change can undo a decision that something else depends on.",
    "ARCH-005": "A part of the system that was not analysed can hide a serious design weakness.",
}


class Problem(NamedTuple):
    control: str
    rule: str
    severity: str
    title: str
    fix: str
    path: str
    line: Optional[int] = None
    code: str = ""


class Checker:
    def __init__(self, project: Path) -> None:
        self.project = project
        self.profile = docs.read_profile(project)
        self.problems: List[Problem] = []

    def add(self, control: str, rule: str, severity: str, title: str, fix: str, path: str, row: Optional[Row] = None) -> None:
        self.problems.append(Problem(control, rule, severity, title[:200], fix, path, row.line if row else None, row.text if row else ""))

    def document(self, control: str, path: str, command: str) -> Optional[Document]:
        text = docs.read_text(self.project, path)
        if text is None or not text.strip():
            self.add(control, "document-missing", "high", f"{path} is missing or empty", f"Run {command}.", path)
            return None
        return Document(text)

    def table(self, control: str, document: Document, path: str, section: str, columns: tuple) -> Optional[Table]:
        table = document.table(section, columns)
        if table is None or not table.rows:
            self.add(control, "table-missing", "high", f"No table with rows in the section '{section.capitalize()}'",
                     f"Add a table with the columns {', '.join(columns)}.", path)
            return None
        return table

    def filled(self, control: str, path: str, row: Row, name: str, columns: tuple) -> bool:
        missing = [column for column in columns if docs.empty(row.cells[column])]
        if missing:
            self.add(control, "cell-empty", "medium", f"{name}: no {' and no '.join(missing)}",
                     "Decide it with the owner and fill it in.", path, row)
        return not missing

    # --- requirements ---------------------------------------------------------------------------

    def requirements(self) -> Set[str]:
        """Check 01-requirements.md; return the ids of its quality and security requirements."""
        document = self.document("ARCH-001", REQUIREMENTS, "/architect:requirements")
        if document is None:
            self.add("ARCH-002", "document-missing", "high", "There are no security requirements",
                     "Run /architect:requirements.", REQUIREMENTS)
            return set()
        seen: Set[str] = set()
        linked: Set[str] = set()
        plan = (
            ("ARCH-001", "FR", "functional requirements", ("id", "requirement", "acceptance criteria")),
            ("ARCH-001", "NFR", "quality requirements", ("id", "quality", "requirement", "target", "measured by")),
            ("ARCH-002", "SEC", "security requirements", ("id", "requirement", "asvs", "acceptance criteria")),
        )
        security: List[Row] = []
        for control, prefix, section, columns in plan:
            table = self.table(control, document, REQUIREMENTS, section, columns)
            for row in table.rows if table else []:
                name = row.cells["id"]
                if not re.fullmatch(prefix + "-[0-9]{3}", name):
                    self.add(control, "id-invalid", "medium", f"'{name[:40]}' is not an id such as {prefix}-001", "Give the requirement an id.",
                             REQUIREMENTS, row)
                    continue
                if name in seen:
                    self.add(control, "id-duplicate", "medium", f"{name} is used twice",
                             "Give the newer requirement a new id. Never reuse the id of a removed one.", REQUIREMENTS, row)
                seen.add(name)
                self.filled(control, REQUIREMENTS, row, name, columns[1:])
                if prefix == "NFR":
                    target = row.cells["target"]
                    if not docs.empty(target) and not re.search(r"[0-9]|\b(zero|none)\b", target, re.I):
                        self.add(control, "target-not-measurable", "medium", f"{name}: the target has no number",
                                 "Write a value that a test or a metric can compare with.", REQUIREMENTS, row)
                if prefix == "SEC":
                    security.append(row)
                if prefix != "FR":
                    linked.add(name)
        self._data(document)
        self._questions(document)
        self._asvs(document, security)
        return linked

    def _data(self, document: Document) -> None:
        columns = ("data", "classification", "personal data", "retention")
        table = self.table("ARCH-001", document, REQUIREMENTS, "data", columns)
        if table is None:
            return
        for row in table.rows:
            self.filled("ARCH-001", REQUIREMENTS, row, f"Data '{row.cells['data'][:60]}'", columns)
        if self.profile.pii and not any(row.cells["personal data"].casefold().startswith("yes") for row in table.rows):
            self.add("ARCH-001", "personal-data", "medium", "The profile says the app handles personal data, but the data table has none",
                     "Mark the personal data, or correct data.pii in the profile.", REQUIREMENTS)

    def _questions(self, document: Document) -> None:
        lines = document.sections.get("open questions")
        text = " ".join(line for _, line in lines or []).strip(" -*.")
        if lines is None or text.casefold() != "none":
            self.add("ARCH-001", "open-question", "medium", "The section 'Open questions' does not say 'None'",
                     "Answer the questions with the owner, move the answers into the requirements, and write 'None'.", REQUIREMENTS)

    def _asvs(self, document: Document, security: List[Row]) -> None:
        catalog = json.loads(ASVS_FILE.read_text(encoding="utf-8"))["requirements"]
        wanted = ASVS_LEVEL[self.profile.level]
        found = document.value("ASVS level")
        level = re.match(r"[123]\b", found[1]) if found else None
        if level is None or int(level.group(0)) < wanted:
            self.add("ARCH-002", "asvs-level", "high", f"The document does not choose ASVS level {wanted} or higher",
                     f"Write 'ASVS level: {wanted}' or higher; the assurance level is {self.profile.level}.", REQUIREMENTS)
        covered: Set[str] = set()
        for row in security:
            cited = row.cells["asvs"]
            ids = ASVS_ID.findall(cited)
            covered.update(item.split(".")[0] for item in ids if item in catalog)
            unknown = [item for item in ids if item not in catalog]
            if unknown or (not ids and not docs.empty(cited) and cited.casefold() != "none"):
                self.add("ARCH-002", "asvs-unknown", "medium", f"{row.cells['id']}: {', '.join(unknown) or 'the text'} is not a requirement of ASVS 5.0.0",
                         "Look the id up in the standard, or write 'none' for a requirement without one.", REQUIREMENTS, row)
        table = self.table("ARCH-002", document, REQUIREMENTS, "asvs chapters", ("chapter", "applies", "reason"))
        if table is None:
            return
        chapters = {row.cells["chapter"].split(" ")[0].upper(): row for row in table.rows}
        missing = [chapter for chapter in CHAPTERS if chapter not in chapters]
        if missing:
            self.add("ARCH-002", "asvs-chapter-missing", "high", f"Not decided whether these ASVS chapters apply: {', '.join(missing)}",
                     "Add a row for each one.", REQUIREMENTS)
        for chapter in CHAPTERS:
            row = chapters.get(chapter)
            if row is None:
                continue
            applies = row.cells["applies"].casefold()
            if applies not in ("yes", "no"):
                self.add("ARCH-002", "asvs-chapter-undecided", "high", f"{chapter}: 'applies' is not yes or no", "Write yes or no.", REQUIREMENTS, row)
            elif applies == "no":
                self.filled("ARCH-002", REQUIREMENTS, row, chapter, ("reason",))
            elif chapter not in covered:
                self.add("ARCH-002", "asvs-chapter-uncovered", "high", f"{chapter} applies, but no security requirement refers to it",
                         "Add a security requirement for it, or explain why the chapter does not apply.", REQUIREMENTS, row)

    # --- design -----------------------------------------------------------------------------------

    def design(self, required: Set[str]) -> None:
        document = self.document("ARCH-003", ARCHITECTURE, "/architect:design")
        design = docs.Design({}, {})
        if document is not None:
            design = self._architecture(document, required)
        if self.profile.level != "baseline":
            self._decisions()
        self._threat_model(design, required)

    def _architecture(self, document: Document, required: Set[str]) -> docs.Design:
        control, path = "ARCH-003", ARCHITECTURE
        if not document.mermaid:
            self.add(control, "diagram-missing", "medium", "There is no Mermaid diagram", "Add a data flow diagram with the trust zones.", path)
        components = self.table(control, document, path, "components", docs.COMPONENT_COLUMNS)
        flows = self.table(control, document, path, "data flows", docs.FLOW_COLUMNS)
        design = docs.read_design(document)
        for table, key, columns in ((components, "component", docs.COMPONENT_COLUMNS), (flows, "id", docs.FLOW_COLUMNS)):
            names: Set[str] = set()
            for row in table.rows if table else []:
                name = row.cells[key]
                if name in names:
                    self.add(control, "id-duplicate", "medium", f"'{name[:60]}' is listed twice", "Give each entry its own name.", path, row)
                names.add(name)
                self.filled(control, path, row, f"'{name[:60]}'", columns)
        for name, row in design.components.items():
            if row.cells["kind"].casefold() not in docs.KINDS and not docs.empty(row.cells["kind"]):
                self.add(control, "kind-unknown", "medium", f"'{name[:60]}': the kind is not external, process or store", "Use one of the three.", path, row)
        for name, row in design.flows.items():
            if not re.fullmatch(r"DF-[0-9]{3}", name):
                self.add(control, "id-invalid", "medium", f"'{name[:40]}' is not an id such as DF-001", "Give the flow an id.", path, row)
            for end in ("from", "to"):
                if row.cells[end] not in design.components and not docs.empty(row.cells[end]):
                    self.add(control, "component-unknown", "medium", f"{name}: '{row.cells[end][:60]}' is not in the component table",
                             "Use the exact name of a component, or add it.", path, row)
        self._coverage(document, required)
        return design

    def _coverage(self, document: Document, required: Set[str]) -> None:
        control, path = "ARCH-003", ARCHITECTURE
        table = self.table(control, document, path, "requirement coverage", ("requirement", "met by"))
        if table is None:
            return
        listed: Set[str] = set()
        for row in table.rows:
            ids = set(docs.ANY_ID.findall(row.cells["requirement"]))
            listed |= ids
            self.filled(control, path, row, ", ".join(sorted(ids)) or "A row", ("met by",))
            unknown = sorted(item for item in ids - required if not item.startswith("FR-"))
            if unknown:
                self.add(control, "requirement-unknown", "medium", f"{', '.join(unknown)} is not in {REQUIREMENTS}", "Correct the id.", path, row)
        missing = sorted(required - listed)
        if missing:
            self.add(control, "requirement-uncovered", "high", f"The architecture does not say where these are met: {', '.join(missing)}",
                     "Add each one to the table 'Requirement coverage'.", path)

    def _decisions(self) -> None:
        control = "ARCH-004"
        folder = self.project / ADR_FOLDER
        docs.read_text(self.project, f"{ADR_FOLDER}/0000-none.md")  # refuses a link anywhere on the path
        names = sorted(path.name for path in folder.glob("*.md") if path.name.casefold() != "readme.md") if folder.is_dir() else []
        if not names:
            self.add(control, "adr-missing", "medium", "There is no decision record", "Record each significant decision with /architect:adr.", ADR_FOLDER)
        numbers: Set[str] = set()
        for name in names:
            path = f"{ADR_FOLDER}/{name}"
            if not ADR_NAME.match(name):
                self.add(control, "adr-name", "low", "The file name is not like 0001-short-title.md", "Rename the file.", path)
            elif name[:4] in numbers:
                self.add(control, "adr-name", "low", f"The number {name[:4]} is used twice", "Give the newer record the next number.", path)
            numbers.add(name[:4])
            document = Document(docs.read_text(self.project, path) or "")
            missing = [section for section in ADR_SECTIONS
                       if docs.empty(" ".join(line for _, line in document.sections.get(section, [])).strip())]
            if missing:
                self.add(control, "adr-incomplete", "medium", f"Missing or empty sections: {', '.join(missing)}", "Complete the record.", path)
            elif sum(1 for _, line in document.sections["options"] if re.match(r"\s{0,3}([-*+]|[0-9]+[.)])\s", line)) < 2:
                self.add(control, "adr-incomplete", "medium", "The record compares fewer than two options",
                         "List the options that were considered, one list item each.", path)
            status = document.value("Status")
            if not status or not ADR_STATUS.match(status[1]):
                self.add(control, "adr-status", "medium", "The record has no valid status",
                         "Write 'Status:' with proposed, accepted, rejected, deprecated or superseded.", path)
            elif status[1].casefold().startswith("proposed"):
                self.add(control, "adr-status", "medium", "The decision is still proposed", "Decide it with the owner before the design gate.", path)

    # --- threat model -------------------------------------------------------------------------------

    def _threat_model(self, design: docs.Design, required: Set[str]) -> None:
        control, path = "ARCH-005", THREAT_MODEL
        document = self.document(control, path, "/architect:threat-model")
        if document is None:
            return
        based_on = document.value("Design")
        if not based_on or design.fingerprint not in based_on[1]:
            self.add(control, "threat-model-stale", "high", "The components or data flows changed after the threat model",
                     "Run /architect:threat-model for the changed parts.", path)
        table = self.table(control, document, path, "coverage", ("element", "stride"))
        analysed: Set[str] = set()
        for row in table.rows if table else []:
            element = row.cells["element"]
            if design.elements and element not in design.elements:
                self.add(control, "element-unknown", "medium", f"'{element[:60]}' is not in the architecture", "Use the exact name or flow id.", path, row)
            letters = re.sub(r"[\s,]", "", row.cells["stride"]).upper()
            if letters and set(letters) <= set(STRIDE):
                analysed.add(element)
                left = [letter for letter in design.categories(element) if letter not in letters] if element in design.elements else []
                if left:
                    self.add(control, "stride-incomplete", "medium", f"'{element[:60]}' was not analysed for {', '.join(left)}",
                             "Analyse these categories too, and add the letters.", path, row)
            else:
                self.add(control, "element-not-analysed", "high", f"'{element[:60]}' has no STRIDE categories",
                         "Write the letters of the categories that were analysed.", path, row)
        missing = sorted(design.elements - analysed - {row.cells["element"] for row in table.rows}) if table else []
        if missing:
            self.add(control, "element-not-analysed", "high", f"Not analysed: {', '.join(missing)}", "Analyse them with /architect:threat-model.", path)
        threats = docs.threats_of(docs.read_findings(self.project))
        still_open = [item for item in threats if item["status"] in ("open", "accepted-risk")]
        self._mitigated(document, required, {item["id"] for item in still_open})
        self._open_threats(document, threats, still_open)

    def _mitigated(self, document: Document, required: Set[str], still_open: Set[str]) -> None:
        control, path = "ARCH-005", THREAT_MODEL
        table = document.table("mitigated threats", ("threat", "mitigated by"))
        for row in table.rows if table else []:
            ids = set(docs.ANY_ID.findall(row.cells["mitigated by"]))
            if not ids or ids - required:
                self.add(control, "mitigation-unknown", "high", f"{row.cells['threat'][:40]}: the mitigation is not a quality or security requirement",
                         f"Name an existing NFR or SEC id from {REQUIREMENTS}.", path, row)
            if row.cells["threat"] in still_open:
                self.add(control, "threat-still-open", "high", f"{row.cells['threat'][:40]} is listed as mitigated, but it is open",
                         "Remove the row, or record how the threat is mitigated.", path, row)

    def _open_threats(self, document: Document, threats: List[Dict[str, Any]], still_open: List[Dict[str, Any]]) -> None:
        control, path = "ARCH-005", THREAT_MODEL
        stated = document.value("Open threats")
        number = re.match(r"[0-9]+\b", stated[1]) if stated else None
        if number is None or int(number.group(0)) != len(still_open):
            self.add(control, "open-threats-differ", "high",
                     f"{path} and the findings file do not have the same number of open threats",
                     f"{docs.FINDINGS} is not in Git. Run the check on the machine that has it, or repeat /architect:threat-model.", path)
        if self.profile.public:
            text = " ".join((docs.read_text(self.project, path) or "").split()).casefold()
            named = [item["id"] for item in still_open
                     if item["id"].casefold() in text or " ".join(str(item.get("title", "")).split()).casefold() in text]
            if named:
                self.add(control, "open-threat-published", "high", f"The document names threats that are still open: {', '.join(named)[:120]}",
                         "Remove them before you commit: the repository is public. If they were pushed, treat them as known to attackers.", path)
        unrated = [item["id"] for item in threats
                   if item["status"] != "false-positive" and docs.UNRATED in item.get("references", [])]
        if unrated:
            self.add(control, "threat-unrated", "high", f"The owner has not rated these threats: {', '.join(unrated)[:140]}",
                     "Rate them with /architect:threat-model.", path)


def as_findings(problems: List[Problem], today: str) -> List[Dict[str, Any]]:
    version = docs.plugin_version()
    seen: Dict[tuple, int] = {}
    result = []
    for item in problems:
        key = (item.rule, item.path, item.title, " ".join(item.code.split()))
        seen[key] = seen.get(key, 0) + 1
        location: Dict[str, Any] = {"path": item.path}
        if item.line:
            location["line"] = item.line
        result.append({
            "id": docs.fingerprint(docs.CHECK, item.rule, item.path, item.title, item.code, seen[key]),
            "control": item.control, "severity": item.severity, "confidence": "high", "title": item.title,
            "location": location, "evidence": f"architect-check, rule {item.rule}.", "impact": IMPACT[item.control],
            "remediation": item.fix, "references": REFERENCES[item.control],
            "source": {"type": "tool", "name": docs.CHECK, "rule_id": item.rule, "version": version},
            "status": "open", "first_seen": today,
        })
    return result


def merge(existing: List[Dict[str, Any]], reported: List[Dict[str, Any]], controls: List[str]) -> List[Dict[str, Any]]:
    """Update this tool's own findings of the checked controls; keep everything else as it is."""
    new = {item["id"]: item for item in reported}
    merged = []
    for old in existing:
        if old["source"]["name"] != docs.CHECK:
            merged.append(old)
        elif old["id"] in new:
            item = new.pop(old["id"])
            status = "open" if old["status"] == "fixed" else old["status"]  # the owner's mark stays
            merged.append(dict(item, status=status, first_seen=old.get("first_seen", item["first_seen"])))
        elif old["status"] == "open" and old.get("control") in controls:
            merged.append(dict(old, status="fixed"))
        else:
            merged.append(old)
    return merged + list(new.values())


def current_phase(project: Path) -> str:
    state = docs.read_text(project, ".sdlc/state.yaml") or ""
    found = re.search(r"^current_phase:\s*[\"']?([a-z]+)", state, re.M)
    return "requirements" if not found or found.group(1) in ("inception", "requirements") else "design"


def run(project: Path, phase: Optional[str], record: bool, today: str) -> Dict[str, Any]:
    checker = Checker(project)
    phase = phase or current_phase(project)
    required = checker.requirements()
    if phase == "design":
        checker.design(required)
    controls = []
    for control in PHASE_CONTROLS[phase]:
        number = sum(1 for item in checker.problems if item.control == control)
        status = "not-applicable" if control == "ARCH-004" and checker.profile.level == "baseline" else "fail" if number else "pass"
        controls.append({"id": control, "status": status, "problems": number})
    findings = docs.read_findings(project)
    result: Dict[str, Any] = {
        "tool": docs.CHECK, "version": docs.plugin_version(), "phase": phase, "today": today,
        "verdict": "fail" if checker.problems else "pass", "controls": controls,
        "report_detail": "counts-only" if checker.profile.public else "full",
    }
    if phase == "design":
        threats = [item for item in docs.threats_of(findings) if item["status"] in ("open", "accepted-risk")]
        result["open_threats"] = {severity: sum(1 for item in threats if item["severity"] == severity) for severity in docs.SEVERITIES}
    result["problems_total"] = len(checker.problems)
    result["problems"] = [
        {"control": item.control, "rule": item.rule, "severity": item.severity, "title": item.title, "fix": item.fix, "path": item.path, "line": item.line}
        for item in checker.problems[:MAX_LISTED]]
    if record:
        merged = merge(findings, as_findings(checker.problems, today), PHASE_CONTROLS[phase])
        if merged or findings:
            docs.write_findings(project, merged)
        result["recorded"] = docs.FINDINGS
        if not docs.ignored_by_git(project):
            result["warnings"] = [".gitignore does not list .sdlc/findings/; open findings are vulnerability details, so add that line"]
    return result


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="architect-check", description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--project", type=Path, default=Path("."), help="application repository (default: current folder)")
    parser.add_argument("--phase", choices=sorted(PHASE_CONTROLS), help="default: from .sdlc/state.yaml")
    parser.add_argument("--record", action="store_true", help=f"write the problems to {docs.FINDINGS}")
    parser.add_argument("--today", type=date.fromisoformat, default=None, help="date for first_seen (default: today)")
    args = parser.parse_args(argv)
    try:
        result = run(args.project, args.phase, args.record, (args.today or date.today()).isoformat())
    except (FileProblem, NotLinked, OSError) as problem:
        print(json.dumps({"tool": docs.CHECK, "verdict": "error", "message": str(problem)}, indent=2, ensure_ascii=False))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())

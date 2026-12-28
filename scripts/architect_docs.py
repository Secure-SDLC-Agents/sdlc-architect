"""Shared code of architect-check and architect-threats: files, Markdown tables, profile and findings.

Python 3.9+, standard library only. Everything read here is data. Files are read only when they are
regular files below the project and no part of their path is a symbolic link.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "architect"
CHECK, THREATS = "architect-check", "architect-threats"  # `source.name` of the two kinds of findings
REQUIREMENTS = "docs/sdlc/01-requirements.md"
ARCHITECTURE = "docs/sdlc/02-architecture.md"
THREAT_MODEL = "docs/sdlc/03-threat-model.md"
ADR_FOLDER = "docs/sdlc/adr"
FINDINGS = ".sdlc/findings/architect.json"
SEVERITIES = ("critical", "high", "medium", "low", "info")
MAX_BYTES = 2_000_000
UNRATED = "severity-proposed"  # in `references` of a threat that the owner has not rated yet

ID = re.compile(r"^(FR|NFR|SEC)-[0-9]{3}$")
ANY_ID = re.compile(r"\b(?:NFR|FR|SEC)-[0-9]{3}\b")
PLACEHOLDER = re.compile(r"^(|[-–—?.…]+|n/?a|<.*>|to be (decided|defined|confirmed))$|\b(TBD|TODO|FIXME)\b", re.I)


class FileProblem(Exception):
    """A file cannot be used; the message never quotes its content."""


class NotLinked(Exception):
    """The project has no .sdlc/profile.yaml."""


# --- files ------------------------------------------------------------------------------------


def read_text(project: Path, relative: str) -> Optional[str]:
    """The text of a file below the project, or None when there is no such file."""
    path = project
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise FileProblem(f"{relative}: the path contains a symbolic link")
    if not path.exists():
        return None
    if not path.is_file():
        raise FileProblem(f"{relative} is not a regular file")
    try:
        with path.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError as error:
        raise FileProblem(f"{relative} cannot be read ({error.strerror})") from None
    if len(data) > MAX_BYTES:
        raise FileProblem(f"{relative} is larger than {MAX_BYTES} bytes")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise FileProblem(f"{relative} is not UTF-8 text") from None


class Profile(NamedTuple):
    level: str
    public: bool
    pii: bool


def _setting(text: str, group: str, key: str) -> Optional[str]:
    """`key` of the top-level mapping `group`, in block or flow style; None when it is not there."""
    block = re.search(rf"^{group}:(.*(?:\n(?:[ \t]+.*|[ \t]*(?:#.*)?)$)*)", text, re.M)
    found = re.search(rf"(?:^|[\s{{,]){key}:\s*[\"']?([\w-]+)", block.group(1)) if block else None
    return found.group(1) if found else None


def read_profile(project: Path) -> Profile:
    """The three settings the checks need. `sdlc-validate` checks the whole file."""
    text = read_text(project, ".sdlc/profile.yaml")
    if text is None:
        raise NotLinked(".sdlc/profile.yaml not found; run /sdlc:init")
    level = re.search(r"^assurance_level:\s*[\"']?(baseline|standard|high)\b", text, re.M)
    if not level:
        raise FileProblem(".sdlc/profile.yaml has no valid assurance_level; run sdlc-validate")
    # What cannot be read counts as the stricter case.
    return Profile(level.group(1), _setting(text, "repository", "visibility") not in ("private", "internal"),
                   _setting(text, "data", "pii") != "false")


# --- Markdown ---------------------------------------------------------------------------------


class Row(NamedTuple):
    line: int
    cells: Dict[str, str]  # by lower-case column title
    text: str


class Table(NamedTuple):
    line: int
    columns: List[str]
    rows: List[Row]


class Document:
    """Sections and pipe tables of a Markdown file. Comments and code blocks do not count."""

    def __init__(self, text: str) -> None:
        self.mermaid = False
        self.sections: Dict[str, List[Tuple[int, str]]] = {}
        text = re.sub(r"<!--.*?(?:-->|\Z)", lambda match: "\n" * match.group(0).count("\n"), text, flags=re.S)
        section, fence = "", ""
        for number, line in enumerate(text.split("\n"), 1):
            mark = re.match(r"\s{0,3}(`{3,}|~{3,})\s*(\w*)", line)
            if mark and not fence:
                fence = mark.group(1)
                self.mermaid = self.mermaid or mark.group(2).lower() == "mermaid"
            elif fence:
                if mark and mark.group(1).startswith(fence) and not mark.group(2):
                    fence = ""
            elif re.match(r"#{1,6}\s", line):
                section = line.strip("# \t").casefold()
                self.sections.setdefault(section, [])
            else:
                self.sections.setdefault(section, []).append((number, line))

    def table(self, section: str, columns: Iterable[str]) -> Optional[Table]:
        """The first table of a section that has all these columns."""
        lines = self.sections.get(section.casefold(), [])
        for index in range(len(lines) - 1):
            header = [cell.casefold() for cell in _cells(lines[index][1])]
            if not set(columns) <= set(header) or not re.match(r"^\s*\|?\s*:?-+", lines[index + 1][1]):
                continue
            rows = []
            for number, line in lines[index + 2:]:
                if "|" not in line:
                    break
                cells = _cells(line)
                rows.append(Row(number, dict(zip(header, cells + [""] * (len(header) - len(cells)))), line))
            return Table(lines[index][0], header, rows)
        return None

    def value(self, label: str) -> Optional[Tuple[int, str]]:
        """The rest of the first line `label: value`, with its line number."""
        for lines in self.sections.values():
            for number, line in lines:
                match = re.match(rf"^[\s>*-]*{re.escape(label)}\W*:\W*(.*?)[\s*`]*$", line, re.I)
                if match:
                    return number, match.group(1)
        return None


def _cells(line: str) -> List[str]:
    if "|" not in line:
        return []
    parts = re.split(r"(?<!\\)\|", line.strip())
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return [part.replace("\\|", "|").strip().strip("`*").strip() for part in parts]


def empty(text: str) -> bool:
    return PLACEHOLDER.search(text.strip()) is not None


# --- the design, as far as the threat model depends on it --------------------------------------


COMPONENT_COLUMNS = ("component", "kind", "responsibility", "trust zone")
FLOW_COLUMNS = ("id", "from", "to", "data", "protection")
KINDS = {"external": "SR", "process": "STRIDE", "store": "TRID"}  # with the STRIDE categories to analyse


class Design(NamedTuple):
    components: Dict[str, Row]
    flows: Dict[str, Row]

    @property
    def elements(self) -> Set[str]:
        return set(self.components) | set(self.flows)

    def categories(self, element: str) -> str:
        """The STRIDE letters that must be analysed for an element."""
        if element in self.components:
            return KINDS.get(self.components[element].cells["kind"].casefold(), "")
        ends = [self.components.get(self.flows[element].cells[end]) for end in ("from", "to")]
        zones = {row.cells["trust zone"].casefold() for row in ends if row}
        return "STID" if len(zones) > 1 else "TID"

    @property
    def fingerprint(self) -> str:
        """Changes when a component or a flow changes, and not when only the text around them does."""
        rows = [[row.cells[name] for name in COMPONENT_COLUMNS] for row in self.components.values()]
        rows += [[row.cells[name] for name in FLOW_COLUMNS] for row in self.flows.values()]
        text = json.dumps(sorted([" ".join(cell.split()).casefold() for cell in row] for row in rows))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def read_design(document: Document) -> Design:
    components = document.table("components", COMPONENT_COLUMNS)
    flows = document.table("data flows", FLOW_COLUMNS)
    return Design({row.cells["component"]: row for row in components.rows} if components else {},
                  {row.cells["id"]: row for row in flows.rows} if flows else {})


def requirement_ids(document: Document) -> Set[str]:
    """The ids in the first column of the requirement tables."""
    found = set()
    for section in ("functional requirements", "quality requirements", "security requirements"):
        table = document.table(section, ("id",))
        found.update(row.cells["id"] for row in table.rows if ID.match(row.cells["id"])) if table else None
    return found


# --- findings ---------------------------------------------------------------------------------


def fingerprint(tool: str, rule: str, path: str, title: str, code: str = "", number: int = 1) -> str:
    """A stable id (agent design standard section 7)."""
    code = " ".join(code.split())[:200]
    text = "|".join((tool, rule, path, title, str(number), code))
    return "ARCH-F-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def plugin_version() -> str:
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def read_findings(project: Path) -> List[Dict[str, Any]]:
    text = read_text(project, FINDINGS)
    if text is None:
        return []
    try:
        data = json.loads(text)
        findings = data["findings"]
        if data["schema"] != "sdlc-findings/v1" or not all(
                isinstance(item["id"], str) and item["severity"] in SEVERITIES and isinstance(item["source"]["name"], str)
                and isinstance(item["status"], str) and isinstance(item["location"], dict) for item in findings):
            raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError):
        raise FileProblem(f"{FINDINGS} is not a valid findings file; run sdlc-validate, then fix or move it") from None
    return findings


def threats_of(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [item for item in findings if item["source"]["name"] == THREATS]


def write_findings(project: Path, findings: List[Dict[str, Any]]) -> None:
    """Replace the findings file in one step, so a crash never leaves half a file."""
    document = {
        "schema": "sdlc-findings/v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "producer": {"name": PLUGIN, "version": plugin_version()},
        "findings": findings,
    }
    read_text(project, FINDINGS)  # refuses a link anywhere on the path
    folder = (project / FINDINGS).parent
    folder.mkdir(exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=folder, prefix=".architect.", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
        os.replace(temporary, project / FINDINGS)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise


def ignored_by_git(project: Path) -> bool:
    lines = [line.strip().rstrip("/") for line in (read_text(project, ".gitignore") or "").splitlines()]
    return any(line.lstrip("/") in (".sdlc/findings", ".sdlc/findings/*") for line in lines)

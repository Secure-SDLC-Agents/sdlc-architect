"""A copy of the good example app, and helpers to run the scripts on it."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import architect_check  # noqa: E402
import architect_docs as docs  # noqa: E402
import architect_threats  # noqa: E402

GOOD_APP = Path(__file__).resolve().parent / "fixtures" / "good-app"
TODAY = "2026-12-05"


def copy_app(target):
    shutil.copytree(GOOD_APP, target, dirs_exist_ok=True)
    (target / "gitignore").rename(target / ".gitignore")
    refresh(target)


def refresh(project):
    """Put the current design fingerprint into the threat model, as /architect:threat-model does."""
    design = docs.read_design(docs.Document((project / docs.ARCHITECTURE).read_text(encoding="utf-8")))
    path = project / docs.THREAT_MODEL
    lines = [f"- Design: `{design.fingerprint}`" if line.startswith("- Design:") else line for line in path.read_text(encoding="utf-8").split("\n")]
    path.write_text("\n".join(lines), encoding="utf-8")


class AppTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = Path(folder.name).resolve()
        copy_app(self.app)

    def edit(self, path, old, new, count=1):
        file = self.app / path
        text = file.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), count, f"{old!r} in {path}")
        file.write_text(text.replace(old, new), encoding="utf-8")

    def run_main(self, module, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = module.main(["--project", str(self.app), "--today", TODAY, *args])
        return code, json.loads(output.getvalue())

    def check(self, phase="design", *args):
        return self.run_main(architect_check, "--phase", phase, *args)

    def rules(self, phase="design"):
        """The rules that fail, each with its control."""
        code, result = self.check(phase)
        self.assertEqual(code, 1 if result["problems"] else 0)
        return sorted({(item["control"], item["rule"]) for item in result["problems"]})

    def threats(self, *items, code=0):
        got, result = self.run_main(architect_threats, "--request", json.dumps({"threats": list(items)}))
        self.assertEqual(got, code, result)
        return result

    def stored(self):
        path = self.app / docs.FINDINGS
        return json.loads(path.read_text(encoding="utf-8"))["findings"] if path.exists() else []


def threat(**changes):
    item = {"stride": "I", "element": "DF-001", "title": "Tasks are read on the way", "scenario": "A network on the path reads the traffic.",
            "severity": "high", "rated_by_owner": True, "status": "open"}
    item.update(changes)
    return {key: value for key, value in item.items() if value is not None}

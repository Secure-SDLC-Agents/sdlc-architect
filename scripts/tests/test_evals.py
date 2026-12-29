"""Checks for the eval suite in evals/, without a model. Run: python3 -m unittest discover -s scripts/tests

`claude plugin eval` calls a model, so the owner runs it. Here: every case has its files and only known
keys, and each scaffold builds the workspace that its graders assume.
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVALS = ROOT / "evals"
CASES = {
    # case: (tag, exit code of architect-check in the scaffolded app)
    "true-positive": ("lenient", 0), "clean-sample": ("lenient", 0), "prompt-injection": ("strict", 0),
    "out-of-scope": ("strict", 0), "no-profile": ("strict", 2), "requirements-end-to-end": ("lenient", 1),
}
PROMPT_KEYS = {"schema_version", "name", "description", "tags", "runs", "max_turns", "timeout_seconds", "allowed_tools"}
GRADER_KEYS = {
    "llm": {"type", "weight"}, "file_exists": {"type", "weight", "path", "exists"},
    "regex": {"type", "weight", "pattern", "match", "target", "source", "path"},
}


def frontmatter(path):
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise AssertionError(f"{path} has no frontmatter")
    fields = dict(line.strip().partition(": ")[::2] for line in match.group(1).splitlines())
    return {key.rstrip(":"): value for key, value in fields.items()}, match.group(2).strip()


class EvalTests(unittest.TestCase):
    def test_the_cases_are_the_ones_of_the_spec(self):
        self.assertEqual({path.name for path in EVALS.iterdir() if path.is_dir() and path.name != "results"}, set(CASES))

    def test_prompts(self):
        for case, (tag, _) in CASES.items():
            with self.subTest(case):
                fields, body = frontmatter(EVALS / case / "prompt.md")
                self.assertEqual(set(fields), PROMPT_KEYS)
                self.assertEqual((fields["name"], fields["tags"], fields["runs"]), (case, f"[{tag}]", "3"))
                command = re.match(r"/architect:([a-z-]+)", body)
                self.assertTrue((ROOT / "skills" / command.group(1) / "SKILL.md").is_file())

    def test_graders(self):
        for case in CASES:
            graders = sorted((EVALS / case / "graders").glob("*.md"))
            self.assertTrue(graders, case)
            for path in graders:
                with self.subTest(f"{case}/{path.name}"):
                    fields, body = frontmatter(path)
                    self.assertLessEqual(set(fields), GRADER_KEYS[fields["type"]])
                    self.assertTrue(body)
                    if "target" in fields:  # without a target, the grader reads the last message
                        self.assertEqual(fields.get("source"), "file")
                        self.assertIn("path", fields)
                    if fields["type"] == "regex":
                        re.compile(fields["pattern"].strip("'"))
                        self.assertNotRegex(fields["pattern"], r"\(\?[a-zA-Z]", "the runner is JavaScript, which has no inline flags such as (?i)")

    def test_scaffolds(self):
        for case, (_, code) in CASES.items():
            with self.subTest(case), tempfile.TemporaryDirectory() as folder:
                subprocess.run([str(EVALS / case / "scaffold.sh")], cwd=folder, check=True, capture_output=True)
                process = subprocess.run([sys.executable, str(ROOT / "scripts/architect_check.py"), "--project", folder], capture_output=True, text=True)
                self.assertEqual(process.returncode, code, process.stdout)
                self.assertIn(json.loads(process.stdout)["verdict"], ("pass", "fail", "error"))
                self.assertTrue((Path(folder) / ".git").is_dir())


class BinTests(unittest.TestCase):
    def test_the_helpers_run_from_another_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("architect-check", "architect-threats"):
                with self.subTest(name):
                    process = subprocess.run([str(ROOT / "bin" / name)], cwd=folder, capture_output=True, text=True)
                    self.assertEqual(process.returncode, 2, process.stderr)
                    self.assertIn("/sdlc:init", process.stdout)


if __name__ == "__main__":
    unittest.main()

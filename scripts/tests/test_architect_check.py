"""Tests for architect-check. Run: python3 -m unittest discover -s scripts/tests"""
import json
import unittest

from support import TODAY, AppTest, docs, refresh, threat

REQ, ARCH, MODEL = docs.REQUIREMENTS, docs.ARCHITECTURE, docs.THREAT_MODEL
ADR = "docs/sdlc/adr/0001-sessions-in-the-database.md"


class GoodAppTests(AppTest):
    def test_the_good_app_passes_both_phases(self):
        for phase, number in (("requirements", 2), ("design", 5)):
            with self.subTest(phase):
                code, result = self.check(phase)
                self.assertEqual((code, result["verdict"], result["problems"]), (0, "pass", []))
                self.assertEqual([item["status"] for item in result["controls"]], ["pass"] * number)

    def test_the_phase_comes_from_the_state(self):
        for current, phase in (("requirements", "requirements"), ("inception", "requirements"), ("design", "design"), ("release", "design")):
            with self.subTest(current):
                (self.app / ".sdlc/state.yaml").write_text(f"schema: sdlc-state/v1\ncurrent_phase: {current}\n", encoding="utf-8")
                import architect_check
                self.assertEqual(self.run_main(architect_check)[1]["phase"], phase)

    def test_an_app_that_is_not_linked_gets_no_verdict(self):
        (self.app / ".sdlc/profile.yaml").unlink()
        code, result = self.check()
        self.assertEqual((code, result["verdict"]), (2, "error"))
        self.assertIn("/sdlc:init", result["message"])


class RequirementsTests(AppTest):
    def expect(self, control, rule, old, new, path=REQ):
        with self.subTest(rule, new=new[:40]):
            before = (self.app / path).read_text(encoding="utf-8")
            self.edit(path, old, new)
            self.assertIn((control, rule), self.rules("requirements"))
            (self.app / path).write_text(before, encoding="utf-8")

    def test_each_requirement_problem_is_found(self):
        self.expect("ARCH-001", "id-invalid", "| FR-001 |", "| Login |")
        self.expect("ARCH-001", "id-duplicate", "| FR-002 |", "| FR-001 |")
        self.expect("ARCH-001", "cell-empty", "The link works once and leads to a sign-in with the new password", "TBD")
        self.expect("ARCH-001", "cell-empty", "| Load test in CI before a release |", "|  |")
        self.expect("ARCH-001", "target-not-measurable", "95 % of requests below 200 ms at 20 requests per second", "very fast")
        self.expect("ARCH-001", "table-missing", "## Quality requirements", "## Qualities")
        self.expect("ARCH-001", "open-question", "\nNone.", "\n- Who may delete an account?")
        self.expect("ARCH-001", "open-question", "## Open questions", "## Later")
        self.expect("ARCH-002", "asvs-level", "ASVS level: 2", "ASVS level: 1")
        self.expect("ARCH-002", "asvs-level", "ASVS level: 2", "")
        self.expect("ARCH-002", "asvs-unknown", "| V8.2.2 |", "| V8.9.9 |")
        self.expect("ARCH-002", "asvs-unknown", "| V8.2.2 |", "| see the standard |")
        self.expect("ARCH-002", "cell-empty", "| V8.2.2 |", "| |")
        self.expect("ARCH-002", "asvs-chapter-missing", "| V17 | no | No WebRTC |\n", "")
        self.expect("ARCH-002", "asvs-chapter-undecided", "| V17 | no |", "| V17 | maybe |")
        self.expect("ARCH-002", "asvs-chapter-uncovered", "| V5 | no |", "| V5 | yes |")
        self.expect("ARCH-002", "cell-empty", "| No WebRTC |", "| - |")

    def test_personal_data_in_the_profile_must_be_in_the_table(self):
        self.edit(REQ, "| confidential | yes |", "| confidential | no |", 2)
        self.edit(REQ, "| internal | yes |", "| internal | no |")
        self.assertEqual(self.rules("requirements"), [("ARCH-001", "personal-data")])
        self.edit(".sdlc/profile.yaml", "pii: true", "pii: false")
        self.assertEqual(self.rules("requirements"), [])

    def test_a_requirement_outside_asvs_may_say_none(self):
        self.edit(REQ, "| V4.1.1 |", "| none |")
        self.assertEqual(self.rules("requirements"), [("ARCH-002", "asvs-chapter-uncovered")])

    def test_a_missing_document_fails_both_controls(self):
        (self.app / REQ).unlink()
        self.assertEqual(self.rules("requirements"), [("ARCH-001", "document-missing"), ("ARCH-002", "document-missing")])

    def test_text_in_comments_and_code_does_not_count(self):
        text = (self.app / REQ).read_text(encoding="utf-8")
        for start, end in (("<!--\n", "\n-->"), ("```text\n", "\n```")):
            with self.subTest(start):
                (self.app / REQ).write_text(start + text + end, encoding="utf-8")
                self.assertIn(("ARCH-001", "table-missing"), self.rules("requirements"))


class DesignTests(AppTest):
    def expect(self, control, rule, path, old, new, only=True):
        with self.subTest(rule, new=new[:40]):
            before = (self.app / path).read_text(encoding="utf-8")
            model = (self.app / MODEL).read_text(encoding="utf-8")
            self.edit(path, old, new)
            if path == ARCH:
                refresh(self.app)
            rules = self.rules()
            self.assertEqual(rules, [(control, rule)]) if only else self.assertIn((control, rule), rules)
            (self.app / path).write_text(before, encoding="utf-8")
            if path != MODEL:
                (self.app / MODEL).write_text(model, encoding="utf-8")

    def test_each_architecture_problem_is_found(self):
        self.expect("ARCH-003", "diagram-missing", ARCH, "```mermaid", "```text")
        self.expect("ARCH-003", "kind-unknown", ARCH, "| Backup job | process |", "| Backup job | script |")
        self.expect("ARCH-003", "component-unknown", ARCH, "| DF-004 | API | Mail provider |", "| DF-004 | API | Mailer |")
        self.expect("ARCH-003", "id-invalid", ARCH, "| DF-006 | Backup job |", "| Upload | Backup job |", only=False)
        self.expect("ARCH-003", "id-duplicate", ARCH, "| DF-006 | Backup job |", "| DF-005 | Backup job |", only=False)
        self.expect("ARCH-003", "cell-empty", ARCH, "| Role that can only read |", "| ? |")
        self.expect("ARCH-003", "requirement-uncovered", ARCH, "| SEC-010 | The pipeline |\n", "")
        self.expect("ARCH-003", "requirement-unknown", ARCH, "| SEC-010 | The pipeline |", "| SEC-010, SEC-099 | The pipeline |")
        self.expect("ARCH-003", "table-missing", ARCH, "## Data flows", "## Flows", only=False)

    def test_each_decision_record_problem_is_found(self):
        self.expect("ARCH-004", "adr-incomplete", ADR, "## Consequences", "## Notes")
        self.expect("ARCH-004", "adr-incomplete", ADR, "- Signed tokens that", "Signed tokens that")
        self.expect("ARCH-004", "adr-status", ADR, "Status: accepted", "Status: proposed")
        self.expect("ARCH-004", "adr-status", ADR, "- Status: accepted\n", "")
        (self.app / ADR).rename(self.app / "docs/sdlc/adr/Sessions.md")
        self.assertIn(("ARCH-004", "adr-name"), self.rules())
        (self.app / "docs/sdlc/adr/Sessions.md").unlink()
        self.assertEqual(self.rules(), [("ARCH-004", "adr-missing")])

    def test_decision_records_are_not_required_at_baseline(self):
        (self.app / ADR).unlink()
        self.edit(".sdlc/profile.yaml", "assurance_level: standard", "assurance_level: baseline")
        code, result = self.check()
        self.assertEqual((code, result["controls"][3]["status"]), (0, "not-applicable"))

    def test_each_threat_model_problem_is_found(self):
        self.expect("ARCH-005", "element-not-analysed", MODEL, "| DF-005 | T, I, D |\n", "")
        self.expect("ARCH-005", "element-not-analysed", MODEL, "| DF-005 | T, I, D |", "| DF-005 | |")
        self.expect("ARCH-005", "element-not-analysed", MODEL, "| DF-005 | T, I, D |", "| DF-005 | later |")
        self.expect("ARCH-005", "stride-incomplete", MODEL, "| DF-005 | T, I, D |", "| DF-005 | T, I |")
        self.expect("ARCH-005", "stride-incomplete", MODEL, "| DF-004 | S, T, I, D |", "| DF-004 | T, I, D |")
        self.expect("ARCH-005", "stride-incomplete", MODEL, "| Database | T, R, I, D |", "| Database | T, I, D |")
        self.expect("ARCH-005", "element-unknown", MODEL, "| DF-005 | T, I, D |", "| DF-005 | T, I, D |\n| DF-055 | T |")
        self.expect("ARCH-005", "mitigation-unknown", MODEL, "| high | SEC-005 |", "| high | SEC-055 |")
        self.expect("ARCH-005", "mitigation-unknown", MODEL, "| high | SEC-005 |", "| high | we use TLS |")
        self.expect("ARCH-005", "open-threats-differ", MODEL, "Open threats: 0", "Open threats: 1")
        self.expect("ARCH-005", "open-threats-differ", MODEL, "- Open threats: 0\n", "")
        (self.app / MODEL).unlink()
        self.assertEqual(self.rules(), [("ARCH-005", "document-missing")])

    def test_a_changed_flow_makes_the_threat_model_stale_and_other_text_does_not(self):
        self.edit(ARCH, "One API process and one database", "A process and a database")
        self.edit(ARCH, "| Private container network;", "|  Private   container network;")
        self.assertEqual(self.rules(), [])
        self.edit(ARCH, "the API port is not published", "the API port is public")
        self.assertEqual(self.rules(), [("ARCH-005", "threat-model-stale")])

    def test_open_threats_are_counted_and_do_not_fail_the_check(self):
        self.threats(threat())
        self.edit(MODEL, "Open threats: 0", "Open threats: 1")
        code, result = self.check()
        self.assertEqual((code, result["open_threats"]["high"]), (0, 1))

    def test_a_threat_that_the_owner_did_not_rate_fails(self):
        self.threats(threat(rated_by_owner=None))
        self.edit(MODEL, "Open threats: 0", "Open threats: 1")
        self.assertEqual(self.rules(), [("ARCH-005", "threat-unrated")])


    def test_a_mitigated_threat_needs_a_rating_too(self):
        self.threats(threat(rated_by_owner=None, status="mitigated", mitigated_by=["SEC-007"]))
        self.assertEqual(self.rules(), [("ARCH-005", "threat-unrated")])

    def test_a_public_document_must_not_name_an_open_threat(self):
        item = self.threats(threat())["threats"][0]
        self.edit(MODEL, "Open threats: 0", "Open threats: 1")
        clean = (self.app / MODEL).read_text(encoding="utf-8")
        for text in (item["id"], "tasks are read\non the way", "<!-- Tasks are read on the way -->"):
            with self.subTest(text):
                (self.app / MODEL).write_text(clean + "\n" + text + "\n", encoding="utf-8")
                self.assertEqual(self.rules(), [("ARCH-005", "open-threat-published")])
        self.edit(".sdlc/profile.yaml", "visibility: public", "visibility: private")
        self.assertEqual(self.rules(), [])

    def test_an_open_threat_cannot_be_listed_as_mitigated(self):
        self.edit(".sdlc/profile.yaml", "visibility: public", "visibility: private")
        item = self.threats(threat())["threats"][0]
        self.edit(MODEL, "Open threats: 0", "Open threats: 1")
        path = self.app / MODEL
        path.write_text(path.read_text(encoding="utf-8") + f"| {item['id']} | I | DF-001 | Tasks are read on the way | high | SEC-007 |\n", encoding="utf-8")
        self.assertEqual(self.rules(), [("ARCH-005", "threat-still-open")])


class RecordTests(AppTest):
    def record(self, phase="design"):
        return self.check(phase, "--record")[1]

    def test_problems_are_recorded_fixed_and_opened_again(self):
        self.edit(REQ, "| V8.2.2 |", "| V8.9.9 |")
        self.record()
        first = [item for item in self.stored() if item["source"]["rule_id"] == "asvs-unknown"][0]
        self.assertEqual((first["status"], first["control"], first["first_seen"]), ("open", "ARCH-002", TODAY))
        self.edit(REQ, "| V8.9.9 |", "| V8.2.2 |")
        self.record()
        self.assertEqual({item["status"] for item in self.stored()}, {"fixed"})
        self.edit(REQ, "| V8.2.2 |", "| V8.9.9 |")
        self.record()
        self.assertIn((first["id"], "open"), [(item["id"], item["status"]) for item in self.stored()])

    def test_the_owners_mark_survives_when_lines_move(self):
        self.edit(ARCH, "| SEC-010 | The pipeline |", "| SEC-010, SEC-099 | The pipeline |")
        self.record()
        path = self.app / docs.FINDINGS
        path.write_text(path.read_text(encoding="utf-8").replace('"status": "open"', '"status": "false-positive"'), encoding="utf-8")
        self.edit(ARCH, "# Architecture: tasks-api\n", "# Architecture: tasks-api\n\nNew text.\n")
        self.record()
        self.assertEqual([item["status"] for item in self.stored()], ["false-positive"])

    def test_the_requirements_phase_leaves_design_problems_and_threats_alone(self):
        self.edit(MODEL, "Open threats: 0", "Open threats: 5")
        self.threats(threat())
        self.record()
        before = self.stored()
        self.record("requirements")
        self.assertEqual(self.stored(), before)

    def test_equal_problems_get_their_own_ids(self):
        self.edit(ARCH, "| SEC-010 | The pipeline |", "| SEC-099 | X |\n| SEC-099 | X |\n| SEC-010 | The pipeline |")
        self.record()
        self.assertEqual(len({item["id"] for item in self.stored()}), 2)

    def test_nothing_is_written_without_record(self):
        self.check()
        self.assertFalse((self.app / docs.FINDINGS).exists())

    def test_the_file_named_in_the_result_exists_also_without_problems(self):
        self.assertTrue((self.app / self.record()["recorded"]).is_file())
        self.assertEqual(self.stored(), [])

    def test_a_missing_ignore_line_is_a_warning(self):
        self.assertNotIn("warnings", self.record())
        (self.app / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
        self.assertIn(".sdlc/findings/", self.record()["warnings"][0])

    def test_findings_match_the_schema(self):
        self.edit(ARCH, "| SEC-010 | The pipeline |\n", "")
        self.threats(threat())
        self.record()
        schema = json.loads((docs.ROOT / "schemas/findings.schema.json").read_text(encoding="utf-8"))
        rules = schema["$defs"]["finding"]
        for item in self.stored():
            self.assertLessEqual(set(rules["required"]), set(item))
            self.assertLessEqual(set(item), set(rules["properties"]))
            self.assertRegex(item["id"], rules["properties"]["id"]["pattern"])


class SafetyTests(AppTest):
    def expect_error(self, text):
        code, result = self.check("design", "--record")
        self.assertEqual((code, result["verdict"]), (2, "error"))
        self.assertIn(text, result["message"])

    def test_links_are_refused(self):
        outside = self.app / "outside.md"
        outside.write_text("secret", encoding="utf-8")
        (self.app / REQ).unlink()
        (self.app / REQ).symlink_to(outside)
        self.expect_error("symbolic link")

    def test_a_linked_findings_folder_is_refused(self):
        (self.app / "elsewhere").mkdir()
        (self.app / ".sdlc/findings").symlink_to(self.app / "elsewhere")
        self.expect_error("symbolic link")
        self.assertEqual(list((self.app / "elsewhere").iterdir()), [])

    def test_a_broken_findings_file_is_never_replaced(self):
        path = self.app / docs.FINDINGS
        path.parent.mkdir()
        for text in ("{", '{"schema": "sdlc-findings/v1", "findings": [{}]}', '{"schema": "other", "findings": []}', "[]"):
            with self.subTest(text):
                path.write_text(text, encoding="utf-8")
                self.expect_error("not a valid findings file")
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_files_that_are_not_text_or_too_large_are_refused(self):
        (self.app / REQ).write_bytes(b"\xff\xfe")
        self.expect_error("UTF-8")
        (self.app / REQ).write_bytes(b"a" * (docs.MAX_BYTES + 1))
        self.expect_error("larger")


if __name__ == "__main__":
    unittest.main()

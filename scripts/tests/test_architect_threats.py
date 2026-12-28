"""Tests for architect-threats. Run: python3 -m unittest discover -s scripts/tests"""
import json
import unittest

from support import TODAY, AppTest, architect_threats, docs, threat


class ThreatTests(AppTest):
    def refused(self, text, *items):
        before = self.stored()
        self.assertIn(text, self.threats(*items, code=1)["error"])
        self.assertEqual(self.stored(), before)

    def test_an_open_threat_becomes_a_finding(self):
        result = self.threats(threat(fix="Use TLS."))
        item = self.stored()[0]
        self.assertEqual(item, {
            "id": item["id"], "control": "ARCH-005", "severity": "high", "confidence": "medium", "title": "Tasks are read on the way",
            "location": {"path": docs.ARCHITECTURE, "resource": "DF-001"}, "evidence": "A network on the path reads the traffic.",
            "references": ["SSDF:PW.1"], "remediation": "Use TLS.", "status": "open", "first_seen": TODAY,
            "source": {"type": "agent", "name": "architect-threats", "rule_id": "stride-information-disclosure", "version": docs.plugin_version()},
        })
        self.assertRegex(item["id"], r"^ARCH-F-[0-9a-f]{12}$")
        self.assertEqual((result["document"]["open_threats"], result["document"]["mitigated_rows"]), (1, []))
        self.assertEqual(result["open_by_severity"]["high"], 1)

    def test_the_report_does_not_repeat_the_scenario(self):
        self.assertNotIn("network on the path", json.dumps(self.threats(threat())))

    def test_a_mitigated_threat_names_requirements_and_gets_a_row(self):
        result = self.threats(threat(status="mitigated", mitigated_by=["SEC-007", "NFR-001"]))
        item = self.stored()[0]
        self.assertEqual((item["status"], item["references"]), ("fixed", ["SSDF:PW.1", "NFR-001", "SEC-007"]))
        self.assertEqual(result["document"]["mitigated_rows"],
                         [f"| {item['id']} | I | DF-001 | Tasks are read on the way | high | NFR-001, SEC-007 |"])
        self.assertEqual(result["document"]["open_threats"], 0)

    def test_a_recorded_threat_changes_by_id(self):
        first = self.threats(threat(rated_by_owner=None))["threats"][0]
        self.assertFalse(first["rated_by_owner"])
        self.assertTrue(self.threats({"id": first["id"], "rated_by_owner": True})["threats"][0]["rated_by_owner"])
        self.assertFalse(self.threats({"id": first["id"], "severity": "low"})["threats"][0]["rated_by_owner"])
        self.threats({"id": first["id"], "status": "mitigated", "mitigated_by": ["SEC-007"], "rated_by_owner": True})
        self.assertEqual(self.stored()[0]["references"], ["SSDF:PW.1", "SEC-007"])
        self.threats({"id": first["id"], "status": "open"})
        self.assertEqual((self.stored()[0]["status"], self.stored()[0]["references"]), ("open", ["SSDF:PW.1"]))
        self.threats({"id": first["id"], "status": "not-a-threat", "reason": "The flow was removed."})
        self.assertEqual((self.stored()[0]["status"], self.stored()[0]["evidence"]), ("false-positive", "The flow was removed."))
        self.assertEqual(len(self.stored()), 1)

    def test_wrong_requests_change_nothing(self):
        known = self.threats(threat())["threats"][0]["id"]
        self.refused("already recorded", threat())
        self.refused("twice", threat(title="New"), threat(title="New"))
        self.refused("threat 2: stride", threat(title="Good"), threat(title="Bad", stride="X"))
        self.refused("element", threat(title="New", element="Cache"))
        self.refused("severity", threat(title="New", severity="huge"))
        self.refused("missing fields: severity", threat(title="New", severity=None))
        self.refused("status must", threat(title="New", status="fixed"))
        self.refused("mitigated_by must", threat(title="New", status="mitigated"))
        self.refused("SEC-099", threat(title="New", status="mitigated", mitigated_by=["SEC-099"]))
        self.refused("FR-001", threat(title="New", status="mitigated", mitigated_by=["FR-001"]))
        self.refused("belongs to the status mitigated", threat(title="New", mitigated_by=["SEC-001"]))
        self.refused("reason", threat(title="New", status="not-a-threat"))
        self.refused("reason", threat(title="New", reason="Because"))
        self.refused("unknown fields: owner", threat(title="New", owner="me"))
        self.refused("without '|'", threat(title="a | b"))
        self.refused("1 to 200", threat(title="x" * 201))
        self.refused("rated_by_owner", threat(title="New", rated_by_owner="yes"))
        self.refused("not a recorded threat", {"id": "ARCH-F-000000000000", "severity": "low"})
        self.refused("title cannot change", {"id": known, "title": "Other"})
        self.refused("is not an object", "text")

    def test_secret_like_text_is_refused(self):
        key = "AK" + "IA" + "Q3EGRIPJ7XWN5KZ2"
        self.refused("looks like it contains a secret", threat(scenario=f"The key {key} is in the log."))
        self.assertNotIn(key, json.dumps(self.threats(threat(scenario=f"The key {key} is in the log."), code=1)))

    def test_text_that_cannot_be_stored_is_refused(self):
        self.refused("not text", threat(title="broken \ud800"))
        self.refused("not text", threat(scenario="bell \x07"))
        self.threats(threat(scenario="Two\nlines, and Urdu: خطرہ"))

    def test_requests_that_are_not_a_threat_list_are_refused(self):
        for request in ("", "{", "[]", '{"threats": []}', '{"threats": {}}', '{"threats": [], "x": 1}'):
            with self.subTest(request):
                self.assertEqual(self.run_main(architect_threats, "--request", request)[0], 1)

    def test_listing_writes_nothing(self):
        code, result = self.run_main(architect_threats)
        self.assertEqual((code, result["threats"]), (0, []))
        self.assertIn("DF-001", result["elements"])
        self.assertFalse((self.app / docs.FINDINGS).exists())

    def test_without_a_design_or_a_profile_nothing_is_recorded(self):
        self.edit(docs.ARCHITECTURE, "## Data flows", "## Flows")
        self.assertIn("architect-check", self.threats(threat(), code=2)["error"])
        (self.app / docs.ARCHITECTURE).unlink()
        self.assertIn("/architect:design", self.threats(threat(), code=2)["error"])
        (self.app / ".sdlc/profile.yaml").unlink()
        self.assertIn("/sdlc:init", self.threats(threat(), code=2)["error"])


class ProfileTests(AppTest):
    def test_block_and_flow_style_and_unknown_values(self):
        cases = {
            "assurance_level: high\nrepository:\n  # comment\n  visibility: private # x\ndata:\n  pii: false\n": ("high", False, False),
            "assurance_level: 'baseline'\nrepository: {visibility: internal}\ndata: {classification: public, pii: true}\n": ("baseline", False, True),
            "assurance_level: standard\nother:\n  visibility: private\n": ("standard", True, True),
            "assurance_level: standard\nrepository:\n  default_branch: main\nx:\n  visibility: private\n": ("standard", True, True),
        }
        for text, expected in cases.items():
            with self.subTest(text):
                (self.app / ".sdlc/profile.yaml").write_text(text, encoding="utf-8")
                self.assertEqual(tuple(docs.read_profile(self.app)), expected)

    def test_a_missing_level_is_an_error(self):
        (self.app / ".sdlc/profile.yaml").write_text("app:\n  assurance_level: high\n", encoding="utf-8")
        with self.assertRaises(docs.FileProblem):
            docs.read_profile(self.app)


if __name__ == "__main__":
    unittest.main()

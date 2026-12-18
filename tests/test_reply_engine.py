import json
import unittest
from pathlib import Path

from reply_engine import extract_ticket, process_inbox


ROOT = Path(__file__).parents[1]


class ReplyEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        payload = json.loads((ROOT / "data" / "client-inbox.json").read_text(encoding="utf-8"))
        cls.results = {item["id"]: item for item in process_inbox(payload)}

    def test_malformed_ticket_does_not_prefix_match(self):
        self.assertIsNone(extract_ticket("SR-4011 status please"))
        self.assertEqual(self.results["m14"]["decision"], "needs_review")

    def test_sensitive_identifier_is_masked_and_never_auto_sent(self):
        result = self.results["m08"]
        self.assertEqual(result["decision"], "needs_review")
        self.assertIn("government_id", result["risk_flags"])
        self.assertNotIn("4521 8890 1234", result["body"])

    def test_safety_incident_is_urgent_and_never_auto_sent(self):
        result = self.results["m11"]
        self.assertEqual((result["priority"], result["decision"]), ("urgent", "needs_review"))
        self.assertIn("do not use", result["draft"].lower())

    def test_all_24_messages_receive_a_draft_and_decision(self):
        self.assertEqual(len(self.results), 24)
        self.assertTrue(all(item["draft"] and item["decision"] for item in self.results.values()))


if __name__ == "__main__":
    unittest.main()


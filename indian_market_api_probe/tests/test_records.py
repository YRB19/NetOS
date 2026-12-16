import json
import unittest
from pathlib import Path

import qualification as q

RECORDS = Path(__file__).resolve().parents[2] / "docs" / "provider-qualification" / "records"
VOCAB = {v for k, v in vars(q).items() if k.isupper() and isinstance(v, str)}
DIMS = (
    "authentication",
    "instrument_resolution",
    "rest_data",
    "websocket_authorization",
    "websocket_connection",
    "websocket_payload",
    "active_session_quality",
    "use_rights",
    "overall",
)


class ProviderRecords(unittest.TestCase):
    def setUp(self):
        if not RECORDS.exists():
            self.skipTest("records directory not present")

    def test_states_use_documented_vocabulary(self):
        for f in RECORDS.glob("*.json"):
            rec = json.loads(f.read_text())
            for dim in DIMS:
                if dim in rec:
                    self.assertIn(rec[dim], VOCAB, f"{f.name}:{dim}={rec[dim]}")

    def test_overall_follows_aggregation_rule(self):
        for f in RECORDS.glob("*.json"):
            rec = json.loads(f.read_text())
            dims = {d: rec.get(d, q.NOT_TESTED) for d in DIMS[:-1]}
            self.assertEqual(q.overall_status(dims), rec["overall"], f.name)

    def test_no_provider_is_qualified_without_rights_and_active_review(self):
        for f in RECORDS.glob("*.json"):
            self.assertNotEqual(
                json.loads(f.read_text())["overall"], q.QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH
            )

    def test_no_secret_like_strings(self):
        for f in RECORDS.glob("*.json"):
            self.assertNotRegex(f.read_text(), r"(?i)wss?://|code=|bearer ")


if __name__ == "__main__":
    unittest.main()

import unittest

import qualification as q
from provider_probe import decode_upstox_frame
from test_upstox_decoder import bfield, vfield


class MarketInfoDecoding(unittest.TestCase):
    def _info_frame(self, status_code):
        entry = bfield(1, b"NSE_EQ") + vfield(2, status_code)
        return vfield(1, 2) + bfield(4, bfield(1, entry))

    def test_closing_end_market_info_decodes_and_classifies_after_hours(self):
        dec = decode_upstox_frame(self._info_frame(5))
        self.assertEqual(dec["marketInfo"]["segmentStatus"]["NSE_EQ"], "CLOSING_END")
        self.assertEqual(
            q.derive_session_state(dec["marketInfo"]["segmentStatus"]), "AFTER_HOURS_OR_CLOSED"
        )

    def test_normal_open_classifies_active(self):
        dec = decode_upstox_frame(self._info_frame(2))
        self.assertEqual(q.derive_session_state(dec["marketInfo"]["segmentStatus"]), "ACTIVE")

    def test_unknown_field_preserved(self):
        frame = self._info_frame(5) + vfield(99, 1000)
        dec = decode_upstox_frame(frame)
        self.assertEqual(dec["_unknown_fields"][0]["field_number"], 99)


if __name__ == "__main__":
    unittest.main()

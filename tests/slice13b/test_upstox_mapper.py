import unittest
from datetime import UTC, datetime, timedelta

from data.live.feed_contract import FeedFrame
from data.live.quote import candle_to_live_observation, quote_problems
from data.live.upstox_v3 import (
    InstrumentRef,
    UpstoxV3Mapper,
    build_subscribe_message,
    count_unknown,
    decode_frame,
)
from markets.lane import DataProvenance, SessionPhase
from tests.slice13b import pb

KEY = "NSE_EQ|INE002A01018"
RECV = datetime(2026, 11, 16, 5, 0, 5, tzinfo=UTC)
LTT_MS = int(datetime(2026, 11, 16, 5, 0, 0, tzinfo=UTC).timestamp() * 1000)
NOW = lambda: RECV + timedelta(milliseconds=3)  # noqa: E731


def mapper(prov=DataProvenance.LIVE, **kw):
    return UpstoxV3Mapper({KEY: InstrumentRef("RELIANCE")}, prov, clock=NOW, **kw)


def frame(payload, seq=1, recv=RECV):
    return FeedFrame(recv, payload, "run1", seq)


FULL = pb.response(
    {
        KEY: pb.feed(
            1234.5,
            LTT_MS,
            depth=[(10, 1234.0, 12, 1234.5), (0, 0.0, 0, 0.0)],
            candles=[
                ("1d", 1200.0, 1240.0, 1195.0, 1234.5, 900000, LTT_MS),
                ("I1", 1233.0, 1235.0, 1232.0, 1234.5, 1500, LTT_MS - 60000),
            ],
        )
    }
)


class Decoder(unittest.TestCase):
    def test_decode_exact_values(self):
        dec = decode_frame(FULL)
        ff = dec["feeds"][KEY]["fullFeed"]["marketFF"]
        self.assertEqual(ff["ltpc"], {"ltp": 1234.5, "ltt": LTT_MS, "ltq": 7, "cp": 100.0})
        self.assertEqual(ff["vtt"], 5000)
        self.assertEqual(len(ff["marketLevel"]["bidAskQuote"]), 2)
        self.assertEqual(ff["marketOHLC"]["ohlc"][1]["interval"], "I1")

    def test_unknown_fields_preserved_and_counted(self):
        dec = decode_frame(FULL + pb.v(99, 7))
        self.assertEqual(dec["_unknown_fields"][0]["field_number"], 99)
        self.assertEqual(count_unknown(dec), 1)

    def test_subscribe_message_is_binary_and_validated(self):
        m = build_subscribe_message([KEY], guid="g")
        self.assertIsInstance(m, bytes)
        self.assertIn(b'"method": "sub"', m)
        self.assertIn(b'"mode": "full"', m)
        with self.assertRaises(ValueError):
            build_subscribe_message([])


class Mapping(unittest.TestCase):
    def test_exact_field_mapping(self):
        res = mapper().map_frame(frame(FULL))
        self.assertEqual((len(res.quotes), len(res.rejections)), (1, 0))
        q = res.quotes[0]
        self.assertEqual(
            (q.instrument_id, q.provider_instrument_key, q.venue, q.currency),
            ("RELIANCE", KEY, "NSE", "INR"),
        )
        self.assertEqual(q.event_time, datetime(2026, 11, 16, 5, 0, 0, tzinfo=UTC))
        self.assertEqual(q.available_time, RECV)
        self.assertEqual(q.ingestion_time, NOW())
        self.assertEqual(
            (
                q.ltp,
                q.ltq,
                q.prev_close,
                q.avg_traded_price,
                q.volume,
                q.total_buy_qty,
                q.total_sell_qty,
            ),
            (1234.5, 7, 100.0, 100.5, 5000, 11.0, 12.0),
        )
        self.assertEqual(q.source_ref, "run1:1")
        self.assertEqual(len(q.frame_sha256), 64)
        self.assertEqual(quote_problems(q), [])

    def test_empty_depth_level_kept_and_flagged_empty(self):
        q = mapper().map_frame(frame(FULL)).quotes[0]
        self.assertEqual(len(q.depth), 2)
        self.assertFalse(q.depth[0].empty)
        self.assertTrue(q.depth[1].empty)

    def test_candles_passed_through_with_unverified_semantics(self):
        q = mapper().map_frame(frame(FULL)).quotes[0]
        self.assertEqual([c.interval for c in q.candles], ["1d", "I1"])
        self.assertTrue(any("candle ts" in s for s in q.source_limitations))
        self.assertTrue(any("unit" in s for s in q.source_limitations))

    def test_session_status_event_and_stateful_session(self):
        m = mapper()
        info = m.map_frame(frame(pb.response(info={"NSE_EQ": 5}, ts=0), seq=1))
        self.assertEqual(
            (info.session_events[0].provider_status, info.session_events[0].session),
            ("CLOSING_END", "CLOSED"),
        )
        self.assertEqual(m.map_frame(frame(FULL, seq=2)).quotes[0].session, SessionPhase.CLOSED)
        m.map_frame(frame(pb.response(info={"NSE_EQ": 2}, ts=0), seq=3))
        self.assertEqual(m.map_frame(frame(FULL, seq=4)).quotes[0].session, SessionPhase.REGULAR)

    def test_closing_auction_not_classified(self):
        m = mapper()
        m.map_frame(frame(pb.response(info={"NSE_EQ": 4}, ts=0)))
        self.assertEqual(m.map_frame(frame(FULL, seq=2)).quotes[0].session, SessionPhase.UNKNOWN)

    def test_seconds_unit_configurable(self):
        f = pb.response({KEY: pb.feed(10.0, LTT_MS // 1000)})
        q = mapper(timestamp_unit="s").map_frame(frame(f)).quotes[0]
        self.assertEqual(q.event_time.year, 2026)

    def test_rejections_are_recorded_not_raised(self):
        cases = {
            "UNKNOWN_INSTRUMENT": pb.response({"NSE_EQ|OTHER": pb.feed(1.0, LTT_MS)}),
            "NO_LAST_TRADE_TIME": pb.response({KEY: pb.feed(1.0, 0)}),
            "EVENT_TIME_IMPLAUSIBLE": pb.response({KEY: pb.feed(1.0, 1000)}),
            "NO_LTPC": pb.response({KEY: pb.b(2, pb.b(1, pb.d(5, 1.0)))}),
        }
        for reason, payload in cases.items():
            with self.subTest(reason):
                res = mapper().map_frame(frame(payload))
                self.assertEqual([r.reason for r in res.rejections], [reason])
                self.assertEqual(res.quotes, [])
                self.assertEqual(res.rejections[0].source_ref, "run1:1")

    def test_future_event_time_rejected(self):
        fut = int((RECV + timedelta(hours=2)).timestamp() * 1000)
        res = mapper().map_frame(frame(pb.response({KEY: pb.feed(1.0, fut)})))
        self.assertEqual(res.rejections[0].reason, "EVENT_TIME_IMPLAUSIBLE")

    def test_malformed_payloads(self):
        for payload in (FULL[:-3], b"\x07", b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff", b""):
            res = mapper().map_frame(frame(payload))
            self.assertEqual(res.quotes, [])
        self.assertEqual(mapper().map_frame(frame(FULL[:-3])).rejections[0].reason, "DECODE_ERROR")

    def test_invalid_values_reach_problem_list(self):
        q = mapper().map_frame(frame(pb.response({KEY: pb.feed(0.0, LTT_MS)}))).quotes[0]
        self.assertIn("LTP_INVALID", quote_problems(q))
        bad = (
            mapper()
            .map_frame(
                frame(
                    pb.response(
                        {KEY: pb.feed(5.0, LTT_MS, candles=[("I1", 5.0, 4.0, 6.0, 5.0, 1, LTT_MS)])}
                    )
                )
            )
            .quotes[0]
        )
        self.assertTrue(any(p.startswith("CANDLE_INVALID") for p in quote_problems(bad)))
        crossed = (
            mapper()
            .map_frame(frame(pb.response({KEY: pb.feed(5.0, LTT_MS, depth=[(1, 6.0, 1, 5.0)])})))
            .quotes[0]
        )
        self.assertIn("CROSSED_TOP_OF_BOOK", quote_problems(crossed))

    def test_quote_is_provider_neutral(self):
        keys = " ".join(mapper().map_frame(frame(FULL)).quotes[0].to_dict())
        for provider_word in ("ltpc", "bidQ", "marketFF", "vtt", "tbq", "fullFeed"):
            self.assertNotIn(provider_word, keys)

    def test_candle_bridge_to_live_observation(self):
        q = mapper().map_frame(frame(FULL)).quotes[0]
        o = candle_to_live_observation(q, "I1")
        self.assertEqual(
            (o.open, o.close, o.volume, o.provenance), (1233.0, 1234.5, 1500, DataProvenance.LIVE)
        )
        self.assertIsNone(candle_to_live_observation(q, "nope"))

    def test_mapping_is_deterministic(self):
        a = mapper().map_frame(frame(FULL)).quotes[0]
        b = mapper().map_frame(frame(FULL)).quotes[0]
        self.assertEqual(a.content_hash(), b.content_hash())


if __name__ == "__main__":
    unittest.main()

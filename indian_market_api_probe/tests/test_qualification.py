import json
import unittest
from pathlib import Path

import provider_probe as pp
import qualification as q

REPORTS = Path(__file__).resolve().parent.parent / "reports"


def req(name, ok, http=200, role=None):
    r = {"name": name, "ok": ok, "http_status": http}
    if role:
        r["role"] = role
    return r


def frame(feeds=None, status=None, ts=None, t=0.0, ltp=100.0, depth_empty=False):
    dec = {}
    if status:
        dec["marketInfo"] = {"segmentStatus": {"NSE_EQ": status}}
    if feeds:
        quote = (
            {"bidQ": 0, "bidP": 0.0, "askQ": 0, "askP": 0.0}
            if depth_empty
            else {"bidQ": 5, "bidP": 1.0, "askQ": 5, "askP": 1.1}
        )
        dec["feeds"] = {
            k: {
                "fullFeed": {
                    "marketFF": {"ltpc": {"ltp": ltp}, "marketLevel": {"bidAskQuote": [quote]}}
                }
            }
            for k in feeds
        }
        if ts is not None:
            dec["currentTs"] = ts
    return {"received_monotonic": t, "decoded": dec}


GROWW_403 = {
    "status": "TRANSPORT_OK",
    "stream": {"status": "NOT_REQUESTED"},
    "requests": [req("Generate daily Groww access token", True, role=q.ROLE_AUTH)]
    + [req(f"Live quote: NSE {s}", False, 403) for s in ("RELIANCE", "TCS", "INFY")]
    + [req("Live LTP batch", False, 403), req("Live OHLC batch", False, 403)],
}


class Aggregation(unittest.TestCase):
    def test_auth_success_with_all_data_403_is_not_qualified(self):
        d = q.qualify(GROWW_403)
        self.assertEqual(d["authentication"], q.AUTHENTICATION_OK)
        self.assertEqual(d["rest_data"], q.REST_DATA_BLOCKED)
        self.assertEqual(d["overall"], q.NOT_QUALIFIED)

    def test_partial_rest(self):
        r = {
            "requests": [req("Full market quote: a", True), req("LTP quote: a", False, 403)],
            "stream": {},
        }
        self.assertEqual(q.qualify(r)["rest_data"], q.REST_DATA_PARTIAL)

    def test_all_rest_ok_no_stream_is_provisional_candidate_only(self):
        r = {
            "status": "TRANSPORT_OK",
            "requests": [
                req("Full market quote: a", True),
                req("Resolve NSE equity instrument key: X", True, role=q.ROLE_INSTRUMENT),
            ],
            "instrument_resolution": [{"selected_instrument": {"instrument_key": "k"}}],
            "stream": {"status": "SKIPPED_BY_DURATION"},
        }
        d = q.qualify(r)
        self.assertEqual(d["rest_data"], q.REST_DATA_OK)
        self.assertEqual(d["instrument_resolution"], q.INSTRUMENT_RESOLUTION_OK)
        self.assertEqual(d["authentication"], q.AUTHENTICATION_OK)
        self.assertEqual(d["websocket_connection"], q.NOT_TESTED)
        self.assertEqual(d["overall"], q.PROVISIONAL_CANDIDATE)

    def test_ws_authorization_failure(self):
        r = {
            "requests": [
                req("Full market quote: a", True),
                req("Authorize Upstox Market Data Feed V3", False, 401),
            ],
            "stream": {"status": "AUTH_FAILED"},
        }
        d = q.qualify(r)
        self.assertEqual(d["websocket_authorization"], q.WEBSOCKET_AUTH_FAILED)
        self.assertEqual(d["websocket_connection"], q.WEBSOCKET_AUTH_FAILED)

    def test_connected_without_payload(self):
        r = {
            "requests": [req("Full market quote: a", True)],
            "stream": {"status": "CONNECTED_NO_FRAMES", "summary": q.summarize_frames([])},
        }
        d = q.qualify(r)
        self.assertEqual(d["websocket_connection"], q.WEBSOCKET_CONNECTED)
        self.assertEqual(d["websocket_payload"], q.WEBSOCKET_CONNECTED_NO_PAYLOAD)
        self.assertEqual(d["overall"], q.PROVISIONAL_CANDIDATE)

    def test_after_hours_payload(self):
        frames = [frame(status="CLOSING_END"), frame(feeds=["A", "B"], ts=5, t=1.0)]
        r = {
            "requests": [req("Full market quote: a", True)],
            "stream": {"status": "FRAMES_RECEIVED", "summary": q.summarize_frames(frames)},
        }
        d = q.qualify(r)
        self.assertEqual(d["websocket_payload"], q.AFTER_HOURS_FEED_PAYLOAD_OBSERVED)
        self.assertEqual(d["active_session_quality"], q.ACTIVE_SESSION_QUALITY_PENDING)
        self.assertEqual(d["use_rights"], q.USE_RIGHTS_PENDING)
        self.assertEqual(d["overall"], q.PROVISIONAL_PRIMARY_CANDIDATE)

    def test_after_hours_is_never_active_session(self):
        frames = [
            frame(status="CLOSING_END"),
            frame(feeds=["A"], ts=1, t=1),
            frame(feeds=["A"], ts=2, t=2),
        ]
        self.assertNotEqual(
            q.classify_stream(
                {"stream": {"status": "FRAMES_RECEIVED", "summary": q.summarize_frames(frames)}}
            )[1],
            q.ACTIVE_SESSION_DATA_OBSERVED,
        )

    def test_active_session_data_observed_still_not_qualified(self):
        frames = [
            frame(status="NORMAL_OPEN"),
            frame(feeds=["A"], ts=1, t=1.0, ltp=1),
            frame(feeds=["A"], ts=2, t=1.5, ltp=2),
        ]
        r = {
            "requests": [req("Full market quote: a", True)],
            "stream": {"status": "FRAMES_RECEIVED", "summary": q.summarize_frames(frames)},
        }
        d = q.qualify(r)
        self.assertEqual(d["websocket_payload"], q.ACTIVE_SESSION_DATA_OBSERVED)
        self.assertNotEqual(d["overall"], q.QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH)

    def test_qualified_requires_human_review_and_rights(self):
        r = {"requests": [req("Full market quote: a", True)], "stream": {}}
        self.assertNotEqual(
            q.qualify(r, use_rights=q.USE_RIGHTS_CONFIRMED)["overall"],
            q.QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH,
        )
        self.assertEqual(
            q.qualify(
                r,
                use_rights=q.USE_RIGHTS_CONFIRMED,
                active_session_review=q.ACTIVE_SESSION_STREAM_VERIFIED,
            )["overall"],
            q.QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH,
        )

    def test_credentials_absent(self):
        d = q.qualify(
            {"status": "MISSING_CREDENTIALS", "requests": [], "stream": {"status": "NOT_REQUESTED"}}
        )
        self.assertEqual(d["authentication"], q.MISSING_CREDENTIALS)
        self.assertEqual(d["overall"], q.NOT_QUALIFIED)

    def test_untested_provider(self):
        d = q.qualify({"status": "NOT_RUN", "requests": [], "stream": {"status": "NOT_REQUESTED"}})
        self.assertEqual(d["authentication"], q.NOT_TESTED)
        self.assertEqual(d["overall"], q.NOT_QUALIFIED)

    def test_malformed_and_timeout_requests_do_not_crash(self):
        r = {
            "requests": [
                {"name": "Full market quote: a", "ok": False, "error": "ReadTimeout: x"},
                {"name": "x"},
            ],
            "stream": None,
        }
        self.assertEqual(q.qualify(r)["rest_data"], q.REST_DATA_BLOCKED)

    def test_merge_runs_rest_plus_after_hours(self):
        rest = {
            "requests": [req("Full market quote: a", True)],
            "stream": {"status": "SKIPPED_BY_DURATION"},
        }
        frames = [frame(status="CLOSING_END"), frame(feeds=["A"], ts=1, t=1)]
        ws = {
            "requests": [req("Authorize Upstox Market Data Feed V3", True)],
            "stream": {"status": "FRAMES_RECEIVED", "summary": q.summarize_frames(frames)},
        }
        m = q.merge_runs([q.qualify(rest), q.qualify(ws)])
        self.assertEqual(m["websocket_authorization"], q.WEBSOCKET_AUTH_OK)
        self.assertEqual(m["websocket_payload"], q.AFTER_HOURS_FEED_PAYLOAD_OBSERVED)
        self.assertEqual(m["overall"], q.PROVISIONAL_PRIMARY_CANDIDATE)

    def test_summary_observations(self):
        s = q.summarize_frames(
            [
                frame(status="CLOSING_END"),
                frame(feeds=["A"], ts=1, t=1.0, depth_empty=True),
                frame(feeds=["A"], ts=1, t=3.0),
                {"received_monotonic": 4, "decoded": {"decode_error": "x"}},
            ]
        )
        self.assertEqual(s["market_session_state"], "AFTER_HOURS_OR_CLOSED")
        self.assertEqual(s["market_data_frame_count"], 2)
        self.assertEqual(s["empty_depth_level_count"], 1)
        self.assertEqual(s["decode_error_count"], 1)
        self.assertEqual(s["message_interval_seconds"]["max"], 2.0)

    def test_real_historical_reports(self):
        g = REPORTS / "provider_probe_20261112T113402Z.json"
        u = REPORTS / "provider_probe_20261112T115616Z.json"
        if not (g.exists() and u.exists()):
            self.skipTest("operator reports not present")
        gd = q.qualify(json.loads(g.read_text())["providers"]["groww"])
        self.assertEqual(
            (gd["authentication"], gd["rest_data"], gd["overall"]),
            (q.AUTHENTICATION_OK, q.REST_DATA_BLOCKED, q.NOT_QUALIFIED),
        )
        ud = q.qualify(json.loads(u.read_text())["providers"]["upstox"])
        self.assertEqual(
            (ud["authentication"], ud["instrument_resolution"], ud["rest_data"], ud["overall"]),
            (
                q.AUTHENTICATION_OK,
                q.INSTRUMENT_RESOLUTION_OK,
                q.REST_DATA_OK,
                q.PROVISIONAL_CANDIDATE,
            ),
        )


class Redaction(unittest.TestCase):
    URL = "wss://wsfeeder-api.upstox.com/market-data-feeder/v3/upstox-developer-api/feeds?requestId=abc&code=SECRETCODE-123"

    def test_authorized_redirect_uri_keys(self):
        for key in ("authorizedRedirectUri", "authorized_redirect_uri"):
            out = json.dumps(q.redact({"data": {key: self.URL}}))
            self.assertNotIn("SECRETCODE", out)

    def test_url_inside_free_text_and_exceptions(self):
        out = q.redact_text(f"ConnectionClosed while connecting to {self.URL}: refused")
        self.assertNotIn("SECRETCODE", out)
        self.assertNotIn("wsfeeder", out)

    def test_query_param_without_scheme(self):
        self.assertNotIn("abc123", q.redact_text("GET /x?code=abc123&y=1"))

    def test_headers_tokens_cookies(self):
        out = json.dumps(
            q.redact(
                {
                    "Authorization": "Bearer ZZZ",
                    "set-cookie": "s=1",
                    "access_token": "TT",
                    "api_secret": "S",
                    "nested": [{"X-SessionToken": "ST"}],
                    "msg": "sent Bearer LEAKTOKEN",
                }
            )
        )
        for leak in ("ZZZ", "s=1", '"TT"', '"S"', '"ST"', "LEAKTOKEN"):
            self.assertNotIn(leak, out)

    def test_market_data_and_error_code_fields_preserved(self):
        d = {"code": "GA003", "ltp": 123.4, "instrument_key": "NSE_EQ|INE002A01018"}
        self.assertEqual(q.redact(d), d)

    def test_probe_reexports_same_redactor(self):
        self.assertIs(pp.redact, q.redact)

    def test_unknown_protobuf_fields_preserved_through_redact(self):
        d = {
            "decoded": {
                "_unknown_fields": [{"field_number": 99, "wire_type": 0, "raw_hex": "e803"}]
            }
        }
        self.assertEqual(q.redact(d), d)


if __name__ == "__main__":
    unittest.main()

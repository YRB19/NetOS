import json
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from data.live.capture import CaptureError, FrameCaptureWriter, read_capture, verify_capture
from data.live.feed_contract import (
    FeedFrame,
    FeedState,
    FeedSupervisor,
    ReconnectPolicy,
    TransportEvent,
    Unrecoverable,
    reconnecting_items,
    to_quality_feed_event,
)
from data.live.feed_contract import (
    TransportEventKind as K,
)
from data.live.feed_pipeline import FeedPipeline
from data.live.quality import QualityEngine, QualityPolicy, QualityVerdict, SessionHealth
from data.live.quote import candle_to_live_observation
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper
from feed_transports.upstox_v3 import AuthorizationRejected, UpstoxV3Transport, redact
from markets.lane import DataProvenance, MarketLane
from shared.arch_lint.checker import scan_directory
from tests.slice13b import pb
from tests.slice13b.test_upstox_mapper import FULL, KEY, LTT_MS, NOW, RECV

T = datetime(2026, 11, 16, 5, 0, 0, tzinfo=UTC)
ONE_TIME = "wss://wsfeeder-api.upstox.com/feeds?requestId=r1&code=SECRETCODE"


def frames(n=3):
    return [
        FeedFrame(
            RECV + timedelta(seconds=i),
            pb.response({KEY: pb.feed(1000.0 + i, LTT_MS + i * 1000)}),
            "run1",
            i + 1,
        )
        for i in range(n)
    ]


def mapper(prov):
    return UpstoxV3Mapper({KEY: InstrumentRef("RELIANCE")}, prov, clock=NOW)


class Capture(unittest.TestCase):
    def test_roundtrip_and_verify(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.ndjson"
            w = FrameCaptureWriter(p)
            w.write_event(TransportEvent(K.CONNECTED, T, "run1"))
            for f in frames():
                w.write_frame(f)
            self.assertTrue(verify_capture(p).ok)
            items = list(read_capture(p))
            self.assertEqual(len(items), 4)
            self.assertEqual([i.payload for i in items[1:]], [f.payload for f in frames()])
            self.assertEqual(FrameCaptureWriter(p)._n, 4)  # re-open continues the chain

    def test_tamper_detected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.ndjson"
            w = FrameCaptureWriter(p)
            for f in frames():
                w.write_frame(f)
            lines = p.read_text().splitlines()
            rec = json.loads(lines[1])
            rec["body"]["seq"] = 99
            lines[1] = json.dumps(rec, sort_keys=True)
            p.write_text("\n".join(lines) + "\n")
            self.assertFalse(verify_capture(p).ok)
            with self.assertRaises(CaptureError):
                list(read_capture(p))
            with self.assertRaises(CaptureError):
                FrameCaptureWriter(p)

    def test_payload_digest_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.ndjson"
            FrameCaptureWriter(p).write_frame(frames(1)[0])
            rec = json.loads(p.read_text())
            rec["body"]["payload_sha256"] = "0" * 64
            from data.live.reader import line_hash

            rec["hash"] = line_hash(
                rec["prev"], rec["body"]
            )  # attacker re-chains but cannot fix digest
            p.write_text(json.dumps(rec, sort_keys=True) + "\n")
            self.assertFalse(verify_capture(p).ok)

    def test_credential_like_detail_refused(self):
        with tempfile.TemporaryDirectory() as d:
            w = FrameCaptureWriter(Path(d) / "c.ndjson")
            for bad in (ONE_TIME, "x?code=abc", "Bearer abc", "?access_token=zz"):
                with self.assertRaises(CaptureError):
                    w.write_event(TransportEvent(K.DISCONNECTED, T, "r", bad))

    def test_raw_persisted_before_mapping_even_if_mapper_crashes(self):
        class Boom:
            provider_id = "X"

            def map_frame(self, fr):
                raise RuntimeError("mapper bug")

        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.ndjson"
            pipe = FeedPipeline(Boom(), FeedSupervisor(timedelta(seconds=5)), FrameCaptureWriter(p))
            with self.assertRaises(RuntimeError):
                pipe.process(frames(1)[0])
            self.assertEqual(verify_capture(p).count, 1)


class ReplayParity(unittest.TestCase):
    def test_live_path_and_replay_path_produce_identical_observations(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.ndjson"
            live = FeedPipeline(
                mapper(DataProvenance.LIVE),
                FeedSupervisor(timedelta(seconds=5)),
                FrameCaptureWriter(p),
            )
            live.run(
                [
                    TransportEvent(K.CONNECTED, T, "run1"),
                    *frames(),
                    FeedFrame(RECV, FULL, "run1", 9),
                    FeedFrame(RECV, b"\x07garbage", "run1", 10),
                ]
            )
            replay = FeedPipeline(
                mapper(DataProvenance.REPLAY), FeedSupervisor(timedelta(seconds=5))
            )
            replay.run(read_capture(p))
            a = [q.comparable_dict() for r in live.results for q in r.quotes]
            b = [q.comparable_dict() for r in replay.results for q in r.quotes]
            self.assertEqual(len(a), 4)
            self.assertEqual(a, b)
            self.assertEqual(
                [[x.reason for x in r.rejections] for r in live.results],
                [[x.reason for x in r.rejections] for r in replay.results],
            )
            self.assertTrue(
                all(q.provenance is DataProvenance.REPLAY for r in replay.results for q in r.quotes)
            )


class Supervisor(unittest.TestCase):
    def test_threshold_required_and_positive(self):
        with self.assertRaises(TypeError):
            FeedSupervisor()
        with self.assertRaises(ValueError):
            FeedSupervisor(timedelta(0))

    def test_fail_closed_lifecycle(self):
        s = FeedSupervisor(timedelta(seconds=10))
        self.assertFalse(s.usable(T))
        s.on_event(TransportEvent(K.CONNECTED, T, "r"))
        self.assertEqual(s.state(T), FeedState.CONNECTED_AWAITING_DATA)
        self.assertFalse(s.usable(T))
        s.on_frame(T)
        self.assertTrue(s.usable(T + timedelta(seconds=10)))
        self.assertEqual(s.state(T + timedelta(seconds=11)), FeedState.STALE)
        self.assertFalse(s.usable(T + timedelta(seconds=11)))

    def test_reconnect_alone_does_not_restore_usability(self):
        s = FeedSupervisor(timedelta(seconds=10))
        s.on_event(TransportEvent(K.CONNECTED, T, "r"))
        s.on_frame(T)
        s.on_event(TransportEvent(K.DISCONNECTED, T, "r"))
        self.assertEqual(s.state(T), FeedState.DISCONNECTED)
        s.on_event(TransportEvent(K.RECONNECTING, T, "r"))
        s.on_event(TransportEvent(K.CONNECTED, T, "r"))
        s.on_event(TransportEvent(K.SUBSCRIBED, T, "r"))
        self.assertFalse(s.usable(T))
        s.on_frame(T + timedelta(seconds=1))
        self.assertTrue(s.usable(T + timedelta(seconds=1)))

    def test_failure_is_sticky_until_explicit_reset(self):
        for kind in (K.AUTH_FAILED, K.FAILED):
            s = FeedSupervisor(timedelta(seconds=10))
            s.on_event(TransportEvent(kind, T, "r"))
            s.on_event(TransportEvent(K.CONNECTED, T, "r"))
            s.on_frame(T)
            self.assertEqual(s.state(T), FeedState.FAILED_CLOSED)
            s.reset()
            self.assertEqual(s.state(T), FeedState.NOT_STARTED)

    def test_frame_while_disconnected_is_not_usable(self):
        s = FeedSupervisor(timedelta(seconds=10))
        s.on_event(TransportEvent(K.DISCONNECTED, T, "r"))
        s.on_frame(T)
        self.assertFalse(s.usable(T))


class Reconnect(unittest.TestCase):
    def test_policy_validation(self):
        with self.assertRaises(ValueError):
            ReconnectPolicy(2, ())
        with self.assertRaises(ValueError):
            ReconnectPolicy(-1, (1.0,))
        ReconnectPolicy(0, ())

    def test_bounded_attempts_and_events(self):
        sleeps = []

        def connect():
            raise OSError("down")
            yield  # pragma: no cover

        out = list(
            reconnecting_items(
                connect, ReconnectPolicy(2, (1.0, 5.0)), "r", sleep=sleeps.append, clock=lambda: T
            )
        )
        self.assertEqual(
            [e.kind for e in out],
            [
                K.DISCONNECTED,
                K.RECONNECTING,
                K.DISCONNECTED,
                K.RECONNECTING,
                K.DISCONNECTED,
                K.FAILED,
            ],
        )
        self.assertEqual(sleeps, [1.0, 5.0])

    def test_zero_budget_fails_immediately(self):
        def connect():
            raise OSError("x")
            yield  # pragma: no cover

        out = list(
            reconnecting_items(
                connect, ReconnectPolicy(0, ()), "r", sleep=lambda s: None, clock=lambda: T
            )
        )
        self.assertEqual([e.kind for e in out], [K.DISCONNECTED, K.FAILED])

    def test_budget_resets_after_a_frame(self):
        calls = {"n": 0}
        fr = frames(1)[0]

        def connect():
            calls["n"] += 1
            if calls["n"] < 5:
                yield fr
            raise OSError("drop")

        out = list(
            reconnecting_items(
                connect, ReconnectPolicy(1, (0.0,)), "r", sleep=lambda s: None, clock=lambda: T
            )
        )
        self.assertEqual(calls["n"], 5)  # would have died on the 2nd drop without the reset
        self.assertEqual(out[-1].kind, K.FAILED)

    def test_unrecoverable_is_not_retried(self):
        def connect():
            raise Unrecoverable("nope")
            yield  # pragma: no cover

        out = list(
            reconnecting_items(
                connect,
                ReconnectPolicy(5, (1.0,)),
                "r",
                sleep=lambda s: self.fail("slept"),
                clock=lambda: T,
            )
        )
        self.assertEqual([e.kind for e in out], [K.AUTH_FAILED])


class FakeSocket:
    def __init__(self, script):
        self.script, self.sent, self.closed = list(script), [], False

    def send(self, data):
        self.sent.append(data)

    def recv(self, timeout=None):
        if not self.script:
            raise OSError("socket closed")
        x = self.script.pop(0)
        if isinstance(x, BaseException):
            raise x
        return x

    def close(self):
        self.closed = True


class Transport(unittest.TestCase):
    def make(self, sockets, token="TOKEN123", authorize=None, stop=lambda: False, policy=None):
        it = iter(sockets)
        return UpstoxV3Transport(
            lambda: token,
            [KEY],
            policy or ReconnectPolicy(1, (0.0,)),
            authorize=authorize or (lambda t: ONE_TIME),
            connect=lambda url: next(it),
            clock=lambda: T,
            sleep=lambda s: None,
            should_stop=stop,
            run_id="run1",
        )

    def test_subscribe_binary_frames_text_ignored_and_timeouts_tolerated(self):
        sock = FakeSocket(["text-ack", TimeoutError(), b"AA", b"BB"])
        stop = {"n": 0}

        def should_stop():
            stop["n"] += 1
            return stop["n"] > 4

        out = list(self.make([sock], stop=should_stop).items())
        self.assertEqual([getattr(i, "kind", None) for i in out[:2]], [K.CONNECTED, K.SUBSCRIBED])
        self.assertEqual(
            [(f.seq, f.payload) for f in out if isinstance(f, FeedFrame)], [(1, b"AA"), (2, b"BB")]
        )
        self.assertIsInstance(sock.sent[0], bytes)
        self.assertIn(KEY.encode(), sock.sent[0])
        self.assertTrue(sock.closed)

    def test_missing_token_fails_closed_without_connecting(self):
        calls = []
        t = UpstoxV3Transport(
            lambda: None,
            [KEY],
            ReconnectPolicy(3, (0.0,)),
            authorize=lambda x: calls.append(1) or "u",
            connect=lambda u: calls.append(2),
            clock=lambda: T,
            sleep=lambda s: None,
            run_id="r",
        )
        self.assertEqual([e.kind for e in t.items()], [K.AUTH_FAILED])
        self.assertEqual(calls, [])

    def test_authorize_rejection_is_unrecoverable(self):
        def rej(tok):
            raise AuthorizationRejected("authorize HTTP 401")

        out = list(self.make([], authorize=rej, policy=ReconnectPolicy(5, (0.0,))).items())
        self.assertEqual([e.kind for e in out], [K.AUTH_FAILED])

    def test_one_time_url_never_leaks_into_events_or_capture(self):
        def connect_fail(url):
            raise ConnectionError(f"failed to open {url}")

        t = UpstoxV3Transport(
            lambda: "T",
            [KEY],
            ReconnectPolicy(1, (0.0,)),
            authorize=lambda x: ONE_TIME,
            connect=connect_fail,
            clock=lambda: T,
            sleep=lambda s: None,
            run_id="run1",
        )
        out = list(t.items())
        with tempfile.TemporaryDirectory() as d:
            w = FrameCaptureWriter(Path(d) / "c.ndjson")
            for e in out:
                w.write_event(e)  # would raise CaptureError if a URL/token leaked
            blob = (Path(d) / "c.ndjson").read_text()
        self.assertNotIn("SECRETCODE", repr(out) + blob)
        self.assertNotIn("wsfeeder", repr(out) + blob)

    def test_token_never_in_events(self):
        out = list(
            self.make([FakeSocket([OSError("Bearer TOKEN123 rejected")])], token="TOKEN123").items()
        )
        self.assertNotIn("TOKEN123", repr(out))

    def test_reconnect_resubscribes_and_marks_gap(self):
        s1, s2 = FakeSocket([b"A", OSError("reset")]), FakeSocket([b"B"])
        stop = {"n": 0}

        def should_stop():
            stop["n"] += 1
            return stop["n"] > 3

        out = list(self.make([s1, s2], stop=should_stop).items())
        kinds = [i.kind for i in out if isinstance(i, TransportEvent)]
        self.assertEqual(
            kinds,
            [K.CONNECTED, K.SUBSCRIBED, K.DISCONNECTED, K.RECONNECTING, K.CONNECTED, K.SUBSCRIBED],
        )
        self.assertEqual(len(s1.sent), 1)
        self.assertEqual(len(s2.sent), 1)
        self.assertEqual(
            [f.seq for f in out if isinstance(f, FeedFrame)], [1, 2]
        )  # seq continues across reconnect

    def test_redact_helper(self):
        self.assertNotIn("SECRETCODE", redact(f"x {ONE_TIME} y"))
        self.assertNotIn("abc", redact("?code=abc"))


class QualityIntegration(unittest.TestCase):
    def policy(self):
        return QualityPolicy(
            MarketLane.IN_EQUITIES,
            "INR",
            frozenset({"RELIANCE"}),
            frozenset({"RELIANCE"}),
            timedelta(seconds=120),
            timedelta(seconds=300),
            0.5,
            1.0,
            timedelta(seconds=30),
        )
        # lag limit 120s: an I1 candle timestamp (start) is up to ~60s older than the tick that
        # completes it

    def test_candle_flows_through_existing_quality_engine(self):
        q = mapper(DataProvenance.LIVE).map_frame(FeedFrame(RECV, FULL, "run1", 1)).quotes[0]
        eng = QualityEngine(self.policy())
        self.assertEqual(
            eng.assess(candle_to_live_observation(q, "I1")).verdict, QualityVerdict.ACCEPTED
        )

    def test_disconnect_blocks_session_after_gap(self):
        eng = QualityEngine(self.policy())
        pipe = FeedPipeline(
            mapper(DataProvenance.LIVE), FeedSupervisor(timedelta(seconds=10)), quality=eng
        )
        pipe.process(TransportEvent(K.DISCONNECTED, T, "r"))
        health, detail = eng.health(T + timedelta(seconds=31))
        self.assertEqual(health, SessionHealth.BLOCKED)
        self.assertIsNotNone(
            to_quality_feed_event(
                TransportEvent(K.DISCONNECTED, T, "r"), MarketLane.IN_EQUITIES, "P"
            )
        )
        self.assertIsNone(
            to_quality_feed_event(TransportEvent(K.FAILED, T, "r"), MarketLane.IN_EQUITIES, "P")
        )


class Boundaries(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[2]

    def violations(self, files):
        with tempfile.TemporaryDirectory() as d:
            for rel, src in files.items():
                p = Path(d) / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(src)
            return scan_directory(Path(d))

    def test_provider_schema_cannot_leak_into_strategy_risk_research(self):
        for pkg in (
            "intelligence",
            "risk_execution",
            "research",
            "simulation",
            "observability",
            "console_api",
        ):
            v = self.violations({f"{pkg}/x.py": "import data.live.upstox_v3\n"})
            self.assertTrue(v, pkg)

    def test_no_plane_may_import_transports(self):
        for pkg in (
            "intelligence",
            "risk_execution",
            "research",
            "data",
            "governance",
            "console_api",
            "model_providers",
        ):
            self.assertTrue(
                self.violations({f"{pkg}/x.py": "import feed_transports.upstox_v3\n"}), pkg
            )

    def test_transports_cannot_reach_execution_or_strategy(self):
        for tgt in ("risk_execution", "intelligence", "research", "governance", "simulation"):
            self.assertTrue(self.violations({"feed_transports/x.py": f"import {tgt}.y\n"}), tgt)

    def test_transports_may_use_neutral_contracts(self):
        self.assertEqual(
            self.violations(
                {
                    ("feed_transports/x.py"): (
                        "from data.live import feed_contract\nimport markets.lane\n"
                    )
                }
            ),
            [],
        )

    def test_data_live_import_has_no_network_dependency(self):
        code = (
            "import sys, data.live.upstox_v3, data.live.feed_pipeline, data.live.capture;"
            "sys.exit(1 if ('requests' in sys.modules or 'websockets' in sys.modules) else 0)"
        )
        self.assertEqual(subprocess.run([sys.executable, "-c", code], cwd=self.ROOT).returncode, 0)

    def test_real_tree_clean(self):
        self.assertEqual(scan_directory(self.ROOT), [])


if __name__ == "__main__":
    unittest.main()

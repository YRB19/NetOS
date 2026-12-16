"""Upstox Market Data Feed V3 transport (Slice 13B). READ-ONLY market data; it can never place\
 orders.

Network and credentials live here and nowhere else. Everything is injectable so the logic is\
 unit-testable
offline: `authorize` (token -> one-time wss URL), `connect` (URL -> socket object with\
 recv/send/close).
The one-time authorization URL is held in a local variable only: it is never logged, stored, put\
 in an
event detail or an exception message. Exception text is redacted before it leaves this module.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Any, Protocol

from data.live.feed_contract import (
    FeedFrame,
    ReconnectPolicy,
    TransportEvent,
    TransportEventKind,
    Unrecoverable,
    reconnecting_items,
)
from data.live.upstox_v3 import FEED_URL_AUTHORIZE, build_subscribe_message

_REDACT = re.compile(r"(?i)(wss?://\S+|([?&](?:code|token|access_token)=)[^&\s]+|bearer\s+\S+)")


def redact(text: str) -> str:
    return _REDACT.sub("<REDACTED>", text)


class AuthorizationRejected(Unrecoverable):
    pass


class _Socket(Protocol):
    def send(self, data: bytes) -> None: ...
    def recv(self, timeout: float | None = None) -> Any: ...
    def close(self) -> None: ...


def default_authorize(token: str, *, timeout: float = 15.0) -> str:
    import requests  # lazy: keeps import of this module free of network deps

    try:
        r = requests.get(
            FEED_URL_AUTHORIZE,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise ConnectionError(redact(type(exc).__name__)) from None
    if r.status_code in (401, 403):
        raise AuthorizationRejected(f"authorize HTTP {r.status_code}")
    if not r.ok:
        raise ConnectionError(f"authorize HTTP {r.status_code}")
    uri = ((r.json() or {}).get("data") or {}).get("authorized_redirect_uri")
    if not uri:
        raise ConnectionError("authorize response carried no URL")
    return str(uri)


def default_connect(url: str) -> _Socket:
    from websockets.sync.client import connect  # lazy

    return connect(url, open_timeout=15, close_timeout=5, max_size=None)


class UpstoxV3Transport:
    def __init__(
        self,
        token_provider: Callable[[], str | None],
        instrument_keys: list[str],
        reconnect: ReconnectPolicy,
        *,
        mode: str = "full",
        authorize: Callable[[str], str] = default_authorize,
        connect: Callable[[str], _Socket] = default_connect,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] | None = None,
        should_stop: Callable[[], bool] = lambda: False,
        recv_timeout: float = 5.0,
        run_id: str | None = None,
    ):
        if not instrument_keys:
            raise ValueError("instrument_keys must be non-empty")
        self._token, self._keys, self._policy, self._mode = (
            token_provider,
            list(instrument_keys),
            reconnect,
            mode,
        )
        self._auth, self._connect, self._clock = authorize, connect, clock
        self._stop, self._recv_timeout = should_stop, recv_timeout
        self.run_id = run_id or str(uuid.uuid4())
        self._seq = 0
        import time

        self._sleep = sleep or time.sleep

    def items(self) -> Iterator[FeedFrame | TransportEvent]:
        return reconnecting_items(
            self._one_connection, self._policy, self.run_id, sleep=self._sleep, clock=self._clock
        )

    def _one_connection(self) -> Iterator[FeedFrame | TransportEvent]:
        token = self._token()
        if not token:
            raise AuthorizationRejected("no token available")  # fail closed, no retry storm
        try:
            url = self._auth(token)
            ws = self._connect(url)
        except Unrecoverable:
            raise
        except (
            Exception
        ) as exc:  # message may contain the one-time URL: re-raise redacted, drop the chain
            raise ConnectionError(redact(f"{type(exc).__name__}: {exc}")) from None
        del url
        try:
            yield TransportEvent(TransportEventKind.CONNECTED, self._clock(), self.run_id)
            ws.send(build_subscribe_message(self._keys, self._mode))  # BINARY frame
            yield TransportEvent(
                TransportEventKind.SUBSCRIBED,
                self._clock(),
                self.run_id,
                f"mode={self._mode} keys={len(self._keys)}",
            )
            while not self._stop():
                try:
                    msg = ws.recv(timeout=self._recv_timeout)
                except TimeoutError:
                    continue  # silence is the supervisor's business, not an error here
                if isinstance(msg, str):
                    continue  # text/control frames carry no market data
                self._seq += 1
                yield FeedFrame(self._clock(), bytes(msg), self.run_id, self._seq)
        except Exception as exc:  # noqa: BLE001
            raise ConnectionError(redact(f"{type(exc).__name__}: {exc}")) from None
        finally:
            try:
                ws.close()
            except Exception:  # noqa: BLE001, S110
                pass

"""Read-only view of saved trial paper sessions: <root>/trial/<date>[-record]/status.json."""

from __future__ import annotations

import re

from console_api.errors import ApiError, valid_id
from console_api.store import ArtifactStore

SCHEMA = "netos-trial-status-v1"
CANDLES_SCHEMAS = ("netos-trial-candles-v1", "netos-trial-candles-v2")
_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}(-record)?$")


def trial_session(
    store: ArtifactStore, session: str | None = None, stock: str | None = None
) -> dict:
    """The requested session, or the newest. A trading session is preferred to a recording."""
    try:
        names = [
            p.parent.name
            for p in store._safe("trial").glob("*/status.json")
            if _NAME.match(p.parent.name)
        ]
    except OSError:
        names = []
    names.sort(key=lambda n: (n[:10], not n.endswith("-record")), reverse=True)
    if session is not None and valid_id(session, "session") not in names:
        raise ApiError(404, "TRIAL_SESSION_NOT_FOUND", "no saved paper session with that date")
    if not names:
        raise ApiError(404, "NO_TRIAL_SESSION", "no paper session has been started yet")
    chosen = session or names[0]
    status = store.read_json(store._safe("trial", chosen, "status.json"))
    if not status or status.get("schema") != SCHEMA:
        raise ApiError(409, "TRIAL_STATUS_UNREADABLE", "the session status file cannot be read")
    drawn = store.read_json(store._safe("trial", chosen, "candles.json")) or {}
    drawn = drawn if drawn.get("schema") in CANDLES_SCHEMAS else {}
    names_shown = [s["name"] for s in status.get("stocks") or []]
    selected = stock if stock in names_shown else _most_useful(status.get("stocks") or [])
    # Only the selected stock's candles are sent: thirty charts would be a large page.
    candles = (drawn.get("stocks") or {}).get(selected or status.get("instrument_id"))
    candles = candles or drawn.get("rows")
    # Named without "session": the console redacts such fields as possible login secrets.
    return {
        **status,
        "candles": candles,
        "selected": selected,
        "chosen": chosen,
        "available": names,
        "execution_authorized": False,
    }


def _most_useful(stocks: list[dict]) -> str | None:
    """A stock that is held, else one that traded, else the first."""
    held = [s for s in stocks if s["report"]["open_shares"]]
    traded = [s for s in stocks if s["report"]["fills"]]
    return next((s["name"] for s in [*held, *traded, *stocks]), None)

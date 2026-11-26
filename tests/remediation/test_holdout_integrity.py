"""F07: immutable declarations and monotonic exposure, including reopen/stale handles."""

from datetime import timedelta
from unittest.mock import patch

import pytest

from markets.lane import MarketLane
from research.confirmatory.protocol import ConfirmatoryHoldoutRegistry, ConfirmatoryProtocolError
from tests.slice13.helpers import T0

LANE = MarketLane.IN_EQUITIES
END = T0 + timedelta(days=30)


def test_redeclaration_cannot_erase_exposure_or_reason(tmp_path):
    registry = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    registry.declare("h", T0, END)
    registry.mark_exposed("h", "inspected outcomes")
    registry.declare("h", T0, END)
    registry.mark_exposed("h", "another use")
    restored = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    assert restored.overlaps_exposed(T0, END)
    assert restored.data["h"]["why"] == "inspected outcomes"


def test_changed_boundaries_are_rejected_without_altering_existing_state(tmp_path):
    registry = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    registry.declare("h", T0, END)
    before = registry.path.read_bytes()
    with pytest.raises(ConfirmatoryProtocolError):
        registry.declare("h", T0, END + timedelta(days=1))
    assert registry.path.read_bytes() == before


def test_stale_handle_cannot_reset_an_exposure_or_overwrite_other_declarations(tmp_path):
    first = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    first.declare("h", T0, END)
    stale = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    first.mark_exposed("h", "inspected outcomes")
    stale.declare("other", END + timedelta(days=1), END + timedelta(days=2))
    assert stale.overlaps_exposed(T0, END)
    assert first.overlaps_exposed(T0, END)


def test_exposed_windows_use_closed_boundaries_and_do_not_cross_lanes(tmp_path):
    registry = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    registry.declare("h", T0, END)
    registry.mark_exposed("h", "inspected")
    assert registry.overlaps_exposed(END, END + timedelta(days=1))
    assert not registry.overlaps_exposed(END + timedelta(seconds=1), END + timedelta(days=1))
    assert not ConfirmatoryHoldoutRegistry(tmp_path, MarketLane.US_EQUITIES).overlaps_exposed(
        T0, END
    )


@pytest.mark.parametrize("start,end", [(END, T0), (T0, T0), (T0.replace(tzinfo=None), END)])
def test_invalid_window_is_rejected(tmp_path, start, end):
    registry = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    with pytest.raises(ConfirmatoryProtocolError):
        registry.declare("h", start, end)
    assert not registry.path.exists()


def test_interrupted_replace_keeps_prior_exposure_durable(tmp_path):
    registry = ConfirmatoryHoldoutRegistry(tmp_path, LANE)
    registry.declare("h", T0, END)
    registry.mark_exposed("h", "inspected")
    before = registry.path.read_bytes()
    with patch("os.replace", side_effect=OSError("simulated write failure")):
        with pytest.raises(OSError):
            registry.declare("other", END, END + timedelta(days=1))
    assert registry.path.read_bytes() == before
    assert "other" not in registry.data
    assert ConfirmatoryHoldoutRegistry(tmp_path, LANE).overlaps_exposed(T0, END)

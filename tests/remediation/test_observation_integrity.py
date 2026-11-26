"""F05: revisions must pass the same timing rules as original observations."""

from datetime import timedelta

import pytest

from data.live.quality import QualityEngine, QualityVerdict
from data.live.reader import ObservationReader
from data.live.store import ObservationStore
from markets.lane import MarketLane
from tests.slice13.helpers import T0, obs, policy


@pytest.mark.parametrize("initial_lag", [0, 600])
def test_late_revision_is_unusable_and_does_not_refresh_instrument(initial_lag):
    engine = QualityEngine(policy())
    engine.assess(obs(lag=initial_lag))
    revision = engine.assess(obs(lag=601, revision=1))
    assert revision.verdict is QualityVerdict.LATE
    assert not revision.usable
    assert "AAA" in engine.stale_instruments(T0 + timedelta(seconds=601))


def test_late_revision_is_retained_without_overwriting_previously_usable_input(tmp_path):
    engine = QualityEngine(policy())
    store = ObservationStore(tmp_path, MarketLane.US_EQUITIES)
    for observation in (obs(close=100), obs(close=999, lag=601, revision=1)):
        store.append(observation, engine.assess(observation))
    reader = ObservationReader(tmp_path, MarketLane.US_EQUITIES)
    assert len(reader.all()) == 2
    assert reader.verdict_counts()["LATE"] == 1
    assert [o.close for o in reader.usable_as_of(T0 + timedelta(seconds=610))] == [100]

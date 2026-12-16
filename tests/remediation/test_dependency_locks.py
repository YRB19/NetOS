"""Dependency drift must fail before installation; pins alone are not a resolved graph."""

import json
import shutil

import pytest

from scripts.lock_dependencies import INPUTS, LOCKS, RECORD, ROOT, check, contract, pins


@pytest.fixture
def lock_root(tmp_path):
    for name in (*INPUTS, *LOCKS, RECORD):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    return tmp_path


@pytest.mark.parametrize("name", (*INPUTS, *LOCKS))
def test_unreviewed_dependency_drift_refused(lock_root, name):
    path = lock_root / name
    path.write_text(path.read_text() + "\n# unreviewed edit\n")
    with pytest.raises(ValueError, match="review and regenerate"):
        check(lock_root)


@pytest.mark.parametrize(
    "row",
    [
        "requests==2.* --hash=sha256:" + "a" * 64,
        "requests==2.34.2",
        "--index-url https://example.invalid/simple",
        "requests @ https://example.invalid/requests.whl",
        "requests==2.34.2 --hash=md5:" + "a" * 32,
        "requests==2.34.2 --hash=sha256:" + "a" * 64 + " --trusted-host example.invalid",
    ],
)
def test_nonregistry_unpinned_or_unhashed_requirement_refused(row):
    with pytest.raises(ValueError):
        pins(row)


def test_rehashed_wrong_runtime_version_still_refused(lock_root):
    path = lock_root / "requirements/runtime.txt"
    path.write_text(path.read_text().replace("requests==2.34.2", "requests==2.34.1"))
    with pytest.raises(ValueError, match="disagrees with declared"):
        contract(lock_root)


def test_dev_cannot_substitute_runtime_transitive(lock_root):
    path = lock_root / "requirements/dev.txt"
    path.write_text(path.read_text().replace("urllib3==2.8.0", "urllib3==2.7.0"))
    with pytest.raises(ValueError, match="dev/runtime"):
        contract(lock_root)


def test_committed_lock_record_matches_inputs_and_profiles():
    record = check()
    assert record["requires_python"] == ">=3.12,<3.15"
    assert json.loads((ROOT / RECORD).read_text()) == record

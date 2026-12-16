"""Real pinned scanner poison tests; no genuine credentials or network required."""

import json
import os
import secrets
import subprocess
import zipfile
from pathlib import Path

import pytest

from scripts.fetch_gitleaks import ROOT
from scripts.secret_scan import export_snapshot, run, scan, snapshot, verify_binary


@pytest.fixture
def scanner():
    value = os.environ.get("NETOS_GITLEAKS")
    if not value:
        pytest.skip("set NETOS_GITLEAKS to verified pinned scanner; mandatory in security CI")
    binary = Path(value).resolve()
    verify_binary(binary)
    return binary


def repo(path):
    path.mkdir()
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    return path


def commit(root):
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=canary",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "synthetic scanner regression",
        ],
        check=True,
    )


@pytest.mark.parametrize(
    "location",
    [
        "fixture.txt",
        "frontend/tests/fixtures/snapshot.json",
        "docs/qualification/canary/preservation.json",
        "tests/unit/test_console_api.py",
    ],
)
def test_canary_detected_even_in_exception_paths(scanner, tmp_path, location):
    source = tmp_path / "source"
    target = source / location
    target.parent.mkdir(parents=True)
    value = "NETOS_CANARY_" + secrets.token_hex(24)
    target.write_text(f'UPSTOX_ACCESS_TOKEN="{value}"\n')
    rows = scan(scanner, "dir", source, ROOT / ".gitleaks.toml", tmp_path)
    assert "netos-provider-credential" in {r["rule"] for r in rows}
    assert value not in json.dumps(rows)
    assert all(set(r) == {"rule", "file", "line", "commit"} for r in rows)
    assert not (tmp_path / "raw.json").exists()


def test_feed_url_and_private_key_detection(scanner, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    value = secrets.token_hex(24)
    marker = "PRIVATE" + " KEY"
    (source / "poison.txt").write_text(
        f"wss://feed.upstox.com/feed?code={value}\n"
        f"-----BEGIN {marker}-----\n" + "A" * 80 + f"\n-----END {marker}-----\n"
    )
    rows = scan(scanner, "dir", source, ROOT / ".gitleaks.toml", tmp_path)
    rules = {r["rule"] for r in rows}
    assert "netos-authenticated-feed-url" in rules
    assert "private-key" in rules
    assert value not in json.dumps(rows)


def test_reviewed_hash_exception_is_narrow(scanner, tmp_path):
    source = tmp_path / "source"
    path = source / "docs/qualification/canary/preservation.json"
    path.parent.mkdir(parents=True)
    value = secrets.token_hex(32)
    path.write_text(json.dumps({"frontend/public/api.js": value}, indent=2))
    assert not scan(scanner, "dir", source, ROOT / ".gitleaks.toml", tmp_path)
    path.write_text(f'UPSTOX_ACCESS_TOKEN="{value}"\n')
    assert scan(scanner, "dir", source, ROOT / ".gitleaks.toml", tmp_path)


def test_deleted_history_secret_still_blocks(scanner, tmp_path):
    root = repo(tmp_path / "repo")
    value = "NETOS_CANARY_" + secrets.token_hex(24)
    path = root / "poison.py"
    path.write_text(f'GROWW_API_SECRET="{value}"\n')
    commit(root)
    path.write_text("# removed canary\n")
    commit(root)
    result = run(scanner, root, [])
    assert not result["passed"]
    assert not result["findings"]["source"]
    assert result["findings"]["history"]
    assert value not in json.dumps(result)

    # A secret introduced only while resolving a merge must be inspected against
    # its parents, even after it has disappeared from the current tree.
    def git(*args):
        return (
            subprocess.check_output(
                [
                    "git",
                    "-C",
                    str(root),
                    "-c",
                    "user.name=canary",
                    "-c",
                    "user.email=test@example.invalid",
                    *args,
                ],
                stderr=subprocess.PIPE,
            )
            .decode()
            .strip()
        )

    branch = git("branch", "--show-current")
    git("checkout", "-qb", "side")
    (root / "side.txt").write_text("safe\n")
    commit(root)
    git("checkout", branch)
    (root / "main.txt").write_text("safe\n")
    commit(root)
    git("merge", "--no-commit", "--no-ff", "side")
    merged = root / "merge.py"
    merged.write_text(f'GROWW_API_SECRET="{value}"\n')
    commit(root)
    merge_head = git("rev-parse", "HEAD")
    merged.write_text("# removed merge-only canary\n")
    commit(root)
    result = run(scanner, root, [])
    assert not result["findings"]["source"]
    assert any(r["commit"] == merge_head for r in result["findings"]["history"])
    assert value not in json.dumps(result)


def test_ignored_credential_untouched_and_tracked_credential_refused(tmp_path):
    root = repo(tmp_path / "repo")
    (root / ".gitignore").write_text(".env\n")
    path = root / ".env"
    path.write_text("private-placeholder")
    before = path.stat().st_mtime_ns
    hashes = snapshot(root, tmp_path / "snapshot")
    assert ".env" not in hashes
    assert path.stat().st_mtime_ns == before
    subprocess.run(["git", "-C", str(root), "add", "-f", ".env"], check=True)
    with pytest.raises(ValueError, match="credential"):
        snapshot(root, tmp_path / "second")


@pytest.mark.parametrize("name", ["../escape", ".env", "sub/key.pem", "inner.zip"])
def test_export_unsafe_members_refused(tmp_path, name):
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as contents:
        contents.writestr(name, "harmless")
    with pytest.raises(ValueError):
        export_snapshot(archive, tmp_path / "out")


def test_poisoned_export_blocks(scanner, tmp_path):
    root = repo(tmp_path / "repo")
    (root / "safe.py").write_text("# safe\n")
    commit(root)
    archive = tmp_path / "export.zip"
    value = "NETOS_CANARY_" + secrets.token_hex(24)
    with zipfile.ZipFile(archive, "w") as contents:
        contents.writestr("app.py", f'GROWW_API_KEY="{value}"\n')
    result = run(scanner, root, [archive])
    assert not result["passed"]
    assert result["findings"]["export-0"]
    assert value not in json.dumps(result)


def test_wrong_scanner_refused(tmp_path):
    binary = tmp_path / "scanner"
    binary.write_bytes(b"not the scanner")
    with pytest.raises(ValueError, match="checksum"):
        verify_binary(binary)


def test_tool_failure_never_clean(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(ValueError, match="scanner error"):
        scan(Path("/usr/bin/false"), "dir", source, ROOT / ".gitleaks.toml", tmp_path)


def test_inline_suppression_cannot_hide_canary(scanner, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    value = "NETOS_CANARY_" + secrets.token_hex(24)
    (source / "poison.txt").write_text(f'GROWW_API_SECRET="{value}" # gitleaks:allow\n')
    assert scan(scanner, "dir", source, ROOT / ".gitleaks.toml", tmp_path)


def test_empty_assignments_do_not_consume_next_line(scanner, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "example").write_text("GROWW_API_KEY=\nGROWW_API_SECRET=\n")
    assert not scan(scanner, "dir", source, ROOT / ".gitleaks.toml", tmp_path)


def test_shallow_history_refused(scanner, tmp_path):
    root = repo(tmp_path / "original")
    (root / "safe.py").write_text("# safe\n")
    commit(root)
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth=1", root.as_uri(), str(shallow)], check=True)
    with pytest.raises(ValueError, match="complete reachable history"):
        run(scanner, shallow, [])

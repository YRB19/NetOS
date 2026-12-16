"""Native-Mac bootstrap faults; keys are TEST ONLY, never actual operator setup.

Successful cases declare a different *test* runtime UID to exercise the ceremony
under pytest's UID. They do not establish actual cross-user access denial.
"""

import json
import os
import pwd
import stat
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "tools/bootstrap_paper_operator.rb"
pytestmark = pytest.mark.skipif(
    sys.platform != "darwin" or not Path("/usr/bin/ruby").exists() or os.getuid() == 0,
    reason="non-root native Mac operator bootstrap",
)


def run_bootstrap(tmp_path, *, runtime_uid=None, private=None, export=None, operator="TEST-ONLY"):
    private = private or tmp_path / "TEST-ONLY-private"
    export = export or tmp_path / "TEST-ONLY-export"
    return subprocess.run(
        [
            "/usr/bin/ruby",
            "--disable-gems",
            str(SCRIPT),
            "--runtime-uid",
            str(os.getuid() + 1000 if runtime_uid is None else runtime_uid),
            "--operator-id",
            operator,
            "--private-root",
            str(private),
            "--export-root",
            str(export),
        ],
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
        capture_output=True,
        text=True,
        timeout=70,
    )


def test_runtime_login_refused_before_any_file_creation(tmp_path):
    result = run_bootstrap(tmp_path, runtime_uid=os.getuid())
    assert result.returncode == 2
    assert "runtime UID refused" in result.stderr
    assert result.stdout == "" and list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("which", ["private", "export"])
def test_existing_root_and_contents_never_changed(tmp_path, which):
    existing = tmp_path / ("TEST-ONLY-" + which)
    existing.mkdir(mode=0o700)
    sentinel = existing / "keep.txt"
    sentinel.write_text("preserve original evidence")
    result = run_bootstrap(tmp_path, **{which: existing})
    assert result.returncode == 2
    assert sentinel.read_text() == "preserve original evidence"
    assert list(tmp_path.iterdir()) == [existing]


def test_symlink_destination_refused_without_touching_target(tmp_path):
    target = tmp_path / "retained"
    target.mkdir()
    link = tmp_path / "TEST-ONLY-private"
    link.symlink_to(target, target_is_directory=True)
    result = run_bootstrap(tmp_path, private=link)
    assert result.returncode == 2
    assert list(target.iterdir()) == []
    assert not (tmp_path / "TEST-ONLY-export").exists()


def test_writable_ancestor_refused(tmp_path):
    parent = tmp_path / "writable"
    parent.mkdir(mode=0o700)
    parent.chmod(0o777)
    result = run_bootstrap(tmp_path, private=parent / "private")
    assert result.returncode == 2 and "writable ancestor" in result.stderr
    assert list(parent.iterdir()) == []


def test_allow_acl_requires_review_before_key_creation(tmp_path):
    parent = tmp_path / "acl-parent"
    parent.mkdir(mode=0o700)
    subprocess.run(
        [
            "/bin/chmod",
            "+a",
            f"user:{pwd.getpwuid(os.getuid()).pw_name} allow read,write,delete",
            str(parent),
        ],
        check=True,
        capture_output=True,
    )
    result = run_bootstrap(tmp_path, private=parent / "private")
    assert result.returncode == 2
    assert list(parent.iterdir()) == []
    assert not (tmp_path / "TEST-ONLY-export").exists()


@pytest.mark.parametrize("operator", ["", "bad/name", "line\nbreak"])
def test_invalid_operator_id_refused_without_mutation(tmp_path, operator):
    result = run_bootstrap(tmp_path, operator=operator)
    assert result.returncode == 2
    assert list(tmp_path.iterdir()) == []


def test_test_only_keypair_permissions_signature_and_no_overwrite(tmp_path):
    result = run_bootstrap(tmp_path)
    assert result.returncode == 0, result.stderr
    manifest = json.loads(result.stdout)
    private, export = tmp_path / "TEST-ONLY-private", tmp_path / "TEST-ONLY-export"
    key, public = private / "operator-private.pem", export / "operator-public.pem"
    assert stat.S_IMODE(private.stat().st_mode) == 0o700
    assert stat.S_IMODE((private / "retained-receipts").stat().st_mode) == 0o700
    assert stat.S_IMODE(key.stat().st_mode) == 0o600 and key.stat().st_nlink == 1
    assert stat.S_IMODE(export.stat().st_mode) == 0o755
    assert stat.S_IMODE(public.stat().st_mode) == 0o644
    assert stat.S_IMODE((export / "bootstrap.json").stat().st_mode) == 0o644
    assert manifest == json.loads((export / "bootstrap.json").read_text())
    for field in (
        "execution_allowed",
        "grants_created",
        "journal_heads_created",
        "runtime_access_denial_verified",
        "independent_retention_qualified",
    ):
        assert manifest[field] is False
    assert list((private / "retained-receipts").iterdir()) == []
    message, signature = tmp_path / "TEST-ONLY-message", tmp_path / "TEST-ONLY-signature"
    message.write_bytes(b"TEST-ONLY bootstrap compatibility challenge; no authority")
    subprocess.run(
        [
            "/usr/bin/openssl",
            "dgst",
            "-sha256",
            "-sign",
            str(key),
            "-out",
            str(signature),
            str(message),
        ],
        capture_output=True,
        check=True,
    )
    verify = subprocess.run(
        [
            "/usr/bin/openssl",
            "dgst",
            "-sha256",
            "-verify",
            str(public),
            "-signature",
            str(signature),
            str(message),
        ],
        capture_output=True,
    )
    assert verify.returncode == 0
    before = {str(p): (p.stat().st_ino, p.stat().st_mtime_ns) for p in tmp_path.rglob("*")}
    assert run_bootstrap(tmp_path).returncode == 2
    assert {str(p): (p.stat().st_ino, p.stat().st_mtime_ns) for p in tmp_path.rglob("*")} == before

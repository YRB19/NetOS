"""Canonical checker must prove a nonempty source scope before claiming it is clean."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from shared.arch_lint.cli import main

ROOT = Path(__file__).resolve().parents[2]


def write(root, name, source):
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source)


@pytest.mark.parametrize("kind", ["missing", "file", "empty", "unrecognized"])
def test_invalid_scope_never_passes(tmp_path, capsys, kind):
    root = tmp_path / "scope"
    if kind == "file":
        root.write_text("not a directory")
    elif kind != "missing":
        root.mkdir()
        if kind == "unrecognized":
            write(root, "tools/only.py", "# outside plane scope\n")
    assert main([str(root)]) == 2
    output = capsys.readouterr().out
    assert "PASSED" not in output
    assert "ERROR" in output


def test_default_root_is_independent_of_cwd(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main([]) == 0
    assert str(ROOT) in capsys.readouterr().out


@pytest.mark.parametrize(
    "source,expected",
    [
        ("import shared\n", 0),
        ("from risk_execution.broker import adapters\n", 1),
        ("this is not valid Python !\n", 2),
    ],
)
def test_module_cli_checks_requested_tree_from_another_cwd(tmp_path, source, expected):
    root = tmp_path / "repo"
    write(root, "data/source.py", source)
    environment = dict(os.environ, PYTHONPATH=str(ROOT))
    result = subprocess.run(
        [sys.executable, "-m", "shared.arch_lint.cli", str(root)],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
    )
    assert result.returncode == expected
    assert ("PASSED" in result.stdout) == (expected == 0)
    assert "Traceback" not in result.stderr


def test_cycle_fails_even_without_a_forbidden_plane_edge(tmp_path, capsys):
    write(tmp_path, "domain/a.py", "import domain.b\n")
    write(tmp_path, "domain/b.py", "import domain.a\n")
    assert main([str(tmp_path)]) == 1
    assert "Import cycle:" in capsys.readouterr().out


def test_extra_arguments_refused(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "shared.arch_lint.cli", str(ROOT), str(tmp_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "PASSED" not in result.stdout


@pytest.mark.parametrize("ancestor", ["build", ".venv", "node_modules"])
def test_exclusions_are_relative_to_the_requested_root(tmp_path, ancestor, capsys):
    root = tmp_path / ancestor / "requested-source"
    write(root, "research/bad.py", "import risk_execution.broker\n")
    assert main([str(root)]) == 1
    assert "VIOLATIONS" in capsys.readouterr().out


def test_only_excluded_sources_cannot_prove_a_clean_scope(tmp_path, capsys):
    write(tmp_path, "data/build/cached.py", "import risk_execution.broker\n")
    assert main([str(tmp_path)]) == 2
    assert "PASSED" not in capsys.readouterr().out

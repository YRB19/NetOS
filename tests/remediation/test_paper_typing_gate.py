"""Exercise the actual configured checker with bad quantities in each selected package."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def source_copy(tmp_path_factory):
    target = tmp_path_factory.mktemp("paper-typing")
    for package in ROOT.iterdir():
        if not (package / "__init__.py").is_file() or package.name in {
            "tests",
            "scripts",
            "tools",
            "indian_market_api_probe",
        }:
            continue
        for source in package.rglob("*.py"):
            destination = target / source.relative_to(ROOT)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
    shutil.copyfile(ROOT / "mypy-paper.ini", target / "mypy-paper.ini")
    return target


def check(root):
    environment = dict(os.environ)
    environment.pop("MYPYPATH", None)
    return subprocess.run(
        [sys.executable, "-m", "mypy", "--config-file", "mypy-paper.ini", "--no-incremental"],
        cwd=root,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_configured_paper_core_is_clean(source_copy):
    result = check(source_copy)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("package", ["domain", "shared", "markets", "risk_execution", "governance"])
def test_bad_quantity_in_unannotated_body_is_blocked(source_copy, package):
    poison = source_copy / package / "_typing_gate_canary.py"
    poison.write_text("""from domain.models.enums import Action
from domain.models.order_request import OrderRequest, OrderType


def forbidden_quantity():
    return OrderRequest(
        instrument_id="synthetic",
        side=Action.BUY,
        quantity="not-a-number",
        order_type=OrderType.MARKET,
        risk_decision_id="synthetic",
    )
""")
    try:
        result = check(source_copy)
    finally:
        poison.unlink()
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"{package}/_typing_gate_canary.py" in result.stdout
    assert "[arg-type]" in result.stdout
    assert "quantity" in result.stdout

"""Installed-artifact regressions; run in the separate distribution CI job.

NETOS_WHEEL, NETOS_SDIST and NETOS_INSTALLED_PYTHON select freshly built artifacts
and a clean venv. Every application probe uses -I outside the checkout so pytest's
repository-path setup cannot conceal missing installed modules or assets.
"""

import hashlib
import json
import os
import subprocess
import tarfile
import tomllib
import zipfile
from email.parser import Parser
from pathlib import Path

import pytest
from packaging.specifiers import SpecifierSet

from scripts.lock_dependencies import pins

ROOT = Path(__file__).resolve().parents[2]


def application_files():
    roots = [
        p
        for p in ROOT.iterdir()
        if (p / "__init__.py").is_file() and p.name not in {"tests", "scripts"}
    ]
    files = {
        p.relative_to(ROOT).as_posix(): p.read_bytes()
        for package in roots
        for p in package.rglob("*.py")
        if "__pycache__" not in p.parts
    }
    files.update(
        (p.relative_to(ROOT).as_posix(), p.read_bytes())
        for p in (ROOT / "frontend/public").iterdir()
        if p.suffix in {".html", ".css", ".js"}
    )
    return files


@pytest.fixture(scope="module")
def distribution():
    names = ("NETOS_WHEEL", "NETOS_SDIST", "NETOS_INSTALLED_PYTHON")
    values = [os.environ.get(name) for name in names]
    if not any(values):
        pytest.skip("requires the separate installed-distribution lane; see docs/distribution.md")
    assert all(values), f"set all of {names}"
    return tuple(Path(value).absolute() for value in values)


def probe(python, cwd, *args):
    result = subprocess.run(
        [str(python), "-I", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_wheel_has_every_application_file_and_only_public_assets(distribution):
    wheel, _, _ = distribution
    expected = application_files()
    with zipfile.ZipFile(wheel) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert len(names) == len(set(names))
        metadata = {
            "trading_system-0.1.0.dist-info/" + name
            for name in ("METADATA", "WHEEL", "top_level.txt", "RECORD")
        }
        assert {name for name in names if ".dist-info/" in name} == metadata
        actual = {name for name in names if ".dist-info/" not in name}
        assert actual == set(expected), {
            "missing": sorted(set(expected) - actual),
            "unexpected": sorted(actual - set(expected)),
        }
        for name, data in expected.items():
            assert archive.read(name) == data, name


def test_sdist_contains_application_sources_without_local_material(distribution):
    _, sdist, _ = distribution
    expected = application_files()
    with tarfile.open(sdist, "r:gz") as archive:
        members = [m for m in archive.getmembers() if m.isfile()]
        names = [Path(m.name).relative_to(Path(m.name).parts[0]).as_posix() for m in members]
        assert len(names) == len(set(names))
        allowed = set(expected) | {
            "README.md",
            "pyproject.toml",
            "MANIFEST.in",
            "PKG-INFO",
            "setup.cfg",
        }
        allowed.update(
            "trading_system.egg-info/" + name
            for name in (
                "PKG-INFO",
                "SOURCES.txt",
                "dependency_links.txt",
                "requires.txt",
                "top_level.txt",
            )
        )
        unexpected = set(names) - allowed
        assert not unexpected
        assert set(expected) <= set(names)
        for member, name in zip(members, names, strict=True):
            if name in expected:
                assert archive.extractfile(member).read() == expected[name], name


def test_all_installed_application_modules_import_outside_checkout(distribution, tmp_path):
    _, _, python = distribution
    modules = sorted(
        name.removesuffix(".py").replace("/", ".").removesuffix(".__init__")
        for name in application_files()
        if name.endswith(".py") and not name.endswith("/__main__.py")
    )
    script = """
import importlib, json, sys
from pathlib import Path
assert sys.prefix != sys.base_prefix, 'probe requires a clean virtual environment'
assert not __import__('site').ENABLE_USER_SITE
for name in json.loads(sys.argv[1]):
    module = importlib.import_module(name)
    assert Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()), name
print(len(json.loads(sys.argv[1])))
"""
    assert int(probe(python, tmp_path, "-c", script, json.dumps(modules))) == len(modules)


def test_installed_console_serves_unchanged_assets_read_only(distribution, tmp_path):
    _, _, python = distribution
    assets = {
        Path(name).name: hashlib.sha256(data).hexdigest()
        for name, data in application_files().items()
        if name.startswith("frontend/public/")
    }
    script = """
import hashlib, http.client, json, threading, sys
from pathlib import Path
from console_api.errors import ApiError
from console_api.server import make_server
root = Path('empty-artifacts')
root.mkdir()
try:
    make_server(root, host='0.0.0.0', port=0)
except ApiError as error:
    assert error.code == 'NON_LOOPBACK_BIND_REFUSED'
else:
    raise AssertionError('non-loopback bind accepted')
server = make_server(root, port=0)
worker = threading.Thread(target=server.serve_forever, daemon=True)
worker.start()
def request(method, path, headers=None):
    connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    try:
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        return response.status, response.read(), dict(response.getheaders())
    finally:
        connection.close()
try:
    for name, expected in json.loads(sys.argv[1]).items():
        status, body, headers = request('GET', '/' if name == 'index.html' else '/' + name)
        assert status == 200, (name, status)
        assert hashlib.sha256(body).hexdigest() == expected, name
        assert "default-src 'none'" in headers['Content-Security-Policy']
    assert request('GET', '/api/health')[0] == 200
    assert request('POST', '/api/health')[0] == 405
    assert request('GET', '/%2e%2e/console_api/server.py')[0] == 404
    assert request('GET', '/', {'Host': 'example.invalid'})[0] == 403
    assert not list(root.iterdir()), 'read-only console mutated the artifact root'
finally:
    server.shutdown()
    server.server_close()
    worker.join(timeout=5)
"""
    probe(python, tmp_path, "-c", script, json.dumps(assets))


def test_installed_console_module_entry_point(distribution, tmp_path):
    _, _, python = distribution
    assert "read-only" in probe(python, tmp_path, "-m", "console_api", "--help")


def test_distribution_pins_runtime_and_bounds_python(distribution):
    wheel, _, _ = distribution
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    with zipfile.ZipFile(wheel) as archive:
        metadata = Parser().parsestr(
            archive.read("trading_system-0.1.0.dist-info/METADATA").decode()
        )
    assert set(metadata.get_all("Requires-Dist")) == set(project["dependencies"]) | {
        f'{requirement}; extra == "dev"' for requirement in project["optional-dependencies"]["dev"]
    }
    support = SpecifierSet(metadata["Requires-Python"])
    assert all(v in support for v in ("3.12.0", "3.13.0", "3.14.0"))
    assert all(v not in support for v in ("3.11.9", "3.15.0", "4.0.0"))


def test_installed_dependency_closure_matches_runtime_lock(distribution, tmp_path):
    _, _, python = distribution
    actual = json.loads(
        probe(
            python,
            tmp_path,
            "-c",
            "import importlib.metadata as m, json, re; "
            "print(json.dumps({re.sub(r'[-_.]+', '-', d.metadata['Name']).lower(): d.version "
            "for d in m.distributions()}))",
        )
    )
    actual.pop("pip")  # Interpreter-provided bootstrap, outside the application lock.
    assert actual.pop("trading-system") == "0.1.0"
    assert actual == pins((ROOT / "requirements/runtime.txt").read_text())

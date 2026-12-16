"""Regenerate or check reviewed pip hash locks; no installation or trading capability."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = "uv 0.11.25"
INPUTS = ("pyproject.toml", "requirements/build.in")
LOCKS = tuple(f"requirements/{profile}.txt" for profile in ("runtime", "dev", "build"))
RECORD = "requirements/lock-metadata.json"
PIN = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]*)==([0-9][A-Za-z0-9.!+_-]*)")
HASH = re.compile(r"--hash=sha256:[0-9a-f]{64}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pins(text):
    """Only exact registry versions with SHA-256 hashes; no URLs or pip options."""
    result = {}
    for row in text.replace("\\\n", " ").splitlines():
        row = row.strip()
        if not row or row.startswith("#"):
            continue
        match = PIN.match(row)
        if not match:
            raise ValueError("lock requires exact registry pins")
        name, version = match.groups()
        name = re.sub(r"[-_.]+", "-", name).lower()
        rest = row[match.end() :].strip()
        hash_start = rest.find("--hash=")
        marker = rest[:hash_start].strip() if hash_start >= 0 else ""
        hashes = rest[hash_start:].split() if hash_start >= 0 else []
        if (
            not hashes
            or any(not HASH.fullmatch(h) for h in hashes)
            or (marker and not marker.startswith(";"))
            or name in result
        ):
            raise ValueError("invalid, duplicate or unhashed lock entry")
        result[name] = version
    if not result:
        raise ValueError("empty lock")
    return result


def contract(root):
    project = tomllib.loads((root / "pyproject.toml").read_text())
    profiles = {Path(n).stem: pins((root / n).read_text()) for n in LOCKS}
    expected = {
        "runtime": project["project"]["dependencies"],
        "dev": project["project"]["optional-dependencies"]["dev"],
        "build": project["build-system"]["requires"],
    }
    for profile, declarations in expected.items():
        for declaration in declarations:
            match = PIN.fullmatch(declaration)
            if not match:
                raise ValueError("direct dependencies must be exactly pinned")
            name, version = match.groups()
            name = re.sub(r"[-_.]+", "-", name).lower()
            if profiles[profile].get(name) != version:
                raise ValueError(f"{profile} lock disagrees with declared dependency {name}")
    for name, version in profiles["runtime"].items():
        if profiles["dev"].get(name) != version:
            raise ValueError("dev/runtime dependency versions differ")
    for name in profiles["build"].keys() & profiles["dev"].keys():
        if profiles["build"][name] != profiles["dev"][name]:
            raise ValueError("build/dev shared dependency versions differ")
    return {
        "schema": "netos-dependency-locks-v1",
        "compiler": COMPILER,
        "resolution": "universal, minimum Python 3.12, registry wheels only at installation",
        "requires_python": project["project"]["requires-python"],
        "sha256": {n: digest(root / n) for n in (*INPUTS, *LOCKS)},
    }


def check(root=ROOT):
    actual = contract(root)
    if json.loads((root / RECORD).read_text()) != actual:
        raise ValueError("dependency inputs or locks changed; review and regenerate together")
    return actual


def write(*, upgrade=False, root=ROOT):
    version = subprocess.check_output(["uv", "--version"], text=True).split(" (")[0]
    if version != COMPILER:
        raise ValueError(f"regeneration requires {COMPILER}")
    with tempfile.TemporaryDirectory(prefix="netos-dependency-locks-") as temp:
        staged = {}
        for name in LOCKS:
            profile = Path(name).stem
            source = "requirements/build.in" if profile == "build" else "pyproject.toml"
            output = Path(temp) / Path(name).name
            command = [
                "uv",
                "pip",
                "compile",
                source,
                "--universal",
                "--python-version",
                "3.12",
                "--generate-hashes",
                "--no-header",
                "--no-annotate",
                "--no-build",
                "--output-file",
                str(output),
                "--quiet",
            ]
            if profile == "dev":
                command += ["--extra", "dev", "--constraint", str(staged["runtime"])]
            if profile == "build":
                command += ["--constraint", str(staged["dev"])]
            if not upgrade and (root / name).exists():
                command += ["--constraint", str(root / name)]
            subprocess.run(command, cwd=root, check=True)
            pins(output.read_text())
            staged[profile] = output
        for name in LOCKS:
            (root / name).write_bytes(staged[Path(name).stem].read_bytes())
    record = contract(root)
    (root / RECORD).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    check(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="resolve and record reviewed locks")
    parser.add_argument(
        "--upgrade", action="store_true", help="allow transitive upgrades with --write"
    )
    args = parser.parse_args()
    if args.upgrade and not args.write:
        parser.error("--upgrade requires --write")
    if args.write:
        write(upgrade=args.upgrade)
    else:
        check()
    print("Dependency lock contract verified (no installation performed).")


if __name__ == "__main__":
    main()

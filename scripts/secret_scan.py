"""Offline, redacted source/history/export secret gate; never reads ignored credentials."""

import argparse
import json
import os
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from scripts.fetch_gitleaks import ROOT, release, sha

MAX_FILE = 16 * 1024 * 1024
MAX_EXPORT = 128 * 1024 * 1024


def safe_name(name):
    path = PurePosixPath(name)
    if (
        not name
        or path.is_absolute()
        or ".." in path.parts
        or "\\" in name
        or any(ord(c) < 32 for c in name)
    ):
        raise ValueError("unsafe source/export path")
    return path


def permitted(name):
    path = safe_name(name)
    for part in path.parts:
        if (
            part in {".git", ".venv", "venv", "__pycache__", ".demo-artifacts", "node_modules"}
            or (part.startswith(".env") and part not in {".env.example", ".env.sample"})
            or part.endswith((".pem", ".key", ".p12", ".pfx"))
        ):
            raise ValueError("credential/cache path refused")
    if "data/live/captures" in path.as_posix():
        raise ValueError("private capture path refused")
    return path


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, check=False, timeout=120
    )
    if result.returncode:
        raise ValueError("Git inspection failed")
    return result.stdout


def verify_binary(binary):
    version, pin = release()
    if sha(binary.read_bytes()) != pin["binary_sha256"]:
        raise ValueError("scanner binary checksum mismatch")
    result = subprocess.run([str(binary), "version"], capture_output=True, timeout=10)
    if result.returncode or result.stdout.decode().strip() != version:
        raise ValueError("scanner version mismatch")
    return version


def scan(binary, mode, source, config, temporary, *, history=False):
    report = temporary / "raw.json"
    report.unlink(missing_ok=True)
    ignore = temporary / "empty-ignore"
    ignore.write_text("")
    command = [
        str(binary),
        mode,
        str(source),
        "--config",
        str(config),
        "--redact=100",
        "--no-banner",
        "--no-color",
        "--ignore-gitleaks-allow",
        "--gitleaks-ignore-path",
        str(ignore),
        "--report-format",
        "json",
        "--report-path",
        str(report),
        "--max-decode-depth",
        "2",
    ]
    if history:
        # Include merge resolutions against each parent, not just linear patches.
        command += ["--log-opts=--all --full-history -m"]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITLEAKS_")}
    result = subprocess.run(command, capture_output=True, env=env, timeout=300)
    if result.returncode not in (0, 1) or not report.is_file():
        raise ValueError("scanner error or missing report")
    rows = json.loads(report.read_text())
    report.unlink()
    if not isinstance(rows, list) or bool(rows) != bool(result.returncode):
        raise ValueError("inconsistent scanner verdict")
    findings = []
    for row in rows:
        name = row["File"]
        if mode == "dir":
            name = str(Path(name).relative_to(source))
        safe_name(name)
        findings.append(
            {
                "rule": row["RuleID"],
                "file": name,
                "line": row["StartLine"],
                "commit": row.get("Commit", ""),
            }
        )
    return findings


def snapshot(root, destination):
    names = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    hashes = {}
    for raw in sorted(set(names.split(b"\0")) - {b""}):
        name = raw.decode("utf-8")
        relative = permitted(name)
        path = root.joinpath(*relative.parts)
        if any(parent.is_symlink() for parent in [path, *path.parents] if parent != root):
            raise ValueError("source symlink refused")
        if not path.is_file() or path.stat().st_size > MAX_FILE:
            raise ValueError("missing or oversized source")
        data = path.read_bytes()
        hashes[name] = sha(data)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if not hashes:
        raise ValueError("empty source scope")
    return hashes


def export_snapshot(archive, destination):
    """Inspect file members explicitly, without archive extraction or following links."""
    total = 0
    seen = set()

    def write(name, size, read):
        nonlocal total
        path = permitted(name)
        total += size
        if size > MAX_FILE or total > MAX_EXPORT or name in seen:
            raise ValueError("oversized/duplicate export member")
        if path.suffix in {".zip", ".whl", ".gz", ".tgz", ".7z"}:
            raise ValueError("nested export archive refused")
        seen.add(name)
        data = read()
        if len(data) != size:
            raise ValueError("incomplete export member")
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as contents:
            for item in contents.infolist():
                if item.is_dir():
                    permitted(item.filename)
                    continue
                if (item.external_attr >> 16) & 0o170000 not in (0, 0o100000):
                    raise ValueError("export special member refused")
                write(item.filename, item.file_size, lambda i=item: contents.read(i))
    else:
        with tarfile.open(archive, "r:gz") as contents:
            for item in contents:
                if item.isdir():
                    permitted(item.name)
                    continue
                if not item.isfile():
                    raise ValueError("export special member refused")
                write(item.name, item.size, lambda i=item: contents.extractfile(i).read())
    if not seen:
        raise ValueError("empty export")
    return len(seen)


def run(binary, root, exports):
    version = verify_binary(binary)
    if git(root, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("complete reachable history required")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    refs = git(root, "show-ref", "--head")
    config = ROOT / ".gitleaks.toml"
    config_hash = sha(config.read_bytes())
    with tempfile.TemporaryDirectory(prefix="netos-secret-scan-") as temp:
        temporary = Path(temp)
        source = temporary / "source"
        hashes = snapshot(root, source)
        findings = {"source": scan(binary, "dir", source, config, temporary)}
        findings["history"] = scan(binary, "git", root, config, temporary, history=True)
        artifacts = []
        for index, archive in enumerate(exports):
            data_hash = sha(archive.read_bytes())
            target = temporary / f"export-{index}"
            count = export_snapshot(archive, target)
            findings[f"export-{index}"] = scan(binary, "dir", target, config, temporary)
            if data_hash != sha(archive.read_bytes()):
                raise ValueError("export changed during scan")
            artifacts.append({"sha256": data_hash, "files": count})
        if (
            hashes != snapshot(root, temporary / "after")
            or head != git(root, "rev-parse", "HEAD").decode().strip()
            or refs != git(root, "show-ref", "--head")
            or config_hash != sha(config.read_bytes())
        ):
            raise ValueError("source changed during scan")
    return {
        "schema": "netos-secret-scan-v1",
        "scanner": version,
        "head": head,
        "source_files": len(hashes),
        "source_sha256": hashes,
        "config_sha256": config_hash,
        "exports": artifacts,
        "findings": findings,
        "passed": not any(findings.values()),
        "scope": "nonignored working source; all reachable Git patches; supplied exports",
        "credential_rotation_verified": False,
        "paper_execution_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--export", dest="exports", action="append", type=Path, default=[])
    args = parser.parse_args()
    try:
        result = run(args.binary.resolve(), ROOT, args.exports)
        # Exclusive creation prevents overwriting retained qualifications.
        with args.report.open("x") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    except Exception:
        print("Secret gate ERROR: no clean verdict; inspect tool/setup/input integrity.")
        return 2
    print(f"Secret gate {'PASS' if result['passed'] else 'FAIL'}; redacted report written.")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

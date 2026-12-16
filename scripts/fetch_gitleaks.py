"""Explicit official download; normal secret scans remain offline."""

import argparse
import hashlib
import io
import json
import platform
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def release():
    manifest = json.loads((ROOT / "tools/gitleaks-release.json").read_text())
    key = {("Darwin", "arm64"): "darwin_arm64", ("Linux", "x86_64"): "linux_x64"}.get(
        (platform.system(), platform.machine())
    )
    if key not in manifest["platforms"]:
        raise ValueError("unsupported scanner platform")
    return manifest["version"], manifest["platforms"][key]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch(destination):
    version, pin = release()
    url = f"https://github.com/gitleaks/gitleaks/releases/download/v{version}/{pin['archive']}?download=1"
    with urllib.request.urlopen(url, timeout=30) as response:
        data = response.read(32 * 1024 * 1024 + 1)
    if sha(data) != pin["archive_sha256"]:
        raise ValueError("scanner archive checksum mismatch")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        member = archive.getmember("gitleaks")
        if not member.isfile() or member.size > 32 * 1024 * 1024:
            raise ValueError("invalid scanner archive member")
        binary = archive.extractfile(member).read()
    if sha(binary) != pin["binary_sha256"]:
        raise ValueError("scanner binary checksum mismatch")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream:
        stream.write(binary)
    destination.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        fetch(args.destination)
    except Exception:
        parser.exit(2, "scanner download failed; no verified scanner installed\n")
    print("Verified pinned scanner installed")

"""Local TEST-ONLY TSA. Its receipts exercise crypto, never establish independent evidence."""

import subprocess
from pathlib import Path


def openssl(*args):
    result = subprocess.run(
        ["openssl", *map(str, args)], capture_output=True, check=True, timeout=20
    )
    return result.stdout


class TestTimestampAuthority:
    __test__ = False

    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.ca = root / "ca.pem"
        openssl(
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "2",
            "-subj",
            "/CN=NetOS TEST ONLY Root",
            "-keyout",
            root / "ca.key",
            "-out",
            self.ca,
            "-addext",
            "basicConstraints=critical,CA:TRUE",
        )
        openssl(
            "req",
            "-new",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-subj",
            "/CN=NetOS TEST ONLY TSA",
            "-keyout",
            root / "tsa.key",
            "-out",
            root / "tsa.csr",
        )
        ext = root / "tsa.ext"
        ext.write_text(
            "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
            "extendedKeyUsage=critical,timeStamping\n"
        )
        openssl(
            "x509",
            "-req",
            "-in",
            root / "tsa.csr",
            "-CA",
            self.ca,
            "-CAkey",
            root / "ca.key",
            "-CAcreateserial",
            "-days",
            "2",
            "-extfile",
            ext,
            "-out",
            root / "tsa.pem",
        )
        (root / "serial").write_text("01\n")
        self.config = root / "tsa.cnf"
        self.config.write_text(
            f"[tsa]\ndefault_tsa=tsa_config\n[tsa_config]\nserial={root}/serial\n"
            f"signer_cert={root}/tsa.pem\ncerts={self.ca}\nsigner_key={root}/tsa.key\n"
            "signer_digest=sha256\ndefault_policy=1.2.3.4.1\ndigests=sha256\n"
            "accuracy=secs:1, millisecs:500, microsecs:100\nclock_precision_digits=6\n"
            "ordering=yes\ntsa_name=yes\ness_cert_id_chain=yes\ness_cert_id_alg=sha256\n"
        )

    def respond(self, query: bytes) -> bytes:
        path = self.root / "query.tsq"
        path.write_bytes(query)
        return openssl("ts", "-reply", "-config", self.config, "-queryfile", path)

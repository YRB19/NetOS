"""Single CLI for ADR-6 rules and cycles: python -m shared.arch_lint.cli [ROOT].

Exit 0: clean recognized source. Exit 1: rule/cycle violations. Exit 2: invalid
arguments, missing/empty scope or unreadable/unparsable source. Scanned modules
are parsed, never imported. This static check is not runtime access control.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from shared.arch_lint.api import check_import_graph


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[2])
    root = parser.parse_args(argv).root
    try:
        root = root.resolve()
        violations = check_import_graph(root)
    except (OSError, ValueError, SyntaxError, RuntimeError) as exc:
        print(f"ADR-6 import-isolation check: ERROR ({type(exc).__name__}); no clean verdict")
        return 2
    if not violations:
        print(f"ADR-6 import-isolation check: PASSED (0 violations) — scanned {root}")
        return 0

    print(f"ADR-6 import-isolation check: VIOLATIONS ({len(violations)} issue(s))\n")
    for violation in violations:
        print(violation)
        print()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

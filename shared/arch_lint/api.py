"""Canonical dependency-rule and cycle check; no execution of scanned modules."""

from pathlib import Path

from shared.arch_lint.checker import (
    KNOWN_TOP_LEVEL_PACKAGES,
    _iter_python_files,
    scan_directory,
)
from shared.arch_lint.graph import build_graph, find_cycles


def check_import_graph(repo_root: str | Path) -> list[str]:
    """Return rule/cycle violations; reject invalid or empty plane-source scopes.

    The existing scanner, rule set and graph resolution remain authoritative.
    At least one recognized first-party module is required for a clean verdict.
    Filesystem, decoding and parsing errors propagate to the caller.
    """
    root = Path(repo_root).resolve()
    if not root.is_dir():
        raise ValueError("scan root must be an existing directory")
    if not any(
        path.relative_to(root).parts[0] in KNOWN_TOP_LEVEL_PACKAGES
        for path in _iter_python_files(root)
    ):
        raise ValueError("scan root contains no recognized plane source")
    graph = build_graph(root)
    return [str(v) for v in scan_directory(root)] + [
        "Import cycle: " + " -> ".join(cycle) for cycle in find_cycles(graph)
    ]

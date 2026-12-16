# One architecture checker (ADR-69)

Run `python -m shared.arch_lint.cli [ROOT]`. With no argument it scans the source root
containing the module’s first-party packages, independently of the current directory. An explicit root is useful
for static checks of a separate source tree. The Python API is
`shared.arch_lint.api.check_import_graph(root)`, returning the same list of rule/cycle
messages formerly returned by the two wrappers. It propagates invalid-scope, file and
parse errors to its caller. No third-party dependency or network is needed.

Exit 0 means no violation in a nonempty recognized first-party source scope. Exit 1 means
forbidden imports or cycles were found. Exit 2 means bad arguments, missing/nondirectory
or empty/unrecognized scope, unreadable source or parsing failure. The CLI never treats
those errors as a clean check or prints scanned source in a traceback.

The former `scripts/check_import_graph.py` and `tools/check_import_graph.py` are removed;
migrate invocations and imports to the command/API above. The cumulative source delta
lists both required deletions alongside the three previous legacy console deletions.
Removal uses `git rm` (only these new deletions are staged); the preceding dirty source
and documentation work remains unstaged and is not committed or overwritten. Retained
historical documents/results keep their original invocation records.

The rule definitions are byte-identical. Rule scanning applies its existing excluded names
relative to the requested root, so an ancestor named `build`, `.venv` or `node_modules`
cannot hide the requested source. Empty-scope validation uses that eligible source scope.
The graph module changes its
usage docstring only; its package set, resolution and cycle algorithm are unchanged.
Archived pre-change commands were reconstructed from HEAD and checked against checkpoint
hashes: all three produced identical clean/forbidden/cycle results, preserved by the new
command. All three previously accepted a missing root with exit 0; the new command refuses
it. Existing boundary poison tests move to the canonical API, retaining their assertions.
A separate dependency-free CI job runs the canonical command and unittest boundary poisons
independently of inherited global lint debt. Other test jobs use the same command.

This consolidates enforcement; it does not expand the static analyzer's claims. Recognized
package names and excluded-directory names remain unchanged. A nonempty partial tree is still a partial
scope, not proof of a complete checkout. Existing absolute-import extraction and graph
resolution do not prove every relative/dynamic import or runtime access-control boundary.
It does not establish operator identity, credential isolation, permission, feed validity,
profitability or paper-session readiness. Qualify new component source hashes before
operator activation; do not rewrite old bound artifacts to match new code.

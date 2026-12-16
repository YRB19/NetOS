# Blocking paper-core typing (ADR-70)

Run `python -m mypy --config-file mypy-paper.ini` with the reviewed hashed development
environment. The selected 91-file scope is domain, shared, markets, risk_execution and
governance. Unlike the preceding 47-file advisory invocation, it checks unannotated
function bodies and reports missing imports. Unused-ignore detection remains enabled;
no new ignores, excluded files or disabled error codes are introduced to obtain a pass.

The independent blocking CI matrix installs hash-checked development tools, runs this
command and executes `tests/remediation/test_paper_typing_gate.py` on supported Python
minors. These actual-checker tests copy the application code and configuration: clean
source passes; a string quantity inside an unannotated function must fail from each
selected family. Existing lint debt cannot prevent the separate type job from running.
The former advisory CI step is also replaced by this command with no continue-on-error.
Hosted execution is not inferred from local results.

The initial 54 errors are state/container inference and narrowing problems, not 54
reproduced trading defects. Explicit types describe existing serialized envelopes and
broker statuses. Disjoint local variables replace conflicting inferred names. Ten precise
casts reflect facts already established by event/fill checks, quarantine filtering,
validated account phases/ownership markers, non-None cost-basis branches and accepted quote
policy. No cast supplies missing runtime validation. The durable broker's nonoptional
lease annotation describes its existing mandatory owner check. The source fingerprint's
explicit None-module guard rejects the same input already rejected by its path guard.
Two obsolete type ignores are removed.

Accounting arithmetic, order/quote/authority guards, journal schema fields, policy versions,
serialization and financial thresholds remain authoritative. An AST comparison normalizes
the reviewed typing constructs, local aliases and equivalent missing-module guard before
comparing all ten changed modules. It is structural evidence, not proof of behavior for
every input; runtime/recovery and installed-artifact tests remain necessary.

This is gradual typing, not full-repository strict coverage. Many unannotated signatures
still accept Any, validated JSON boundaries remain dynamic and static casts are trusted
postconditions rather than runtime checks. Research, orchestration, transport, console and
other source families are not newly selected by this gate; imports may still be followed.
No increase in autonomy, new risk settings, credential access, operator setup or paper
activation. New source hashes require new approved component bindings; preserve old
records and qualifications unchanged.

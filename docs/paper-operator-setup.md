# Actual paper operator setup — 14 December 2026

The owner selected **SUNPHARMA on NSE**, INR 10,000 virtual cash and the seven
limits in the [selection record](operator-paper-session-proposal.json). The
[component review](operator-paper-configuration-review.json) now contains concrete
constructor-validated strategy, risk, sizing, broker, mapper, quality, fee,
intraday, supervision and operating payloads. It is **unsigned and non-executable**.
The owner subsequently approved the remaining reviewed values. Preserve that
decision and the frozen review SHA-256 in the
[selection record](operator-paper-configuration-selection.json). Approval selects
values; actual operator/account binding and signed authority remain incomplete.

## Completed local preparation

Create the actual runtime directories under
`/Users/yoboxo/Library/Application Support/NetOS`: `controls`, `account-registry`,
`ledger` and `monitor-receipts`. All four are empty, canonical, UID 502 owned and
mode 0700. Their initial `ls -lde` listings contain no ACL entries. Record
path/device/inode/UID, free space and initial permission observations in
`build/operator-feed-preparation-20261214/root-preparation.json`. No journal,
control history, key, account binding or session marker is initialized. No existing
permissions are changed. The worksheet records the observed Darwin/arm64 runtime
user `yoboxo`; this is not a choice of signing identity or evidence of isolation.

Download the current public [Upstox BOD master](https://upstox.com/developer/api-documentation/instruments/)
without credentials. SUNPHARMA resolves uniquely to `NSE_EQ|INE044A01036`, lot 1,
normal equity and CAS eligible. Its JSON tick is `10.0`; the same-key current CSV
crosscheck is `0.1`. Use **INR 0.10** in this specific review, rather than the
synthetic tests' INR 0.05. CSV is deprecated and is a corroborating observation,
not the future primary loader or proof of all segments' units. Refresh metadata
before a dated run; BOD eligibility does not establish current continuous-market
status. Retain both original compressed masters, HTTP metadata and SHA-256 receipts
locally. The earlier RELIANCE lookup remains diagnostic evidence only.

## Concrete review and capacity boundary

The candidate date is **15 December**, with the existing proposed 09:15 opening,
11:00 final signal and 11:00:05 entry cutoff (India time). The owner selected the
[CAS closeout amendment](operator-paper-session-cas-amendment.json): liquidation
at **15:05**, flatness **before 15:10**, and authorization expiry at **15:15 IST**.
This supersedes the frozen review’s 15:15 liquidation / 15:20 flat times; preserve
that historical review and rebind affected hashes before signing. Upstox documents
[CTS_CLOSE around 15:15](https://upstox.com/developer/api-documentation/appendix/market-status/).
Actual source status still governs. The date is a reference, not a scheduled or authorized session.
Regenerate all dated components if the gates remain unresolved; never move the
opening range into a later part of the day or backfill bars into earlier decisions.

The selected review uses 2 shares as an additional order authorization ceiling, 1-second
modeled latency, 10 bps adverse slippage, 10% displayed-depth participation and a
30-second order TTL. These are uncalibrated simulation assumptions. Risk selects
50% position/gross exposure, no leverage above equity, at most four orders per
60 seconds, and a total-equity-loss fractional backstop. The independently bound
INR 200 daily loss latch remains active. The INR 500 drawdown threshold remains a
manual review of independently retained account closeouts before another grant;
it is not silently converted into an automatic fraction.

Selected operating values are 22,500 seconds, 128 actions, a 5-second fence-to-cancel
budget, 10-second action timeout, 0.5-second heartbeat, monitor progress/response
timeouts of 5/1 seconds, 100,000 monitor checks, 64 record/check reserves,
512 KiB history reserve and 1 GiB filesystem reserve. Constructors validate
these values against the actual empty roots, including root pins. No actual
monitor or dispatcher is launched, and no timing/throughput claim follows.

**Capacity still needs actual evidence.** Feed, risk and settlement histories have
512-record hard caps. A 128-action envelope is a bounded rehearsal, not a full-day
high-frequency feed capacity qualification. Before entering, replay the qualified
retained input schedule through the exact composition and measure records, bytes,
monitor checks and closeout reserves. Record input selection prospectively; do not
select ticks by their eventual outcome. Refuse entry if capacity cannot cover the
experiment and its closeout. Exhaustion may leave a residual paper position; retain
it truthfully and block another session pending review.

## Remaining source and operator steps

1. Resolve the two clock guarantees in the [feed checklist](provider-qualification/upstox-clock-contract.md).
   The current mapper still emits no qualified source book time or finalized
   minutes. A source-only quote policy cannot change that fact. Keep the existing
   private-data permission confirmation; it need not be requested again.
2. The owner approved the reviewed component values and then requested creation
   of the isolated signer/receipt setup when asked for integration metadata.
   Do not assume an existing deployment from the preceding answer. Establish the
   operator signing identity and **public** verification key using the bootstrap below.
   Keep the private signing key inaccessible to the runtime identity. A sibling
   directory owned by the same UID does not meet that requirement. A separate
   operator account or offline signing host is a candidate arrangement, not a
   qualified deployment. Do not place a private key or token in this repository.
3. Choose independently retained control/account receipt heads and a coherent
   rollback procedure. Restoring an old local backup cannot reset those trusted
   minima; do not recreate missing histories or invent initial head values.
4. Reconstruct and bind the actual components **with** the public key and
   `AccountLedgerPolicy`, regenerate dated hashes, obtain the operator-signed
   AUTHORIZE and account/root/session mapping, and provision via the existing
   explicit APIs in the [preflight guide](paper-operator-preflight.md).
   The review's incomplete hashes omit account binding and **must not be signed**.
5. Run actual read-only preflight, host STOP/cancellation and fresh-process
   recovery, then a source-qualified bounded rehearsal. Retain exact accounting,
   partial fills, timing and residual positions. Local preparation and constructor
   validation do not authorize an entry or establish paper profitability.

The runtime roots can now be used for the eventual approved setup. Source facts,
signing custody and independent retention remain necessary external inputs; this
preparation does not substitute manufactured evidence for them.

## Prepared operator bootstrap — one local administrator step

Creating the separate account requires local macOS administrator authentication.
The observed `sudo -n true` returns `a password is required`; no account or actual
signing key has been created by this process. Use Apple's
[Add a user on Mac](https://support.apple.com/en-gb/guide/mac-help/mchl3e281fc9/26/mac/26)
flow: **System Settings → Users & Groups → Add User**, type **Standard**, account
name **`netosoperator`**. Authenticate locally, then log in as that new user.
On the latest attempt, this chat opens **Users & Groups → Add User** and observes
the native **Unlock** password sheet. Complete that authentication locally, choose
**Standard**, use account name **`netosoperator`**, and choose/confirm its password
yourself. No account has been created yet. After logging into it, run the verified
bootstrap block below. Neither password belongs in chat. This local action is
required by macOS; repeating approval of the paper settings cannot unlock it.

In its Terminal, paste the following block. It copies the helper into a fresh
operator-owned directory, checks its independently recorded digest, and runs it
with system tools and a clean environment. Existing destinations are refused.
The shared source is only an untrusted transfer copy until the local digest check
passes. No project or Homebrew interpreter is used: this Mac's Xcode Python has
a group-writable `/Applications` ancestor and fails the stricter trust check.
The native Mac bootstrap uses the observed system Ruby 2.6.10 and LibreSSL 3.3.6;
it adds no dependency to the trading runtime.

```zsh
/bin/zsh -f <<'NETOS_OPERATOR_SETUP'
set -euo pipefail
umask 077
[[ $(/usr/bin/id -un) == netosoperator && $UID != 502 && $UID != 0 ]]
netos_bootstrap_dir="$HOME/NetOS-Operator-Bootstrap-20261214"
/bin/mkdir -m 700 "$netos_bootstrap_dir"
/bin/cp /Users/Shared/NetOS-operator-bootstrap-20261214.rb "$netos_bootstrap_dir/bootstrap.rb"
/bin/chmod 700 "$netos_bootstrap_dir/bootstrap.rb"
netos_bootstrap_hash=$(/usr/bin/shasum -a 256 "$netos_bootstrap_dir/bootstrap.rb")
[[ ${netos_bootstrap_hash%% *} == ccdf62c6921d9b0051dd58bfb0a08995caba238304584d479c8dd27e504fef9c ]]
/usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/ruby --disable-gems \
  "$netos_bootstrap_dir/bootstrap.rb" \
  --runtime-uid 502 --operator-id netos-operator \
  --private-root "$HOME/NetOS-Paper-Operator" \
  --export-root /Users/Shared/NetOS-Operator-netosoperator
NETOS_OPERATOR_SETUP
```

The helper refuses UID 502, root, changed effective UID, existing paths, unsafe
ancestor ownership/write permissions, allow/unknown ACL entries and untrusted
native executable paths. It removes ACLs only from its newly created directories,
generates RSA-3072 matching the existing SHA-256 signing contract, keeps private
key/receipt roots 0700 and the key 0600, and publishes only the 0644 public key
and bootstrap metadata beneath an operator-owned 0755 export root. It creates
no grant, journal head or session and never overwrites a prior ceremony.

After successful bootstrap, return to the normal trading login and continue this
chat. The public integration record will be
`/Users/Shared/NetOS-Operator-netosoperator/bootstrap.json`. Next verify its actual
UID/ACLs and prove that UID 502 cannot read the private key or modify the operator
store/export. Only then bind the public key, provision signed controls/account
mapping and independently retain the real resulting heads. Empty directories and
a generated key alone do not qualify retention, rollback or runtime isolation.

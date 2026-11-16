# ICICI Breeze — evidence record

**Classification:** account `ACCOUNT_VERIFICATION_PENDING`; authentication `NOT_TESTED`; REST `NOT_TESTED`; streaming
`NOT_TESTED`. **Overall: `NOT_QUALIFIED`.** No Breeze result has been supplied; none is invented here.

Documentation notes (retrieved 2026-11-12; ICICI FAQ plus third-party summaries, Tier C/D): API use is described as free for
ICICI Direct customers; daily session token via browser login (not automatable per the FAQ); quoted limits 100 calls/min and
5,000 calls/day; WebSocket live OHLC/tick streams exist; 3 years of historical data per the FAQ. All **unverified** against
the current official reference. When the account is verified: set `BREEZE_API_KEY`, `BREEZE_API_SECRET`, `BREEZE_API_SESSION`
(+ `BREEZE_SCRIPT_CODES` for the stream) and run `python provider_probe.py --providers icici`. Note the probe's quote test
uses the `quotes` endpoint with symbol names; script codes must come from ICICI's `StockScriptNew.csv`.

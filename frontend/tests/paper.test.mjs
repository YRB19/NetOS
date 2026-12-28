import test from "node:test";
import assert from "node:assert/strict";
import { createApp } from "../public/app.js";
import { ApiFailure } from "../public/api.js";
import { eventText, extendTrail, groupCandles, headline, pageAge, paperPage, reason } from "../public/paper.js";
import { bookHeadline, bookPage } from "../public/paperbook.js";
import { fakeRoot, snapApi, text } from "./harness.mjs";

const at = (h, m) => `2026-12-28T${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:00+05:30`;
const now = Date.parse(at(12, 0));
const buy = { side: "BUY", quantity: 2, price: "2136.70", fees: "1.80" };
// Invented prices.
const session = (over = {}, report = {}) => ({ schema: "netos-trial-status-v1", phase: "RUNNING", updated_at: at(12, 0), record_only: false, trading_day: "2026-12-28", instrument_id: "SUNPHARMA",
  chosen: "2026-12-28", available: ["2026-12-28"], recording_failure: null, trading_fault: null,
  times: { connect: at(9, 0), open: at(9, 15), range_end: at(9, 30), last_buy: at(11, 0), sell_from: at(15, 5), flat_by: at(15, 10), end: at(15, 35) },
  limits: { starting_cash: "10000", max_position: "5000", max_shares: 2, daily_loss: "200" },
  range: { high: "2130.50", low: "2118.00" }, stop: "2118.00", target: "2174.10", price: { last: "2151.3", bid: "2151.2", at: at(12, 0) }, marked_result: "20.10",
  prices: [[at(9, 15), 2125], [at(12, 0), 2151.2]], events: [{ kind: "FILL", at: at(10, 8), data: buy }],
  report: { entry: "SUBMITTED", exit_reason: null, halted: null, fills: [buy], cash: "5724.80", open_shares: 2, realised_result: "0", worst_marked_loss: "4.20", quotes_accepted: 10, quotes_refused: {}, minutes_missing: [], provider_candle_check: {}, ...report }, ...over });
const title = (s, when = now) => headline(s, when).title;

test("the headline names each state, and problems come first", () => {
  assert.equal(title(session()), "Holding 2 shares");
  assert.match(title(session(), now + 60000), /out of date/);
  assert.match(headline(session(), now + 60000).text, /still shows 2 shares held/);
  assert.match(title(session({ price: { last: "2151", bid: "2151", at: at(11, 57) } })), /No new prices/);
  assert.match(title(session({ price: null })), /No new prices/);
  assert.match(title(session({ recording_failure: "RECORDING_FAILED: OSError" })), /recording failed/);
  assert.match(title(session({ trading_fault: "X" })), /program error/);
  assert.equal(title(session({ phase: "WAITING", report: undefined })), "Waiting for 09:00");
  assert.match(title(session({ phase: "ENDED" }), now + 9e7), /2 shares unsold/);
  assert.match(title(session({}, { halted: "OPERATOR_STOP" })), /unsold/);
  assert.match(title(session({}, { exit_reason: "STOP" })), /Selling/);
  assert.match(title(session({}, { open_shares: 0, exit_reason: "STOP", realised_result: "-41.5" })), /Finished: \u2212₹41\.50/);
  assert.match(title(session({ events: [] }, { fills: [], open_shares: 0, entry: "NO_SIGNAL" })), /No trade today/);
  assert.equal(title(session({}, { fills: [], open_shares: 0, entry: "WAITING" })), "Waiting for a close above ₹2,130.50");
  assert.match(title(session({ range: null }, { fills: [], open_shares: 0, entry: "WAITING" })), /first 15 minutes/);
});

test("the live graph grows with each new price and keeps ten minutes", () => {
  let trail = extendTrail(null, session());
  assert.equal(trail.points.length, 1);
  for (let i = 1; i <= 700; i++) trail = extendTrail(trail, session({ price: { bid: String(2151 + i % 3), at: new Date(now + i * 1000).toISOString() } }));
  assert.equal(trail.points.length, 601);
  assert.equal(extendTrail(trail, session({ price: { bid: "1", at: new Date(now + 700000).toISOString() } })).points.length, 601);
  assert.equal(extendTrail(trail, session({ chosen: "2026-12-29" })).points.length, 1);
  assert.match(paperPage({ session: session(), now, trail: trail.points }), /LIVE PRICE/);
});

test("one-minute candles group into five and draw on both charts", () => {
  const rows = Array.from({ length: 7 }, (_, i) => [at(9, 15 + i), 100 + i, 102 + i, 99 + i, 101 + i, true]);
  const open = Date.parse(at(9, 15));
  assert.deepEqual(groupCandles([...rows, ["bad", 1, 1, 1, 1]], 5, open), [[open, 100, 106, 99, 105], [open + 300000, 105, 108, 104, 107]]);
  const html = paperPage({ session: session({ candles: rows }), now });
  assert.equal((html.match(/class="cs cs-up"/g) || []).length, 9);
  assert.match(html, /1-minute candles/);
  assert.doesNotMatch(html, /NaN|undefined/);
  assert.doesNotMatch(paperPage({ session: session({ candles: null }), now }), /class="cs /);
});

test("a page that stops refreshing says so", () => {
  assert.deepEqual(pageAge(at(12, 0), now + 3000), { text: "Updated 3 s ago", stale: false });
  assert.equal(pageAge(at(12, 0), now + 25000).stale, true);
  assert.equal(pageAge("", now).stale, true);
});

test("the page labels virtual money, has no trading control and escapes recorded text", () => {
  const html = paperPage({ session: session({ instrument_id: "<img src=x>" }), now });
  assert.match(text(html), /Virtual money only/);
  assert.match(html, /\+₹20\.10/);
  assert.doesNotMatch(html, /<img|<button|<form|NaN|undefined|style=/);
  assert.match(eventText({ kind: "NEW_KIND", data: {} })[0], /NEW_KIND/);
  assert.equal(reason("SOMETHING_NEW"), "SOMETHING_NEW");
});

test("the route reads only the session, and says when there is none", async () => {
  const root = fakeRoot(), api = snapApi({ "/trial-session": session() });
  assert.equal((await createApp({ root, api }).go("#/paper")).ok, true);
  assert.match(root.innerHTML, /MODE: PAPER TRIAL/);
  assert.deepEqual(api.calls.filter((c) => c !== "/health"), ["/trial-session"]);
  await createApp({ root, api: snapApi({ "/trial-session": new ApiFailure("api", "NO_TRIAL_SESSION", "none", 404) }) }).go("#/paper");
  assert.match(root.innerHTML, /No paper session yet/);
});

// Several stocks in one account. Invented prices.
const one = (name, report = {}, over = {}) => ({ name, price: { last: "478", bid: "477.9", at: at(12, 0) }, marked_result: null, range: { high: "477.50", low: "475" }, stop: null, target: null, report: { entry: "WAITING", exit_reason: null, halted: null, fills: [], open_shares: 0, realised_result: "0", ...report }, ...over });
const held = one("AAA", { entry: "SUBMITTED", fills: [buy], open_shares: 2 }, { marked_result: "6.40", stop: "475", target: "484" });
const book = (over = {}, report = {}) => session({ instrument_id: "3 stocks", max_buys: 10, ai: true, selected: "AAA", price: undefined, report: undefined, results: [[at(9, 15), 0], [at(12, 0), 6.4]],
  stocks: [one("CCC", { entry: "AI_SAID_SKIP" }), one("BBB", { entry: "ASKING_AI" }), held],
  events: [{ kind: "AI_ANSWER", at: at(10, 0), data: { stock: "CCC", verdict: "SKIP", score: 2, reason: "Thin <b>volume</b>.", used: true } }, { kind: "FILL", at: at(10, 8), data: { ...buy, stock: "AAA" } }], ...over,
  ...(over.report === null ? { report: undefined } : { report: { watched: 3, bought: 1, open_stocks: 1, open_shares: 2, fills: [buy], cash: "9044", result_now: "6.40", worst_marked_loss: "3", day_closed: null, halted: null, stocks_halted: {}, quotes_accepted: 9, quotes_refused: {}, minutes_missing: [], ...report } }) });

test("the several-stock headline names each state, and problems come first", () => {
  const t = (s, when = now) => bookHeadline(s, when).title;
  assert.equal(t(book()), "Holding 1 stock: +₹6.40");
  assert.match(t(book(), now + 60000), /out of date/);
  assert.match(t(book({ recording_failure: "RECORDING_FAILED:OSError" })), /recording failed/);
  assert.match(t(book({ phase: "ENDED" })), /1 stock was not sold/);
  assert.match(t(book({}, { halted: "OPERATOR_STOP" })), /not sold/);
  assert.match(t(book({}, { day_closed: "DAILY_LOSS_LIMIT", open_stocks: 0, result_now: "-201" })), /Stopped for the day: \u2212₹201/);
  assert.match(t(book({}, { open_stocks: 0, open_shares: 0 })), /Finished: \+₹6\.40/);
  assert.match(t(book({}, { open_stocks: 0, open_shares: 0, bought: 0 })), /No trades today/);
  assert.equal(t(book({ phase: "WAITING", report: null })), "Waiting for 09:00");
  assert.match(t(book({ updated_at: at(10, 0), stocks: [one("AAA", {}, { price: { last: "1", bid: "1", at: at(10, 0) } })] }, { open_stocks: 0, open_shares: 0, bought: 0 }), Date.parse(at(10, 0))), /Looking for breakouts/);
});

test("the several-stock page lists held stocks first, links each chart and escapes Claude's words", () => {
  const html = bookPage({ session: book({ candles: [[at(9, 15), 475, 478, 475, 477, true], [at(9, 16), 477, 479, 476, 478, true]] }), now });
  assert.ok(html.indexOf(">AAA</a>") < html.indexOf(">BBB</a>") && html.indexOf(">BBB</a>") < html.indexOf(">CCC</a>"));
  assert.match(html, /href="#\/paper\?session=2026-12-28&amp;stock=BBB"/);
  assert.match(html, /Claude: skip, score 2 of 10\. Thin &lt;b&gt;volume/);
  assert.match(html, /AAA, LIVE PRICE/);
  assert.match(text(html), /Virtual money only/);
  assert.doesNotMatch(html, /<button|<form|NaN|undefined|style=/);
  assert.match(text(bookPage({ session: book({ phase: "WAITING", report: null, stocks: undefined }), now })), /LIMITS/);
});

test("the route shows the several-stock page and says that Claude takes part", async () => {
  const root = fakeRoot();
  assert.equal((await createApp({ root, api: snapApi({ "/trial-session": book() }) }).go("#/paper?stock=AAA")).ok, true);
  assert.match(root.innerHTML, /FIXED RULES \+ CLAUDE/);
  assert.match(root.innerHTML, /1 of 10/);
});

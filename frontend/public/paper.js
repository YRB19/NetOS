// Trial paper session page: pure (data, now) => HTML string. Every dynamic value is escaped. No network, no DOM.
// Plain words on purpose: this page is read during market hours. The sealed journal, not this page, is the record.
import { esc, toNum, dir, kv, buildHash } from "./format.js";

const STALE_SECONDS = 20, QUIET_SECONDS = 60;
export const inr = (v, dp = 2) => { const n = toNum(v); return n === null ? null : `\u20b9${Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: dp, maximumFractionDigits: dp })}`; };
export const money = (v, dp) => inr(v, dp) ?? "Not available";
export const signed = (v) => { const n = toNum(v); return n === null ? "Not available" : `${n > 0 ? "+" : n < 0 ? "\u2212" : ""}${inr(n)}`; };
export const clock = (t, seconds = false) => { const d = new Date(t); return Number.isFinite(d.getTime()) ? d.toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", ...(seconds ? { second: "2-digit" } : {}) }) : "Unknown"; };
export const dayName = (d) => { const t = new Date(`${d}T00:00:00Z`); return Number.isFinite(t.getTime()) ? t.toLocaleDateString("en-GB", { timeZone: "UTC", weekday: "short", day: "numeric", month: "short" }) : String(d); };
export const shares = (n) => `${n} share${Number(n) === 1 ? "" : "s"}`;
const ago = (s) => (s < 90 ? `${Math.max(0, Math.round(s))} s` : s < 5400 ? `${Math.round(s / 60)} min` : `${Math.round(s / 3600)} h`);

/** Reasons recorded by the engine, in plain words. An unlisted reason is shown as recorded, never hidden. */
export function reason(code) {
  const c = String(code ?? "");
  const known = [
    [/FEED_NOT_CONTINUOUS/, "The price feed had a gap, or started after 09:15"], [/NO_PROVIDER_CANDLE/, "A one-minute candle from Upstox did not arrive in time"], [/NO_TRADE_SEEN/, "A minute passed with no trade seen"],
    [/^NO_SIGNAL|NO_BREAKOUT_BY_CUTOFF/, "The price never closed above the first 15 minutes\u2019 range by 11:00"],
    [/^SIGNAL_TOO_LATE/, "The breakout was noticed too late to act on"], [/^REFUSED_BY_RISK_OR_SIZING/, "The risk limits refused the order"],
    [/^UNAFFORDABLE/, "One share would not fit the limits"], [/^OPERATOR_STOP/, "You stopped it"], [/^SESSION_ENDED_EARLY/, "The session was ended early"],
    [/^LOCAL_CLOCK_WENT_BACKWARDS/, "The Mac\u2019s clock jumped backwards"], [/^RECORDING_FAILED/, "The recording failed"],
    [/^AI_SAID_SKIP/, "Claude advised against buying"], [/^AI_SELL/, "Claude advised selling"], [/^ALL_BUYS_USED/, "All of today\u2019s buys were already used"], [/^PRICE_FELL_BACK/, "The price fell back before it could buy"],
    [/^ENGINE_ERROR|^TRADING_FAULT/, "A program error stopped trading"], [/^STOP$/, "The price fell to the stop"], [/^TARGET$/, "The price reached the target"],
    [/^DAILY_LOSS_LIMIT/, "The daily loss limit was reached"], [/^SCHEDULED_CLOSE/, "The scheduled sale before the close"],
  ];
  const hit = known.find(([re]) => re.test(c));
  return hit ? hit[1] : c || "No reason recorded";
}

/** The one thing to know now: {tone, title, text}. Problems come before progress. */
export function headline(s, now) {
  const r = s.report || {}, t = s.times || {}, held = toNum(r.open_shares) ?? 0, fills = r.fills || [];
  const age = (now - Date.parse(s.updated_at)) / 1000;
  const holding = held ? ` It still shows ${shares(held)} held.` : "";
  if (s.phase !== "ENDED" && !(age >= -5 && age <= STALE_SECONDS)) return { tone: "bad", title: "This page is out of date", text: `Nothing new for ${ago(Math.abs(age))}. Check that the session is still running in Terminal and the Mac is awake.${holding}` };
  if (s.recording_failure) return { tone: "bad", title: "The recording failed", text: `${reason(s.recording_failure)}. Trading has stopped.${holding}` };
  if (s.trading_fault) return { tone: "bad", title: "Trading stopped after a program error", text: `Prices may still be recorded.${holding}` };
  if (s.phase === "WAITING") return { tone: "info", title: `Waiting for ${clock(t.connect)}`, text: `Recording starts at ${clock(t.connect)} and the market opens at ${clock(t.open)}. Keep the Mac plugged in with the lid open.` };
  if (s.record_only) return s.phase === "ENDED" ? { tone: "info", title: "Recording finished", text: "Prices were recorded. No trading was tried." } : { tone: "info", title: "Recording prices only", text: `No trading in this session. It ends at ${clock(t.end)}.` };
  if (held && (r.halted || s.phase === "ENDED")) return { tone: "bad", title: `Ended with ${shares(held)} unsold`, text: `${r.halted ? reason(r.halted) : "The shares could not be sold in time"}. There is no final result for the day.` };
  if (r.halted && !fills.length) return { tone: "warn", title: "Stopped without trading", text: `${reason(r.halted)}.` };
  if (fills.length && !held) return { tone: dir(r.realised_result) === "up" ? "ok" : "warn", title: `Finished: ${signed(r.realised_result)} after fees`, text: `${reason(r.exit_reason)}. No more buying today.` };
  const quiet = (now - Date.parse(s.price ? s.price.at : t.open)) / 1000;
  if (s.phase === "RUNNING" && !r.halted && quiet > QUIET_SECONDS && now > Date.parse(t.open) + QUIET_SECONDS * 1000 && now < Date.parse(t.flat_by)) return { tone: "bad", title: "No new prices", text: `The last usable price is ${ago(quiet)} old. Check the internet connection.${holding}` };
  if (held && r.exit_reason) return { tone: "warn", title: `Selling ${shares(held)}`, text: `${reason(r.exit_reason)}. Waiting for the sale to go through.` };
  if (held) return { tone: "ok", title: `Holding ${shares(held)}`, text: `It will sell at ${money(s.target)} for a gain, at ${money(s.stop)} to limit a loss, or from ${clock(t.sell_from)} at the latest.` };
  if (r.entry && !["WAITING", "SUBMITTED"].includes(r.entry)) return { tone: "info", title: "No trade today", text: `${reason(r.entry)}.${s.phase === "ENDED" ? "" : ` Prices are still being recorded until ${clock(t.end)}.`}` };
  if (r.entry === "SUBMITTED") {
    const pending = !(s.events || []).some((e) => ["ORDER_EXPIRED", "ORDER_CANCELLED"].includes(e.kind));
    return pending ? { tone: "info", title: "Buying", text: "The buy order is waiting for a price it can use." } : { tone: "info", title: "No trade today", text: "The buy order ran out of time before it could be filled." };
  }
  if (now < Date.parse(t.open)) return { tone: "info", title: "Waiting for the market to open", text: `The market opens at ${clock(t.open)}.` };
  if (!s.range) return { tone: "info", title: "Watching the first 15 minutes", text: `The highest and lowest prices until ${clock(t.range_end)} set the range.` };
  return { tone: "info", title: `Waiting for a close above ${money(s.range.high)}`, text: `It buys if a one-minute close is above that price by ${clock(t.last_buy)}.` };
}

/** One recorded event as [text, detail]. */
export function eventText(e) {
  const d = e.data || {}, buy = d.side === "BUY";
  switch (e.kind) {
    case "FEED": return [{ CONNECTED: "Connected to Upstox", SUBSCRIBED: "Receiving prices", DISCONNECTED: "Lost the connection to Upstox", RECONNECTING: "Reconnecting", AUTH_FAILED: "Upstox refused the token", FAILED: "Gave up reconnecting" }[d.event] || `Feed: ${d.event}`, ""];
    case "SIGNAL": return [`Breakout: closed at ${money(d.reference_close)}`, `Above ${money(d.range_high)}`];
    case "ORDER": return [`${buy ? "Buy" : "Sell"} order placed for ${shares(d.quantity)}`, ""];
    case "ORDER_REFUSED": return [`${buy ? "Buy" : "Sell"} order refused`, (d.veto || []).join("; ") || d.sizing || ""];
    case "FILL": return [`${buy ? "Bought" : "Sold"} ${shares(d.quantity)} at ${money(d.price)}`, `Fees ${money(d.fees)}`];
    case "ORDER_EXPIRED": return ["Order ran out of time", ""];
    case "ORDER_CANCELLED": return ["Order cancelled", ""];
    case "EXIT_TRIGGER": return [`Selling: ${reason(d.reason)}`, ""];
    case "NO_ENTRY": return ["No trade today", reason(d.reason)];
    case "NOT_FLAT_BY_DEADLINE": return [`${shares(d.held)} still unsold at the deadline`, ""];
    case "AI_ANSWER": return [`Claude: ${String(d.verdict).toLowerCase()}${toNum(d.score) === null ? "" : `, score ${d.score} of 10`}${d.used ? "" : " (too late to use)"}`, d.reason];
    case "AI_NO_ANSWER": return ["Claude did not answer in time, so the fixed rule decided", ""];
    case "DAY_CLOSED": return [`Stopped for the day: ${reason(d.reason)}`, `Loss ${money(d.loss)}`];
    case "HALT": return ["Trading stopped", reason(d.reason)];
    default: return [String(e.kind), ""];
  }
}

export function priceChart(s) {
  const points = (s.prices || []).map(([t, p]) => [Date.parse(t), toNum(p)]).filter(([t, p]) => Number.isFinite(t) && p !== null);
  if (points.length < 2) return `<p class="empty" role="status">The chart starts once prices arrive after ${esc(clock(s.times.open))}.</p>`;
  const buy = ((s.report || {}).fills || []).filter((f) => f.side === "BUY"), qty = buy.reduce((n, f) => n + Number(f.quantity), 0);
  const paid = qty ? buy.reduce((n, f) => n + Number(f.price) * f.quantity, 0) / qty : null;
  const levels = [["Target", s.target, "up"], ["Bought", paid, "paid"], ["Stop", s.stop, "stop"], [s.phase === "RUNNING" ? "Now" : "Last", points.at(-1)[1], "now"]].map(([n, v, k]) => [n, toNum(v), k]).filter(([, v]) => v !== null);
  const rng = s.range ? [toNum(s.range.low), toNum(s.range.high)] : [];
  const candles = groupCandles(s.candles, 5, Date.parse(s.times.open));
  const all = [...points.map(([, p]) => p), ...candles.flatMap((c) => [c[2], c[3]]), ...levels.map(([, v]) => v), ...rng, ...((s.report || {}).fills || []).map((f) => toNum(f.price)).filter((p) => p !== null)];
  const lo = Math.min(...all), hi = Math.max(...all), t0 = Date.parse(s.times.open), t1 = Date.parse(s.times.flat_by);
  const x = (t) => (56 + (Math.min(Math.max(t, t0), t1) - t0) / (t1 - t0) * 590).toFixed(1), y = (p) => (322 - (p - lo) / (hi - lo || 1) * 290).toFixed(1);
  // Labels keep their order but never sit on top of one another.
  let last = -Infinity;
  const labels = [...levels].sort((a, b) => b[1] - a[1]).map(([n, v, k]) => { const at = last = Math.max(Number(y(v)) + 4, last + 15); return `<line class="lv lv-${k}" x1="${k === "now" ? x(points.at(-1)[0]) : 56}" x2="646" y1="${y(v)}" y2="${y(v)}"/><text class="lt lt-${k}" x="654" y="${at.toFixed(1)}">${esc(n)} ${esc(money(v))}</text>`; }).join("");
  const range = rng.length ? `<rect class="range" x="${x(t0)}" width="${(x(Date.parse(s.times.range_end)) - x(t0)).toFixed(1)}" y="${y(rng[1])}" height="${Math.max(1, y(rng[0]) - y(rng[1])).toFixed(1)}"/>` : "";
  const deals = ((s.report || {}).fills || []).map((f) => [Date.parse(f.at), toNum(f.price), f.side === "BUY"]).filter(([t, p]) => Number.isFinite(t) && p !== null)
    .map(([t, p, b]) => `<circle class="${b ? "mk-buy" : "mk-sell"}" cx="${x(t)}" cy="${y(p)}" r="5"><title>${b ? "Bought" : "Sold"} at ${esc(money(p))}, ${esc(clock(t, true))}</title></circle>`).join("");
  const now_ = points.at(-1), marks = [s.times.open, s.times.last_buy, s.times.sell_from].map((t, i) => `<text class="axis" x="${x(Date.parse(t))}" y="348"${i === 2 ? ' text-anchor="end"' : ""}>${esc(clock(t))}</text>`).join("");
  return `<svg class="chart paperchart" viewBox="0 0 830 360" role="img" aria-label="Price today, from ${esc(money(points[0][1]))} to ${esc(money(now_[1]))}${levels.map(([n, v]) => `, ${esc(n.toLowerCase())} ${esc(money(v))}`).join("")}">${range}${labels}${candles.length ? bodies(candles, (t) => Number(x(t)), (p) => Number(y(p)), Number(x(t0 + 300000)) - Number(x(t0))) : `<polyline class="pl" points="${points.map(([t, p]) => `${x(t)},${y(p)}`).join(" ")}"/>`}<circle class="eq-dot" cx="${x(now_[0])}" cy="${y(now_[1])}" r="4"/>${deals}${marks}</svg>
${rng.length ? `<p class="note">Shaded: the first 15 minutes, ${esc(money(rng[0]))} to ${esc(money(rng[1]))}. White dot: bought. Amber dot: sold.${s.candles?.length ? " Candles: green closed higher, red closed lower." : ""}</p>` : ""}`;
}

const TRAIL_MS = 10 * 60000;
/** Every price this page has seen in the last ten minutes, started from the recorded one-minute prices. */
export function extendTrail(trail, s) {
  const at = Date.parse(s.price?.at), p = toNum(s.price?.bid ?? s.price?.last);
  let points = trail?.name === s.chosen ? trail.points : (s.prices || []).map(([t, v]) => [Date.parse(t), toNum(v)]).filter(([t, v]) => Number.isFinite(t) && v !== null && !(t > at));
  if (Number.isFinite(at) && p !== null && !(points.length && at <= points.at(-1)[0])) points = [...points, [at, p]];
  const end = points.length ? points.at(-1)[0] : 0;
  return { name: s.chosen, points: points.filter(([t]) => t >= end - TRAIL_MS) };
}

export function pageAge(updatedAt, now) {
  const age = (now - Date.parse(updatedAt)) / 1000;
  return { text: `Updated ${ago(age)} ago`, stale: !(age <= STALE_SECONDS) };
}

export function stockChart(s, points) {
  if (points.length < 2) return `<p class="empty" role="status">Waiting for prices.</p>`;
  const vs = points.map(([, p]) => p), t1 = points.at(-1)[0], t0 = Math.min(points[0][0], t1 - 60000), mid = (Math.min(...vs) + Math.max(...vs)) / 2;
  const half = Math.max(1, (Math.max(...vs) - Math.min(...vs)) / 2) * 1.15, lo = mid - half, hi = mid + half, now_ = points.at(-1)[1];
  const x = (t) => (20 + (t - t0) / (t1 - t0) * 626).toFixed(1), y = (p) => (206 - (p - lo) / (hi - lo) * 186).toFixed(1);
  const grid = [0.1, 0.5, 0.9].map((f) => lo + f * (hi - lo)).filter((p) => Math.abs(y(p) - y(now_)) > 16).map((p) => `<line class="grid" x1="20" x2="646" y1="${y(p)}" y2="${y(p)}"/><text class="axis" x="654" y="${Number(y(p)) + 4}">${esc(money(p))}</text>`).join("");
  const steps = points.map(([t, p], i) => `${i ? `${x(t)},${y(points[i - 1][1])} ` : ""}${x(t)},${y(p)}`).join(" ");
  return `<svg class="chart paperchart" viewBox="0 0 830 240" role="img" aria-label="Last ten minutes, now ${esc(money(now_))}">${grid}<line class="lv lv-now" x1="20" x2="646" y1="${y(now_)}" y2="${y(now_)}"/><polyline class="pl" points="${steps}"/><circle class="eq-dot" cx="${x(t1)}" cy="${y(now_)}" r="4"/><text class="lt lt-now" x="654" y="${Number(y(now_)) + 4}">Now ${esc(money(now_))}</text><text class="axis" x="20" y="232">${esc(clock(t0, true))}</text><text class="axis" x="646" y="232" text-anchor="end">${esc(clock(t1, true))}</text></svg>`;
}

/** Recorded one-minute candles grouped into `size` minutes: [start, open, high, low, close]. */
export function groupCandles(rows, size, open) {
  const groups = new Map();
  for (const [t, ...v] of rows || []) {
    const at = Date.parse(t), [o, h, l, c] = v.slice(0, 4).map(toNum);
    if (!Number.isFinite(at) || [o, h, l, c].includes(null)) continue;
    const start = open + Math.floor((at - open) / (size * 60000)) * size * 60000, g = groups.get(start);
    groups.set(start, g ? [start, g[1], Math.max(g[2], h), Math.min(g[3], l), c] : [start, o, h, l, c]);
  }
  return [...groups.values()].sort((a, b) => a[0] - b[0]);
}

const bodies = (candles, x, y, width) => candles.map(([t, o, h, l, c]) => {
  const mid = x(t) + width / 2, top = Math.min(y(o), y(c)), w = Math.max(1.5, width * 0.7);
  return `<g class="cs ${c >= o ? "cs-up" : "cs-down"}"><title>${esc(clock(t))}: open ${esc(money(o))}, high ${esc(money(h))}, low ${esc(money(l))}, close ${esc(money(c))}</title><line x1="${mid.toFixed(1)}" x2="${mid.toFixed(1)}" y1="${y(h).toFixed(1)}" y2="${y(l).toFixed(1)}"/><rect x="${(mid - w / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${w.toFixed(1)}" height="${Math.max(1, Math.abs(y(o) - y(c))).toFixed(1)}"/></g>`;
}).join("");

export function minuteCandles(s) {
  const all = groupCandles(s.candles, 1, Date.parse(s.times.open)).slice(-30), end = all.at(-1)[0] + 60000, start = end - 30 * 60000, now_ = all.at(-1)[4];
  const candles = all.filter(([t]) => t >= start), top = Math.max(...candles.map((c) => c[2])), low = Math.min(...candles.map((c) => c[3])), pad = Math.max(0.5, (top - low) * 0.06), lo = low - pad, hi = top + pad;
  const x = (t) => 20 + (t - start) / (end - start) * 626, y = (p) => 212 - (p - lo) / (hi - lo) * 198, ny = y(now_);
  const grid = [top, (top + low) / 2, low].filter((p) => Math.abs(y(p) - ny) > 16).map((p) => `<line class="grid" x1="20" x2="646" y1="${y(p).toFixed(1)}" y2="${y(p).toFixed(1)}"/><text class="axis" x="654" y="${(y(p) + 4).toFixed(1)}">${esc(money(p))}</text>`).join("");
  return `<svg class="chart paperchart" viewBox="0 0 830 240" role="img" aria-label="One-minute candles for the last half hour, now ${esc(money(now_))}">${grid}<line class="lv lv-now" x1="20" x2="646" y1="${ny.toFixed(1)}" y2="${ny.toFixed(1)}"/>${bodies(candles, x, y, 626 / 30)}<text class="lt lt-now" x="654" y="${(ny + 4).toFixed(1)}">Now ${esc(money(now_))}</text><text class="axis" x="20" y="232">${esc(clock(start))}</text><text class="axis" x="646" y="232" text-anchor="end">${esc(clock(end))}</text></svg>`;
}

export const panel = (id, title, body, sub = "") => `<section class="panel" aria-labelledby="${id}"><header class="panel-h"><h3 id="${id}">${title}</h3><span class="panel-sub">${sub}</span></header>${body}</section>`;
export const kpi = (label, value, note, tone = "") => `<li class="kpi${tone ? ` kpi-${tone}` : ""}"><span class="kpi-l">${esc(label)}</span><strong class="kpi-v">${esc(value)}</strong><small>${esc(note)}</small></li>`;

function kpis(s) {
  const r = s.report, held = toNum(r.open_shares) ?? 0, fills = r.fills || [], used = Math.max(0, toNum(r.worst_marked_loss) ?? 0);
  const result = held ? s.marked_result : r.realised_result, tone = { up: "good", down: "bad" }[dir(result)] || "";
  const buys = fills.filter((f) => f.side === "BUY"), qty = buys.reduce((n, f) => n + Number(f.quantity), 0);
  const paid = qty ? `bought at ${money(buys.reduce((n, f) => n + Number(f.price) * f.quantity, 0) / qty)}` : "nothing bought yet";
  return `<ul class="kpis kpis-paper">${kpi(held ? "IF SOLD NOW" : "RESULT TODAY", fills.length ? signed(result) : inr(0), fills.length ? (held ? "after estimated fees" : "after fees") : "no trade yet", fills.length ? tone : "")}
${kpi("PRICE", money(s.price && (s.price.bid ?? s.price.last)), s.price ? `best price to sell at, ${clock(s.price.at, true)}` : "no price yet")}
${kpi("HOLDING", shares(held), held ? paid : "")}${kpi("VIRTUAL CASH", money(r.cash), `started with ${money(s.limits.starting_cash, 0)}`)}
${kpi("LOWEST POINT TODAY", used ? signed(-used) : inr(0), `not the result now. Stops at \u2212${inr(s.limits.daily_loss, 0)}`, used >= Number(s.limits.daily_loss) ? "bad" : "")}</ul>`;
}

export function dataCheck(s, several = false) {
  const r = s.report, missing = r.minutes_missing || [], refused = r.quotes_refused || {}, c = r.provider_candle_check || {};
  const total = Object.values(refused).reduce((a, b) => a + Number(b), 0);
  return kv([...(several ? [] : [["Missing minutes before 11:00", esc(missing.length ? `${missing.length}, first at ${clock(missing[0][0])}` : "None so far")]]),
    ["Prices used", esc(Number(r.quotes_accepted || 0).toLocaleString("en-IN"))],
    ["Prices refused", total ? `${esc(total.toLocaleString("en-IN"))}<br><small>${Object.entries(refused).map(([k, v]) => `${esc(k.replaceAll("_", " ").toLowerCase())}: ${esc(v)}`).join("<br>")}</small>` : "None"],
    ...(several ? [] : [r.candles_used === undefined ? ["Closing prices matching Upstox", esc(c.compared ? `${c.close_matches} of ${c.compared}` : "Nothing to compare yet")] : ["Upstox candles used", esc(r.candles_used)]])]);
}

export const schedule = (s, now) => `<ol class="term plan">${[["connect", "Connect to Upstox and start recording"], ["open", "Watch the first 15 minutes to set the range"], ["range_end", "Look for a one-minute close above the range"], ["last_buy", "Last chance to buy"], ["sell_from", "Sell anything still held"], ["flat_by", "Everything should be sold"], ["end", "Stop recording and write the report"]]
  .map(([k, text]) => { const done = now >= Date.parse(s.times[k]); return `<li class="ev ev-plain${done ? " is-done" : ""}"><span class="ev-t">${esc(clock(s.times[k]))}</span><span class="ev-x">${esc(text)}${done ? " <small>(time passed)</small>" : ""}</span></li>`; }).join("")}</ol>`;

export function paperPage({ session: s, now, trail = [] }) {
  const h = headline(s, now), l = s.limits;
  const events = [...(s.events || [])].reverse();
  const log = events.length ? `<ol class="term">${events.map((e) => { const [text, more] = eventText(e); return `<li class="ev ev-plain"><span class="ev-t">${esc(clock(e.at, true))}</span><span class="ev-x">${esc(text)}${more ? `<br><small>${esc(more)}</small>` : ""}</span></li>`; }).join("")}</ol>` : `<p class="empty" role="status">Nothing has happened yet.</p>`;
  const others = s.available.length > 1 ? panel("h-days", "OTHER SESSIONS", `<ul class="dchips">${s.available.map((n) => `<li><a class="dchip${n === s.chosen ? " is-selected" : ""}" href="${esc(buildHash("/paper", { session: n }))}"${n === s.chosen ? ' aria-current="true"' : ""}>${esc(dayName(n.slice(0, 10)))}${n.endsWith("-record") ? " (recording only)" : ""}</a></li>`).join("")}</ul>`) : "";
  const limits = panel("h-limits", "LIMITS", kv([["Position", esc(`${money(l.max_position, 0)} and ${shares(l.max_shares)} at most`)], ["Buying", "Once a day at most"], ["Daily loss", esc(`Sells and stops at ${money(l.daily_loss, 0)}`)], ["Closing", esc(`Sells from ${clock(s.times.sell_from)}, sold by ${clock(s.times.flat_by)}`)]]));
  const plan = panel("h-plan", "TODAY\u2019S PLAN", schedule(s, now), "India time");
  return `<div data-paper-session="1"><h2 class="cc-title">Paper session <small>${esc(s.instrument_id)}, ${esc(dayName(s.trading_day))}. ${s.phase === "ENDED" ? `Ended at ${esc(clock(s.updated_at))}` : `<span data-updated-at="${esc(s.updated_at)}">${esc(pageAge(s.updated_at, now).text)}</span>`}</small></h2>
<section class="now now-${h.tone}"${h.tone === "bad" ? ' role="alert"' : ""}><h3>${esc(h.title)}</h3><p>${esc(h.text)}</p></section>
${s.report ? `${kpis(s)}<div class="cc-grid cc-paper"><div>${s.phase === "RUNNING" ? (s.candles?.length ? panel("h-live", "LIVE PRICE", minuteCandles(s), "1-minute candles, last 30 minutes") : panel("h-live", "LIVE PRICE", stockChart(s, trail), "last 10 minutes")) : ""}${panel("h-price", "PRICE TODAY", priceChart(s), s.candles?.length ? "5-minute candles" : "")}${panel("h-data", "DATA CHECK", dataCheck(s))}</div><div>${panel("h-log", "WHAT HAPPENED", log, "newest first")}${limits}${plan}</div></div>` : `<div class="two-col">${plan}${limits}</div>`}
${others}<p class="note">Virtual money only. A trial result does not show that the strategy works. To stop trading, press Ctrl-C in its Terminal window, or ask Claude if it was started for you.</p></div>`;
}

export const noPaperSession = () => `<section class="state" role="status"><h2>No paper session yet</h2><p>Start one in Terminal and this page follows it live:</p><p><code>python -m tools.trial_paper run --date YYYY-MM-DD</code></p></section>`;

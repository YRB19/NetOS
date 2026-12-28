// A paper session with several stocks: pure (data, now) => HTML string, like paper.js, whose pieces it reuses.
import { esc, toNum, dir, kv, table, buildHash } from "./format.js";
import { clock, dataCheck, dayName, eventText, headline, inr, kpi, minuteCandles, money, pageAge, panel, priceChart, reason, schedule, shares, signed, stockChart } from "./paper.js";

const SHOWN_EVENTS = 60;
const ORDER = ["held", "sold", "asking", "watching", "out"];

/** One stock's place in the day: [group, plain words]. */
export function stockState(x) {
  const r = x.report, held = toNum(r.open_shares) ?? 0, fills = r.fills || [];
  if (r.halted && held) return ["held", `Stopped with ${shares(held)} unsold: ${reason(r.halted)}`];
  if (held) return ["held", r.exit_reason ? `Selling: ${reason(r.exit_reason)}` : `Holding ${shares(held)}`];
  if (fills.length) return ["sold", `Sold: ${reason(r.exit_reason)}`];
  if (r.halted) return ["out", reason(r.halted)];
  if (r.entry === "ASKING_AI") return ["asking", "Broke out. Asking Claude"];
  if (r.entry === "SUBMITTED") return ["asking", "Buy order placed, not filled"];
  if (r.entry === "WAITING") return ["watching", x.range ? `Buys above ${money(x.range.high)}` : "Watching the first 15 minutes"];
  return ["out", reason(r.entry)];
}

/** The one thing to know now. Page, recording and program problems use the single-stock wording. */
export function bookHeadline(s, now) {
  const r = s.report, t = s.times;
  const newest = (s.stocks || []).map((x) => x.price).filter(Boolean).sort((a, b) => Date.parse(b.at) - Date.parse(a.at))[0] || null;
  const shared = headline({ ...s, price: newest, range: null, report: r ? { halted: null, fills: [], open_shares: s.phase === "ENDED" ? 0 : r.open_shares, entry: "WAITING" } : undefined }, now);
  if (!r || shared.tone === "bad" || s.phase === "WAITING" || s.record_only) return shared;
  const held = toNum(r.open_stocks) ?? 0, bought = toNum(r.bought) ?? 0, result = signed(r.result_now);
  const stuck = Object.keys(r.stocks_halted || {}).filter((n) => s.stocks.some((x) => x.name === n && toNum(x.report.open_shares)));
  if (held && (r.halted || s.phase === "ENDED" || stuck.length)) return { tone: "bad", title: `${held} ${held === 1 ? "stock was" : "stocks were"} not sold`, text: r.halted ? `${reason(r.halted)}. There is no final result for the day.` : stuck.length ? `Trading stopped for ${stuck.join(", ")}.` : "They could not be sold in time. There is no final result for the day." };
  if (r.halted) return { tone: "warn", title: "Trading stopped", text: `${reason(r.halted)}.` };
  if (r.day_closed) return { tone: "warn", title: `Stopped for the day: ${result}`, text: `${reason(r.day_closed)}.${held ? ` Selling the last ${held}.` : ""} No more buying today.` };
  if (held) return { tone: dir(r.result_now) === "down" ? "warn" : "ok", title: `Holding ${held} ${held === 1 ? "stock" : "stocks"}: ${result}`, text: `Bought ${bought} of ${s.max_buys} today. Anything left is sold from ${clock(t.sell_from)}.` };
  const over = s.phase === "ENDED" || now >= Date.parse(t.last_buy) + 60000;
  if (bought && over) return { tone: dir(r.result_now) === "up" ? "ok" : "warn", title: `Finished: ${result} after fees`, text: `Bought and sold ${bought} ${bought === 1 ? "stock" : "stocks"}.` };
  if (over) return { tone: "info", title: "No trades today", text: "No breakout was bought. The reasons are in the list of stocks." };
  if (now < Date.parse(t.open)) return shared;
  if (now < Date.parse(t.range_end)) return { tone: "info", title: "Watching the first 15 minutes", text: `The highest and lowest prices until ${clock(t.range_end)} set each stock\u2019s range.` };
  return { tone: "info", title: `Looking for breakouts${bought ? `: ${result} so far` : ""}`, text: `Bought ${bought} of ${s.max_buys}. It can buy until ${clock(t.last_buy)}.` };
}

const result = (x) => (toNum(x.report.open_shares) ? x.marked_result : (x.report.fills || []).length ? x.report.realised_result : null);

const opinion = (o) => `${String(o.verdict).toLowerCase()}${toNum(o.score) === null ? "" : `, score ${o.score} of 10`}`;

/** Stock, state and last opinion, held first. */
function stockTable(s) {
  const opinions = {};
  for (const e of s.events || []) if (e.kind === "AI_ANSWER") opinions[e.data.stock] = e.data;
  const rows = [...s.stocks].map((x) => ({ ...x, state: stockState(x) })).sort((a, b) => ORDER.indexOf(a.state[0]) - ORDER.indexOf(b.state[0]));
  const colour = (v) => { const d = dir(v); return `<span class="${d === "up" ? "res-up" : d === "down" ? "res-down" : ""}">${esc(signed(v))}</span>`; };
  return table({ caption: "Stocks, held first. Choose one to see its chart.", rows, columns: [
    { label: "Stock", render: (x) => `<a href="${esc(buildHash("/paper", { session: s.chosen, stock: x.name }))}"${x.name === s.selected ? ' aria-current="true"' : ""}>${esc(x.name)}</a>` },
    { label: "Now", render: (x) => esc(x.price ? money(x.price.bid ?? x.price.last) : "No price yet") },
    { label: "Result", render: (x) => (result(x) === null ? "" : colour(result(x))) },
    { label: "Status", render: (x) => { const o = opinions[x.name]; return `${esc(x.state[1])}${o ? `<br><small>Claude: ${esc(opinion(o))}. ${esc(o.reason)}</small>` : ""}`; } },
  ] });
}

function resultChart(s) {
  const points = (s.results || []).map(([t, v]) => [Date.parse(t), toNum(v)]).filter(([t, v]) => Number.isFinite(t) && v !== null);
  if (points.length < 2) return `<p class="empty" role="status">The chart starts after ${esc(clock(s.times.open))}.</p>`;
  const vs = points.map(([, v]) => v), hi = Math.max(5, ...vs), lo = Math.min(-5, ...vs), t0 = Date.parse(s.times.open), t1 = Date.parse(s.times.flat_by), last = points.at(-1);
  const x = (t) => (56 + (Math.min(Math.max(t, t0), t1) - t0) / (t1 - t0) * 590).toFixed(1), y = (v) => (180 - (v - lo) / (hi - lo) * 160).toFixed(1);
  return `<svg class="chart paperchart" viewBox="0 0 830 215" role="img" aria-label="Result today, now ${esc(signed(last[1]))}"><line class="lv" x1="56" x2="646" y1="${y(0)}" y2="${y(0)}"/><text class="axis" x="20" y="${Number(y(0)) + 4}">${esc(inr(0, 0))}</text><polyline class="pl" points="${points.map(([t, v]) => `${x(t)},${y(v)}`).join(" ")}"/><circle class="eq-dot" cx="${x(last[0])}" cy="${y(last[1])}" r="4"/><text class="lt lt-now" x="654" y="${Number(y(last[1])) + 4}">Now ${esc(signed(last[1]))}</text>${[s.times.open, s.times.last_buy, s.times.sell_from].map((t, i) => `<text class="axis" x="${x(Date.parse(t))}" y="205"${i === 2 ? ' text-anchor="end"' : ""}>${esc(clock(t))}</text>`).join("")}</svg>`;
}

function kpis(s) {
  const r = s.report, held = toNum(r.open_stocks) ?? 0, used = Math.max(0, toNum(r.worst_marked_loss) ?? 0), tone = { up: "good", down: "bad" }[dir(r.result_now)] || "";
  return `<ul class="kpis kpis-paper">${kpi(held ? "IF SOLD NOW" : "RESULT TODAY", toNum(r.bought) ? signed(r.result_now) : inr(0), toNum(r.bought) ? (held ? "after estimated fees" : "after fees") : "no trade yet", toNum(r.bought) ? tone : "")}
${kpi("BOUGHT TODAY", `${r.bought} of ${s.max_buys}`, `watching ${r.watched} stocks`)}${kpi("HOLDING NOW", `${held} ${held === 1 ? "stock" : "stocks"}`, held ? shares(r.open_shares) : "")}
${kpi("VIRTUAL CASH", money(r.cash), `started with ${money(s.limits.starting_cash, 0)}`)}
${kpi("LOWEST POINT TODAY", used ? signed(-used) : inr(0), `not the result now. Stops at \u2212${inr(s.limits.daily_loss, 0)}`, used >= Number(s.limits.daily_loss) ? "bad" : "")}</ul>`;
}

export function bookPage({ session: s, now, trail = [] }) {
  const h = bookHeadline(s, now), l = s.limits, r = s.report;
  const picked = (s.stocks || []).find((x) => x.name === s.selected), one = picked && { ...s, ...picked };
  const events = (s.events || []).filter((e) => e.kind !== "AI_ASKED").reverse().slice(0, SHOWN_EVENTS);
  const log = events.length ? `<ol class="term">${events.map((e) => { const [text, more] = eventText(e), who = e.data && e.data.stock; return `<li class="ev ev-plain"><span class="ev-t">${esc(clock(e.at, true))}</span><span class="ev-x">${who ? `<b>${esc(who)}</b> ` : ""}${esc(text)}${more ? `<br><small>${esc(more)}</small>` : ""}</span></li>`; }).join("")}</ol>` : `<p class="empty" role="status">Nothing has happened yet.</p>`;
  const others = s.available.length > 1 ? panel("h-days", "OTHER SESSIONS", `<ul class="dchips">${s.available.map((n) => `<li><a class="dchip${n === s.chosen ? " is-selected" : ""}" href="${esc(buildHash("/paper", { session: n }))}"${n === s.chosen ? ' aria-current="true"' : ""}>${esc(dayName(n.slice(0, 10)))}${n.endsWith("-record") ? " (recording only)" : ""}</a></li>`).join("")}</ul>`) : "";
  const limits = panel("h-limits", "LIMITS", kv([["Stocks", esc(`${s.max_buys} bought at most, each once a day`)], ["Each stock", esc(`${money(l.max_position, 0)} and ${shares(l.max_shares)} at most`)], ["Daily loss", esc(`Sells everything and stops at ${money(l.daily_loss, 0)}`)], ["Closing", esc(`Sells from ${clock(s.times.sell_from)}, sold by ${clock(s.times.flat_by)}`)], ["Claude", s.ai ? "Scores each breakout, refuses the weakest and can sell early. It cannot change a limit. If it does not answer in 30 seconds, the fixed rule decides." : "Not used today"]]));
  const plan = panel("h-plan", "TODAY\u2019S PLAN", schedule(s, now), "India time");
  const charts = one ? `${s.phase === "RUNNING" ? panel("h-live", `${esc(one.name)}, LIVE PRICE`, s.candles?.length ? minuteCandles(one) : stockChart(one, trail), s.candles?.length ? "1-minute candles, last 30 minutes" : "last 10 minutes") : ""}${panel("h-price", `${esc(one.name)}, PRICE TODAY`, priceChart({ ...one, prices: candlePrices(s) }), s.candles?.length ? "5-minute candles" : "")}` : "";
  const missing = r ? r.minutes_missing || [] : [], check = r ? panel("h-data", "DATA CHECK", `${dataCheck({ report: { ...r, minutes_missing: [], candles_used: undefined, provider_candle_check: {} } }, true)}${missing.length ? `<p class="note">Missing minutes: ${esc([...new Set(missing.map((m) => m[0]))].join(", "))}. A stock with a missing minute before 11:00 cannot buy.</p>` : `<p class="note">No missing minutes.</p>`}`) : "";
  return `<div data-paper-session="1"><h2 class="cc-title">Paper session <small>${esc(s.instrument_id)}, ${esc(dayName(s.trading_day))}. ${s.phase === "ENDED" ? `Ended at ${esc(clock(s.updated_at))}` : `<span data-updated-at="${esc(s.updated_at)}">${esc(pageAge(s.updated_at, now).text)}</span>`}</small></h2>
<section class="now now-${h.tone}"${h.tone === "bad" ? ' role="alert"' : ""}><h3>${esc(h.title)}</h3><p>${esc(h.text)}</p></section>
${r ? `${kpis(s)}<div class="cc-grid cc-paper"><div>${panel("h-result", "RESULT TODAY", resultChart(s))}${charts}${panel("h-stocks", "STOCKS", stockTable(s))}</div><div>${panel("h-log", "WHAT HAPPENED", log, "newest first")}${limits}${plan}${check}</div></div>` : `<div class="two-col">${plan}${limits}</div>`}
${others}<p class="note">Virtual money only. A trial result does not show that the strategy works. To stop trading, press Ctrl-C in its Terminal window, or ask Claude if it was started for you.</p></div>`;
}

const candlePrices = (s) => (s.candles || []).map((c) => [c[0], c[4]]);

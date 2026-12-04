const $ = (id) => document.getElementById(id);
const money = (x) => typeof x === "number" && Number.isFinite(x) ? `₹${x.toLocaleString("en-IN", {minimumFractionDigits:2,maximumFractionDigits:2})}` : "—";
const clock = (x) => { const d = new Date(x); return Number.isFinite(d.getTime()) ? d.toLocaleTimeString("en-IN", {timeZone:"Asia/Kolkata",hour12:false}) + " IST" : "—"; };
function text(id, value) { $(id).textContent = value; }
function plot(rows) {
  const svg = $("chart"); svg.replaceChildren();
  if (!rows?.length) return;
  const prices = rows.map(x=>x.close), lo=Math.min(...prices), hi=Math.max(...prices);
  const line=document.createElementNS("http://www.w3.org/2000/svg","polyline");
  line.setAttribute("points", prices.map((p,i)=>`${20+i*960/Math.max(1,prices.length-1)},${220-(p-lo)*200/Math.max(.01,hi-lo)}`).join(" "));
  line.setAttribute("fill","none");line.setAttribute("stroke","#73dbb7");line.setAttribute("stroke-width","2");svg.append(line);
}
async function refresh() {
  try {
    const response=await fetch("/api/market-observation",{cache:"no-store"});
    if (!response.ok) throw new Error("Observation unavailable");
    const data=await response.json(), q=data.quote, r=data.research, m=data.market;
    const age=(Date.now()-Date.parse(data.received_at))/1000;
    text("connection",data.connection==="CONNECTED" && age<=25 && data.observer_running ? "UPSTOX · RECEIVING" : "STALE / STOPPED / ERROR");
    if (!q || data.connection!=="CONNECTED") throw new Error("Provider observation failed; displayed values may be old");
    text("price",money(q.last_price));text("change",`Day change ${money(q.net_change)} · volume ${q.volume?.toLocaleString("en-IN")}`);
    const bid=q.depth?.buy?.[0]?.price, ask=q.depth?.sell?.[0]?.price;
    text("book",`${money(bid)} / ${money(ask)}`);text("spread",`Displayed spread ${money(ask-bid)} · observation only`);
    text("average",money(q.average_price));text("deviation",`${((q.last_price/q.average_price-1)*100).toFixed(3)}% from provider average`);
    text("phase",`${m.status} / ${m.cas_eligible_status?.status || "CAS UNKNOWN"}`);
    const pairs=[["Locally received",clock(data.received_at)],["Provider quote",clock(q.timestamp)],["Last trade",clock(Number(q.last_trade_time))],["Successful polls",String(data.successful_polls)]];
    $("times").replaceChildren();for(const [k,v] of pairs){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=k;dd.textContent=v;$("times").append(dt,dd);}
    text("orb",r?.opening_range_complete ? `${money(r.range_low)} – ${money(r.range_high)}` : "Opening range unavailable");
    text("trigger",r?.first_breakout ? `First later close above range: ${clock(r.first_breakout.timestamp)} bar at ${money(r.first_breakout.close)}. Historical observation only.` : "No qualifying close above the range before 11:00 IST in retrieved data.");
    plot(r?.chart);text("history-note",`${r?.bar_count || 0} completed-by-clock bars · timestamp semantics unqualified · no point-in-time backtest`);
    text("paper-status",data.paper_status);text("refresh",`Received ${clock(data.received_at)} · ${Math.max(0,Math.floor(age))}s ago`);
  } catch(error) { text("connection","DATA UNAVAILABLE / STALE");text("refresh",error.message); }
}
refresh();setInterval(refresh,3000);

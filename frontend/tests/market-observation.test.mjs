import test from "node:test";
import assert from "node:assert/strict";
import { createApp } from "../public/app.js";
import { marketCommandCentre } from "../public/command.js";
import { fakeRoot, snapApi, META } from "./harness.mjs";

const at="2026-12-04T10:00:00+00:00";
const observation=()=>({ schema:"netos-market-observation-v1", connection:"CONNECTED", provider:"UPSTOX",
  received_at:at, observer_running:true, successful_polls:3, symbol:"RELIANCE",
  quote:{last_price:100, average_price:99, timestamp:at, last_trade_time:Date.parse(at),depth:{buy:[{price:101}],sell:[{price:99}]}},
  market:{status:"NORMAL_OPEN",cas_eligible_status:{status:"CAS_LM_START"}},
  research:{bar_count:0,opening_range_complete:false,chart:[]},paper_status:"Paper session not configured" });

test("actual observation uses the existing command centre, navigation and eight-stage core",async()=>{
  const root=fakeRoot();
  const api=snapApi({"/market-observation":observation()});
  assert.equal((await createApp({root,api}).go("#/")).ok,true);
  const html=root.innerHTML;
  for(const id of ["h-in","h-core","h-term","h-cap","h-sum"]) assert.ok(html.includes(`id="${id}"`));
  assert.match(html,/MODE: REAL DATA OBSERVATION/);
  assert.doesNotMatch(html,/DEMO MODE/);
  assert.match(html,/COMMAND CENTRE/);
  assert.match(html,/CROSSED \/ INVALID/);
  assert.match(html,/No paper orders submitted/);
  assert.equal((html.match(/class="node node-/g)||[]).length,8);
  assert.doesNotMatch(html,/<form|Submit order|Place order|data-live="1"/);
});

test("stopped, old, future-dated and failed observations cannot claim receiving",()=>{
  const fresh=observation();
  assert.match(marketCommandCentre({observation:fresh,now:Date.parse(at)}),/UPSTOX · RECEIVING REAL DATA/);
  for(const [o,now] of [[{...fresh,observer_running:false},Date.parse(at)],[fresh,Date.parse(at)+26000],
    [fresh,Date.parse(at)-1000],[{...fresh,connection:"ERROR"},Date.parse(at)]]) {
    const html=marketCommandCentre({observation:o,now});
    assert.match(html,/STALE \/ STOPPED \/ ERROR/);
    assert.doesNotMatch(html,/UPSTOX · RECEIVING REAL DATA/);
  }
});

test("an explicit recorded run retains its original replay even when observations exist",async()=>{
  const root=fakeRoot();const api=snapApi({"/market-observation":observation()});
  await createApp({root,api}).go(`#/?run=${META.scenarios.success}`);
  assert.match(root.innerHTML,/MODE: RECORDED REPLAY/);
  assert.doesNotMatch(root.innerHTML,/data-market-observation/);
});

test("provider fields are escaped and no portfolio P&L is invented",()=>{
  const o=observation();o.provider='<img src=x onerror=alert(1)>';
  const html=marketCommandCentre({observation:o,now:Date.parse(at)});
  assert.doesNotMatch(html,/<img src=x/);
  assert.match(html,/&lt;img/);
  assert.match(html,/No portfolio equity or P&amp;L curve is fabricated/);
});

import { pageAge } from "./paper.js";
import { makeApi } from "./api.js";
import { createApp } from "./app.js";
import { buildHash, parseHash } from "./format.js";

const root = document.getElementById("app");
const app = createApp({ root, api: makeApi(), setTitle: (t) => { document.title = t; } });

async function render(moveFocus) {
  await app.go(location.hash || "#/");
  if (moveFocus) document.getElementById("main")?.focus({ preventScroll: false }); // keyboard users land on new content
}
window.addEventListener("hashchange", () => render(true));

// Delegated UI glue (no inline handlers: CSP forbids them).
document.addEventListener("change", (e) => {
  const sel = e.target.closest("[data-run-select]");
  if (sel) location.hash = buildHash("/", { run: sel.value });
});
document.addEventListener("submit", (e) => {
  const f = e.target.closest("[data-filter-form]");
  if (!f) return;
  e.preventDefault();
  const params = Object.fromEntries(new FormData(f).entries());
  location.hash = buildHash(f.dataset.filterForm, params);
});
document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-allow-unverified]");
  if (!a) return;
  e.preventDefault();
  const { path, params } = parseHash(location.hash);
  location.hash = buildHash(path, { ...params, allow_unverified: 1 });
});
// Command centre display-only controls. They show/hide already-loaded content; they never call the API or change data.
document.addEventListener("click", (e) => {
  const st = e.target.closest("[data-stage]");
  if (st) {
    e.preventDefault();
    const key = st.dataset.stage;
    document.querySelectorAll("[data-stage-panel]").forEach((p) => { p.hidden = p.dataset.stagePanel !== key; });
    document.querySelectorAll("[data-stage]").forEach((n) => {
      const on = n.dataset.stage === key; n.classList.toggle("is-selected", on);
      if (on) n.setAttribute("aria-current", "true"); else n.removeAttribute("aria-current");
    });
    return;
  }
  const fb = e.target.closest("[data-stream-filter]");
  if (fb) {
    const term = document.querySelector(".term"); if (!term) return;
    term.dataset.filter = fb.dataset.streamFilter;
    document.querySelectorAll("[data-stream-filter]").forEach((b) => b.setAttribute("aria-pressed", String(b === fb)));
  }
});
render(false);

// Some browser extensions blank out visibilityState, so only an explicit "hidden" pauses a refresh.
// Keep the paper session page current, also after a missed read. Focus returns to the same link.
let refreshingPaper = false;
setInterval(async () => {
  if (refreshingPaper || document.visibilityState === "hidden" || parseHash(location.hash || "#/").path !== "/paper") return;
  refreshingPaper = true;
  try {
    const focused = document.activeElement?.getAttribute?.("href");
    await app.go(location.hash, { background: true });
    if (focused && document.activeElement === document.body) [...document.querySelectorAll("a")].find((a) => a.getAttribute("href") === focused)?.focus({ preventScroll: true });
  } finally { refreshingPaper = false; }
}, 2000);
// The age ticks by itself, so a page that stopped refreshing cannot keep looking current.
setInterval(() => {
  const age = document.querySelector("[data-updated-at]"); if (!age) return;
  const note = pageAge(age.dataset.updatedAt, Date.now());
  age.textContent = note.text;
  const now = document.querySelector(".now");
  if (note.stale && now) { now.className = "now now-bad"; now.innerHTML = `<h3>This page is out of date</h3><p>Reload it. If that does not help, check that the Mac is awake and the session is running.</p>`; }
}, 1000);

// Refresh actual market observations inside the existing command centre only.
// Recorded-run pages retain their original navigation and replay behavior.
let refreshingMarket = false;
setInterval(async () => {
  if (refreshingMarket || document.visibilityState === "hidden" || !document.querySelector("[data-market-observation]")) return;
  refreshingMarket = true;
  try {
    const { path, params } = parseHash(location.hash || "#/");
    if (path !== "/" || params.run) return;
    const stage = document.querySelector("[data-stage].is-selected")?.dataset.stage;
    await app.go(buildHash("/", { ...params, ...(stage ? { stage } : {}) }), { background: true });
  } finally { refreshingMarket = false; }
}, 3000);

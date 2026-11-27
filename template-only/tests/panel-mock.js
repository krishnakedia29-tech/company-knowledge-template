// Mock of the Claude page runtime for local testing: db, user, mcp, sample.
(() => {
  const store = { proposals: {}, suggestions: {}, sources: {}, runs: {}, config: {}, meta: {} };
  const listeners = [];
  const P = (id, status, src, extra) => Object.assign({ id, status, audience: "internal", change: "add", confidence: "medium", created_at: "2026-11-1" + (id.length % 9) + "T04:30:00Z", file: "internal/call-insights.md", section: "Feature asks", title: "Record ask " + id, proposed_text: "- A buyer asks for thing " + id + ". Seen 1 time. Last seen: November 2026.", why: "Because.", evidence: "Quote for " + id, source: src }, extra || {});
  const calls = { id: "calls", kind: "call", name: "Calls in Attio", title: "Demo call with Northwind", date: "2026-11-13T10:00:00Z" };
  const rn = { id: "release-notes", kind: "web", name: "Release notes", title: "Release notes" };
  const legacy = { kind: "doc", name: "Shared documents", title: "Old doc" };
  const sugg = { kind: "suggestion" };
  [P("p1", "pending", calls), P("p2", "pending", calls), P("p3", "pending", rn, { audience: "public", current_text: "- Old line about WhatsApp." , change: "edit" }),
   P("p4", "pending", legacy), P("p5", "pending", sugg, { suggested_by: "u_me" }), P("p6", "approved", calls, { reviewer: "u_me", reviewed_at: "2026-11-19T06:00:00Z" }),
   P("p7", "rejected", rn, { reviewer: "u_me", reviewed_at: "2026-11-18T06:00:00Z" }), P("p8", "applied", calls, { reviewer: "u_me", applied_at: "2026-11-17T06:00:00Z" })]
    .forEach((p) => { const { id, ...d } = p; store.proposals[id] = d; });
  const S = (id, d) => (store.sources[id] = d);
  S("crm-clients", { name: "Clients in Attio", type: "attio-crm", enabled: true, order: 1, settings: { lifecycle_value: "Customer", former_value: "Churned", fields: {} } });
  S("calls", { name: "Calls in Attio", type: "attio-calls", enabled: true, order: 2, settings: { max_calls_per_run: 15, skip_titles: ["1:1"] }, resync: { status: "requested", days: 30, requested_by: "u_me", requested_at: "2026-11-19T07:00:00Z" } });
  S("release-notes", { name: "Release notes", type: "web-page", enabled: true, order: 3, settings: { url: "https://example.com/changelog/llms.txt" }, resync: { status: "done", days: 30, done_at: "2026-11-18T04:10:00Z", items_read: 12, proposals: 2 } });
  S("shared-documents", { name: "Shared documents", type: "google-drive", enabled: true, order: 4, settings: { folder_id: "abc" } });
  S("brand-os", { name: "Brand OS", type: "web-page", enabled: false, order: 6, settings: { url: "https://x" } });
  store.config.settings = { rules: { banned_text: ["\u2014", "\u2013"], never_record: ["Pricing"] }, schedule: { apply: "Weekdays at 9:01 IST", apply_url: "https://claude.ai/code/routines/trig_example", ingest_every: { mode: "daily", at: "03:00", tz: "Asia/Kolkata" } } };
  store.runs.r1 = { task: "apply", status: "ok", started_at: "2026-11-19T03:31:00Z", summary: "Nothing to apply." };
  Object.assign(store.config.settings.schedule, window.__SCHED || {});
  if (window.__APPLY_META) store.meta.apply = window.__APPLY_META;
  store.meta.kb = window.__KB || null;
  store.meta.ingest = { cursors: { calls: "2026-11-18T09:46:50Z" }, stats: {} };

  const merge = (a, b) => { const o = Object.assign({}, a); for (const [k, v] of Object.entries(b)) o[k] = v && typeof v === "object" && !Array.isArray(v) && o[k] && typeof o[k] === "object" && !Array.isArray(o[k]) ? merge(o[k], v) : v; return o; };
  const snapOf = (col) => ({ docs: Object.entries(store[col] || {}).map(([id, d]) => ({ id, data: () => JSON.parse(JSON.stringify(d)) })) });
  const notify = () => listeners.forEach((l) => l());
  window.__store = store; window.__writes = []; window.__prompts = [];
  const db = {
    collection: (col) => {
      const q = { orderBy: () => q, limit: () => q,
        onSnapshot: (cb) => { const l = () => cb(snapOf(col)); listeners.push(l); setTimeout(l, 10); },
        add: async (d) => { store[col]["s" + Date.now()] = d; notify(); } };
      return q;
    },
    doc: (path) => {
      const segs = path.split("/"), id = segs.pop(), col = segs.join("/");
      store[col] = store[col] || {};
      return {
        onSnapshot: (cb) => { const l = () => cb({ exists: !!store[col][id], data: () => JSON.parse(JSON.stringify(store[col][id] || null)) }); listeners.push(l); setTimeout(l, 10); },
        update: async (f) => { window.__writes.push({ path, f }); store[col][id] = merge(store[col][id] || {}, f); setTimeout(notify, 5); },
        set: async (f) => { window.__writes.push({ path, f, set: true }); store[col][id] = f; setTimeout(notify, 5); },
        delete: async () => { delete store[col][id]; setTimeout(notify, 5); },
      };
    },
  };
  const user = { me: async () => ({ id: "u_me", canEdit: true }), can: async () => true, profiles: async (ids) => Object.fromEntries(ids.map((i) => [i, { name: "Sam" }])) };
  const mcp = { listTools: async () => ({ servers: [] }) };
  const sample = async () => ({ text: "x" });
  sample.json = (prompt, opts) => new Promise((res, rej) => {
    window.__prompts.push({ prompt, opts });
    const t = setTimeout(() => res(window.__nextAnswer || { text: "- A collections firm asks for a report API. Seen 1 time. Last seen: November 2026.", title: "Record the ask for a report API", note: "Named the buyer as a collections firm." }), window.__delay || 300);
    if (opts && opts.signal) opts.signal.addEventListener("abort", () => { clearTimeout(t); rej({ code: "cancelled" }); });
  });
  const caps = { db, user, mcp, sample };
  window.claude = { use: (n) => new Promise((r) => setTimeout(() => r(caps[n] || null), 20)) };
})();

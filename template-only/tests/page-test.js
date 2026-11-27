// Test of a control panel page in a real browser, against a stand-in for the page's runtime (panel-mock.js).
// usage: node page-test.js <path to the page's index.html> <company name the page should show> [folder for what the page stored]
// Needs Node with Playwright and its Chromium. run_all.py runs this for you.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const [pagePath, company, outDir] = process.argv.slice(2);
const mock = fs.readFileSync(path.join(__dirname, "panel-mock.js"), "utf8");
const KB = {
  files: {
    "internal/call-insights.md": { holds: "Pains, objections, feature asks", audience: "internal", sections: ["Pains", "Objections", "Feature asks"], sample: "- A buyer asks for X.", format: "" },
    "internal/clients.md": { holds: "Who the clients are", audience: "internal", sections: ["Clients"], sample: "", format: "" },
    "releases.md": { holds: "What shipped", audience: "customer-facing", sections: ["2026"], sample: "", format: "" },
  },
  routing: "| Change | File |\n|---|---|\n| What shipped | releases.md |",
};
const results = [];
const check = (name, ok, detail) => { results.push({ name, ok: !!ok, detail }); };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource|net::/.test(m.text())) errors.push(m.text()); });
  await page.route(/fonts\.(googleapis|gstatic)\.com/, (r) => r.abort());
  await page.addInitScript((kb) => { window.__KB = kb; }, KB);
  await page.addInitScript(mock);
  await page.goto("file://" + path.resolve(pagePath));
  await page.waitForSelector("article.card");

  check("title names the company", (await page.title()) === company + " Knowledge Review", await page.title());
  check("eyebrow names the company", (await page.textContent(".eyebrow")).trim() === company + " knowledge base");
  check("no stray null text or placeholders", !/\bnull\b|__[A-Z_]+__/.test(await page.innerText("body")));
  check("5 pending cards", (await page.locator("article.card").count()) === 5);

  // Source filter, including a legacy name-only source and suggestions.
  const opts = await page.locator("#src-filter option").allTextContents();
  check("source filter options", opts.join("|") === "All sources (5)|Calls in Attio (2)|Release notes (1)|Shared documents (1)|Suggested changes (1)", opts.join("|"));
  await page.selectOption("#src-filter", "calls");
  check("filter to calls shows 2", (await page.locator("article.card").count()) === 2);
  await page.selectOption("#src-filter", "all");

  // Revise with Claude: the prompt carries the kb map and the company, and approval writes the item fields.
  const p1 = page.locator('article.card[data-id="p1"]');
  await p1.getByRole("button", { name: "Revise with Claude" }).click();
  await page.fill("#ctx-p1", "The buyer is a collections firm.");
  await p1.getByRole("button", { name: "Revise", exact: true }).click();
  await p1.getByRole("button", { name: "Approve this version" }).waitFor();
  const prompt = await page.evaluate(() => window.__prompts[0]);
  check("prompt names the company", prompt.prompt.includes(company + "'s knowledge base"));
  check("prompt carries the kb map and routing", prompt.prompt.includes("internal/clients.md") && prompt.prompt.includes("| What shipped | releases.md |"));
  check("sample options", prompt.opts.modelTier === "default" && prompt.opts.cache === false);
  check("card shows what Claude changed", (await p1.locator(".changes").count()) === 1);
  await p1.getByRole("button", { name: "Approve this version" }).click();
  await page.waitForFunction(() => window.__store.proposals.p1.status === "approved");
  const p1doc = await page.evaluate(() => window.__store.proposals.p1);
  check("approve writes final_text, original and revision_context",
    p1doc.final_text.startsWith("- A collections firm") && p1doc.original && p1doc.original.title === "Record ask p1" && p1doc.revision_context === "The buyer is a collections firm." && p1doc.title === "Record the ask for a report API");

  // A revision into an unknown file blocks approval.
  await page.evaluate(() => { window.__nextAnswer = { file: "nope.md", text: "- X.", note: "Moved." }; });
  const p2 = page.locator('article.card[data-id="p2"]');
  await p2.getByRole("button", { name: "Revise with Claude" }).click();
  await page.fill("#ctx-p2", "Move it.");
  await p2.getByRole("button", { name: "Revise", exact: true }).click();
  await p2.locator(".error").first().waitFor();
  check("unknown file blocks approval", (await p2.locator(".error").first().textContent()).includes("no file called nope.md") && (await p2.getByRole("button", { name: "Approve this version" }).count()) === 0);
  await p2.getByRole("button", { name: "Cancel" }).click();

  // Approved tab: write-in card and Move back restoring the original.
  await page.getByRole("button", { name: /^Approved/ }).click();
  const writeIn = page.locator(".writein");
  await writeIn.waitFor();
  const card1 = page.locator(".card", { has: writeIn });
  check("write-in card shows the schedule and links to the task", (await writeIn.innerText()).includes("runs weekdays at 9:01 IST") && (await card1.locator('a[href*="/code/routines/"]').count()) === 1);
  check("no Write in now button unless write-ins are batched", (await page.locator("#writein-now").count()) === 0);
  await page.locator('article.card[data-id="p1"]').getByRole("button", { name: "Move back to pending" }).click();
  await page.waitForFunction(() => window.__store.proposals.p1.status === "pending");
  const back = await page.evaluate(() => window.__store.proposals.p1);
  check("move back restores the original", back.title === "Record ask p1" && back.original === null && back.final_text === null);

  // Sources tab: resync row, cancel and request.
  await page.click("#tab-sources");
  await page.waitForSelector("article.card, .card");
  const body = await page.innerText("main");
  check("sources tab shows resync state", /Resync/.test(body) && /Cancel resync/.test(body));
  await page.getByRole("button", { name: "Cancel resync" }).first().click();
  await page.waitForFunction(() => window.__store.sources.calls.resync.status === "cancelled");
  check("cancel resync writes cancelled", true);
  check("no stray null text on sources", !/\bnull\b/.test(await page.innerText("main")));
  const sugSrc = page.locator('[data-source="suggested-changes"]');
  check("suggested changes is listed as a source, always on", (await sugSrc.innerText()).includes("Suggested changes") && (await sugSrc.innerText()).includes("Always on") && (await sugSrc.innerText()).includes("Nothing yet") && (await sugSrc.innerText()).includes("Waiting for review") && (await page.locator('main > [data-source="suggested-changes"]').count()) === 1);
  check("it comes first and counts changes waiting for review", (await page.locator("main > .card").first().getAttribute("data-source")) === "suggested-changes" && /Waiting for review\s*1 change/.test(await sugSrc.innerText()), await sugSrc.innerText());
  await sugSrc.getByRole("button", { name: "Edit" }).click();
  await page.fill("#src-suggested-changes-guide", "Trust product guides over call notes.");
  await page.fill("#src-suggested-changes-never", "Pricing\nCustomer contact names");
  await sugSrc.getByRole("button", { name: "Save" }).click();
  await page.waitForFunction(() => !!window.__store.sources["suggested-changes"]);
  const ssrc = await page.evaluate(() => window.__store.sources["suggested-changes"]);
  check("saving its guidelines creates the source document", ssrc.type === "suggestions" && ssrc.enabled === true && ssrc.guidelines === "Trust product guides over call notes." && ssrc.never_record.join("|") === "Pricing|Customer contact names" && ssrc.name === "Suggested changes");
  await page.waitForFunction(() => document.querySelector('[data-source="suggested-changes"]').innerText.includes("Trust product guides"));
  check("the saved source shows once, with its guidelines", (await page.locator('[data-source="suggested-changes"]').count()) === 1 && (await page.locator("main").innerText()).includes("Customer contact names"));
  await sugSrc.getByRole("button", { name: "Open Suggest a change" }).click();
  check("its button opens the Suggest a change tab", (await page.locator("#compose-form").count()) === 1);
  await page.click("#tab-sources");

  await page.click("#tab-activity");
  check("hourly wording by default", (await page.innerText("main")).includes("The task wakes up every hour"));
  for (const t of ["suggest", "rules", "activity", "install"]) { await page.click("#tab-" + t); await page.waitForTimeout(80); }
  check("install tab renders (the mock has no repo link)", (await page.innerText("main")).includes("Repository link not set yet"));
  check("no page errors", errors.length === 0, errors.join(" | "));

  // Batched write-ins and an ingest task that wakes once a day.
  const page2 = await browser.newPage();
  page2.on("pageerror", (e) => errors.push(String(e)));
  await page2.route(/fonts\.(googleapis|gstatic)\.com/, (r) => r.abort());
  await page2.addInitScript(() => {
    window.__SCHED = { apply_every: { mode: "daily", at: "09:01", tz: "Asia/Kolkata", days: [1, 2, 3, 4, 5] }, ingest_wakes: "Daily at 9:30 IST" };
    window.__APPLY_META = { last_run: "2026-11-19T08:34:37Z" };
  });
  await page2.addInitScript(mock);
  await page2.goto("file://" + path.resolve(pagePath) + "#approved");
  const btn = page2.locator("#writein-now");
  await btn.waitFor();
  check("batched: Write in now is offered", await btn.isEnabled());
  await btn.click();
  await page2.waitForFunction(() => !!window.__store.config.settings.schedule.apply_now_requested_at);
  const sched = await page2.evaluate(() => window.__store.config.settings.schedule);
  check("request is recorded and the rest of the schedule is kept", sched.apply_now_requested_by === "u_me" && sched.apply === "Weekdays at 9:01 IST" && sched.apply_every.at === "09:01" && !!sched.ingest_every);
  await page2.locator(".ok", { hasText: "A write-in was requested" }).waitFor();
  check("request shows who asked, and the button waits", (await page2.locator(".ok").innerText()).includes("by Sam. It starts within the hour.") && (await btn.isDisabled()));
  await page2.evaluate(() => window.claude.use("db").then((db) => db.doc("meta/apply").set({ last_run: new Date(Date.now() + 60000).toISOString() })));
  await page2.locator(".ok", { hasText: "A write-in was requested" }).waitFor({ state: "detached" });
  check("after the task runs, the request clears", await btn.isEnabled());
  await page2.click("#tab-activity");
  const act = () => page2.innerText("main");
  check("activity names the real wake time", (await act()).includes("The task wakes up daily at 9:30 IST") && (await act()).includes("Write in now on the Approved tab"));
  await page2.getByRole("button", { name: "Check sources now" }).click();
  await page2.locator(".ok", { hasText: "A check was requested" }).waitFor();
  check("a requested check promises the next wake, not the hour", (await page2.locator(".ok").innerText()).includes("It runs the next time the task wakes up (daily at 9:30 IST)."));
  check("no page errors (batched)", errors.length === 0, errors.join(" | "));

  // File structure: the Files tab, a structure plan, and a revision into a new file.
  const page3 = await browser.newPage();
  page3.on("pageerror", (e) => errors.push(String(e)));
  await page3.route(/fonts\.(googleapis|gstatic)\.com/, (r) => r.abort());
  await page3.addInitScript((kb) => { window.__KB = kb; }, KB);
  await page3.addInitScript(mock);
  await page3.goto("file://" + path.resolve(pagePath) + "#files");
  await page3.waitForSelector('article[data-file="releases.md"]');
  check("files tab lists the files with their sections", (await page3.locator("article[data-file]").count()) === 3 && (await page3.locator('article[data-file="internal/call-insights.md"]').innerText()).includes("Objections"));
  await page3.evaluate(() => { window.__nextAnswer = { title: "Create a partners file", why: "Partner facts get their own place.", note: "Two steps.", steps: [
    { do: "create_file", file: "partners.md", title: "Partners", holds: "Partner names and what each does", read_when: "Partner questions", audience: "customer-facing" },
    { do: "move_section", from: "references/internal/call-insights.md", section: "## Objections", to: "partners.md" }] }; });
  await page3.fill("#structure-ask", "Make a partners file and move Objections there.");
  await page3.getByRole("button", { name: "Draft the plan" }).click();
  await page3.locator("#structure-plan").waitFor();
  check("a plan that leaks internal content is blocked", (await page3.locator("main .error").first().innerText()).includes("move internal content") && (await page3.getByRole("button", { name: "Approve this plan" }).count()) === 0);
  await page3.evaluate(() => { window.__nextAnswer = { title: "Create internal/partners.md and move Objections into it", why: "Partner facts get their own place.", note: "Made it internal.", steps: [
    { do: "create_file", file: "internal/partners.md", title: "Partners", holds: "Partner names and what each does", read_when: "Partner questions", audience: "internal" },
    { do: "move_section", from: "internal/call-insights.md", section: "Objections", to: "internal/partners.md" }] }; });
  await page3.getByRole("button", { name: "Draft again" }).click();
  await page3.getByRole("button", { name: "Approve this plan" }).waitFor();
  check("the plan is shown in plain words", (await page3.locator("#structure-plan").innerText()).includes("Move the whole section") && (await page3.locator("#structure-plan li").count()) === 2);
  await page3.getByRole("button", { name: "Approve this plan" }).click();
  await page3.waitForFunction(() => Object.values(window.__store.proposals).some((p) => p.change === "restructure"));
  const sp = await page3.evaluate(() => Object.entries(window.__store.proposals).find(([, p]) => p.change === "restructure"));
  check("approving creates an approved structure proposal with the plan", /^p-\d{8}-[a-z0-9]{6}$/.test(sp[0]) && sp[1].status === "approved" && sp[1].plan.steps.length === 2 && sp[1].reviewer === "u_me" && sp[1].proposed_text.startsWith("1. Create the file internal/partners.md"));
  await page3.waitForSelector('article[data-file="internal/partners.md"]');
  check("the map shows the result before it is written in", (await page3.locator('article[data-file="internal/partners.md"]').innerText()).includes("Created at the next write-in")
    && (await page3.locator('article[data-file="internal/partners.md"]').innerText()).includes("Objections") && !(await page3.locator('article[data-file="internal/call-insights.md"]').innerText()).includes("Objections"));
  await page3.click("#tab-review");
  await page3.getByRole("button", { name: /^Approved/ }).click();
  const sc = page3.locator('article.card[data-id="' + sp[0] + '"]');
  await sc.waitFor();
  check("the structure change has its own card", (await sc.innerText()).includes("File structure") && (await sc.locator("ol.steps li").count()) === 2);
  await page3.getByRole("button", { name: /^Pending/ }).click();
  await page3.evaluate(() => { window.__nextAnswer = { file: "partner-notes.md", section: "Partners", change: "add", text: "- A partner note.", audience: "customer-facing", note: "Put it in a new file.", new_file: { title: "Partner notes", holds: "Notes about partners", read_when: "Partner questions" } }; });
  const q2 = page3.locator('article.card[data-id="p2"]');
  await q2.getByRole("button", { name: "Revise with Claude" }).click();
  await page3.fill("#ctx-p2", "This belongs in a new file for partner notes.");
  await q2.getByRole("button", { name: "Revise", exact: true }).click();
  await q2.getByRole("button", { name: "Approve this version" }).waitFor();
  check("a revision can go into a new file", (await q2.innerText()).includes("Creates the file partner-notes.md") && (await q2.locator(".warn").allInnerTexts()).join(" ").includes("creates a new file"));
  await q2.getByRole("button", { name: "Approve this version" }).click();
  await page3.waitForFunction(() => window.__store.proposals.p2.status === "approved");
  const p2doc = await page3.evaluate(() => window.__store.proposals.p2);
  check("approving it records the new file", p2doc.file === "partner-notes.md" && p2doc.new_file.holds === "Notes about partners" && p2doc.new_file.audience === "customer-facing" && p2doc.change === "add" && p2doc.original.file === "internal/call-insights.md");
  await page3.getByRole("button", { name: /^Approved/ }).click();
  await page3.locator('article.card[data-id="p2"]').getByRole("button", { name: "Move back to pending" }).click();
  await page3.waitForFunction(() => window.__store.proposals.p2.status === "pending");
  const p2back = await page3.evaluate(() => window.__store.proposals.p2);
  check("moving it back drops the new file", p2back.new_file === null && p2back.file === "internal/call-insights.md");
  check("no page errors (structure)", errors.length === 0, errors.join(" | "));

  // The Suggest a change tab is one chat-style box: a message, any number of files, Send.
  const page4 = await browser.newPage();
  page4.on("pageerror", (e) => errors.push(String(e)));
  const outside = [];
  page4.on("request", (r) => { if (!r.url().startsWith("file:") && !/fonts\.(googleapis|gstatic)\.com/.test(r.url())) outside.push(r.url()); });
  await page4.route(/fonts\.(googleapis|gstatic)\.com/, (r) => r.abort());
  await page4.addInitScript((kb) => { window.__KB = kb; }, KB);
  await page4.addInitScript(mock);
  await page4.goto("file://" + path.resolve(pagePath) + "#suggest");
  await page4.waitForSelector("#compose-form");
  const fx = (n) => path.join(__dirname, "fixtures", n);
  const bytesOf = (parts, f) => Buffer.from(Object.keys(parts).sort().filter((k) => parts[k].f === f).map((k) => parts[k].b64).join(""), "base64");
  const chips = () => page4.locator("#compose-files .chip");
  const sentCount = () => page4.evaluate(() => Object.keys(window.__store.suggestions).length);
  check("one box and two buttons, nothing else to fill in", (await page4.locator("#compose-form textarea, #compose-form input:not([hidden]), #compose-form select").count()) === 1 && (await page4.locator("#compose-form button").count()) === 2);

  // A short message with nothing attached is a plain suggestion, and Enter sends it.
  await page4.fill("#compose-text", "Campaigns is live now, not in beta.");
  await page4.press("#compose-text", "Enter");
  await page4.waitForFunction(() => Object.keys(window.__store.suggestions).length === 1);
  const plain = await page4.evaluate(() => Object.values(window.__store.suggestions)[0]);
  check("a short message becomes a plain suggestion, sent with Enter", plain.text === "Campaigns is live now, not in beta." && plain.status === "new" && plain.kind === undefined && plain.created_by === "u_me" && (await page4.inputValue("#compose-text")) === "");
  await page4.fill("#compose-text", "Line one");
  await page4.press("#compose-text", "Shift+Enter");
  await page4.type("#compose-text", "line two");
  check("Shift and Enter starts a new line and sends nothing", (await page4.inputValue("#compose-text")) === "Line one\nline two" && (await sentCount()) === 1);
  await page4.fill("#compose-text", "");
  await page4.press("#compose-text", "Enter");
  check("an empty message is not sent", (await page4.locator("#compose-form .error").innerText()).includes("Write a message or attach a file first") && (await sentCount()) === 1);

  // Several files at once, added in two goes, one removed, then sent with one message.
  await page4.setInputFiles("#compose-file", [fx("mixed.docx"), fx("scan.pdf"), fx("call.vtt")]);
  await page4.setInputFiles("#compose-file", [fx("note.doc"), fx("bars.png"), fx("scan.pdf")]);
  check("files add up across picks, without doubles", (await chips().count()) === 5, String(await chips().count()));
  await page4.getByRole("button", { name: "Remove call.vtt" }).click();
  check("a file can be taken off again", (await chips().count()) === 4 && !(await page4.locator("#compose-files").innerText()).includes("call.vtt"));
  await page4.setInputFiles("#compose-file", [{ name: "recording.mp3", mimeType: "audio/mpeg", buffer: Buffer.alloc(100, 65) }, { name: "huge.pdf", mimeType: "application/pdf", buffer: Buffer.alloc(10 * 1024 * 1024 + 1, 65) }]);
  const refused = await page4.locator("#compose-form .error").innerText();
  check("a recording and an oversized file are refused, the rest stay", refused.includes("recording.mp3") && refused.includes("attach its transcript") && refused.includes("huge.pdf") && refused.includes("up to 10 MB") && (await chips().count()) === 4, refused);
  await page4.fill("#compose-text", "Please update the knowledge base with everything in these documents.");
  await page4.getByRole("button", { name: "Send" }).click();
  await page4.waitForFunction(() => Object.values(window.__store.suggestions).some((s) => s.kind === "upload"));
  const up = await page4.evaluate(() => { const [id, d] = Object.entries(window.__store.suggestions).find(([, s]) => s.kind === "upload"); return { id, d, parts: window.__store["suggestions/" + id + "/parts"] }; });
  const names = ["mixed.docx", "scan.pdf", "note.doc", "bars.png"];
  check("one message carries all four files", /^u-\d{8}-[a-z0-9]{6}$/.test(up.id) && up.d.status === "new" && up.d.text === "Please update the knowledge base with everything in these documents." && up.d.text_parts === 0
    && up.d.name === "mixed and 3 more" && up.d.files.map((f) => f.name).join() === names.join() && up.d.parts === Object.keys(up.parts).length && up.d.files.reduce((s, f) => s + f.parts, 0) === up.d.parts && up.d.created_by === "u_me", JSON.stringify(up.d));
  names.forEach((n, i) => check(n + " is stored byte for byte", bytesOf(up.parts, i + 1).equals(fs.readFileSync(fx(n))) && up.d.files[i].bytes === fs.statSync(fx(n)).size && up.d.files[i].ext === n.split(".").pop()));
  check("the box is empty again after sending", (await chips().count()) === 0 && (await page4.inputValue("#compose-text")) === "");
  const row = page4.locator('article[data-sent="' + up.id + '"]');
  await row.waitFor();
  check("the sent message lists its files and waits", (await row.innerText()).includes("Waiting to be read") && (await row.locator(".chip").count()) === 4 && (await row.innerText()).includes("Please update the knowledge base"));
  check("the page reads nothing itself and loads nothing from outside", outside.length === 0, outside.join(" "));

  // Files with no message at all, and a larger file split into pieces.
  const big = Buffer.alloc(700 * 1024); for (let i = 0; i < big.length; i++) big[i] = (i * 31 + 7) % 251;
  await page4.setInputFiles("#compose-file", [{ name: "deck.pptx", mimeType: "application/octet-stream", buffer: big }]);
  await page4.getByRole("button", { name: "Send" }).click();
  await page4.waitForFunction(() => Object.values(window.__store.suggestions).some((s) => s.name === "deck"));
  const bigUp = await page4.evaluate(() => { const [id, d] = Object.entries(window.__store.suggestions).find(([, s]) => s.name === "deck"); return { d, parts: window.__store["suggestions/" + id + "/parts"] }; });
  check("files can be sent with no message, and a larger one joins back exactly", bigUp.d.text === "" && bigUp.d.parts === 6 && Object.values(bigUp.parts).every((x) => x.b64.length <= 180000) && bytesOf(bigUp.parts, 1).equals(big), bigUp.d.parts + " parts");

  // A very long pasted message is kept whole, in parts.
  const long = ("Speaker A: we want one place to edit every message. ".repeat(40) + "\n").repeat(70);
  await page4.fill("#compose-text", long);
  await page4.getByRole("button", { name: "Send" }).click();
  await page4.waitForFunction(() => Object.values(window.__store.suggestions).some((s) => s.text_parts > 0));
  const up2 = await page4.evaluate(() => { const [id, d] = Object.entries(window.__store.suggestions).find(([, s]) => s.text_parts > 0); const parts = window.__store["suggestions/" + id + "/parts"]; return { id, d, parts, joined: Object.keys(parts).sort().map((k) => parts[k].text).join(""), max: Math.max(...Object.values(parts).map((x) => x.text.length)) }; });
  check("a long pasted transcript is kept whole", up2.d.kind === "upload" && up2.d.files.length === 0 && up2.d.text_parts === Object.keys(up2.parts).length && up2.d.text_parts > 1 && up2.max <= 60000 && Object.values(up2.parts).every((x) => x.f === 0)
    && up2.joined === long.replace(/[ \t]+\n/g, "\n").trim() && up2.joined.length === up2.d.chars && up2.d.text.length === 280, up2.d.text_parts + " parts, " + up2.d.chars);

  // Save what the page stored, in the shape the task gets it, for the end-to-end check of ops/upload_file.py.
  const e2e = outDir || path.join(require("os").tmpdir(), "panel-test-out");
  fs.rmSync(e2e, { recursive: true, force: true });
  for (const u of [up, up2]) {
    const dir = path.join(e2e, "suggestions", u.id, "parts");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(e2e, "suggestions", u.id + ".json"), JSON.stringify({ id: u.id, data: u.d, version: 1 }, null, 1));
    for (const [k, v] of Object.entries(u.parts)) fs.writeFileSync(path.join(dir, k + ".json"), JSON.stringify({ id: k, data: v, version: 1 }));
  }
  fs.writeFileSync(path.join(e2e, "ids.txt"), up.id + "\n" + up2.id + "\n");

  // The task has read the files: the changes show under Review as Manual upload, each naming its own file.
  await page4.evaluate((id) => {
    const src = (title) => ({ kind: "upload", id: "manual-upload", name: "Manual upload", title, upload_id: id, date: "2026-11-26T05:00:00Z" });
    const base = { status: "pending", audience: "customer-facing", change: "add", confidence: "high", created_at: "2026-11-26T05:10:00Z", file: "releases.md", section: "2026", why: "From the files.", evidence: "Flows runs multi step journeys", suggested_by: "u_me" };
    window.__store.proposals.pu1 = Object.assign({}, base, { title: "Say what Flows does", proposed_text: "- Flows runs multi step journeys across channels.", source: src("mixed.docx") });
    window.__store.proposals.pu2 = Object.assign({}, base, { title: "Record the retry window", proposed_text: "- Connect retries a failed SMS within 8 seconds.", source: src("scan.pdf"), evidence: "Table on page 1: SMS, 8 seconds" });
    return window.claude.use("db").then((db) => db.doc("suggestions/" + id).update({ status: "converted", proposal_ids: ["pu1", "pu2"], note: "2 changes proposed. 3 points were already in the knowledge base." }));
  }, up.id);
  await row.getByRole("button", { name: "Show the changes under Review" }).waitFor();
  check("a read message says what came of it", (await row.innerText()).includes("Turned into 2 changes") && (await row.innerText()).includes("Claude: 2 changes proposed. 3 points were already in the knowledge base."));
  await row.getByRole("button", { name: "Show the changes under Review" }).click();
  await page4.waitForSelector('article.card[data-id="pu1"]');
  check("review shows only that message's changes", (await page4.locator("article.card[data-id]").count()) === 2 && (await page4.locator("#src-filter option:checked").innerText()) === "Manual upload: mixed and 3 more (2)");
  check("each card names its own file and who sent it", (await page4.locator('article.card[data-id="pu1"] .meta').innerText()).includes("Uploaded by Sam (Manual upload)") && (await page4.locator('article.card[data-id="pu1"] cite').innerText()) === "mixed.docx" && (await page4.locator('article.card[data-id="pu2"] cite').innerText()) === "scan.pdf");
  await page4.getByRole("button", { name: "Approve all (2)" }).click();
  await page4.getByRole("button", { name: "Yes, do it" }).click();
  await page4.waitForFunction(() => window.__store.proposals.pu1.status === "approved" && window.__store.proposals.pu2.status === "approved");
  check("approve all approves only that message's changes", await page4.evaluate(() => window.__store.proposals.p1.status === "pending"));
  check("no page errors (suggest)", errors.length === 0, errors.join(" | "));

  await browser.close();
  for (const r of results) console.log((r.ok ? "PASS " : "FAIL ") + r.name + (r.ok || !r.detail ? "" : "  -> " + r.detail));
  process.exit(results.every((r) => r.ok) ? 0 : 1);
})().catch((e) => { console.error("ERROR", e.message); for (const r of results) console.log((r.ok ? "PASS " : "FAIL ") + r.name); process.exit(2); });

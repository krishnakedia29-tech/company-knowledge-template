---
name: kb-setup
description: "Set up this repository as the company's knowledge base: fill in the company, publish its control panel, seed the sources and rules, create the scheduled tasks that keep it current, and print how everyone installs it. Use when someone asks to set up, finish setting up, or repair the knowledge base in this repository, or runs /kb-setup."
---

# Set up this knowledge base

This repository is a copy of the Company Knowledge template. Your job is to turn it into one company's knowledge base. You might be running in Claude Code on a computer, in the Code tab of Claude Desktop, or in a browser session at claude.ai/code. The person may not be technical: keep each message short, ask questions in batches, and say what you are doing in one line per step.

When you finish, the company has:
- **This repo** as its knowledge base. It installs as a Claude plugin, and its main skill is `skills/<slug>-knowledge`.
- **A control panel** (a claude.ai page) where people review changes with one click, manage sources, connectors and rules, see activity, and find install steps.
- **Two scheduled tasks** on this person's Claude account: *ingest* proposes changes from the sources as often as the control panel says (daily by default), and *apply* writes approved changes into this repo (within the hour by default, or batched with a Write in now button for editors).

## 0. Where are we?

- If `git remote get-url origin` names the template itself (a repository called `company-knowledge-template`) and not a company's own copy, stop. The template stays blank. Point the person to "Start a new company" in its README to make their copy first, and offer to run the `gh repo create` line there for them if `gh` is signed in. Creating a repo is visible to their organization, so show the owner, the name `<slug>-knowledge` and that it will be private, and get a yes first.
- If `skills/__SLUG__-knowledge` exists, this is a fresh copy: do every step.
- If it does not, setup already ran. Ask what to repair (republish the control panel, recreate the scheduled tasks, add a source), and do only that part.
- To bring in a newer version of the software into a copy that is already set up: get a checkout of the template (`git clone` it next to this repository), and from that checkout run `python3 template-only/update_copy.py <path to this repository>`. It copies every shared file across and keeps this company's name, theme, logo, knowledge and settings. Then run `python3 ops/check_kb.py` here, commit and push, and republish the control panel if the update said the page changed. Running it with `--check` first shows what would change.
- If the person already gave the company name and slug, do not ask again.

## 1. Check the ground

- `git remote get-url origin` names the company's repo, for example `github.com/acme/acme-knowledge`. Note the owner/repo pair.
- Cloud scheduled tasks clone the repo through the person's GitHub account connected to Claude. If it isn't connected, Claude refuses to save the tasks (`github_token_missing`). Ask them to connect it at https://claude.ai/connect-github before step 6.
- Note which claude.ai connectors this session has. Their tool names start with `mcp__claude_ai_<Name>__`, for example Attio or Google Drive. Sources can only use connectors the person has connected (claude.ai Settings, Connectors).

## 2. Ask, in one batch

- Company name, slug (lowercase with hyphens; default: the repo name without `-knowledge`), a one-line description, and product names. Product names go into the skill description, so Claude loads it whenever one is mentioned.
- Existing material to import: an existing knowledge skill or documents (they can attach files or paste a link).
- Which sources to read. Offer only those whose connector is present, from the adapters in `ops/sources/`:

| Type | Needs | Ask for |
|---|---|---|
| `attio-crm` | Attio | Which Lifecycle Stage value means client (call `list-attribute-definitions` on `companies` to show the real options). Then which fields hold industry, products and go-live. They can also pick these later on the control panel. |
| `attio-calls` | Attio | Meeting titles to skip, such as 1:1 or standup |
| `google-drive` | Google Drive | The folder link; the ID is the part after `/folders/` |
| `web-page` | nothing | URLs: release notes, changelog, docs. Prefer an `llms.txt` index when the site has one. |

For a connected connector with no adapter (HubSpot, Salesforce, Notion, Gong, Zime and so on), offer to draft `ops/sources/<type>.md` with the same sections as the existing adapters: settings, what it feeds, Fetch (new since a cursor, oldest first, plus catch-up windows), Extract, source fields, and Never record. Use that connector's real tool names and parameters from this session. Never guess a parameter, and make one safe read call to learn the response shape. Show the draft and get a yes.

Sources always start from the day they are added. Older material comes in only when someone asks for a catch-up on the control panel, so do not offer a backfill now.

## 3. Fill in the company

```bash
python3 template-only/setup.py --company "<Company>" --slug <slug> --products "<Product A, Product B>"
```

This also replaces `README.md`, which until now described the template, with the company's own README. Then replace `<owner>` in `README.md` with the GitHub owner.

## 4. Import existing material (if any)

- Copy existing reference files into `skills/<slug>-knowledge/references/`, keeping their names. Internal-only material goes under `references/internal/`.
- Delete the starter files (`company.md`, `products.md`, `voice.md`) that imported files already cover. Then rewrite `INDEX.md` so every file has an accurate row; write **Holds** from each file's real headings, because ingest routes facts by it.
- Merge rules from an existing `SKILL.md` (voice, what never to claim, how to work with other skills) into the new one. Keep its four standard sections: How to use it, Lines that are never crossed, When the knowledge base has no answer, and When something new or corrected comes up.
- Remove instructions that describe an old manual update process (copying folders, uploading zips, version markers). Changes now go through the control panel.
- Other company skills that should ship with the knowledge base go into `skills/<name>/`, each with its own guides in a `references/` folder next to its `SKILL.md`. Delete any copies of knowledge files they carry: every fact lives once, in `<slug>-knowledge`. Make each of them tell Claude to load the `<slug>-knowledge` skill for facts and voice, by its name. Do not point at its folder by path: in claude.ai chat a skill can only reach its own folder, so a path into another skill's folder does not work there.
- Run `python3 ops/check_kb.py` and fix every error. For a file over the size budget, offer to split it by moving whole sections into new files, then update INDEX.md and every cross-reference.

## 5. Publish the control panel and seed it

1. Publish `control-panel/index.html` with the Artifact tool, `icon: "checklist"`, and these capabilities. Drop an `mcp` server the person has not connected.
   ```json
   { "db": { "rules": [
       { "path": "proposals",   "read": "view", "write": "admin" },
       { "path": "config",      "read": "view", "write": "admin" },
       { "path": "sources",     "read": "view", "write": "admin" },
       { "path": "runs",        "read": "view", "write": "admin" },
       { "path": "meta",        "read": "view", "write": "admin" },
       { "path": "suggestions", "read": "view", "write": "interact" } ] },
     "user": { "scopes": ["profile"] },
     "sample": {},
     "mcp": { "servers": [
       { "server": "claude_ai_Attio", "tools": ["list-attribute-definitions", "list-records"] },
       { "server": "claude_ai_Google_Drive", "tools": ["search_files"] } ] } }
   ```
   `sample` is what lets Revise with Claude on the Review tab ask Claude, on the account of whoever is looking at the page. Each person is asked to allow it the first time. Without it the page falls back to "Edit, then approve".

   The publish result names each connector's display name. The page calls them as "Attio" and "Google Drive"; if a display name differs, fix the page's calls and publish again.
2. Replace `__REVIEW_URL__` with the page URL in `kb.yaml`, `README.md` and `skills/<slug>-knowledge/SKILL.md`.
3. Seed the page's database with ArtifactData, in one `batch`:
   - `config/settings`: `{ rules: <rules in template-only/seed.yaml>, schedule: { ingest_every: <schedule.ingest_every in the same file, with tz set to the person's time zone, e.g. Asia/Kolkata>, apply: <when the apply task really runs, in plain words; "Every hour" for the default in step 7>, ingest_url: "", apply_url: "" }, repo_url: "https://github.com/<owner>/<repo>" }`. Ask how often to read the sources (every few hours, daily at a time, weekly, or only on request) and their time zone, or use daily at 03:00 local.
   - Ask whether approved changes should be written in within the hour (the default) or batched, for example on weekdays at 9:00. To batch, add `apply_every` to `schedule`, in the same shape as `ingest_every` (`daily` also takes `days`, with 0 for Sunday: `{ mode: "daily", at: "09:00", tz, days: [1, 2, 3, 4, 5] }`), and set `apply` to the same thing in plain words. The Approved tab then shows editors a Write in now button for anything that can't wait.
   - `meta/kb`: the map of the knowledge base that Revise with Claude reads to know which files and sections a change can go to. Build it from the files as they are now, exactly as step 7 of `ops/apply.md` describes: `{ files: { "<path under references/>": { holds, audience, sections, sample, format } }, routing, source, updated_at }`. The apply task refreshes it after every push, so seed it here only once.
   - `sources/<id>` per chosen source: `{ name, type, enabled: true, description, guidelines, never_record: [], settings, order }`. Use the defaults for the type: short plain-English description and guidelines that a non-technical colleague understands.
   - `meta/ingest`: `{ cursors: {}, last_ids: {}, stats: {}, last_run: null }`
4. Check it once: ArtifactData `list` on `sources` shows the seeded docs, and `get` on `meta/kb` lists every file in INDEX.md. A write to `sources` with `as_level: "interact"` is refused.
5. Tell the person how to share the page: approvers as **Editor**, colleagues who should suggest corrections as **Contributor**, read-only people as **Viewer**.

## 6. Commit and push

First remove the `template-only/` folder (`rm -rf template-only`). It holds what only the template needs: the setup script, the starting values you have now used, and the template's tests. A company's copy is the template without it.

```bash
rm -rf template-only && python3 ops/check_kb.py && git add -A && git commit -m "Set up the <Company> knowledge base" && git push origin HEAD:main
```

Push to `main` itself; browser sessions otherwise default to a `claude/` branch. Do not add branch protection to `main`, because the apply task pushes to it.

## 7. Create the scheduled tasks

Use the RemoteTrigger tool (load the `schedule` skill for the request shape). Attach the connectors the enabled sources need to ingest, and none to apply. Both wake every hour and `ops/due.py` decides whether there is work to do, so nobody has to edit a task to change a schedule: how often sources are read is set on the control panel (Activity tab), and write-ins are batched only if `schedule.apply_every` is set. A wake with nothing due ends in a few seconds.

| Task | When | Model | Allowed tools | Prompt |
|---|---|---|---|---|
| `<Company> knowledge: ingest` | hourly at :30 (`30 * * * *`); it reads the sources only when the control panel's schedule says so | Sonnet | Bash, Read, Glob, Grep, ArtifactData, ToolSearch, WebFetch | `Follow ops/ingest.md in this repository exactly. Do not edit, commit or push any files. Your only writes are to the control panel database named in kb.yaml.` |
| `<Company> knowledge: apply` | hourly at :00 (`0 * * * *`); with `schedule.apply_every` set it writes only when that says so or an editor presses Write in now | Opus | Bash, Read, Write, Edit, Glob, Grep, ArtifactData, ToolSearch | `Follow ops/apply.md in this repository exactly. Commit and push to the main branch itself, not to a new branch. If there is nothing approved and no new suggestion, stop immediately.` |

- New tasks get every connector on the account by default. Check the create result: ingest should list only the connectors its sources need, and apply none. If apply lists any, send an update with `clear_mcp_connections: true`, because apply handles text that came from outside and should have no tools beyond the repo and the page.
- Save both request bodies as `scheduled-tasks.json` at the top of the repository, commit and push.
- Write each task's link (`https://claude.ai/code/routines/<id>`) into `config/settings.schedule.ingest_url` and `apply_url`, so the Activity tab can open them and the Approved tab's "Write in now" card can link to the apply task.
- Keep both tasks hourly. The page's buttons (Check sources now, Write in now, resync and catch-up requests) are only picked up when a task wakes.
  - To write approved changes in less often, set `schedule.apply_every` (step 5) and leave the apply task hourly.
  - If the person insists on an ingest task that wakes less often, set `config/settings.schedule.ingest_wakes` to when it wakes in plain words, for example "Daily at 9:30 (Asia/Kolkata)". The page then stops promising "within the hour", and `ingest_every` should not ask for more than the task can do.
  - `config/settings.schedule.apply` is shown to reviewers as when approved changes get written in. Keep it a plain description of what really happens, for example "Weekdays at 9:00 (Asia/Kolkata)".
- **If RemoteTrigger isn't available on this surface:** give the person the table above to fill in at claude.ai/code/routines, then New routine, one field at a time, and ask them to paste back the two routine links.
- Run ingest once now (a first run is always due). It records the cursors, so sources start from today, and reads the full client list if a CRM source is on. Then check that the Activity tab shows the run.

## 8. Hand over

Tell the person, briefly:
1. **The control panel link.** Everything from here on happens there: review, sources and connectors, rules, catch-ups, activity.
2. **Install for everyone:** an Owner of their Claude Team or Enterprise organization installs the Claude GitHub App on the repo, then adds it under Organization settings, Plugins & skills, with **Sync automatically** on. The page's Install tab repeats this, and covers individuals and Claude Code.
3. **Cost:** ingest runs on their Claude plan, about 30k tokens plus about 6k per call transcript per day. Apply costs almost nothing when there is nothing to apply.

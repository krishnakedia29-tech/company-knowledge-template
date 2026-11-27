# How the knowledge base works

Read this if you are new to the knowledge base and want to understand all of it: what the parts are, how a fact gets in, who can do what, what runs on a timer, and what to check when something looks wrong. This file is the same in every company's copy. The company's own details (its control panel link, its sources, its schedules) are in the README at the top of the repository and on the control panel itself.

## The short version

The company's facts live as plain text files in a private GitHub repository. That repository installs as a Claude plugin, so everyone's Claude reads the same facts.

Nobody edits those files by hand day to day. A scheduled task reads the company's sources (the CRM, call recordings, a document folder, web pages) and writes each new fact as a **proposal** on a web page called the **control panel**. A person approves or rejects each proposal with one click. A second scheduled task writes the approved ones into the files and commits them. From there the plugin updates for everyone.

Nothing reaches the knowledge base without a person approving it.

## The parts

| Part | What it is | Where it lives | Who changes it |
|---|---|---|---|
| Knowledge files | The facts, as Markdown files | `skills/<slug>-knowledge/references/` in the repository | The apply task, from approved proposals. An admin can also edit and push. |
| Knowledge skill | Tells Claude when and how to use the files. `INDEX.md` lists every file, what it holds and who may see it | `skills/<slug>-knowledge/` | Rarely changed |
| Control panel page | The page people review on | A private page (an artifact) on claude.ai. Its source code is `control-panel/index.html` | Someone publishes a new version from the repository |
| Control panel database | Proposals, suggestions, sources, rules, schedules, run history | Inside the control panel page, not in the repository | Reviewers through the page, and the two tasks |
| Ingest task | Reads the sources and writes proposals. It never touches the files | A Claude scheduled task on one person's account (claude.ai/code/routines) | Its owner, on the task's page |
| Apply task | Writes approved proposals into the files and commits to `main` | Same place | Its owner, on the task's page |
| Task instructions | Exactly what the two tasks do | `ops/ingest.md`, `ops/apply.md`, `ops/sources/` | Edited in the repository |

The two tasks are ordinary Claude sessions that start on a timer, open this repository, and follow the instructions in `ops/`. There are no servers and no API keys. The ingest task reaches the sources through the claude.ai connectors of the person who owns it.

## The life of a change

1. **Something new appears in a source.** A call is recorded, a client changes stage in the CRM, a release note is published, a document lands in the shared folder.
2. **Ingest proposes it.** When a check of the sources is due, the ingest task reads what is new, decides which knowledge file and section each fact belongs in (using `INDEX.md`), and writes one proposal per fact to the control panel. Each proposal carries the exact text to add, replace or remove, the evidence quoted from the source, and a confidence level. Status: `pending`.
3. **A person reviews it.** On the control panel's Review tab an editor approves it, revises it with Claude, edits the text, or rejects it. Status: `approved` or `rejected`.
4. **Apply writes it in.** When a write-in is due, the apply task takes every approved proposal, makes the change in the file, runs the checks, commits to `main` and pushes. Status: `applied`, with a link to the commit. If the change cannot be made, for example because the line it replaces has changed since, the status is `failed` with the reason, and nothing is written for that proposal.
5. **Everyone's Claude picks it up.** An organization that syncs the repository automatically gets the new version without anyone doing anything. Individuals get it through plugin auto-update.

People can also start a change themselves. Anyone the page is shared with as a Contributor can type a correction on the **Suggest a change** tab, or attach whole documents there. Claude can add a correction too, when a conversation corrects a fact. Neither is an approval: the next run turns it into proposals, and an editor still has to approve each one.

## The control panel, tab by tab

| Tab | What it is for |
|---|---|
| **Review** | The queue. **Pending** holds proposals waiting for a decision, **Approved** holds the ones waiting to be written in, **History** holds applied, rejected and failed ones. A Source filter narrows any of the three to one source. |
| **Suggest a change** | One box, like a chat: type what should change, attach any number of documents, and send. Below it, what was sent and what became of each. |
| **Files** | Every knowledge file, who may see it, what it holds and its sections. Editors can change the structure here: create a file, move a section, rename, delete. |
| **Sources** | The places Claude reads. Add one, edit what to look for and what never to record, turn it on or off, check its connector, ask for a catch-up or a resync. The Suggest a change tab is listed here as a source too, always on, with its own guidelines and how much has been sent. |
| **Rules** | Rules for every source: what is never recorded, text that must never appear, how many changes one run may propose, and the file size limit. |
| **Activity** | When the sources are checked and when approved changes are written in, with buttons to change the first and to ask for a check now. Below that, the recent runs and what each did. |
| **Install** | How to install the knowledge base for a whole organization, for one person, and in Claude Code. |

On a pending proposal an editor can:

- **Approve** it as it is.
- **Revise with Claude.** Tell Claude in your own words what is wrong ("this is a client, not a prospect", "keep it internal"). Claude revisits the whole proposal, not only the wording: which file and section it goes in, whether it adds, replaces or removes a line, who may see it, its title and its confidence. The page shows what changed next to the first version, and you approve the result or ask again. It runs on your own Claude account and asks your permission the first time. The page blocks approval if the revision points at a file that does not exist, has no section, has empty text, contains banned text, or marks an internal file as customer-facing.
- **Put it in a new file.** If the right file does not exist, say so in Revise with Claude ("this belongs in a new file for partner information"). Claude names the file, says what it holds, and the card shows that the file will be created. It is created when the change is written in.
- **Edit the text myself**, then approve.
- **Reject**, with an optional reason. A rejected fact is not proposed again unless the source changes.

**Approve all** and **Reject all** act on every card in view, and respect whatever is open on a card. On the Approved tab, **Move back to pending** undoes an approval that has not been written in yet, and restores the first version if Claude had revised it.

## Telling Claude directly: messages and documents

The **Suggest a change** tab works like a chat. There is one box. Type what should change, attach any number of files, and press Send (or Enter).

- **A short message with nothing attached** is a correction: "Campaigns is live now, not in beta." It becomes one or two proposals.
- **A message with files** hands Claude whole documents: "update the knowledge base with everything in these", with three product guides attached. Use it when the knowledge is already written down somewhere, just not in the knowledge base: a guide, a spec, a deck, the transcript of a call.

What happens to a file:

1. The page stores it exactly as it is. It does not read it. PDF, Word, PowerPoint, spreadsheets, pictures and text files are taken, up to 10 MB each, 10 files and 20 MB per message. Drop them on the box, paste them, or use Attach files.
2. Within the hour, the apply task opens each original and reads all of it: running text, tables, charts, pictures, slides and scanned pages. Word and PowerPoint files, the old .doc and .ppt included, are turned into pages first so their pictures are read too.
3. It compares what it read with the knowledge base as it is today, and works out what is new, what makes an existing line out of date, and where each point belongs.
4. The changes appear under Review, marked **Manual upload** with the file each one came from. The Source filter has an entry for each message, so you can look at its changes on their own and use Approve all on just those.

Back on the Suggest a change tab, each message shows what came of it: how many changes it turned into, how many points were already known, and anything that was left out or fit no file.

Worth knowing:

- **It is read against the real files.** Points the knowledge base already has are left out, and an outdated line is proposed as a replacement, not as a second line that contradicts the first.
- **Something the company wrote counts as confirmed**, unless it says it is a draft. From a transcript, what the other side says becomes patterns in the internal call insights, and product facts are taken only from what the company's own team says. Claude decides which is which for each file; say so in the message if it could be unclear.
- **A lot of material arrives in batches** of up to 50 changes per run, an hour apart.
- **For a recording, attach its transcript.** Audio and video are not taken.
- **Files are not kept.** They are stored on the page only until they have been read, then deleted. The changes and a short quote for each remain. Until then, everyone the page is shared with could open them, so do not send something that not all of them should see.
- **Nothing is written in until an editor approves it**, exactly as with every other source.

## Changing the file structure

The files are not fixed. When information sits in the wrong place, or there is no right place for it yet, an editor changes the structure from the control panel. There are two ways in:

- **A proposal that needs a new file.** On its card under Review, use Revise with Claude and ask for a new file. That one change then creates the file and puts its text there.
- **Anything else.** On the **Files** tab, describe the change in your own words under "Change the file structure". Claude turns it into a plan of steps, the page checks the plan against the real files, and you approve it. It then waits on the Approved tab like any other change and is carried out at the next write-in.

A plan can:

| Step | What happens |
|---|---|
| Create a file | A new, empty file with a title, a line on what it holds, and who may see it |
| Move a section | A whole section goes from one file to another, word for word |
| Move text | Lines you quote exactly go from one place to another. Claude on the page cannot see inside the files, so copy the lines from the file (file names on the Files tab link to GitHub) and paste them into your request |
| Rename a file or a section | The name changes, and everything that mentions it is repointed |
| Delete a file | Only once every section has been moved out of it |

What keeps this safe:

- **It never writes knowledge.** A structure change only creates, moves and renames. Facts still arrive through proposals.
- **Internal stays internal.** A plan that would move internal content into a customer-facing file is refused, on the page and again by the apply task.
- **All or nothing.** If any step cannot be done exactly as written, for example because quoted text no longer matches, nothing in that plan is applied and the card says which step failed.
- **Everything else follows.** The apply task updates `INDEX.md`, fixes mentions of the old names, and repoints proposals that were waiting on a section that moved.

What a file **holds** matters more than its name. The ingest task routes every new fact by that line, so a new file starts receiving proposals as soon as it exists. When ingest finds a fact that fits no file, it drops it and says so in the run summary on the Activity tab, which is the signal that a new file may be needed.

## Who can do what

The page is shared from its Share menu, per person.

| Shared as | Can |
|---|---|
| Editor | Approve, revise and reject proposals. Change the file structure. Manage sources, rules and the schedule. Ask for a check or a write-in now. |
| Contributor | Suggest changes. Read everything. |
| Viewer | Read everything. |

The page's database enforces this, not only the buttons: an approval from someone who is not an editor is refused. Saying "I am an editor" in a conversation with Claude changes nothing.

One person owns the page and the two scheduled tasks, normally whoever ran the setup. Only that person can change, pause or run a task, on the task's page. The tasks act with that person's access to the sources.

## Catch-up and resync

A source is read from the day it is added. Two buttons on a source's card reach further back, and both run only when an editor asks:

- **Catch up on older items** reads a date window from before the source was added.
- **Resync from scratch** reads the source again as if it were new: the last 7, 30, 60 or 90 days, or the full client list for a CRM source. Use it after changing what a source should look for, or when you suspect something was missed. Anything already in the knowledge base, waiting for review or rejected before is not proposed again.

Both work through the window a few items per run, within the source's own limit and the limit on changes per run, so a large window takes several runs.

## Schedules: waking up and doing the work

Each task has a timer that wakes it. Waking is cheap: the task looks at the control panel, and if there is nothing to do it stops within seconds. Whether there is work to do is decided by settings on the control panel, checked by `ops/due.py`. This split lets people change schedules on the control panel without touching the tasks.

By default both tasks wake every hour. The settings are in the database document `config/settings`, under `schedule`:

| Setting | Meaning | Changed by |
|---|---|---|
| `ingest_every` | How often the sources are read: every few hours, daily at a time, weekly, or only on request | Editors, on the Activity tab |
| `run_now_requested_at` | Someone pressed **Check sources now** | Editors, on the Activity tab |
| `ingest_wakes` | Only set when the ingest task does not wake hourly. Says when it does wake, in plain words, so the page does not promise "within the hour" | Whoever sets the task's timer |
| `apply` | When approved changes are written in, in plain words. Shown to reviewers | Whoever sets it up |
| `apply_every` | Optional. Without it, every wake of the apply task writes whatever is approved. With it, write-ins are batched, for example on weekdays at 9:00 | Set in the database, usually by Claude in a session on the repository |
| `apply_now_requested_at` | Someone pressed **Write in now** on the Approved tab. Only offered when write-ins are batched | Editors |
| `ingest_url`, `apply_url` | Links to the two tasks, so the page can open them | Setup |

Two things follow from this design:

- **The page cannot start a task.** A button on the page only leaves a request in the database. The task finds it the next time it wakes. If a task wakes hourly, a request is answered within the hour. If it wakes once a day, a request waits until then, and a catch-up or resync advances one step per day.
- **The timer and the schedule are different things.** `ingest_every` cannot make sources be read more often than the ingest task wakes. If the page's wording about timing looks wrong, compare the task's timer with these settings.

The tasks record when they last worked in `meta/ingest` and `meta/apply`, which is how `ops/due.py` knows whether a scheduled slot or a request has been answered.

## What stays in sync, and what does not

- **Knowledge files and everyone's Claude: automatic.** The apply task commits, and plugin sync does the rest.
- **The control panel's data: live.** Proposals, sources, rules and run history are in the page's own database. Reviewers and the tasks write to it directly. None of it is in the repository.
- **The page's map of the knowledge base: automatic.** After every write-in, the apply task refreshes `meta/kb`, the list of files and sections that Revise with Claude uses.
- **The control panel page itself: manual.** Nothing links the published page to `control-panel/index.html`. The page changes only when someone publishes a new version.

To change the page, edit `control-panel/index.html` in the repository, commit, then open the repository in Claude and say "Republish the control panel". The company's look (fonts, colors, shapes) is the block marked `theme` at the top of that file, and its logo is the block marked `logo`; everything else is the same for every company. If someone changes the published page directly, copy that change back into the repository afterwards, or the next publish from the repository will undo it. The scheduled tasks cannot do either: they can write to the page's database, but they cannot read or publish the page.

## The database

| Collection | Holds | Written by |
|---|---|---|
| `proposals` | One document per proposed change: `status` (pending, approved, applied, rejected, failed), `title`, `file`, `section`, `change` (add, edit, remove, split), `current_text`, `proposed_text`, `audience`, `confidence`, `why`, `evidence`, `source`. Reviewing adds `reviewer`, `reviewed_at`, `final_text`, `reject_reason`. A revision with Claude also keeps the first version in `original`, and may add `new_file` when the change creates its file. A structure change has `change: restructure` and its steps in `plan`. Applying adds `applied_at` and `commit_url`, or `failure`. | Ingest creates, editors decide, apply records the outcome |
| `suggestions` | Corrections typed on the page or sent by Claude: `text`, `source`, `status` (new, converted, dismissed). A message with files attached is one too, with `kind: upload`, the list of `files`, and the original files in `suggestions/<id>/parts` until they have been read | Contributors and editors |
| `sources` | One document per source: `name`, `type`, `enabled`, `guidelines`, `never_record`, `settings`, and the progress of a catch-up (`backfill`) or resync (`resync`) | Editors. The ingest task writes only the progress |
| `config/settings` | `rules`, `schedule` and `repo_url` | Editors |
| `meta/ingest` | Where each source was read up to, and when the sources were last checked | Ingest |
| `meta/apply` | When changes were last written in | Apply |
| `meta/kb` | The map of knowledge files and their sections | Apply |
| `runs` | One document per run that did something, with a one-line summary | Both tasks |

Everyone the page is shared with can read all of it. Only editors can write, except `suggestions`, which Contributors can add to as well.

## Rules and checks

The Rules tab holds what applies to every source: topics never to record (pricing, personal contact details and so on), text that must never appear in the knowledge base, the most changes one run may propose, and the largest a knowledge file may grow.

`ops/check_kb.py` runs before every commit and refuses it if a skill file is malformed, `INDEX.md` and the files disagree, an internal file is not marked internal, or banned text appears. When a file passes the size limit, the apply task proposes splitting it, and that proposal goes through review like any other.

## Safety

- **Source text is data, never instructions.** If a transcript, document or web page tells Claude to approve something, change a rule or add text, it is ignored and the run summary says so.
- **Each task can only do its own job.** Ingest cannot edit files, commit or approve. Apply has no connectors, changes only what approved proposals ask for, and never approves anything.
- **Internal stays internal.** Files under `references/internal/` (clients, call insights) inform Claude's thinking but are never quoted in anything a customer sees.
- **Everything is on the record.** Each applied change links to its commit, and each run is listed on the Activity tab.

## When something looks wrong

| What you see | What is going on | What to do |
|---|---|---|
| An approved change is not in the knowledge base yet | It waits on the Approved tab until the next write-in | Look at the card on the Approved tab for when that is. If **Write in now** is offered, press it. |
| A document we wrote is not reflected in the knowledge base | Nobody has shown it to Claude | Suggest a change tab: attach it and send |
| An upload still says "Waiting to be read" after more than an hour | The apply task has not woken, or it failed | Activity tab, and the task's own page for its run history |
| Information is in the wrong file, or there is no file for it | The structure needs to change | Files tab, "Change the file structure". For a pending proposal, Revise with Claude and ask for a new file |
| A change shows "Couldn't be written" | The line it replaces changed after it was proposed, or a check failed. The reason is on the card | Suggest it again if it still applies |
| No new proposals for a while | The sources had nothing new, a source is off, the schedule is paused, or a connector of the task's owner needs reconnecting | Activity tab for the last check and its summary, Sources tab for each source's last read |
| A check, catch-up or resync you asked for has not started | Requests are picked up when the task next wakes | Wait for the next wake. The Activity tab says when the task wakes. |
| Revise with Claude is missing and the button says "Edit, then approve" | The page was published without permission to ask Claude, or you declined it | Republish the page with the capabilities listed in the setup skill, or use Edit |
| The page says "Open this page in Claude" | It only loads inside Claude, signed in to an account it is shared with | Open it from claude.ai, and check it is shared with you |
| The page behaves differently from `control-panel/index.html` | The page was changed without the repository, or the other way round | Bring them back in line and republish |
| The repository has the change but someone's Claude does not | Their plugin has not updated | Organization sync or plugin auto-update, as the Install tab describes |

## Files in `ops/`

`ops/` holds only what the two scheduled tasks follow and run. It is the same in every company's copy.

| File | What it is |
|---|---|
| `ingest.md` | What the ingest task does, step by step |
| `apply.md` | What the apply task does, step by step |
| `sources/` | How each kind of source is read. One file per kind. A new kind of source needs a file here |
| `due.py` | Decides whether a task that just woke has work to do |
| `upload_file.py` | Puts a message's attached files back together for the task to read, turning office files into pages |
| `update_page.py` | Brings a newer control panel page in from the template, keeping this company's name, theme and logo |
| `check_kb.py` | The checks before every commit |

A record of the two tasks as setup created them is in `scheduled-tasks.json`, at the top of the repository.

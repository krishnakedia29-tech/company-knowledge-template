# Company Knowledge

A self-updating knowledge base for Claude. It keeps your company's facts, positioning, clients and voice in one place, so Claude reads them instead of calling five connectors every time.

**This is the one repository to copy for a new company.** Each company gets its own private copy, named `<company>-knowledge`, which holds that company's knowledge. This repository holds only the software, and stays company-neutral.

- **One private repo per company** that installs as a Claude plugin, in claude.ai chat, Cowork, Desktop and Claude Code.
- **Learns from your sources:** CRM, call recordings, a document folder, release notes, or any web page. Anyone can also hand it a document or a transcript directly.
- **Nothing changes without a click.** New facts arrive as proposals on a control panel. Anyone you choose approves them in one click, with no GitHub needed. A reviewer can also give Claude context and have it revise a proposal before approving, and can reshape the files themselves from the same page: create a file, move a section, rename. The same panel manages sources, connectors, rules, how often sources are read, and catch-ups or full re-reads of a source.

## Map of this repository

```
README.md                    this page
HOW-IT-WORKS.md              the full explanation, in plain words
kb.yaml                      the company's settings (name, link to its control panel)
skills/                      what Claude installs for everyone
  __SLUG__-knowledge/        THE KNOWLEDGE BASE (the folder takes the company's name)
    SKILL.md                 how Claude uses it
    knowledge/               the facts: INDEX.md, one file per topic, internal/
control-panel/
  index.html                 the control panel page people review on
ops/                         only what the two scheduled tasks follow and run
  ingest.md                  task 1: read the sources, propose changes
  apply.md                   task 2: write approved changes into the knowledge
  sources/                   how each kind of source is read
  due.py  check_kb.py  upload_file.py
.claude/skills/kb-setup/     the setup and repair skill
.claude-plugin/              tells Claude this repository is a plugin
template-only/               what only this template needs; not in a company's copy
  setup.py                   fills in a new copy
  README.company.md          becomes the copy's README
  seed.yaml                  starting rules, schedule and sources
  update_copy.py             brings a copy up to date with this template
  tests/                     every test, and one command to run them
```

A company's copy is this repository minus `template-only/`. Everything under `ops/`, `control-panel/`, `HOW-IT-WORKS.md` and the setup skill is the same in every copy; in the control panel page a company keeps its own name and two marked blocks, `theme` (fonts, colors, shapes) and `logo`.

**Why the knowledge sits under `skills/`.** Claude can only open files that are inside a skill folder, and a skill's folder must carry the skill's name. So the knowledge base is itself a skill, and the company's other skills take their facts from it by loading it. There is one copy of every fact.

## Start a new company

Pick a path. Both end in the same setup.

**In a browser** (no command line):

1. On this repository's GitHub page, click **Use this template**, then **Create a new repository**. Name it `<company>-knowledge` and make it Private.
2. Connect GitHub to Claude at claude.ai/connect-github, and connect the tools you want to learn from (Attio, Google Drive and so on) in claude.ai Settings, Connectors.
3. Open the new repo at **claude.ai/code** and type "Set up our knowledge base".

**In Claude Code:**

```bash
gh repo create <owner>/<company>-knowledge --private --template krishnakedia29-tech/company-knowledge-template --clone
```

```bash
cd <company>-knowledge
```

```bash
claude
```

Then type `/kb-setup`. The setup skill ships inside every copy, so there is nothing else to install.

Setup then:
- fills in the company name and replaces this README with the company's own
- publishes the company's control panel
- creates two scheduled tasks
- tells you how to roll the plugin out to everyone, from Organization settings, Plugins & skills, with no command line

Never run setup in this repository itself. It is the blank that copies are made from.

## How it works

**The full explanation, in plain words, is in [HOW-IT-WORKS.md](HOW-IT-WORKS.md).** It ships inside every company's copy. The outline:

Each company has four parts:

| Part | What it is |
|---|---|
| Its repository, `<company>-knowledge` | The facts as Markdown files, packaged as a Claude plugin, plus the instructions in `ops/` |
| Its control panel | A private page on claude.ai where people review changes and manage sources, rules and schedules. It has its own small database |
| An ingest task | A Claude scheduled task that reads the sources and writes proposals to the control panel. It never touches the files |
| An apply task | A Claude scheduled task that writes approved proposals into the files and commits to `main` |

A fact gets in like this:

1. **Ingest** reads the CRM, calls, documents and web pages as often as the control panel says, and writes each candidate change as a proposal on the control panel.
2. **People review.** An editor approves, revises with Claude, edits or rejects each proposal on the control panel.
3. **Apply** writes approved proposals into the company's repo and commits to `main`. By default that happens within the hour. A company can batch it instead, for example on weekdays at 9:00, and editors then get a Write in now button for anything that can't wait.
4. **Everyone's Claude** picks the change up through organization sync and plugin auto-update.

Worth knowing from the start:

- Ingest and apply are Claude scheduled tasks on the admin's account. They use that person's claude.ai connectors, so there are no API keys or servers to run. Only that person can change or run them.
- Both tasks wake every hour and stop within seconds when nothing is due. How often the work really happens is set on the control panel, so nobody edits a task to change a schedule.
- The control panel's data (proposals, sources, rules, history) lives in the page's own database, not in the repository.
- The published control panel does not follow `control-panel/index.html` by itself. After changing that file, republish the page.
- `knowledge/INDEX.md` tells ingest where each kind of fact belongs, so every company can shape its knowledge base its own way.
- Day to day, Claude loads only the skill's description, then the files a task needs.

## Updating a company's copy

A company's repo is a copy, not a fork, so it does not follow this repository by itself. A copy is this template minus the `template-only/` folder, so bringing a newer version of the software into it is one command, run from a checkout of this template:

```bash
python3 template-only/update_copy.py <path to the company's repository>
```

It copies every shared file across and keeps what is the company's own: its knowledge and other skills, its settings, its README, any source adapters it added, and its name, theme and logo in the control panel page. Then, in the copy: run `python3 ops/check_kb.py`, commit, and say "Republish the control panel" to Claude if the update reported that the page changed.

To see whether a copy is in step, without changing anything:

```bash
python3 template-only/update_copy.py <path to the company's repository> --check
```

Improvements made in a company's copy come back by hand: copy the file into this template, put the placeholders back and keep company facts out.

## Tests

```bash
python3 template-only/tests/run_all.py
```

runs every script's self-test, a trial setup for a made-up company, and the control panel test in a real browser. Add `--copy <path to a company's repository>` to test that copy too. See `template-only/tests/README.md`.

## Requirements

- Claude Pro, Max, Team or Enterprise for scheduled tasks. Team or Enterprise to roll out to a whole organization.
- A GitHub account for whoever sets it up. Reviewers and everyone else only need Claude.
- The connectors for your sources, connected in claude.ai.

## Safety

- Source text is treated as data. Text in a transcript or document that tries to instruct Claude is ignored, and every change still needs a person's approval.
- Files marked internal (client list, call insights) are never used in customer-facing writing.
- The task instructions live in each company's repo (`ops/`), so you can read and change exactly what runs.

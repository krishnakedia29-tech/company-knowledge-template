# __COMPANY__ knowledge base

The source of truth Claude uses for anything about __COMPANY__: what the company is, its products, its clients, what shipped when, and how it sounds. It installs as a Claude plugin, so everyone's Claude answers from the same facts.

**New here? Read [How the knowledge base works](ops/HOW-IT-WORKS.md).** It explains every part in plain words.

## The three things to know

1. **The facts are files in this repository**, under `skills/__SLUG__-knowledge/references/`. `INDEX.md` in that folder lists every file, what it holds, and whether it is internal or may be quoted to customers.
2. **Nobody edits them by hand day to day.** Claude reads the company's sources on a schedule and proposes changes on the control panel. A person approves each one. Approved changes are then written into the files here.
3. **The control panel is where everything happens:** __REVIEW_URL__

## Where things are

| What | Where |
|---|---|
| Review proposed changes, suggest a correction | Control panel, Review and Suggest a change tabs |
| The sources Claude reads, and what it looks for in each | Control panel, Sources tab |
| What is never recorded, and banned text | Control panel, Rules tab |
| When sources are read and when changes are written in, and the run history | Control panel, Activity tab. It also links to the two scheduled tasks |
| Who may approve | The people the control panel is shared with as Editor, in its Share menu |
| The facts themselves | `skills/__SLUG__-knowledge/references/` |
| What the two scheduled tasks do | `ops/ingest.md` (reads sources, proposes changes) and `ops/apply.md` (writes approved changes here) |
| How each kind of source is read | `ops/sources/` |
| The control panel's source code | `control-panel/index.html` |

## Install

In Claude Code:

```
/plugin marketplace add <owner>/__SLUG__-knowledge
/plugin install __SLUG__@__SLUG__
```

Then turn on auto-update for the `__SLUG__` marketplace in `/plugin`, under Marketplaces. Organizations roll it out to everyone from claude.ai Organization settings, under Plugins & skills, by syncing this repo with "Sync automatically" on. Individuals use Customize, Plugins, Add, and paste this repo's address. The control panel's Install tab has all three.

## Changing things

- **Whole documents or transcripts:** on the control panel's Suggest a change tab, attach as many files as you need (PDF, Word, PowerPoint, pictures, text), say what to do with them, and send, as in a chat. Claude opens the originals, reads them against the knowledge base and lists what is new under Review, marked Manual upload.
- **A fact:** suggest it on the control panel. It is proposed, reviewed and written in like any other change. Admins can also edit a knowledge file directly and push; run `python3 ops/check_kb.py` first.
- **The file structure** (a new file, moving a section, renaming): on the control panel's Files tab. It is carried out at the next write-in.
- **Sources, rules, schedule:** on the control panel, not in files.
- **A new kind of source:** add an adapter in `ops/sources/` modelled on the existing ones, then add the source on the control panel.
- **How the control panel looks:** the blocks marked `theme` (fonts, colors, shapes) and `logo` at the top of `control-panel/index.html` are yours to restyle.
- **The control panel page:** edit `control-panel/index.html`, commit, then open this repository in Claude and say "Republish the control panel". The published page does not follow the repository by itself.
- **The scheduled tasks:** only their owner can change, pause or run them, from the links on the Activity tab.

## Where the software comes from

The control panel, the task instructions in `ops/` and the setup skill come from the [Company Knowledge template](https://github.com/krishnakedia29-tech/company-knowledge-template). Its README says how to pick up a newer version.

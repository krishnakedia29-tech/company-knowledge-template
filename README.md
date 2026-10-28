# __COMPANY__ knowledge base

The source of truth Claude uses for anything about __COMPANY__. It installs as a Claude plugin, and its main skill is `skills/__SLUG__-knowledge`.

- **Control panel:** __REVIEW_URL__. Review proposed changes, manage sources, connectors and rules, request catch-ups, see activity, and find install steps.
- **What the scheduled tasks do:** `ops/ingest.md` (daily, proposes changes) and `ops/apply.md` (hourly, writes approved ones here)
- **Where each fact lives:** `skills/__SLUG__-knowledge/references/INDEX.md`
- **How each source is read:** `ops/sources/`

## Install

In Claude Code:

```
/plugin marketplace add <owner>/__SLUG__-knowledge
/plugin install __SLUG__@__SLUG__
```

Then turn on auto-update for the `__SLUG__` marketplace in `/plugin`, under Marketplaces. Organizations roll it out to everyone from claude.ai Organization settings, under Plugins & skills, by syncing this repo with "Sync automatically" on. Individuals use Customize, Plugins, Add, and paste this repo's address. The control panel's Install tab has all three.

## Changing things

Sources, connectors and rules are managed on the control panel, not in files. To add a new kind of source, add an adapter in `ops/sources/` modelled on the existing ones, then add the source on the control panel.

You can also edit the knowledge files directly and push. Run `python3 ops/check_kb.py` before committing.

## Starting from this template

This repository starts as a template. To make your own: click **Use this template** on GitHub (name it `<company>-knowledge`, Private), connect GitHub to Claude at claude.ai/connect-github, open the new repo at claude.ai/code, and type "Set up our knowledge base".

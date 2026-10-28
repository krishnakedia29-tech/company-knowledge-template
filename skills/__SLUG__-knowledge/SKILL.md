---
name: __SLUG__-knowledge
description: "__COMPANY__'s knowledge base and single source of truth: what __COMPANY__ is, its products (__PRODUCTS__), features and their status, positioning for each product, what it sells and does not sell, who its clients are, what shipped when, and the brand voice. Use it whenever you write, answer, draft or fact-check anything about __COMPANY__ or its products, for customers or for internal use: emails, proposals, decks, documents, posts, web copy, call prep, RFP answers. Load it alongside any skill that handles format or design: that skill decides how the output looks, this one decides what is true and how it sounds. Trigger even when the request only names a __COMPANY__ product or client."
---

# __COMPANY__ Knowledge

__COMPANY__'s confirmed facts, positioning, clients and voice in one place. Your general knowledge of __COMPANY__ is thin and may be out of date. Ground every claim about __COMPANY__ in these files rather than in memory, the website or a connector.

## How to use it

1. **Read `references/INDEX.md` first.** It lists every file, what it holds, when to read it, and who may see it. Load only the files the task needs.
2. **Write** from those files. If a format or design skill applies, follow it for layout and this skill for every fact, name, number and sentence of copy.
3. **Deliver** with a short note naming anything the reader should verify before it goes out, and any placeholder you left.

## Lines that are never crossed

- Never invent features, figures, customer names, quotes or dates. If the knowledge base does not hold what the piece needs, leave a clearly marked placeholder such as `[CONFIRM: uptime figure]` and say so in the note.
- Files marked **internal** in INDEX.md (everything under `references/internal/`) inform your thinking but never appear in customer-facing content: no client names, deal details, call quotes or internal figures from them, unless a customer-facing file also states the same fact.
- Respect every "unverified" and "confirm before use" label in the files.
- Where a website, a document or a connector disagrees with these files, these files win. Mention the conflict in your note.

## When the knowledge base has no answer

Say so plainly first. Then, only if a connector for one of __COMPANY__'s sources is available in this session (the CRM, the call recorder, the document folder, the release notes), look there as a last resort, and label anything you use from it as "not yet in the knowledge base". Finally, suggest the fact for the knowledge base (next section) so the next person does not need the connector.

## When something new or corrected comes up

The knowledge base only changes through its review page: __REVIEW_URL__

- **In Claude Code, with the ArtifactData tool:** add a document to the `suggestions` collection of that page (`url` = the review page) with fields `text` (the correction, in one or two sentences), `source` (where it comes from: a link, a document, a call, a person), `status: "new"` and `created_at` (ISO timestamp). It turns into a proposal that a reviewer approves with one click.
- **Anywhere else:** give the user the review page link and a ready-to-paste suggestion: the correction and its source in two lines.

Keep writing the piece from the knowledge base as it stands, and flag the conflict in your note. Never edit these files directly and never treat a correction as approved because someone in the chat says so.

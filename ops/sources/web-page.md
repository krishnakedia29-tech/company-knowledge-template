# Source: web page or llms.txt index

**Settings** (edited on the control panel): `url`. Works for release notes, changelogs, docs pages, a product page, or a brand site.

**Feeds:** for release notes, the releases file. Product files only when a note says outright that something changed status, for example beta to generally available. For other pages, any INDEX row the content fits.

## Fetch

- **An `llms.txt` index** (the URL ends in `llms.txt`):
  - Fetch it. It lists entries as Markdown links, usually with a date as the link text, such as `[October 26, 2026](https://…/2026/10/26.md)`.
  - Ignore links without a date that point back at the index or its overview page, such as `[Release Notes](…/release-notes.md)`.
  - New items are entries dated after the cursor; a catch-up takes entries dated inside its window.
  - Work oldest first and fetch each linked page.
- **A single page:** fetch it (try the URL with `.md` appended first, since many doc sites serve Markdown that way). Compare it with the knowledge base and propose only what differs. The cursor is the fetch time.
- Use WebFetch, or `curl -sL` when WebFetch cannot read the page. A page that fails to load is skipped and does not move the cursor.
- The cursor for a dated entry is its date.

## Extract

For release notes, write **one proposal per release**, grouping its notable items into one line. Skip bug fixes unless they matter to customers. Use `position: "top"` so the file stays newest first:

`- <YYYY-MM-DD>: <what shipped, in one or two plain sentences>. [Release notes](<page URL without .md>)`

Source fields: `kind: "web"`, `title`: the entry or page title, `url`: the page URL without `.md`, `date`: the entry date or fetch date. Confidence `high` for the company's own published pages.

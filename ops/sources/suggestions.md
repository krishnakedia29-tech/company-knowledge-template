# Source: suggested changes

**Connector:** none. **Settings:** none.

This source stands for the control panel's Suggest a change tab: the corrections people type there and the documents they attach. It is always on. Editors can give it guidelines and never-record rules on the Sources tab, like any other source.

## Fetch

Nothing. Do not treat it as a source to read in the "Sources" step. Its messages are in the `suggestions` collection and are handled by "Converting suggestions" and "Uploaded documents and transcripts" in `ops/ingest.md`, by the ingest task when a check is due and by the apply task at every wake.

## Extract

As those two sections say. This source's `guidelines` and `never_record` apply to every message and every attached file, on top of the global rules.

Source fields: a typed correction gets `kind: "suggestion"`, an upload gets `kind: "upload"`, as those sections describe.

## Never record

Only the global rules, plus whatever editors add on the Sources tab.

# Source: Google Drive folder

**Connector:** Google Drive. **Settings** (edited on the control panel): `folder_id`, the ID from the folder's link (`drive.google.com/drive/folders/<folder_id>`). The control panel accepts a pasted link and stores the ID.

**Feeds:** any file in INDEX.md. Documents the team writes are usually the most authoritative source.

## Fetch

1. **Window.** New items: modified after the cursor. Catch-up: modified between `backfill.done_until` (or `backfill.from`) and `backfill.to`.
2. `search_files` with `query: "parentId = '<folder_id>' and modifiedTime > '<start, RFC 3339>'"`. For a catch-up, also add `and modifiedTime < '<end>'`. Set `excludeContentSnippets: true` and follow `nextPageToken`. The response is JSON: `files[]` with `id`, `title`, `mimeType`, `modifiedTime` and `viewUrl`.
3. For subfolders (`mimeType` `application/vnd.google-apps.folder`), repeat the search with their `id` as `parentId`, one level at a time.
4. Work oldest modified first. For each file, call `read_file_content` with its `id`. The text of very large files can be cut off; note that in your summary.
5. The cursor for a finished file is its `modifiedTime`, and `last_ids` holds file IDs.

## Extract

Facts that fit an INDEX row. A file updated since the last run may have only small changes: compare it with what the knowledge base already says, and propose only what differs. Files titled or marked as drafts get confidence `medium`, and the text says so.

Source fields: `kind: "doc"`, `title`: the file `title`, `url`: its `viewUrl`, `date`: its `modifiedTime`.

## Never record

Anything under the rules' `never_record`, and figures a document marks as internal, unless they go to an internal file.

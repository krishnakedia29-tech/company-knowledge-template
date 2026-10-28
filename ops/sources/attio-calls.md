# Source: Attio call recordings

**Connector:** Attio. **Settings** (edited on the control panel):
- `skip_titles`: title phrases that mark calls to skip, matched case-insensitively (for example `1:1`, `standup`, `catchup`, `interview`).
- `max_calls_per_run`: relevant calls to process per run (default 15).

**Feeds:** mostly the internal call-insights file, plus the internal clients file when a call reveals a client fact (went live, expanded, paused), and occasionally product or positioning files.

## Fetch

1. **Window.** New items: `starts_after` = the cursor. Catch-up: `starts_after` = `backfill.done_until` (or `backfill.from`) and `starts_before` = `backfill.to`.
2. `search-call-recordings-by-metadata` with that window and `limit: 100`, raising `offset` while `has_more` is true.
   - It returns only `meeting_id`, `call_recording_id` and `started_at`, newest first, with no title or participants.
   - Sort oldest first, and drop IDs listed in `last_ids` (`starts_after` is inclusive).
3. For each call, call `get-call-recording` with `meeting_id` and `call_recording_id`, until `max_calls_per_run` relevant calls are processed or twice that many are fetched.
   - Transcripts over about 50k characters spill to a file. Grep it or read it in parts; never skip a call only because it is long.
   - Skip the call when:
     - the body is `Nothing has been transcribed yet.` or there is no transcript
     - the conversation is under about five minutes
     - the title contains a `skip_titles` phrase
     - it is not a conversation with a client, prospect or partner about the company's product. That covers vendors pitching to us, investors and advisors, cloud-provider account reviews, recruiting, and internal meetings.
   - Skipped calls do not count toward `max_calls_per_run`, but they do move the cursor.
4. The cursor for a finished or skipped call is its `started_at`.

## Extract

- **Patterns for call insights:** pains the other side describes, objections, competitors they mention, features they ask for, and what visibly lands. If the pattern already exists in the file, propose an `edit` that raises its count and updates "last seen" instead of adding a duplicate bullet.
- **Client facts:** a client confirming go-live, expansion, a new use case or a pause goes to the clients file.
- **Product facts:** only when the company's own team states something specific and new about the product (a feature, a status, a limit). Confidence `medium`, and the text says "Stated on a call by the <company> team, <Month YYYY>; confirm before customer use." Never take product facts from what the other side says.

Source fields: `kind: "call"`, `title`: the meeting title and date, `url: ""`, `date`: the call's `started_at`.

## Never record

What a named individual said about themselves or their colleagues, deal values, any pricing (ours, a vendor's, or a channel's such as WhatsApp rates), and anything said to be off the record or confidential.

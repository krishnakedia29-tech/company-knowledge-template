# Source: Attio CRM (clients)

**Connector:** Attio. **Settings** (edited on the control panel):
- `lifecycle_value`: the Lifecycle Stage value that means "client" (default `Customer`).
- `former_value`: the value that means "former client" (default `Churned`).
- `fields`: which company attributes hold `industry`, `products` and `since` (go-live), as Attio attribute slugs. An empty value leaves that column empty.

**Feeds:** the internal clients file only. Never propose anything to a customer-facing file from CRM data alone. Whether a client may be named in public is a decision people make through a suggestion.

## Fetch

Client lists are small, so read them whole every run. This adapter ignores cursors and catch-ups.

1. `list-records` on `companies` with `filter: {"attribute": "lifecycle_stage", "op": "eq", "value": <lifecycle_value>}`, `sorts: [{"attribute": "name", "direction": "asc"}]`, `limit: 50`, raising `offset` while the response says `has_more: true`. Then do the same for `former_value`. Work in that order: clients A to Z, then former clients A to Z.
2. The response is indented text, not JSON. Each record starts with `  - record_id:`; its attributes sit under `attributes:` at exactly 6 spaces of indent (`      name: ESAF Bank`), and nested blocks sit deeper, so match `name:` and the configured slugs at 6 spaces only. Multi-value fields look like `      industry_fyno[1]: Small Finance Bank` (values comma-joined). Records are very large (team lists, enrichment data), so pages spill to a file: parse the file by indentation instead of reading it whole.
3. A configured field may be a reference, shown as `<slug>[n]{object_slug,object_id,record_id}:` followed by `object,object_id,record_id` lines at 8 spaces. Collect the referenced record IDs per object and resolve their names once per run with `get-records-by-ids`, grepping `name:` the same way.

## Extract

One row per company: Client (`name`), Industry, What they use, Status (`Client` or `Former client`), Since, Notes, Source (`Attio`). Use attribute values as they are, and leave a cell empty when the field is unset or not configured. Never guess.

## Propose

Compare with the `## Clients` table:
- A client not in the table: `add` a row.
- A former client not in the table: `add` a row with status `Former client`.
- A changed value: `edit` that row.
- A row whose company is now `former_value`: `edit` its status to `Former client (Month YYYY)`.
- A row whose company is in neither list: `edit` its status to `Not marked as a client in Attio as of Month YYYY, check`. Never `remove` a client row.

Source fields: `kind: "crm"`, `title`: the company name, `url: ""` (the tools return no record link), `date`: today. `evidence`: `slug: value; slug: value` for the fields used, with attribute slugs as keys. Confidence `high`.

## Never record

Deal or contract values, pricing, revenue or ARR estimates, people's names, personal contact details, and commercial remarks in free-text fields ("commercials sent", "paid for this").

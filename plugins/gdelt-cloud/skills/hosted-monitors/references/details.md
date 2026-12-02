# Hosted Monitors

Hosted Monitors run one structured Event/Story question on an hourly or daily schedule. They are
organization-shared, scheduled checks consume no Query Units, and accepted on-demand Previews cost
1 Query Unit. A Monitor reports **new qualifying records since its previous successful checkpoint**; it is not a sentiment,
risk-score, anomaly, or material-involvement claim.

Use a Hosted Monitor when one canonical question can be expressed by its subject plus criteria. Use
client polling when the job needs several endpoints, a custom baseline, joins to private data,
arbitrary state, or a schedule other than hourly/daily. A Monitoring Brief is a generated analytic
memo and is a separate product.

## Supported workflow

### 1. Resolve named entities before drafting

For a person, organization, or place, call the public resolver:

```http
GET /api/v2/search?q=ASML&type=organization&limit=10
```

The canonical candidate resolver is lexical. Use `q`, optional `type`, `country`, and
`holds_office=true` for politicians with published office evidence. With a known `country`, send
`country_match=strict`; without one it changes nothing. `include_unknown` is an explicit broadening option. Country association does not interchangeably
mean citizenship, headquarters or reporting location. Source-universe selection is advanced.

Present candidates with name, type, match explanation, country evidence, sources and identifiers.
Keep ambiguity visible. Use the returned `entity_id` unchanged: `e_…`, `wiki:…` and `llm:…` are
supported. A facility uses `facility_id`; an unlinked source record has no entity ID. Never mint one.
`coverage_30d=0` means quiet in that measured window; null/failed coverage is unknown. Neither
predicts whether future reporting will match.

The MCP server exposes named tools. Use the advertised input schema:

```text
unified_entity_search(q="ASML", type="organization", limit=10)
```

Do not choose the underlying `search_entities` tool for this workflow: that is the news-entity
surface, while `unified_entity_search` is the cross-source resolver of record.

### 2. Draft one supported question

Choose exactly one subject:

- `entity`: 1–25 selected `e_…`, `wiki:…` or `llm:…` ids; the public API supports `match: "coverage"` only.
- `facility`: one canonical `f_…` or `s_…` facility id plus a radius.
- `place`: latitude, longitude, and radius.
- `geography`: countries, region, or continent; `admin1` requires exactly one country.
- `topic`: semantic text belongs in `criteria.search`, not on the subject.
- `category`: a taxonomy selection worldwide; it carries no fields and needs at least one
  `criteria.family_filters` value.
- `connected`: 1–25 selected companies or facilities as `target_type` (`entity` or `facility`) and
  `target_ids`. `related_scope` defaults to `connected`, which adds a company's Exhibit 21 subsidiaries
  and GLEIF consolidated children, or a facility's owners and their parents; `direct` follows the
  selected targets only. It also delivers their record updates: SEC filings, ownership and
  facility-registry changes.
- `query`: a saved Events, Stories, Activity or Situation-editions request; see below.

Entity coverage means a resolved entity appears in the Story coverage. A linked Event does **not**
prove that entity acted in or was materially affected by the Event. Investigate after a trigger
before making that claim.

New criteria select one lane: `events` or `stories`. Existing `events_and_stories` specifications remain compatible. Keep taxonomy values in their family:

```json
{
  "family_filters": {
    "cameoplus": { "domains": ["ECONOMIC"], "subcategories": [] },
    "conflict": { "categories": ["Protests"], "subcategories": [] },
    "story": { "categories": ["cameoplus_economic"] }
  }
}
```

CAMEO+ and Conflict filters require Event data; Story filters require Story data. Ask the docs MCP
for current accepted values instead of inventing a category. `criteria.search` is semantic content
matching and may refine any subject. Omit `criteria.search` entirely for broad structured-subject
coverage with no semantic refinement; do not send an empty string. Geography belongs either to a
geography subject or to criteria for another subject, never both. Duplicate event rows are not a
public Monitor option; the service removes confirmed duplicates automatically.

Public v1 supports only `trigger: {"type":"new_matches"}`. Do not request `volume_spike`, entity
`material`, or entity `actor`; those are deferred compatibility values, not public write options.

A query subject preserves an executed public request. Set `subject.type="query"`, an allowlisted
`endpoint` (`/api/v2/events`, `/api/v2/stories`, `/api/v2/activity`, or
`/api/v2/situations/{story_id}/editions`), and `params` containing supported filters. Do not combine query subjects with criteria filters. Preserve the
original request and its discovery dates separately in `source_request`; they are provenance,
not scheduled matching bounds. Execution owns its cursor and never reuses a discovery page.

To follow one Situation, use a query subject over `/api/v2/situations/{story_id}/editions` with
`params.story_id` set to its `sit_…` UID; each new edition is a match. Countries and offices are not
subjects: follow a country's Events or Stories with a `geography` subject or an `/api/v2/events` or
`/api/v2/stories` query. Follow record changes (SEC filings, ownership, list entries, office holders,
entity and facility records) with a query subject over `/api/v2/activity`, scoped by `entity` or by
`target_type` with `target_ids`, usually with one `kind`. Activity Monitors refuse `kind=event` and
`kind=story`; `/api/v2/entities` is not a Monitor endpoint.

Event and Story Monitors read by reporting date: a daily check reads the day that just closed and
an hourly check the hour that just closed, with no gap and no overlap between windows. Only
activity Monitors read by recorded time. Hourly or daily cadence controls execution and delivery. First enablement establishes the starting checkpoint
without delivering historical preview matches. An interrupted run resumes its same interval and
advances only after complete, deduplicated paging. Preview history never controls this interval.

Resolve candidates with `/search`; `/entities` discovers identities appearing in reporting, and
`/activity?entity=ID` reads reporting publications, list transitions and office changes for an
identity. Public officials remain person entities: preserve the canonical ID and publisher office
status, and do not interpret office jurisdiction as citizenship.

### 3. Preview before consuming a slot

Preview never saves, enables, or sends email/webhooks. The body field `history_days` accepts 7 (default) or 30 and
returns a setup estimate with counts by type, active/quiet days, busiest day, representative evidence
and notification batches at the selected cadence. Read the basis and completeness fields: old
reporting dates are estimates of delivery activity, and missing history is not zero. Hourly estimates
from date-only evidence are ranges. Exact query receipts appear in `executed_requests` and
`setup_executed_requests`; copy them to reproduce the result. The MCP Preview asks for summary receipts:
each keeps its request and `row_count` without the page data, and `setup_executed_requests_ref` names
`executed_requests` when the setup read was the same walk.

REST:

```http
POST /api/v2/monitors/preview
```

MCP: call `preview_monitor` directly. Its arguments are the flattened form published by that
named tool's advertised schema; do not guess from the REST JSON body.
`get_parameter_options` provides free accepted choices when a categorical value is unclear.

Read/write annotations identify side effects. `preview_monitor` is a metered read that creates
nothing. Creation, updates, deletion and delivery tests require user authorization; a delivery
test sends a real signed webhook to an external destination.

Preview and create accept the same Monitor specification. Read the returned rows, not only the
status and count. Confirm that geography, taxonomy, semantic topic, and entity coverage match what
the user meant. Compare a meaningful negative or mirror control when a silently ignored filter
would produce a plausible result. A successful Preview costs 1 Query Unit, creates no Monitor, and
sends no external delivery for an API-key caller. In the signed-in web Builder, every Preview also
performs a real, signed `monitor.test` round-trip to a two-minute first-party receiver and shows the
actual request and response transcript. That demonstration is free, creates no saved Monitor or
run, and does not prove that a user's eventual external endpoint works. The API-key REST response
envelope is `{ "success": true, "preview": { ... } }`; do not invent top-level preview fields.

Example REST body:

```json
{
  "name": "Critical supplier disruption",
  "description": "New disruption coverage for the procurement response team.",
  "subject": {
    "type": "entity",
    "entity_ids": ["e_0123456789abcdef"],
    "match": "coverage"
  },
  "criteria": {
    "data": "events",
    "search": "factory outage, production disruption, logistics interruption",
    "countries": [],
    "family_filters": {
      "cameoplus": { "domains": ["ECONOMIC"], "subcategories": [] }
    },
    "fatalities_only": false
  },
  "trigger": { "type": "new_matches" },
  "schedule": { "cadence": "hourly", "timezone": "UTC", "daily_hour": 8 },
  "delivery": { "email": false, "webhook_url": "${WEBHOOK_URL}" }
}
```

### 4. Create and retain operation-only secrets

REST: `POST /api/v2/monitors`. MCP: call `create_monitor` with its published arguments after
the user confirms the preview and stored settings. Creation changes workspace state.

Creation requires an organization owner/admin and is subject to the plan's Monitor count, cadence,
and webhook entitlement. The response returns the stored canonical Monitor. If webhook delivery is
first configured, `webhook_signing_secret` is returned **once**. Store it immediately; list/get
responses correctly never reveal it.

REST webhook configuration is a flat delivery field, not a nested webhook object:

```json
{ "delivery": { "email": false, "webhook_url": "https://risk.example/webhooks/gdelt" } }
```

Create and PATCH return
`{ "success": true, "monitor": { ... }, "webhook_signing_secret": "..." | null }`. The stored
Monitor uses the response shape below; request bodies use `delivery.webhook_url`, while stored
state exposes the destination as `delivery.webhook.endpoint`:

```json
{
  "delivery": {
    "email": false,
    "webhook": {
      "configured": true,
      "endpoint": "https://risk.example/webhooks/gdelt",
      "consecutive_failures": 0,
      "last_success_at": null,
      "last_failure_at": null
    }
  }
}
```

PATCH `delivery.webhook_url` to `null` to remove webhook delivery. Set
`rotate_webhook_secret: true` to invalidate the old signing secret and receive a replacement once;
changing unrelated fields does not rotate it. Never log the secret or put it in a URL, source file,
or example as a real value.

Call MCP management tools directly: `list_monitors`, `get_monitor`, `list_monitor_runs` and
`get_monitor_run` read stored state. `set_monitor_enabled`, `configure_monitor_delivery`,
`test_monitor_delivery`, `update_monitor`, `run_monitor_now` and `delete_monitor` have side effects.
Use their live schemas and annotations; confirm an external delivery test before sending it.
Confirm the stored subject, criteria, cadence, enabled state and delivery health after mutation.
Delete only when the user explicitly asks; pausing is the reversible choice.

REST equivalents:

```text
GET    /api/v2/monitors
GET    /api/v2/monitors/{id}
PATCH  /api/v2/monitors/{id}
DELETE /api/v2/monitors/{id}
POST   /api/v2/monitors/{id}/test-delivery
```

### 5. Inspect runs and replay complete results

Call the named MCP tools `list_monitor_runs`, then `get_monitor_run`. REST equivalents:

```text
GET /api/v2/monitors/{id}/runs?view=summary
GET /api/v2/monitors/{id}/runs/{run_id}?view=summary
```

Page every match with `GET /api/v2/monitors/{id}/runs/{run_id}/matches`. The full run shape (`results`, `matched_items`, `evaluation_json`) is deprecated and is removed on or after 2026-12-03.

The detailed run adds:

- `summary.total_matches`: complete new-match count for the immutable schedule window.
- `summary.included_matches`: representative matches retained inline, at most ten.
- `summary.truncated`: whether more matches exist.
- `matches`: tagged Event/Story cards; Event wrappers identify CAMEO+ vs Conflict.
- `replay_requests`: canonical Core API calls for retrieving the complete result.

Execute every replay request when `truncated` is true or completeness matters. Mixed-data Monitors
return separate Event and Story requests. Multi-entity Monitors return one request per entity and
endpoint; union results by `(kind, id)` so a Story mentioning two tracked entities is not counted
twice. Walk `pagination.next_cursor` until it is null.

Use each returned `replay_requests` method, URL, and `exact_window_filter` verbatim. Never reconstruct
query parameter names or synthesize a replay URL from memory. The REST run-detail envelope is
`{ "success": true, "monitor": { ... }, "run": { ... } }`; `summary`, `matches`, and
`replay_requests` are inside `run`.

Replay calls are ordinary QU-backed API retrieval. Their date parameters safely cover the run, and
`exact_window_filter` gives the timestamp field plus the half-open `[start, end)` boundary. Apply
that exact boundary to replayed rows before reconciling them with the run.

## Signed webhook handling

Production destinations must be public HTTPS. Localhost HTTP is only for an explicitly enabled
local-development receiver. Verify the signature over the raw request bytes before parsing JSON:

```text
HMAC_SHA256(secret, X-GDELT-Timestamp + "." + raw_body)
```

Compare it to `X-GDELT-Signature` (`v1=<hex>`) in constant time, enforce a short timestamp replay
window, verify the header event id equals the body `id`, and persist `X-GDELT-Event-Id` with the
application side effect. Retries keep the event id and body stable while timestamp, signature, and
`X-GDELT-Delivery-Attempt` change. A `monitor.test` event has no run or matches; a
`monitor.triggered` event carries the run window, trigger counts, and representative matches.

## Final honesty checks

- A quiet run and a broken Monitor are different: inspect last-checked state and saved runs.
- Coverage is evidence intake, not materiality, causality, sentiment, or risk scoring.
- `total_matches` is not the number of inline cards; inspect `included_matches` and `truncated`.
- A replay is complete only after every request, cursor, exact-window filter, and cross-request
  deduplication is handled.
- Scheduled execution costs 0 QU; Preview costs 1 QU; replay and follow-up API calls use their
  normal Query Units.

### Candidate identity and country evidence

Start identity lookup with `/api/v2/search?q=…` (MCP `unified_entity_search`). Inspect the candidates and select the intended identity; never silently select an ambiguous first result. Reuse the returned entity ID in the relevant endpoint’s `entity=` parameter. `/api/v2/entities` discovers entities appearing in reporting within a date/geography/category scope; its legacy name search remains compatible.

Strict country matching requires known source association. It does not equate office country, citizenship, headquarters or reporting location. Explicit `country_match=include_unknown` broadens to candidates without country evidence. Missing/failed coverage is unknown, not zero; withheld source keys are omitted. Facility candidates use `type=facility` and return `facility_id`, separate from owner identity and nearby Events.

### Query-backed topic matching

For `subject_type=query` topic Monitors, use explicit `query_params.search_mode="lexical"`
when the user intends exact text. It matches the phrase as whole words of served Event
titles/summaries or Story titles, ignoring case and accents, before pagination. Default semantic search is a bounded discovery
pool; exhausting its cursors does not establish all matches. Query scheduling refuses bounded
retrieval rather than storing a misleading complete checkpoint. Do not silently change a
semantic request to lexical: explain the meaning change and retain the original
`source_request={"endpoint":"/api/v2/events","params":{...}}`.

Activity query matches retain their own type and stable identity in results.
Unknown publication history cannot establish quiet days. Preview-only `history_days=30` produces
setup history and cadence estimates; remove it before creating a Monitor and choose delivery
explicitly. Inspect `executed_requests` and `setup_executed_requests` for the exact reads.

Saving without scheduling: pass `enabled=false` to MCP `create_monitor` (REST body `enabled: false`). Inspect the saved Monitor, then explicitly enable with `set_monitor_enabled` only when requested. With `enabled` omitted, MCP and REST start the Monitor when a running slot is free. Preview never saves or delivers.

For activity query Monitors, read each check's `query_coverage.note` (on Preview, `evaluation.query_coverage`). A check sends the record changes recorded in its window, each once; the note names sources that are published only in part, paused (also listed in the Monitor's `paused_sources`) or unreadable in that check. Never present a quiet check on those sources as proof that nothing changed.

An activity query Monitor reads its window by recorded time, so `time_basis` need not be set. Keep the original executed request in `source_request`, and retain publication, recorded and source dates in evidence.

## Access and plans

What each plan includes is on https://gdeltcloud.com/pricing. A REST key or an MCP connection that
answers `403 PROGRAMMATIC_ACCESS_DENIED` is a plan state, not a broken key: read
`details.reason` (for example `starter_credit_exhausted`, when the one-time Free starter credit is
spent) and stop retrying. Saved keys and Monitor configurations remain. Do not work around the
response with another transport, headers, or a scheduled client loop. Unknown entitlement status
is a retryable service error.

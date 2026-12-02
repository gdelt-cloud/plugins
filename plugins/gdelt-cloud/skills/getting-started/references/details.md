# Building on GDELT Cloud — read this before your first call

**Who this is for.** Three jobs, and none of them is clicking around a web app:

1. **Building software against the REST API** — `https://gdeltcloud.com/api/v2`, an API key, and
   whatever language you are in. Most of what follows is about getting these calls *right*.
2. **Building an agent on the MCP server** — the same data as tools, with named tools and optional catalog
   guidance for selecting the smallest useful workflow. See `gdelt-cloud-building-with-the-api`.
3. **Answering questions conversationally** in a chat client that can reach an MCP server
   (ChatGPT, Claude, Cowork). The same rules apply; you just call the tools instead of writing
   the requests. Note that some chat clients' connector UIs have no field for an API key, so that
   path should use the supported OAuth flow; a docs-only connection has no data tools — check what you are actually connected to
   before concluding a dataset is empty.

GDELT Cloud is a clean event database over the world's news. It is **not** raw upstream coded data — we ingest
the public GDELT Project article stream as one input and never their coded output. Events are coded here,
from clustered news stories, into a CAMEO+ / ACLED-aligned taxonomy; entities are resolved to one
identity spine across news, SEC filings, sanctions lists and asset registries; and every number
traces back to the articles behind it.

## Orient yourself first — seven nouns

| Noun | What it is | Call it when |
| --- | --- | --- |
| **Story** | One real-world development: its articles, place, entities and coded Events. | You want what happened. `/api/v2/stories` is the incident list. |
| **Event** | One coded action: who did what to whom, where and when, with actors and metrics. | You need actors, a taxonomy code, conflict deaths or metrics. |
| **Entity** | A company, person, other organization or place, with one ID across sources. | The question names someone: resolve it, then pass `entity=`. |
| **Situation** | The Stories and Events about one occurrence and what followed. | You want an ongoing thread. |
| **Country** | One country's reporting, fundamentals and physical sites. | The question is about a country. |
| **Facility** | A physical site and its owners. | The question is about a site or what a company owns. |
| **Monitor** | A saved question that runs on a schedule. | You will ask the same question again. |

**Two surfaces.** The **Core API** is events, stories and entities — the coded news layer described
above. The **Open Feeds** are independent public datasets loaded on the same identity spine so you
can join them to the news: SEC filings, US federal awards and FARA, sanctions and debarment
screening lists, energy and heavy-industry asset registries, vessel positions, FRED macro series,
AI compute. The join key is the entity id, which is why rule 1 below matters more than any other.

**Freshness.** New Events and Stories arrive throughout the day, and recent days keep filling for a
while after they end — end a window yesterday if you need day-over-day stability. Every Events and
Stories response says what it covers: `meta.query_window` is the dates actually served, and
`meta.coverage` says whether every date is complete (`window_complete`) and which are not available
yet (`missing_dates`, `awaiting_dates`), never counting them as zero. See `/concepts#conventions`.

**Where the values live.** Never hardcode a value list from an example. Every vocabulary the API
validates against is published at `/reference/enums`, and each is labelled **closed** (fixed — safe
to switch on), **observed** (what the corpus currently holds — never exhaustive) or **identifier**
(discovered through a call, never enumerated). Treating an observed list as closed is the most
common way to build a filter that silently misses data. The map of which reference page answers
which question is at `/reference/index`.

**The whole risk in this API is the confident wrong answer.** Almost every filter that is wrong in
an interesting way returns `200` with a plausible-looking result set. Twelve rules below prevent that.
Verify them against the response; written guidance alone does not prove correctness.

## Setup

```
Base URL   https://gdeltcloud.com/api/v2
Auth       Authorization: Bearer gdelt_sk_...
Keys       https://gdeltcloud.com/api-keys   (plans: https://gdeltcloud.com/pricing)
```

What each plan includes, Free and Academic among them, is on https://gdeltcloud.com/pricing. Link
to that page rather than restating plan terms from memory.

Two MCP servers are wired by this plugin. `gdelt-cloud` is the data; `gdelt-cloud-docs` is the
documentation. When you need a parameter, a value list, or a response shape, **ask `gdelt-cloud-docs`
rather than guessing** — its `query_docs_filesystem_gdelt_cloud` tool can slice the OpenAPI spec
directly, which is far cheaper and more exact than a prose search:

```
jq '.paths."/api/v2/events".get.parameters[] | {name, description}' openapi-v2.json
```

## The twelve rules

**1. Resolve an entity once, then reuse the id.**
`GET /api/v2/search?q=<name>&type=<person|organization|place|facility>&limit=10` (add `country=<ISO3>&country_match=strict` when you know the country)
returns lexical identity candidates (MCP `unified_entity_search`). Refine with `country`, `type`,
and `holds_office=true` for people with published office evidence. Strict country matching uses
known source association; `country_match=include_unknown` explicitly broadens it.
Inspect match explanations and country evidence, then select the intended candidate. Preserve its
returned `entity_id` (`e_…`, `wiki:…` or `llm:…`) for endpoints that accept that identifier space.
Facilities retain a separate `facility_id`; unlinked source records have no entity ID to reuse.
Never select a candidate just because it ranks first or resolve the same bare name separately
on several endpoints. When you already hold a CIK, ticker, LEI or other official identifier, skip
the search: see rule 2.

**Use the destination endpoint's documented identifier parameter.** `entity` is the recommended
spelling on the reporting and record endpoints that declare it. Some aggregate contracts use a
plural canonical parameter: `/share-of-voice` declares `entities`, with singular compatibility
aliases. Read `/reference/parameters#identifier-parameters` and `applied_filters` rather than
assuming a parameter or a multi-ID format transfers unchanged to another endpoint.

**2. An official identifier is an entity id. Read 404 and 409 as answers.**
`cik:`, `lei:`, `isin:`, `ticker:`, `wikidata:`, `uei:` and `gem:` work wherever an entity id
does: as the id in `/api/v2/entities/{entity_id}`, and in `entity=` on Events, Stories and the
record endpoints. `GET /api/v2/entities/cik:1045810` needs no search first. An identifier resolves
only through what a registry states, never by name:

| Response | Meaning | Do |
| --- | --- | --- |
| `404 ENTITY_IDENTIFIER_NOT_FOUND` | No entity holds it. | For a subsidiary LEI, `details.resolution.nearest` may name the group; otherwise search by name. |
| `409 ENTITY_IDENTIFIER_AMBIGUOUS` | Several entities hold it. | Show `details.candidates` and let the user choose. Never pick one. |
| `400 INVALID_ENTITY_IDENTIFIER` | The value has the wrong shape. | Fix it from `details.example`. |
| `503 ENTITY_IDENTIFIER_UNAVAILABLE` | The lookup could not be read. | Retry; it does not mean unknown. |

`meta.identifier_resolution` shows the chain that resolved it. Then reuse the returned id: a
terminal `e_…` works across sources, but never invent one for a `wiki:…` or `llm:…` candidate.
Facilities keep their own `facility_id`, and `/energy/assets` takes a GEM owner id in
`owner_entity_id`. For a parameter other than `entity`, check
`/reference/parameters#identifier-parameters`.

**3. A `/summary` endpoint is close to its list sibling, but not identical.**
Count before you list. `/events/summary` takes most of the list's filters — `days`,
`date_start`/`date_end`, `entity`, `country_match`, `geo_precision_max` — but not the list-only
`sort` and `cursor`, and its `search` counts the phrase as whole words, ignoring case and accents
(`port congestion` does not count `airport congestion`), or one named person or organisation
instead of ranking by meaning. Descriptor-backed v2 endpoints reject an unknown parameter
with `400 UNKNOWN_PARAM`; older compatibility surfaces may instead report it under
`applied_filters.ignored`. Read the exact per-endpoint parameter set from `/reference/endpoints` or
the OpenAPI spec through the docs MCP, and never interpret a result until every sent filter was
either applied or rejected.

**4. `bbox` axis order differs by family.**
Events, stories, facilities and energy take **latitude first** (`lat_min,lon_min,lat_max,lon_max`).
The maritime endpoints take **longitude first** (`min_lon,min_lat,max_lon,max_lat`). For most real
boxes both orders are numerically valid, so a swap cannot error — it silently queries a different
part of the planet.

**5. "In a country" and "connected to a country" are different questions.**
`country=` defaults to the wide sense, which includes events elsewhere involving an actor from that
country. For events that actually happened there, pass `country_match=location`.

**6. Bound `geo_precision` when you mean "at this place".**
A precision of `3` is a country or region centroid. Inside a bounding box drawn around a site, every
country-centroid event in that country will match. For Singapore, Bahrain or Taiwan the centroid is
inside essentially any box you would draw. Pass `geo_precision_max=2` for site-level questions.

**7. `null` is not `0`.**
A null means we did not measure it, and charting it as zero fabricates data. This applies to every
metric and to `fatalities`, which only the conflict family publishes.

**8. Read `applied_filters` on every response.**
It echoes what the server actually used, under canonical names. A filter you passed that is missing
from it was not applied. This is the fastest way to catch rules 2, 3 and 5 going wrong.

**9. Bound every query by date, and know where history starts.**
Windows are capped on most endpoints, and consistently coded history begins in **March 2026**. A
window entirely before it returns `400 DATE_OUT_OF_COVERAGE`; one that starts before it is trimmed
to the covered part, and `meta.window_adjustment` says so. Every response states where coverage
starts in `meta.coverage.start`; the caps are per-endpoint at `/reference/endpoints`. If you want the corpus as files
rather than pages of JSON, see "Bulk downloads" below.

**10. `count()` over events is not an incident count — read `incident`.**
An event's `id` identifies a CODED STORY. One real-world incident covered by two story clusters is
coded twice, so counting rows over-counts incidents and summing `fatalities` double-counts the dead.
Every event card carries an `incident` block: group or count on `incident.uid` instead of `id`.
**Always read `incident.resolution` before trusting it** — `llm` means the event was confirmed as a
duplicate and `uid` names the survivor; `self` means it was checked and found unique;
`unadjudicated` means it was never checked and `uid` is a fallback, not a verdict. Most events are
`unadjudicated`, so a count of distinct `incident.uid` can still over-count incidents.
Merged and withdrawn records do not necessarily stay retrievable at their old IDs. A detail read
can return `404 EVENT_MERGED` or `404 STORY_MERGED`; follow the successor ID when the body supplies
one. `404 EVENT_WITHDRAWN` has no single live successor, so re-query the list endpoint for the
current event covering the incident. None of these is a blind-retry error.

**11. Size pages for the task and read current costs.**
A `/api/v2` call is charged per CALL, not per row, so `limit=25` is not cheaper than `limit=100`:
it is four times more expensive for the same data. MCP and REST prices can differ by operation.
Ask `GET /api/v2/meta/query-units` for the current rates and your own burn rather than assuming
either number, and read the `x-quota-cost` header to see what a call actually cost. Size a build
as (plan QU) ÷ (calls per subject per month) — a subject refreshed hourly is ~730 calls — and
treat `QUOTA_EXCEEDED` as a sizing problem, not a retry problem.

**12. Consider source-language coverage.**
`languages` filters the source language; semantic query language is a separate retrieval choice.
For a sparse query, try relevant local-language terms and inspect the results. Do not claim an
English query can never retrieve multilingual evidence or confuse language with country.

## Bulk downloads — when you want the corpus, not a page of it

Paging `/events` in 30-day windows to build a local frame is the wrong tool for a backfill, and it
is the expensive one: every page is a charged call. The same coded events are published as files.

```
GET /api/v2/bulk/files                     # the manifest: dataset, period, format, rows, sha256
GET /api/v2/bulk/files/{file_id}/url       # a short-lived signed download URL
```

One file per calendar month plus a rolling full-history file, in Parquet and gzipped CSV with
identical rows and column names. Prefer Parquet: a null stays a null and an array stays a list.
In CSV an empty field IS a null and array columns are JSON — parse them with a JSON reader, not by
splitting on a delimiter. Every file publishes a `sha256`, a byte size and a row count; check the
digest before loading. Full column reference: `/data/bulk-events-schema`.

Two things to know before you plan around it. **It is gated** — bulk export is included on the
Intelligence, Enterprise and Academic plans, and a key without it gets a `403`, not an empty list.
And **it is early**: history is not fully backfilled and completeness varies by period, which is
why every manifest row carries a per-month settled-day count. Read that count rather than assuming
a month is whole.

## The shape of a first build

```python
import os, httpx

BASE = "https://gdeltcloud.com/api/v2"
H = {"Authorization": f"Bearer {os.environ['GDELT_CLOUD_API_KEY']}"}

def read(client, url, params=None):
    response = client.get(url, params=params)
    response.raise_for_status()
    return response.json()

with httpx.Client(timeout=60, headers=H) as c:
    # 1. Shape of the period — where is the volume?
    summary = read(c, f"{BASE}/events/summary", params={
        "country": "Nigeria",
        "country_match": "location",
        "date_start": "2026-07-15",
        "date_end": "2026-08-13",
        "group_by": "category",
    })

    if not summary.get("meta", {}).get("coverage", {}).get("window_complete"):
        raise ValueError("Partial/unknown coverage: inspect the summary receipt")
    if not summary["data"]:
        raise ValueError("No returned summary buckets; do not index an empty result")

    # 2. Drill into the buckets that carried volume. NOTE the extra filters
    #    that only exist on the list endpoint.
    events = read(c, f"{BASE}/events", params={
        "country": "Nigeria",
        "country_match": "location",
        "category": summary["data"][0]["key"],
        "date_start": "2026-07-15",
        "date_end": "2026-08-13",
        "sort": "significance",
        "limit": 50,
    })

    assert "country_match" in events["applied_filters"], events["applied_filters"]

    # 3. Every event carries its evidence.
    #    The card's key is `id`. `event_id` is the PATH-parameter name in the docs, not a field —
    #    reading e["event_id"] raises KeyError.
    for e in events["data"][:5]:
        stories = read(c, f"{BASE}/events/{e['id']}/stories")
        print(e["event_date"], e["category"], e["title"], "→", len(stories["data"]), "stories")
```

## Errors

Read the `code`, not just the status. `RATE_LIMITED` and `QUOTA_EXCEEDED` are both `429` and call for
opposite responses — back off and retry versus stop and tell the user. The full code list is at
`/reference/errors`.

## When you are stuck

Ask the `gdelt-cloud-docs` MCP server. If the docs are wrong or missing something, prepare a precise report. Send feedback only
when the user authorizes contacting the provider. Do not guess a parameter name. Current descriptor-backed v2 endpoints return
`400 UNKNOWN_PARAM`; a compatibility endpoint may disclose an unrecognised spelling in
`applied_filters.ignored`. Treat either outcome as a request to correct the call, not as data.

## Explore and access

Explore starts with Stories and also offers Events, Entities, Facilities and a searchable Countries
directory. Atlas Today defaults to distinct coded Event activity for the current UTC day. Use
reporting/publication labels and keep macro observation years and office as-of dates intact.
Public officials are person entities distinguished by published office evidence, not a separate
kind of person page. Countries and Situations have public frozen daily editions and live signed-in
views. Open linked evidence in new tabs while retaining the selected dates and time basis.

What each plan includes is on https://gdeltcloud.com/pricing. A key that answers
`403 PROGRAMMATIC_ACCESS_DENIED` is a plan state, not a broken key: read `code` and stop retrying.
Creating a shared Situation is a charged write: read its price from
`GET /api/v2/meta/query-units`, and reuse the original idempotency key on a retry. See the core API skill before this write.

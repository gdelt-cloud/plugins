---
name: entity-everything
description: "Find a company, person or organisation and get everything GDELT Cloud holds on it: news, Events, Situations, filings, registries, offices, lists and facilities, joined by one identity."
metadata:
  tool_exposure: named
---

# Entity Everything

"Who is X and what is going on with them?" is the second most common ask after watching a place. In the 30 days to 2026-12-03, users who looked an entity up mostly stopped at one list: they resolved it, read Stories or Events (never both), and never reached its Situations, filings, offices or facilities. Resolve once, then use the identity everywhere.

## Resolve once
- `unified_entity_search(q="Lockheed Martin")` finds companies, people and organisations; filter with `type`, `country`, or an exact identifier (`ticker`, `cik`, `lei`, `isin`, `wikidata`, `uei`). Read the candidates' source availability, not only the top name: a registry-only owner, a registered legal entity and a news-linked corporate group are different records. Ask when a wrong pick would change the answer.
- An official identifier needs no search: pass `ticker:PLTR`, `cik:1321655` or `lei:549300UVN46B3BBDHO85` as the entity id (see below).
- Reuse the returned id (`e_…`, `wiki:…`, `llm:…`) in every later call. Never pass a bare name where an id is expected.

## Use the identity everywhere
| Question | Call |
|---|---|
| What has been reported, and what it did | `search_stories(entity=id)` and `search_events(entity=id)`; both, since Stories carry most of what happened and Events carry the coded action, place and deaths |
| How much and when | `summarize_stories(entity=id, group_by="date")` or `summarize_events(entity=id, group_by="category")` |
| Its share of coverage and tone | `share_of_voice(entity=[id, peer], category=[...])` (it needs a category, topic or query to measure share within) and `entity_tone(entity=id)` |
| Developing situations it is part of | `search_situations(entity=id)` |
| Filings, registries, ownership, offices, assets | `get_entity(entity_id=id, include=[...])`, below |
| Watch it from now on | a hosted Monitor: subject `connected` with `target_type="entity"` and `target_ids=[id]` (see `skill://monitor-anything/SKILL.md`) |

For several entities at once, pass a list in `entity` rather than one call per entity per day. A per-day window with `limit=2` for each of many entities spends one call per entity per day and reads nothing a single list call would not.

## Company watches
Resolve the company once, then search a dated, bounded Story/Event sample with that identity. Use returned `entity_link`/roles and reporting to separate company actions, external policy/customer developments and incidental mentions. Inspect the most relevant Stories and their original articles; multiple articles can repeat one source. Unavailable Event enrichment means unknown, not no Events. Filings are useful for a specific disclosure question, not a mandatory extra pass for every company watch. An empty seven-day filing search does not refute a dated company announcement.

Reconcile material disagreements in dates, currencies or amounts before ranking the findings. A translated Story title is a retrieval aid, not an authoritative financial amount. Start with returned original reporting; if the conflict changes the recommendation, a bounded primary-source check can supplement it. Do not silently drop a major development just because source reconciliation is needed. Label unresolved claims and identify the decisive missing evidence. Give two priorities, supported actors, the business implication and next check. For repetition, retain the resolved identity, date window, filters and record links. REST: `/api/v2/search`, `/api/v2/stories`, `/api/v2/events`, and documented detail/article endpoints; use discovered filing endpoints only when required by the question.

## A company in one call
For one company, open it once with `get_entity` and name what the question needs in `include`, for example `["filings", "relationships"]`; each block replaces a separate call, so ask only for the blocks the answer uses and size their lists with `include_limit`. Read each block's `status` before its lists: `empty` and `not_applicable` are answers; `timeout` and `unavailable` are failed reads to retry or disclose, never "none". A source the plan does not include is `null` and named in `meta.sources_unavailable`. Every list is `{total, items, next}`; `next` is the REST route for the rest of that list, so page further only when the question needs more than the preview, through the matching source tool with the cursor `next` carries. Read `meta.coverage` before quoting the news counts.

When the user gives an official identifier, pass it as the entity id instead of searching by name: `cik:1321655`, `ticker:PLTR` or `lei:549300UVN46B3BBDHO85`. It resolves only through what a registry states: 404 when no registry holds it, 409 with the candidates when several entities do. Present 409 candidates rather than choosing one. `meta.identifier_resolution` shows the chain. `unified_entity_search` takes the same identifiers as filters (`ticker="PLTR"`), and `entity` on Events and Stories accepts them too. REST: `/api/v2/entities/ticker:PLTR?include=filings,relationships`.

## Crosswalk identifiers
- One entity can hold several ids (`e_`, `wiki:`, `llm:` and registry ids). The entities list (`search_entities`) folds them into one row and says so in `meta.identity_fold`; use the returned canonical id in later calls.
- `meta.identifier_resolution` shows how an official identifier was resolved; a 409 lists the candidates when several entities hold it.
- Registry, filings and GLEIF facts are attributed to their publishers and dated; news counts are GDELT Cloud's and come with `meta.coverage`. Keep the two apart in an answer.
- A Story or Event names entities in `entity_refs`; `entity_link` says why an entity matched (an actor, or a mention in coverage). A mention is not an action.

REST: `/api/v2/search`, `/api/v2/entities/{id}?include=…`, `/api/v2/stories?entity=…`, `/api/v2/events?entity=…`, `/api/v2/situations?entity=…`. Evidence: cite the returned GDELT Cloud links and the original articles; an empty filing search over a short window does not refute an announcement.

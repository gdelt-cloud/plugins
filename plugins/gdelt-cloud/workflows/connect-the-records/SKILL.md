---
name: connect-the-records
description: "Follow the links between Stories, Events, Situations, entities, facilities and countries, from a summary or a list to the evidence behind it, and build a country or Situation brief from joined records."
metadata:
  tool_exposure: named
---

# Connect The Records

Every record links to others, and the answer is usually one hop away. In the 30 days to 2026-12-03 almost no one followed those links: users stopped at one list, and the only common follow-up was a Story's articles. Use the ids a record returns; never build URLs or guess ids.

## The links between records
| From | To | How |
|---|---|---|
| A Story | its articles | `get_story_articles(story_id)`; `publisher_country_iso3` and `languages` narrow the sources |
| A Story | its coded Events | `linked_events` ids on the Story, then `get_event(event_id)` |
| An Event | the Story that reports it | `primary_story_url` and `story_refs`, then `get_story(story_id)` |
| A Story or Event | the entities in it | `entity_refs` ids, then `get_entity(entity_id)`; `entity_link` says whether it acted or was mentioned |
| An entity | its Stories, Events, Situations | `entity=id` on `search_stories`, `search_events`, `search_situations` (`skill://entity-everything/SKILL.md`) |
| A Story or Event | the Situation it belongs to | `search_situations(story_id=…)` or `search_situations(event_uid=…)` |
| A Situation | its members | `get_situation` with `include`, then `get_situation_stories`, `get_situation_events`, `get_situation_entities`; pass the `sit_…` id as `story_id` |
| A facility | what happened near it | `facilities_context(facility_id, radius_km)`: a screening lead, not proof of an outage (`skill://facilities-and-assets/SKILL.md`) |
| A country | everything about it | `get_country(iso3)`, `summarize_events(country=…, group_by="category")`, `search_stories(country=…)`, `search_situations(country=…)` |
| A summary bucket | the records in it | the same filters plus the bucket's value (`group_by="category"` bucket `Protests` → `search_events(category=["Protests"], …)`) |
| A Monitor run | the records it matched | `get_monitor_run_matches(monitor_id, run_id)` |

Count with summaries and show evidence with lists, under identical filters: a page of records is a sample, not a total.

## Situations
A Situation is a maintained record of a developing story: its Stories, Events and entities, with editions over time. Search existing Situations (`search_situations`, `sort="rising"` for what is escalating) before considering `create_situation`; a one-time question does not authorize a saved object. Situation reads take the `sit_…` id in `story_id`.

## Country research
Use the named country operations; optional `get_data_catalog(domain="gdelt_cloud", section="countries")` explains related choices. Use `get_countries` to identify available context and `get_country` for one country. Add `summarize_events` for counts/trends, or a bounded `search_events`/`search_stories` query for evidence. REST: `/api/v2/countries`, `/api/v2/countries/{iso3}`, `/api/v2/events/summary`, `/api/v2/events`, `/api/v2/stories`. Use the exact discovered date/filter names for each operation. Native macro series belong to `macro`; source-specific structural data must keep vintage, unit and attribution.

## News and narrative
Use Stories for what happened (the incident list), Events for actors, taxonomy, metrics and aggregation, and article endpoints for reporting. Begin with the smallest scope implied by the question. A headline overview rarely needs every source or a cross-domain sweep. Fetch known records directly when their schema is already understood.

```python
search_events(
    country=["France"], country_match="location", date_start="2026-09-21",
    date_end="2026-09-27", limit=5, include_images=True, include_entity_images=True)
search_stories(
    country=["France"], country_match="location", date_start="2026-09-21",
    date_end="2026-09-27", limit=5, include_images=True, include_entity_images=True)
get_countries(
    country="France", basis="reporting", date_start="2026-09-21",
    date_end="2026-09-27", include_event_metrics=True)
```
These demonstrate one explicit closed-week scope; choose the user's actual country and interval rather than executing the example unchanged. The country reporting endpoint attributes Stories to every authoritative country association, so its Story context can be broader than a location-only Story evidence sample. State that distinction and read coverage before comparing counts. Optional metadata can clarify unfamiliar values; a familiar operation needs no discovery preflight.

Present selected Events and Stories as linked GDELT Cloud records, with relevant returned metrics (magnitude, systemic importance, propagation potential and market sensitivity, plus evidence counts when useful; do not display coding confidence). Explain metric meaning without implying a calibrated probability of real-world impact. Add linked entities or facilities when a supported identity, ownership or geographic join helps answer the question; proximity alone is not impact. Use returned images when helpful (`include_images` where supported), up to three with attribution. Publisher links remain supporting reporting evidence. Report served/missing dates, applied filters and truncated lists. Aggregate totals cannot be reconstructed from the visible compact sample. Events are machine-coded, Stories cluster reporting, and source coverage is uneven; neither is an exhaustive census of reality. Category/subcategory and current metric definitions are authoritative, not raw CAMEO/Goldstein interpretation. Use `gdelt://codes/cameo-event` and `gdelt://codes/goldstein-scale` for the current interpretation.

Outside corroboration can supplement a material claim; it is never mandatory. Registry-only and schema-only questions usually need none. See getting started (`skill://getting-started/SKILL.md`) for hard web bounds and citations.

Rank a brief by the user's decisions and time horizon, not article volume alone. Story counts are coverage, not independent confirmations. Preserve language coverage and entity-match evidence; missing/unavailable enrichment remains unknown. Reconcile important amounts, currencies and dates against returned original reporting before trusting a translated title. A narrow primary-source corroboration can resolve a decision-changing conflict within the shared web bounds. A digest should separate distinct underlying developments even when several clusters repeat the same announcement; it is a selected brief, not an exhaustive census. Finish with the most useful action or missing input, and offer a reusable scope/identity/filter recipe when the user wants to repeat it.

## Quantified geography: country, region, or bounding box
For a specific event type, quantify the matching subtype rather than every Event in its parent category. If the subtype is unclear, use one parent-category subcategory rollup to discover it, then compare identical subtype filters across windows. A broad Infrastructure count does not answer whether transport disruptions increased. Semantic evidence searches support triage; they are not the quantitative population.

Start with `summarize_events` grouped by category for an explicit date window. For events happening in a country/region, use `country_match="location"`; default country matching also includes actor origins and answers a different question. Use the discovered `region` enum or bbox format; never silently replace a box with nearby countries. Explain whether today's open UTC date is included. For a completed-week comparison prefer two adjacent closed seven-day windows, with identical filters and geographic semantics. Read coverage for both before computing change; partial windows cannot support a complete-period growth claim. Complete serving coverage is not exhaustive reporting of reality or proof that an open day has finished.

Align geography on Event and Story evidence searches too: Story country matching has its own default that also admits actor origins. Inspect both applied-filter echoes; disclose any deliberate broader context instead of describing both as location-only. Aggregate links without a returned scoped URL are dataset attribution, not links to a particular week or result.

For shipment briefs, distinguish passenger-service disruption from freight exposure. Require returned route/operator/site evidence before implying cargo impact; a shared country or rail corridor alone is insufficient. Present a useful first screen, then ask which transport modes and routes matter. Show the four available Event metrics and taxonomy beside selected evidence, retaining unknown values. Include a relevant returned image when useful, up to three, rather than disabling enrichment to save response space.

Use returned bucket `metrics`/`metric_stats`, including measurement counts where available; never average displayed samples into country totals. Magnitude is 0–10 and should be compared within a category. The other three metrics are 0–1 scores of reported conditions, not probabilities, forecasts or a country risk index. Missing CAMEO+ values on Conflict Events stay unknown/inapplicable; never substitute zero. Show category counts plus the four core metrics, then drill one important category by subcategory and fetch a few relevant Events with images/entity images. Preserve returned labels, codes and links; do not infer subcategory meaning from remembered raw CAMEO codes.

Identify named actors from returned Event/entity references and resolve only material ambiguities. Actor-country summary buckets describe origin, not a ranking of individual entities. Search existing Situations when persistent context adds value, and explain that a Situation may extend beyond the query geography/time window. Add facilities/structural data only for a supported relation; proximity and co-mention do not establish impact. Finish with the most useful next question, such as a narrower sector, geographic boundary or Monitor preview.

For a reproducible regional/bbox Monitor, prefer a query subject using the documented endpoint and supported query filters when that preserves the analyzed scope. Copy supported filters, not sample limit/cursor/fixed dates; execution owns its moving window. Do not promise aggregate threshold alerts: current Monitors detect new matching records, not changes in aggregate means. Preview only unless the user explicitly confirms creation.


A first pass normally needs one category summary per comparison scope, one focused subcategory drilldown and one evidence sample. Reuse each successful result and the first Monitor preview. Do not refetch identical summaries/Situations or shrink an already returned sample; use full response mode only when a specific missing field is needed. Report the result of a bounded Situation search as “no matches for this search,” not proof that no related Situation exists. Do not combine category averages into a global average unless the API provides each metric's non-null measurement count and all buckets; use the directly returned aggregate or keep the category comparison instead.
Country context links the same canonical Facilities inventory and separate natural-resource statistics. Follow returned evidence URLs or call `resource_statistics` for production/reserves, source year and units. Facility counts and registry-unit counts differ; country mineral reserves are not per-facility reserves. Owner/parent news context is a separate relationship from events located near a site. Retain unlinked identities, missing geography and partial publication coverage.

Country `natural_resources` is a preview of at most 12 source observations. Its `meta.summary` describes the full filtered result before pagination; count facets count observations, not tonnes or reserves. Keep `section_availability` and null sections explicit. Resource reference years are independent of the requested news window. Follow the returned `api_url` for a deeper REST query, or use `resource_statistics` with country/region/continent and `include_summary=true`. Select source and scope from discovery; commodity and statistic suggestions are observed values, not closed allowlists. Compare quantities only with the same source, year, unit, statistic, statistic_detail, material_type and material_form, retaining qualifiers and native publisher fields. A missing numeric value is unknown, not zero. Preserve the returned cursor and exact filters when continuing; summaries cannot be inferred from the visible sample.

## Playbook: Situation-led exposure brief

Use when a user asks how an ongoing development changes a country, sector or supplier's exposure.
Start with their decision and a closed UTC window; take a useful first pass before requesting
optional sector or route refinements. For an ordinary brief, select at most three developments,
two maintained Situations and two relevant sites; fewer supported matches are better than invented
coverage. A request for GDELT Cloud Situations means product records, not newly coined groupings.

1. Compare `summarize_events` over two identical location-scoped windows. A category rollup
   or one targeted subcategory rollup answers a population question; semantic samples do not.
   Keep the same taxonomy predicate and read both coverage receipts before calculating change.
2. Use `search_situations` for maintained context and `get_situation` for a material match.
   Cite its returned public URL and retained edition date, disclose its actual geography and
   explain whether it extends beyond the brief's dates. Use the returned edition/membership
   operations only when a historical snapshot or change in membership answers the question.
   Do not silently substitute a country-filter miss with invented Situations or unrelated matches.
3. Choose evidence Events that explain the decision, including relevant CAMEO+ records when
   available. Present a small table: **linked Event | category → subcategory | magnitude |
   systemic importance | propagation potential | market sensitivity**. Add one compact legend.
   Magnitude is 0–10 within its category; the other scores are 0–1 rubrics, not probabilities.
   Conflict values stay **not applicable**, missing CAMEO+ measurements **unknown**. Keep metric
   version, non-null denominators and evidence assumptions when comparing aggregates; do not
   produce a cross-category risk index. Omit coding confidence.
4. Join a material Facility or Entity through returned identity/role evidence. Use country context
   or `resource_statistics` for one structural observation that changes interpretation; retain
   source, reference year, unit, material basis and estimate qualifiers. A dated capacity or
   national-production observation is not current plant output, inventory or availability.
5. Deliver the decision, selected evidence and limits together: observed reporting, measured or
   operator-confirmed effects, and plausible transmission pathways are distinct. Use up to three
   credited returned images if helpful, labeled representative unless incident provenance is
   established. Finish with one useful refinement or an unsaved Monitor draft when requested.

REST composition uses `/api/v2/events/summary`, `/api/v2/events`, `/api/v2/situations`, the
returned Situation/edition links, `/api/v2/facilities` and `/api/v2/resources/statistics`. Inspect documented
filters and continuation URLs instead of building public citations from identifiers. Publication
history or source failures remain explicit and do not establish no activity. Never sum Situation
membership into country totals: the scopes can overlap and the membership model differs.

### Explain the advantage without overstating exclusivity

Original news, registry and statistical facts can often be found on the web. GDELT Cloud adds a
queryable, reusable Event taxonomy and four metrics, same-filter population comparisons with
coverage receipts, maintained Situation membership/editions, resolved identities, canonical sites
and dated source observations that can be composed into an application or Monitor. Plain search
can be better at a narrow operator disclosure or regulator confirmation; use it as optional
corroboration when that changes the decision. Do not claim that public source facts are exclusive,
that a rubric proves a loss, or that a brief demonstrates exhaustive coverage.

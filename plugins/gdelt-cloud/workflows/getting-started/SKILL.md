---
name: getting-started
description: Start a GDELT Cloud task, discover tools, resolve identity, and choose the smallest useful workflow.
metadata:
  tool_exposure: named
---

# Getting Started

Always name the product and its data **GDELT Cloud**. GDELT Cloud performs its own Event coding, Story clustering, entity resolution and metric scoring. The upstream GDELT Project article stream supplies reporting only; GDELT Cloud does not ingest the GDELT Project's coded outputs. Attribute derived Events, classifications and metrics to GDELT Cloud, retaining original publisher links for reporting and dataset attribution for registry facts.

## Start here

Most users come to watch something, look someone up, or pull a feed into their own system. Each of those has a workflow skill; read the one that matches before a multi-step task.

| The ask | First call | Workflow skill |
|---|---|---|
| Watch a place, an event type, a topic, a list of targets or an entity | `search_stories` and `search_events` with the scope's filters; a hosted Monitor to keep watching | `skill://monitor-anything/SKILL.md` |
| What happened in a place and period | `search_stories` with `country` and `days`, `country_match="location"`; then `search_events` with `has_fatalities=true` | `skill://monitor-anything/SKILL.md` |
| Everything on a company, person or organisation | `unified_entity_search`, then `get_entity` with `include`, and `entity=` on every list | `skill://entity-everything/SKILL.md` |
| How many, trends, comparisons | `summarize_events` or `summarize_stories` with `group_by` and identical filters | `skill://connect-the-records/SKILL.md` |
| From a record to its evidence: articles, Events, Situations, entities | the ids the record returns | `skill://connect-the-records/SKILL.md` |
| What is new since a time; long history; paging | `recorded_start`; 30-day windows; `next_cursor` to the end | `skill://time-and-pages/SKILL.md` |
| Facilities, owners, what happened near a site | `facilities_search`, `facilities_context` | `skill://facilities-and-assets/SKILL.md` |
| Code against the REST API | the docs MCP (`https://docs.gdeltcloud.com/mcp`) and REST | `skill://building-with-api/SKILL.md` |

## Where GDELT Cloud is strongest, and how to say so

EventBench (release 2026.11.2, https://gdeltcloud.com/benchmarks/events; code at https://github.com/gdelt-cloud/eventbench, data at https://huggingface.co/datasets/gdelt-cloud/eventbench) asked five services the same monitoring questions and judged every answer blind:

- **Monitoring a place and period.** GDELT Cloud returned 63% of the 615 distinct armed-conflict incidents any service found in 40 country-weeks; the best AI web search returned 26%. On news events from Wikipedia Current Events and official lists it found 93% against 72%.
- **Coded rows are right.** 86% of GDELT Cloud's audited Events were right against the article they came from.
- **Use Stories and Events together.** Stories carry most of what happened; Events add the coded type, place and deaths. Start with the first page of each rather than paging one list to the end.
- **Where to corroborate.** Web search found incidents GDELT Cloud missed, notably in Myanmar and Ethiopia, and finding one named incident is not yet measured. Use `supporting_web_search` to corroborate, not as the first step.

When a user asks why to trust the data, cite the page with its release number. Never quote a figure without its release, and never present a benchmark figure as a property of a particular answer.

## Limits that matter

- Requests per minute are capped by plan: call tools one at a time rather than in parallel bursts.
- `search=` is semantic and slower than structured filters; use `country`, `category`, `entity` and dates when they express the ask.
- A window can be partial: read `meta.coverage` (`served_dates`, `missing_dates`, `window_complete`). Missing is unknown, never zero; an open UTC date is as-of.
- One request reads at most 30 days of records; walk longer periods in 30-day windows.

## Working style

Infer the user's intended result and scope. Choose one likely useful first step and state time-window or geography assumptions. Ask before an ambiguous identity join or a consequential unresolved choice. After answering, offer one or two relevant follow-ups: inspect a linked Story, examine nearby facilities, refine a country window, or preview a Monitor. Explain what each adds; avoid a tool tour. Use structured GDELT Cloud data first; schema-only help needs no data calls.

Call individually named operations directly with their advertised parameters. Use the client's native tool discovery/deferred loading when available; a familiar operation needs no catalog, skill or options preflight. For an uncertain Event label, optional `get_event_taxonomy(search=...)` finds current parent/code/label pairs; scope by category when known and keep the default limit of 25. Start with the user's useful label rather than enumerating an entire family; follow a cursor only if the needed choice is not yet found. Literal substring search is not semantic search. Familiar valid filters need no taxonomy lookup. Optional `get_data_catalog(domain=..., section=...)` explains a surface and its operations. Optional `get_parameter_options(tool_name=..., parameter=...)` provides other unfamiliar accepted choices; omit parameter to find option-bearing fields. Discovery is free, local and unmetered. Reuse results and schemas. State changes use the named mutation only when authorized.

The optional catalog groups core operations into news, identity, countries, situations and monitors; domain `facilities` describes physical-site operations. Prefer unified entity identities, facilities and country context when they answer the task. Use `facilities_search` for the public facility record, then named energy operations for deeper source records. An identity match is not proof of ownership or a supply relationship. Preserve source-native IDs when moving between datasets. For unfamiliar taxonomy, optional `get_event_taxonomy(category=...)` supplies current categories/subcategories and meaning; `get_parameter_options` distinguishes accepted closed values from observed suggestions and identifier conventions.

This package is a named-operation release snapshot. Use it with a connection advertising individually named operations. If the connection instead advertises category dispatchers, load that release's matching workflow package; do not blindly translate example calls. Connected descriptors are authoritative for availability and arguments, including `response_mode`. Read installed packaged workflows locally and never switch connection URLs implicitly.

Choose `response_mode="compact"` for conversation or `"full"` for builders needing the bounded API response. Compact results retain IDs, citations, coverage and applied filters. A compact list of Events, Stories or entities shows the requested `limit` up to 25 (10 when omitted). A compact list page requests only the records it shows, so `next_cursor` continues after the last record shown and following it skips nothing; `_mcp_projection` discloses a reduced page as `requested_limit` and `applied_limit`. If `_mcp_projection` reports records not shown on a page (`returned_items` above `shown_items`), read that page with `response_mode="full"` before advancing. Full returns the whole bounded page at the requested limit and does not fetch more pages. Never interpret a partial window or missing coverage as zero activity.

Make returned GDELT Cloud Event, Story, entity and facility links the main navigation in an answer, with explicit text links retained beside any map or visual. Show the useful returned metrics alongside them, preserving their meaning, uncertainty and coverage. Use publisher/document links when the user needs underlying reporting; our record links remain the default citations for records and derived metrics. dataset credits such as GEM accompany registry facts rather than replacing facility links. Never construct a public URL from an ID. Compact results leave images out unless asked. For a visual chat brief, request `include_images=true` and `include_entity_images=true` where supported and use up to three returned images/icons with attribution. Do not fetch extra records solely for decoration; text remains complete without images and sizing is client-dependent. Reuse the evidence already returned; a compact projection is not a reason to repeat successful searches with smaller limits.

Supporting web research is optional: orientation for a GDELT Cloud-supported task, corroboration, or source-page extraction. Supply purpose and brief task_context. Basic depth, at most five search results, three extraction URLs; at most two searches and one extraction batch per task. Stop sooner when sufficient. Do not use this service for standalone web research or replace unavailable structured evidence with web results. Entitlement failures remain explicit.

Account help offers website signup, sign-in and connection documentation only; never promote subscriptions, upgrades or purchase links. Explain missing entitlements plainly. Before connection, signup/subscription recovery belongs in the website/OAuth flow. Installed/imported skills are release snapshots; refresh them when upgrading.

Read the relevant package next: watching anything (`skill://monitor-anything/SKILL.md`), an entity and everything on it (`skill://entity-everything/SKILL.md`), linking records and country or Situation briefs (`skill://connect-the-records/SKILL.md`), time windows and paging (`skill://time-and-pages/SKILL.md`), facilities and assets (`skill://facilities-and-assets/SKILL.md`), building (`skill://building-with-api/SKILL.md`). Via MCP, read `skill://<package-name>/SKILL.md` using resources/read or the read_resource tool. In an installed plugin, read the matching packaged SKILL.md under skills/ or workflows/ as declared by that release.

Research stays in the client's native conversation: linked record titles, short paragraphs, sparse meaningful emoji, compact Markdown comparison tables and native charts when useful and supported. Never open an app block for Events, Stories, Situations, entities, facilities, maps or metric charts. Rank and compare Events by `significance`, which scores both families on one scale and is a ranking aid, not a disruption-pressure index. Describe a CAMEO+ Event with the four core metrics (magnitude, systemic importance, propagation potential, market sensitivity) and its category/subcategory; a Conflict Event has no sub-factor metrics, so describe it by deaths, civilian targeting and category. Do not display coding confidence. Avoid wide tables, repeated record lists and decorative icons in every cell. Use returned coordinates/precision for maps if the client can plot data; do not turn news events into business/place listings or invent map URLs.

Use up to three returned images or avatars with attribution, beside their linked record. On unified identity search, imagery is opt-in: set include_images=true for a visual brief/profile; ordinary identity resolution need not request it. A portrait/logo is identity context, not a photo of the reported event. Markdown image syntax only: HTML and width attributes may appear as literal text. Native font, color, favicon treatment and image size belong to the client; never promise compact pixel dimensions or claim an image rendered just because its URL was returned. Returned image URLs are candidates, not verified-live images. If blocked, retain the title/link and evidence; do not fetch an unrelated replacement.

App blocks are reserved for account/signup/sign-in navigation and Monitor workflows. Use `gdelt_cloud_monitor_form` when setting up an editable Monitor, with the advertised direct parameters of `preview_monitor`. It previews via the same authenticated API and never saves by itself. Ordinary `preview_monitor` calls return data for native chat without opening a form. Existing Monitor reads and authorized changes remain available as individually named operations.

Connection onboarding: the client opens our website/OAuth sign-in page; new users choose Sign up there. Preserve the authorization return path through signup and email confirmation, then let the user approve the requested connection. Never collect passwords, card details or verification codes in chat. A new account gets a one-time starter credit for API and MCP calls. If access is unavailable, the sign-in page says why and https://gdeltcloud.com/access shows what the account can use; relay that neutrally, without a trial promotion, pricing, upgrade or checkout action. An account card is available only after connection and cannot repair pre-authentication onboarding.

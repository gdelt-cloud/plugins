---
name: time-and-pages
description: "Choose time windows, walk history, read coverage receipts, page to the end without skipping, and pick up only what is new since the last run."
metadata:
  tool_exposure: named
---

# Time And Pages

Most wasted calls in the 30 days to 2026-12-03 came from time windows and pages: the same `days=` window re-polled every 15 minutes to 24 hours, one significance-sorted page read where the window held more, `limit` above the maximum (it is clamped), and dates asked for before coverage begins. These are the rules that avoid them.

## Windows
- **Coverage begins** 2026-03-01 for Events and 2026-03-08 for Stories. Earlier dates hold only scattered back-dated records; `meta.coverage.start` says so on every response.
- **One request reads at most 30 days.** A longer range is served as its most recent 30 days and the response says so in `meta.window_adjustment`. Walk longer history in 30-day windows with `date_start` and `date_end`.
- **`days=N` is relative** ("the last N days"); `date_start`/`date_end` are literal dates. Around midnight UTC a relative window is anchored to the newest served date and disclosed; a literal one is served as far as it can be.
- **Read the receipt before you count.** `meta.coverage` lists `served_dates`, `missing_dates`, `partial_dates` and `window_complete`. A missing date is unknown, never zero, and today's UTC date is an open snapshot, not a finished day.

## Pages
- Follow `pagination.next_cursor` with the same filters and `limit` until it is null. A null cursor ends the list; a missing one does not.
- REST pages hold up to 100 records; a larger `limit` is clamped and disclosed. MCP compact pages hold up to 25 (10 by default); use `response_mode="full"` for bigger pages when a program, not a person, reads them.
- Walk with `sort="recent"`: its order is stable across pages. `sort="significance"` ranks a sample for a person; it is not a way to walk everything.
- Where a tool offers `cursor`, use it; `offset` (Situations, Monitor runs) pages a short list and can shift as it changes.
- A compact page that shows fewer records than it returned says so in `_mcp_projection`; read that page in full mode before advancing.

## What is new since the last run
- **Recorded interval.** `recorded_start` on `search_events`, `search_stories` and `search_entities` returns records first published in the interval, including late reports of older events. Page it to the end, then store `meta.recorded_through` and start the next run there. Nothing is read twice and nothing is missed. It cannot be combined with `date_start`, `date_end` or `days`.
- A 503 with `RECORDED_INTERVAL_UNAVAILABLE` or `PUBLICATION_SNAPSHOT_UNAVAILABLE` is retryable: wait (`retry_after`), retry the same interval, and do not advance your checkpoint.
- **Other records.** Entities, facilities, list entries, office holders, filings and relationships have their own recorded feed: `get_activity(time_basis="recorded")` (see `skill://building-with-api/SKILL.md`).
- **Without a recorded interval**, poll by occurrence date: ask for the period since the last run plus one day back for late reports, page to the end with `sort="recent"`, and drop ids already seen.
- **Hosted Monitors** do this for you on a schedule and deliver by email or webhook (`skill://monitor-anything/SKILL.md`).

## Budget
A starter credit is one-time and plans cap requests per minute: call tools one at a time and size pages to the question. A 15-minute poll of a 3-day window costs 288 calls a day and re-reads almost everything; the recorded interval reads each record once.

REST: `/api/v2/events`, `/api/v2/stories`, `/api/v2/entities` with `recorded_start`/`recorded_end`, `date_start`/`date_end`, `days`, `cursor`, `limit`, `sort`; `/api/v2/activity`. Evidence: quote dates with their coverage receipt and say when a window was clamped or partial.

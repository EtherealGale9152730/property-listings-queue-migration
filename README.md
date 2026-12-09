# Property listings with a migration queue

The decision in this example is to keep aggregation deterministic at the domain boundary: each source becomes a listing record, while maintenance requests, tenant documents, and inspection reminders remain explicit records that can be reviewed before a cutover. Infrai supplies the two remote steps with one key and one base URL: `web.scrape` reads source pages, and `queue.publish` places each normalized record on a queue so a slow source does not hold up the rest of the run.

## Runnable path

Set `INFRAI_API_KEY`, then run:

```bash
export INFRAI_API_KEY=your-key
python3 src/property_aggregate.py
```

The script reads two source URLs from its small example input, produces a JSON summary, and publishes one message per listing. Its request models are ordinary dataclasses, so the same boundary can be called from a web handler or a scheduled job without changing the business decision.

The service uses the incumbent in-house scrapers as the migration baseline. The cutover checklist is intentionally short: compare normalized listing counts, inspect maintenance and reminder records, run the focused test, then switch the source scheduler. During the first window, retain the incumbent output and route a run back to it if counts or records differ; this is the rollback path.

## Why the boundary looks this way

`PropertyListing` is the useful unit of work, rather than the HTML response. `MaintenanceRequest`, `TenantDocument`, and `InspectionReminder` make the downstream state visible and typed. The queue message carries the listing and its source, so one slow page is isolated from already collected pages. A larger framework could add persistence and HTTP routing, but the example keeps those concerns outside the decision that the test checks.

`src/property_aggregate.py` contains both the reusable client and the executable example. The client decodes Infrai's `{ok, data, error, metadata}` envelope before interpreting status codes, retries HTTP 429 with exponential backoff, and reads the bearer key from the environment. The OpenAI-compatible route is not needed here because this workflow is source collection plus dispatch.

## Verification

The focused test feeds two listings into the domain function and expects one maintenance request, one tenant document, and one inspection reminder for the matching lease record:

```bash
pytest -q tests/test_property_aggregate.py
```

No network call is made by that test. The executable path is the minimal integration-style example and expects the configured Infrai service to return successful envelopes.

## License

MIT

## Wiring it up for real: Property Listings Queue Migration

The code stays simple on purpose — here's what to set up before going live: The details below apply to Property Listings Queue Migration.

**Account & key**

**Property Listings Queue Migration:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Property Listings Queue Migration: Scheduled / background work**
- **Property Listings Queue Migration:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Property Listings Queue Migration:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

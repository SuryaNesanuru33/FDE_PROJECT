# On-call guide

Proposed rolling 30-day SLOs are 99.9% successful readiness probes, queue p95 below one second and a successful sync in the previous 15 minutes for 99% of sampled minutes. Scrape every 15 seconds. Use an independent readiness probe for the first objective. Alert expressions live in alerts/triagedesk.yaml.

| Signal | Investigation and recovery | Verify |
| --- | --- | --- |
| DeskAbsent | Inspect docker compose ps and logs for db, api and metrics. If liveness works and readiness fails, check disk space and database authentication. Restore DB before restarting API. | Both probes return 200 and up is 1. |
| IngestStale | Inspect runs.cursor, failure and upstream_retries_total. Respect upstream throttling. Restore the mock or source and allow automatic retry after 30 seconds. Never clear an unfinished cursor. | Same run advances, finished fills in and the subsequent overlap changes no unchanged records. |
| ProviderFailure | Check Health fallback count. Run `docker compose exec api touch /tmp/desk-rules-only` for immediate rules mode. Set MODEL_ENABLED=0 for persistent disable on next deployment. | New suggestions show rules. Remove the marker with `docker compose exec api unlink /tmp/desk-rules-only` after a provider canary. Existing suggestions remain auditable. |
| DeskErrors | Use X-Trace-ID to locate the request in docker compose logs api. Inspect raw_events.reason counts without bodies. Fix schema issues and run `docker compose exec api python -m api.ingest replay` once. | Compare ticket counts and new reasons. Replay appends fresh raw events, so repeated full replay grows storage. |
| QueueSlow | Check queue latency histogram and active DB queries. Pause bulk replay and CSV imports. Verify DB storage and locks before scaling. | p95 stays below one second for five minutes. |

To rehearse recovery, on a fresh synthetic import watch /stats until the cursor reaches 4000. Kill and restart only the API container. The next request should use that cursor. A transaction interrupted before commit can repeat its current page. The session advisory lock prevents two pollers from committing the same page.

Before upgrades, back up the volume using pg_dump and test restoration in isolation. Roll back to the previous application commit after checking schema compatibility. Never remove the volume to repair a service outage.

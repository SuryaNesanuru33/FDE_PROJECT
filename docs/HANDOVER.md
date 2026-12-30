# Operations handover

At 3 am, check these three things first.

1. Open [Health](http://localhost:3000) and compare the last import time with the five-minute cadence. Check whether the latest run failed.
2. Compare [liveness](http://localhost:8000/healthz) with [database readiness](http://localhost:8000/readyz). Check [Prometheus targets](http://localhost:9090/targets) if dashboards are blank.
3. Check model fallbacks, quarantine volume and queue depth. Freeze the model for provider issues. Keep the original inbox staffed during ingestion outages.

Use the [runbook](RUNBOOK.md), [configuration reference](CONFIGURATION.md), [egress inventory](EGRESS.md), [threat model](THREAT-MODEL.md) and [example incident](POSTMORTEM-example.md). The local Prometheus instance evaluates alerts. Connect the customer's Alertmanager and page rotation before launch.

The integration owner should run a daily retention preview with `docker compose exec api python -m scripts.erasure --days 30`. Schedule with --apply only after approving the period. This removes older raw events and closed tickets, cascading to decisions and suggestions. Open tickets remain actionable. For an individual request replace --days 30 with --email user1@personal.test. Stop source redelivery first. Save the JSON report with the request and verify both remaining counts are zero. Repeat for aliases and audit free text separately. Source data, backup expiration and provider deletion require separate owner confirmation.

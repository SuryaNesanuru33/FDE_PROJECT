# TriageDesk

An internal support inbox for Northwind Logistics. Import unreliable email records, suggest a team and draft, then let an agent decide. Nothing sends email. The default demo runs offline after installation.

### Start locally

Clone this repository and open its root. Install Docker with Compose v2. Copy `.env.example` to `.env` and set **POSTGRES_PASSWORD** to a long random alphanumeric value. Run

```sh
docker compose up --build
```

Open [the queue](http://localhost:3000) once the web service starts. The first page arrives automatically. Allow several minutes for all 10,000 synthetic source records. Use **J/K** to navigate, **A** to accept or **C** to correct. Tab to Save or press Escape to cancel. Open Value for time estimates and Health for ingest status.

[Five-minute demo](docs/demo.mp4) · [Measured results](docs/RESULTS.md) · [Brief](docs/ENGAGEMENT.md) · [Handover](docs/HANDOVER.md) · [API](http://localhost:8000/docs) · [Alerts](http://localhost:9090/alerts)

```sh
docker compose exec api python -m eval.run_eval --gate
docker compose exec api python -m eval.run_eval --feedback
docker compose down
```

Feedback requires at least one correction. Shutdown retains PostgreSQL data. This is a loopback-only pilot with no authentication. Use synthetic messages only. Claude is optional and incurs provider charges. See [configuration](docs/CONFIGURATION.md) before enabling it.

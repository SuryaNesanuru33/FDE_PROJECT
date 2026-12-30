# Configuration

Use one stack and database per customer. Copy customers/northwind.yaml, change the display name, minutes per decision, confidence floor from 0 to 1 and team names. Preserve all five category keys. Set CUSTOMER to the new file stem using lowercase letters, digits and hyphens. Rebuild the API. The harbour-freight example routes Delivery to Dispatch and uses eight minutes and a 0.9 floor. Start a distinct Compose project with separate ports or stop the first project before switching. Never reuse a populated customer volume.

| Variable | Meaning |
| --- | --- |
| POSTGRES_PASSWORD | Required alphanumeric database password for first initialization. Changing the file alone cannot rotate an existing role. |
| CUSTOMER | Defaults to northwind |
| MODEL_ENABLED | 0 for deterministic rules, 1 for Claude on new suggestions |
| ANTHROPIC_API_KEY | Optional provider credential in the API only |
| CLAUDE_MODEL | Defaults to claude-sonnet-4-6. Update token cost assumptions if changing model. |
| DATABASE_URL | Compose supplies the connection string. Required for native API runs. |
| UPSTREAM | API override for mock base URL, default http://mock:8000 |
| API_INTERNAL | Next build proxy target, http://api:8000 in Docker or http://127.0.0.1:8000 locally |
| LIVE_CACHE_TEST | Set to 1 only for a paid cache check with pytest |

Run `sh scripts/preflight.sh` to validate Docker and Compose. For a native checkout use Python 3.13 with requirements.txt and Node 24 with npm ci in web. From the root run `python -m pytest` with an isolated test database. The model test sends two synthetic requests only when explicitly enabled. A paid evaluation uses `docker compose exec api python -m eval.run_eval --model`. This explicit benchmark bypasses the service switch and aborts on provider failure.

The API polls every five minutes. Run `docker compose exec api python -m api.ingest csv` for a complete CSV reconciliation after hours. It can restore missing source records. Schedule this command nightly through the customer scheduler if permitted. The CSV import and raw replay do not advance the REST watermark.

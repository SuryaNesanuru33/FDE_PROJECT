# Data flow and egress

| Origin | Destination | Data and purpose |
| --- | --- | --- |
| Browser | loopback 3000 | Queue, drafts and agent decisions |
| Next server | api port 8000 | Same application payload through /api |
| API | mock port 8000 | Watermark, cursor and sender domain for enrichment, optional CSV |
| API | db port 5432 | Raw records, validated tickets, decisions and timings |
| Prometheus | api port 8000 | Aggregate metrics every 15 seconds |
| API, only when enabled or explicitly benchmarking | api.anthropic.com HTTPS 443 | Static policy, subject, body and priority, including possible personal data in free text |

Docker builds require registry access, PyPI and npm. CI additionally contacts GitHub, scanner registries and vulnerability feeds. Disable public runtime egress by default. Authorize provider access separately after customer review. Internal Compose traffic is plaintext within the local network. No SMTP or ticket writeback integration exists.

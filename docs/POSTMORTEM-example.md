# Exercise report · stale import

This is a tabletop example. At 09:00 the customer began returning 503s. A failed page exhausted its retry budget. At 09:17 the freshness alert fired while both API probes remained healthy. Agents continued reviewing existing mail but saw no new arrivals.

At 09:20 the integration lead compared the frozen cursor with the rising 503 counter and confirmed the upstream outage. Support monitored the source inbox until recovery. At 09:26 the next retry resumed the saved page. Reconciliation checked unique IDs and the last ten minutes of source updates.

The primary gap was that service availability looked healthy during a data outage. The integration owner will add a customer-visible freshness banner before pilot launch. Support will rehearse switching to the original inbox and record the number of delayed messages.

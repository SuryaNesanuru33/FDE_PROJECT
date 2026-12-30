# Pilot results · local synthetic run

The deterministic rules routed 64 of 80 cases correctly. Every miss went to manual review. Keep human sign-off for every ticket until a representative pilot measures urgent misses and false confidence.

| Metric | Rules | Claude |
| --- | ---: | ---: |
| Category and urgency both correct | 80% | Unmeasured |
| Flagged for human review | 20% | Unmeasured |
| Median / p95 computation | 0.0174 / 0.0216 ms | Unmeasured |
| Provider USD per 1,000 | $0 | Unmeasured |

The committed evaluation covers four categories with ten normal and ten high-urgency examples each. Labels derive from the synthetic generator. Eighty cases contain only twenty subject templates. This measures regression on familiar patterns and says little about real inbox generalization. The four missed phrasings include “Paid twice” and “Contents in pieces”. Confidence scores are heuristics. Timing excludes HTTP, database work and reading.

No provider key was present. A live comparison must use the same frozen cases with --model. Report the accuracy difference from 80% and record model version and cache usage. Cost estimates use assumed USD per million tokens of 3 input, 15 output, 3.75 cache write and 0.30 cache read. Recheck rates before budgeting. CI gates the offline score at a drop of two percentage points or more and separately detects prompt changes by hash. It cannot score a changed prompt against Claude offline.

## Integration evidence

A local PostgreSQL 17 import resumed from cursor 7400 after process interruption. The same run finished with 10,410 raw events, 392 validation failures and 9,618 unique tickets. The next overlapping run processed 11 events and changed zero tickets. Counts of raw events can vary with retries and duplicate generation.

In the recorded browser exercise 16 routes were accepted and four corrected. Review timers totalled 265 seconds across 20 decisions, including narration pauses and automated actions. The dashboard therefore shows about 215.6 minutes saved against the reported 220-minute baseline. The correction-only rerun scored 0 of 4, as expected for deliberately selected mistakes.

For planning, if a real agent takes three minutes instead of eleven, that saves 133.3 staff-hours per 1,000 eligible messages. Multiply by the customer's loaded hourly rate and subtract hosting, provider and review overhead. The exercise establishes neither realized labour savings nor total deployment cost.

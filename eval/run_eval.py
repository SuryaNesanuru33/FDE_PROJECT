import hashlib
import json
import math
import sys
import time
from pathlib import Path

from api.triage import PROMPT, ModelTriager, suggest


def measure(cases, model):
    elapsed = []
    correct = review = cost = 0
    for case in cases:
        start = time.perf_counter()
        s = suggest(case["ticket"], model)
        if s["source"] == "fallback":
            raise RuntimeError(
                "Provider failed. Refusing to report rules as model results."
            )
        elapsed.append((time.perf_counter() - start) * 1000)
        correct += all(case[k] == s[k] for k in ("category", "urgency"))
        review += s["escalate"]
        cost += s["usd"]
    elapsed.sort()
    n = len(cases)
    return dict(
        n=n,
        accuracy=correct / n,
        escalation=review / n,
        p50_ms=elapsed[math.ceil(0.5 * n) - 1],
        p95_ms=elapsed[math.ceil(0.95 * n) - 1],
        usd_per_1000=cost * 1000 / n,
        prompt_sha256=hashlib.sha256(PROMPT.encode()).hexdigest(),
    )


if __name__ == "__main__":
    cases = json.loads(Path("eval/cases.v1.json").read_text())
    if "--feedback" in sys.argv:
        from api.ingest import db

        with db() as c:
            cases = [
                dict(ticket=x["sample"], **x["label"])
                for x in c.execute("select * from corrections where not accepted")
            ]
    if not cases:
        sys.exit("No cases available. Save a correction before evaluating feedback.")
    report = measure(cases, ModelTriager() if "--model" in sys.argv else None)
    print(json.dumps(report, indent=2))
    if "--gate" in sys.argv:
        ref = json.loads(Path("eval/baseline.json").read_text())
        if report["n"] < 80 or report["accuracy"] <= ref["accuracy"] - 0.02:
            sys.exit("Accuracy regression or insufficient coverage")
        if ref["prompt_sha256"] != report["prompt_sha256"]:
            sys.exit(
                "Prompt changed. Review live model evaluation before rebaselining."
            )

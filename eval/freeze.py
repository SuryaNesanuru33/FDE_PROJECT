import json
import runpy
from pathlib import Path

mock = runpy.run_path("mock-northwind/app.py")
cases = []
for i, t in enumerate(mock["rows"][:80]):
    cases.append(
        dict(
            ticket=t,
            category=list(mock["topics"])[i % 4],
            urgency="High" if "Urgent," in t["bodyText"] else "Normal",
        )
    )
Path("eval/cases.v1.json").write_text(json.dumps(cases, indent=2) + "\n")

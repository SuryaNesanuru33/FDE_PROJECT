import asyncio
import csv
import io
import random
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, HTTPException, Query, Response

app = FastAPI()
rng = random.Random(20260829)
formats = ["%Y-%m-%dT%H:%M:%S+00:00", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"]
topics = {
    "Delivery": [
        "Late delivery",
        "Tracking stopped",
        "Missing shipment",
        "Delay at depot",
        "Where is my pallet?",
    ],
    "Billing": [
        "Invoice discrepancy",
        "Refund requested",
        "Duplicate charge",
        "Billing address",
        "Paid twice",
    ],
    "Damage": [
        "Broken crate",
        "Damaged cartons",
        "Crushed pallet",
        "Wet parcel",
        "Contents in pieces",
    ],
    "Access": [
        "Login failure",
        "Password reset",
        "Locked out",
        "Account access",
        "Portal won't open",
    ],
}
names = ["Mira Chen", "James Patel", "Ana Ortiz", "Sam Reed", "Nora Lee", "Dev Rao"]
cities = ["Seattle", "Austin", "Portland", "Denver", "Boston"]


def ticket(i):
    category = list(topics)[i % 4]
    subject = topics[category][i // 4 % 5]
    urgent = i // 20 % 2
    domain = "personal.test" if i % 100 < 18 else "atlas.test"
    date = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i)
    return dict(
        ticketId=f"NW-{10001 + i}",
        createdOn=date.isoformat(),
        fromAddr=f"user{i % 100}@{domain}",
        sender=names[i % 6],
        subj=subject,
        bodyText=f"Hi team,\n\n{subject} for order #{73001 + i} at our {cities[i // 3 % 5]} facility. "
        + ("Urgent, our dispatch is blocked. " if urgent else "")
        + "Could you check and let me know the next steps?\n\nThanks,\n"
        + names[i % 6],
        prio="P1" if i % 80 == 20 else "normal",
        acct=domain,
    )


rows = [ticket(i) for i in range(10000)]


@app.get("/tickets")
async def tickets(
    updated_since: datetime,
    cursor: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=500),
):
    roll = rng.random()
    if roll < 0.08:
        raise HTTPException(429, headers={"Retry-After": "2"})
    if roll < 0.10:
        raise HTTPException(503)
    await asyncio.sleep(rng.choice([0.05, 0.08, 0.12, 0.9, 3.4]))
    pool = [r for r in rows if datetime.fromisoformat(r["createdOn"]) >= updated_since]
    items = []
    for original in pool[cursor : cursor + limit]:
        row = original.copy()
        row["createdOn"] = datetime.fromisoformat(row["createdOn"]).strftime(
            rng.choice(formats)
        )
        # Stable defects across replay, including overlapping windows
        defects = random.Random(row["ticketId"])
        if defects.random() < 0.03:
            row["createdOn"] = "last tuesday"
        if defects.random() < 0.01:
            row.pop("ticketId")
        items.append(row)
        if rng.random() < 0.04:
            items.append(row)
    return dict(
        items=items,
        next_cursor=str(cursor + limit) if cursor + limit < len(pool) else None,
    )


@app.get("/accounts/{domain}")
def account(domain: str):
    if rng.random() < 0.05:
        raise HTTPException(429, headers={"Retry-After": "1"})
    if domain.lower() != "atlas.test":
        raise HTTPException(404)
    return {"name": "Atlas Manufacturing"}


@app.get("/tickets.csv")
def export():
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
    return Response(stream.getvalue(), media_type="text/csv")

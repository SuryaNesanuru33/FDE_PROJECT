import argparse
import json

from api.ingest import db


def purge(email=None, days=None, apply=False):
    with db() as c:
        c.execute("set transaction isolation level repeatable read")
        report = {"apply": apply, "tables": {}}
        for table, stamp in (("tickets", "updated"), ("raw_events", "received")):
            clause = (
                "lower(payload->>'fromAddr')=lower(%s)"
                if email
                else stamp + " < now() - %s * interval '1 day'"
            )
            if days and table == "tickets":
                clause = "closed < now() - %s * interval '1 day'"
            params = (email or days,)
            query = f"select count(*) as n from {table} where {clause}"
            before = c.execute(query, params).fetchone()["n"]
            if apply:
                c.execute(f"delete from {table} where {clause}", params)
            remaining = c.execute(query, params).fetchone()["n"]
            report["tables"][table] = dict(matched=before, remaining=remaining)
            if apply and remaining:
                raise RuntimeError("Verification failed")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--email")
    mode.add_argument("--days", type=int)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.email and (not args.days or args.days < 1):
        parser.error("Provide a nonempty address or positive retention period")
    print(json.dumps(purge(**vars(args))))

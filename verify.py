"""Cross-check generated data and idempotent database storage."""
import json
import sqlite3
import subprocess
import sys

import pandas as pd

from process_contributors import norm_name

failed = False


def check(ok, label):
    global failed
    failed |= not ok
    print("PASS" if ok else "FAIL", label)


def read(path):
    with open(path, encoding="utf-8") as source:
        return json.load(source)


def database_count():
    with sqlite3.connect("data/contributors.db") as con:
        return con.execute("SELECT COUNT(*) FROM contributors").fetchone()[0]


for source in ("commits", "releases", "mailing_list", "translations", "interviews"):
    try:
        records = read(f"data/raw/{source}.json")
        check(bool(records), f"{source}.json has data")
    except (OSError, ValueError):
        check(False, f"{source}.json exists and is valid JSON")

try:
    contributors = read("data/processed/contributors.json")
    emails = [person["email"] for person in contributors if person["email"]]
    check(len(emails) == len(set(emails)), "no duplicate emails")

    candidates = pd.read_csv("reports/candidates.csv", keep_default_na=False)
    manual_review = pd.read_csv("reports/manual_review.csv", keep_default_na=False)
    interviewed = {
        norm_name(record.get("name")) for record in read("data/raw/interviews.json")
    } - {""}
    check(bool(len(candidates)), "candidate list is not empty")
    check(
        not any(norm_name(str(name)) in interviewed for name in candidates["name"]),
        "no interviewed person recommended",
    )
    check(
        list(candidates["last_activity"])
        == sorted(candidates["last_activity"], reverse=True),
        "candidates sorted by recency",
    )
    check(
        not set(candidates["name"]) & set(manual_review["name"]),
        "candidates exclude uncertain people",
    )

    before = database_count()
    subprocess.run(
        [sys.executable, "main.py", "--skip-fetch"],
        check=True,
        capture_output=True,
        text=True,
    )
    check(database_count() == before, f"second run adds no database rows ({before})")
except (OSError, ValueError, KeyError, sqlite3.Error, subprocess.CalledProcessError) as error:
    check(False, f"generated output is valid: {error}")

sys.exit(1 if failed else 0)

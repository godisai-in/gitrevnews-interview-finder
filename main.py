"""Run fetch, merge, interview filtering, ranking, and report generation."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from database import save
from identify_candidates import identify
from process_contributors import RAW, process
from rank_candidates import group, rank

FETCHERS = [
    "fetch_commits.py",
    "fetch_releases.py",
    "fetch_mailing_list.py",
    "fetch_translations.py",
    "fetch_interviews.py",
]
SOURCES = ["commits", "releases", "mailing_list", "translations", "interviews"]


def fetch():
    archive = "lore_git" if Path("lore_git").exists() else "lore_small"
    for folder, command in (("git_repo", ["pull", "--ff-only"]), (archive, ["fetch"])):
        if Path(folder).exists():
            args = ["git"]
            if folder != "git_repo":
                args.extend(["-c", "safe.bareRepository=all"])
            args.extend(["-C", folder, *command])
            if subprocess.run(args).returncode:
                print(f"WARNING: could not update {folder}, using old copy")
    for script in FETCHERS:
        if not Path(script).exists():
            print(f"WARNING: {script} not found, skipped")
        elif subprocess.run([sys.executable, script]).returncode:
            print(f"WARNING: {script} failed, using old data if present")


def source_counts():
    for source in SOURCES:
        path = RAW / f"{source}.json"
        if not path.exists():
            print(f"WARNING: {path} is missing")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            rows = data.get("commits", data.get("messages", data)) if isinstance(data, dict) else data
            if not isinstance(rows, list):
                raise ValueError("JSON root does not contain a list")
            print(f"Source records: {source}={len(rows)}")
        except (OSError, ValueError) as error:
            print(f"WARNING: could not count {path}: {error}")


def write_csv(rows, path):
    columns = ["name", "email", "types", "last_activity", "interviewed", "needs_review"]
    frame = pd.DataFrame(rows, columns=columns)
    frame["types"] = frame["types"].str.join(", ")
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def main():
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--top", type=int, default=20)
    args = parser.parse_args()

    if not args.skip_fetch:
        fetch()
    source_counts()
    people = identify(process())
    ranked = rank(people)
    total = save(people)

    reports = Path("reports")
    reports.mkdir(exist_ok=True)
    write_csv(ranked, reports / "candidates.csv")
    write_csv([person for person in people if person["needs_review"]], reports / "manual_review.csv")
    for kind, rows in group(ranked).items():
        write_csv(rows, reports / f"candidates_{kind}.csv")

    print(f"\n{'Contributor':30} {'Last active':12} {'Interviewed':11} Types")
    for person in ranked[:args.top]:
        print(
            f"{person['name'][:30]:30} {person['last_activity']:12} "
            f"{'No':11} {', '.join(person['types'])}"
        )
    for kind, rows in group(ranked).items():
        print(f"\nTop {kind}: " + ", ".join(person["name"] for person in rows[:5]))
    print(
        f"\n{len(ranked)} candidates | "
        f"{sum(person['interviewed'] for person in people)} interviewed "
        f"| {total} rows in database"
    )


if __name__ == "__main__":
    main()
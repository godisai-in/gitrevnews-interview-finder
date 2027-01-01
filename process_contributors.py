"""Merge raw source records into one record per person."""
import json
import re
import subprocess
import unicodedata
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr, parsedate_to_datetime
from pathlib import Path

RAW = Path("data/raw")
OUT = Path("data/processed/contributors.json")
REPO = Path("git_repo")
TRAILERS = {
    "reviewed-by": "review",
    "acked-by": "review",
    "tested-by": "test",
    "suggested-by": "idea",
    "signed-off-by": "code",
}


def load(name):
    path = RAW / name
    if not path.exists():
        print(f"WARNING: {path} is missing, source skipped")
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def norm_name(name):
    text = unicodedata.normalize("NFKD", name or "")
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def norm_email(email):
    email = (email or "").strip().strip("<>").lower()
    if "@" not in email or email.endswith("@vger.kernel.org"):
        return ""
    return email


def norm_date(value):
    """Convert ISO or email dates to YYYY-MM-DD; invalid/future values are omitted."""
    if not value:
        return ""
    try:
        date = datetime.fromisoformat(str(value))
    except ValueError:
        try:
            date = parsedate_to_datetime(str(value))
        except (ValueError, TypeError):
            return ""
    if not date.tzinfo:
        date = date.replace(tzinfo=timezone.utc)
    if date > datetime.now(timezone.utc) + timedelta(days=1):
        return ""
    return date.astimezone(timezone.utc).date().isoformat()


def record(name, email, kind, date=""):
    return (name or "").strip(), norm_email(email), kind, norm_date(date)


def from_commits():
    data = load("commits.json")
    commits = data.get("commits", []) if isinstance(data, dict) else data
    for commit in commits:
        yield record(
            commit.get("author_name", commit.get("name")),
            commit.get("author_email", commit.get("email")),
            "code",
            commit.get("commit_date", commit.get("date")),
        )


def from_releases():
    for release in load("releases.json"):
        yield record(release.get("name"), release.get("email"), "code", release.get("date"))


def from_mail():
    data = load("mailing_list.json")
    messages = data.get("messages", []) if isinstance(data, dict) else data
    for message in messages:
        date = message.get("date")
        if "indicators" in message:
            if str(message.get("thread_id")) != str(message.get("message_id")):
                yield record(
                    message.get("sender_name"), message.get("sender_email"), "discussion", date
                )
            for trailer in message["indicators"]:
                kind = TRAILERS.get(str(trailer.get("type", "")).lower())
                if kind:
                    yield record(trailer.get("name"), trailer.get("email"), kind, date)
        elif "sender" in message:
            if str(message.get("subject", "")).lower().startswith("re:"):
                yield record(*parseaddr(message["sender"]), "discussion", date)
            for key, value in message.get("tags", []):
                kind = TRAILERS.get(key.lower())
                if kind:
                    yield record(*parseaddr(value), kind, date)
        else:
            for kind in message.get("type", []):
                yield record(message.get("name"), message.get("email"), kind, date)


def from_git_paths(path, kind):
    """Read contributor names, emails, and dates for commits touching a folder."""
    if not REPO.exists():
        print(f"WARNING: {REPO} is missing, {kind} history skipped")
        return
    result = subprocess.run(
        [
            "git", "-C", str(REPO), "log", "--no-merges",
            "--format=%an%x09%ae%x09%cI", "--", path,
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    for line in result.stdout.splitlines():
        if line.count("\t") == 2:
            name, email, date = line.split("\t")
            yield record(name, email, kind, date)


def from_translations():
    for translation in load("translations.json"):
        yield record(
            translation.get("name"),
            translation.get("email"),
            "translation",
            translation.get("date"),
        )


def merge(records):
    people, by_name, nameless_email = {}, {}, []

    def add(key, name, email, kind, date):
        person = people.setdefault(
            key,
            {
                "identity": key,
                "name": name,
                "email": email,
                "types": set(),
                "last_activity": "",
                "needs_review": False,
            },
        )
        person["types"].add(kind)
        person["name"] = person["name"] or name
        person["last_activity"] = max(person["last_activity"], date)

    for name, email, kind, date in records:
        if email:
            add(email, name, email, kind, date)
            by_name.setdefault(norm_name(name), set()).add(email)
        elif norm_name(name):
            nameless_email.append((name, kind, date))

    for name, kind, date in nameless_email:
        matches = by_name.get(norm_name(name), set())
        if len(matches) == 1:
            key = next(iter(matches))
            add(key, name, key, kind, date)
        else:
            key = "name:" + norm_name(name)
            add(key, name, "", kind, date)
            people[key]["needs_review"] = True

    return [
        {**person, "types": sorted(person["types"])}
        for person in sorted(people.values(), key=lambda item: item["identity"])
    ]


def process():
    records = []
    for source in (
        from_commits(),
        from_releases(),
        from_mail(),
        from_translations(),
        from_git_paths("po/", "translation"),
        from_git_paths("Documentation/", "documentation"),
    ):
        records.extend(source)
    contributors = merge(records)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(contributors, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return contributors


if __name__ == "__main__":
    print(len(process()), "contributors")

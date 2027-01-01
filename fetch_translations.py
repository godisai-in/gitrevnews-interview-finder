import json
from pathlib import Path

from git import Repo

OUTPUT = Path("data/raw/translations.json")


def fetch_translations():
    repo = Repo("git_repo")
    contributors = {}
    for commit in repo.iter_commits(paths="po/"):
        name = (commit.author.name or "").strip()
        email = (commit.author.email or "").strip().lower()
        if email and email not in contributors:
            contributors[email] = {
                "name": name,
                "email": email,
                "date": commit.committed_datetime.isoformat(),
            }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(list(contributors.values()), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"{len(contributors)} translation contributors -> {OUTPUT}")
    return list(contributors.values())


if __name__ == "__main__":
    fetch_translations()
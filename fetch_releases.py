"""Fetch release-note contributors from the local Git repository history."""
import json
import subprocess
from pathlib import Path

REPO = Path("git_repo")
OUTPUT = Path("data/raw/releases.json")


def fetch_releases():
    if not REPO.exists():
        raise FileNotFoundError(f"{REPO} is missing; fetch the Git repository first")

    result = subprocess.run(
        [
            "git", "-C", str(REPO), "log", "--no-merges",
            "--format=%an%x09%ae%x09%cI", "--", "Documentation/RelNotes",
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    releases = []
    for line in result.stdout.splitlines():
        fields = line.split("\t")
        if len(fields) == 3:
            name, email, date = fields
            releases.append({"name": name, "email": email, "date": date})

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(releases, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(releases)} release-note contributions -> {OUTPUT}")
    return releases


if __name__ == "__main__":
    fetch_releases()

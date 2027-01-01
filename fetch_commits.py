import json
from pathlib import Path
from git import Repo
REPO_URL = "https://github.com/git/git"
REPO_DIR = Path("git_repo")
OUTPUT = Path("data/raw/commits.json")

if not REPO_DIR.exists():
    print("Cloning...")
    Repo.clone_from(REPO_URL, REPO_DIR, multi_options=["--filter=blob:none"])
repo = Repo(REPO_DIR)
commits = []
contributors = {}
for c in repo.iter_commits():
    email = (c.author.email or "").strip().lower()
    commits.append({"author_name": c.author.name,"author_email": email,"commit_date": c.committed_datetime.isoformat(),"commit_message": c.message.strip(),})
    if email and email not in contributors:
        contributors[email] = {"name": c.author.name, "email": email, "tags": ["code"]}

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
with OUTPUT.open("w", encoding="utf-8") as f:
    json.dump({"commits": commits, "contributors": list(contributors.values())},f, indent=2, ensure_ascii=False)

print(f"{len(commits)} commits, {len(contributors)} contributors -> {OUTPUT}")
import json
import re
import subprocess
from email import message_from_bytes, policy
from pathlib import Path

URL = "https://lore.kernel.org/git/1"
REPO_DIR = Path("lore_git")
LEGACY_REPO_DIR = Path("lore_small")
OUTPUT = Path("data/raw/mailing_list.json")


def archive_messages(repo_dir):
    git_dir = f"--git-dir={repo_dir}"
    commits = subprocess.run(
        ["git", git_dir, "log", "--format=%H"],
        capture_output=True,
        check=True,
    ).stdout.splitlines()
    if not commits:
        return []

    requests = b"".join(commit + b":m\n" for commit in commits)
    batch = subprocess.run(
        ["git", git_dir, "cat-file", "--batch"],
        input=requests,
        capture_output=True,
        check=True,
    ).stdout
    messages = []
    offset = 0
    for _ in commits:
        header_end = batch.find(b"\n", offset)
        if header_end < 0:
            raise ValueError("Incomplete response from git cat-file --batch")
        header = batch[offset:header_end].split()
        offset = header_end + 1
        if header[-1] == b"missing":
            continue
        size = int(header[-1])
        messages.append(batch[offset:offset + size])
        offset += size + 1
    return messages


def fetch_mailing_list():
    repo_dir = REPO_DIR if REPO_DIR.exists() else LEGACY_REPO_DIR
    if not repo_dir.exists():
        subprocess.run(
            ["git", "clone", "--bare", "--depth=500", URL, str(REPO_DIR)],
            check=True,
        )
        repo_dir = REPO_DIR

    results = []
    for raw in archive_messages(repo_dir):
        msg = message_from_bytes(raw, policy=policy.default)
        body = raw.decode("utf-8", "replace")
        tags = re.findall(
            r"^(Reviewed-by|Acked-by|Tested-by|Suggested-by|Signed-off-by):[ \t]*([^\r\n]+)",
            body,
            re.M | re.I,
        )
        results.append({
            "sender": str(msg["From"] or ""),
            "date": str(msg["Date"] or ""),
            "subject": str(msg["Subject"] or ""),
            "tags": tags,
        })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(results)} mailing-list messages -> {OUTPUT}")
    return results


if __name__ == "__main__":
    fetch_mailing_list()

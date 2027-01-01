"""Separate interviewed, uncertain, and eligible contributors."""
from process_contributors import load, norm_name


def identify(contributors):
    interview_rows = load("interviews.json")
    interviewed = {norm_name(row.get("name")) for row in interview_rows} - {""}
    if not interviewed:
        raise SystemExit(
            "No interview history found. Run the interview fetcher first; "
            "otherwise interviewed people could be recommended."
        )

    word_sets = [set(name.split()) for name in interviewed]
    for person in contributors:
        name = norm_name(person["name"])
        words = set(name.split())
        person["interviewed"] = name in interviewed
        if not person["interviewed"] and any(
            words and (words <= interview_words or interview_words <= words)
            for interview_words in word_sets
        ):
            person["needs_review"] = True
    return contributors

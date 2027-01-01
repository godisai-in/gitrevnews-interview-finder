"""Rank newest activity first; contribution diversity breaks ties."""
GROUPS = ["code", "review", "translation", "documentation"]


def rank(people):
    eligible = [
        person
        for person in people
        if not person["interviewed"]
        and not person["needs_review"]
        and "bot]" not in person["name"].lower()
    ]
    eligible.sort(key=lambda person: person["name"].lower())
    eligible.sort(
        key=lambda person: (person["last_activity"], len(person["types"])),
        reverse=True,
    )
    return eligible


def group(ranked):
    return {
        kind: [person for person in ranked if kind in person["types"]]
        for kind in GROUPS
    }
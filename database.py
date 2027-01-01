"""SQLite storage that is safe to run repeatedly."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS contributors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    identity TEXT UNIQUE NOT NULL,
    name TEXT,
    email TEXT UNIQUE,
    contribution_types TEXT,
    last_activity TEXT,
    interviewed INTEGER DEFAULT 0,
    score INTEGER DEFAULT 0
)"""

UPSERT = """
INSERT INTO contributors
    (identity, name, email, contribution_types, last_activity, interviewed, score)
VALUES (?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(identity) DO UPDATE SET
    name = excluded.name,
    contribution_types = excluded.contribution_types,
    last_activity = excluded.last_activity,
    interviewed = excluded.interviewed,
    score = excluded.score
"""


def save(people, path="data/contributors.db"):
    con = sqlite3.connect(path)
    with con:
        con.execute(SCHEMA)
        old = {
            row[0]: row[1:]
            for row in con.execute(
                "SELECT identity, contribution_types, last_activity, interviewed "
                "FROM contributors"
            )
        }
        for person in people:
            types, last, seen = old.get(person["identity"], ("", "", 0))
            merged = sorted(set(person["types"]) | set(filter(None, (types or "").split(","))))
            con.execute(
                UPSERT,
                (
                    person["identity"],
                    person["name"],
                    person["email"] or None,
                    ",".join(merged),
                    max(person["last_activity"], last or ""),
                    int(person["interviewed"] or seen),
                    len(merged),
                ),
            )
        current = {person["identity"] for person in people}
        con.executemany(
            "DELETE FROM contributors WHERE identity = ?",
            [(identity,) for identity in old if identity.startswith("name:") and identity not in current],
        )
    total = con.execute("SELECT COUNT(*) FROM contributors").fetchone()[0]
    con.close()
    return total
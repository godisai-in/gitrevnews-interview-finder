# Git Rev News Interview Finder Guide

This project collects Git contributor activity and lists contributors who may be
good candidates for a future Git Rev News interview. It excludes names already
found in the interview archive and sends uncertain name matches to a manual
review report.

## Run it on Windows

Open PowerShell in the project folder:

```powershell
cd C:\GODisai_intern
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python verify.py
```

The first full run needs an internet connection and can take a while because it
fetches Git history and reads the Git Rev News archive. Later, run
`python main.py` to refresh the sources and rebuild the reports. Use
`python main.py --skip-fetch` to rebuild from the snapshots already on disk.
Use `python main.py --top 10` to print a different number of candidates.

If PowerShell prevents environment activation, call the virtual environment's
Python directly:

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe verify.py
```

## Outputs

- `data/raw/` contains the source snapshots fetched by the scripts.
- `data/processed/contributors.json` contains merged contributor records.
- `data/contributors.db` is the SQLite database.
- `reports/candidates.csv` is the ranked list.
- `reports/manual_review.csv` contains uncertain identity matches that should
  not be recommended until a person checks them.
- `reports/candidates_code.csv`, `candidates_review.csv`,
  `candidates_translation.csv`, and `candidates_documentation.csv` group the
  candidates by contribution type.

The data, local repository clones, and reports are ignored by Git. They are
generated locally and can be rebuilt with `python main.py`.

## How the pipeline works

1. `fetch_commits.py` reads commit authors from the Git repository.
2. `fetch_releases.py` reads author names, emails, and dates from Git history
   under `Documentation/RelNotes`.
3. `fetch_mailing_list.py` reads messages and contribution trailers from the
   official Git mailing-list archive clone.
4. `fetch_translations.py` reads authors of commits that touch `po/`.
5. `fetch_interviews.py` reads the Git Rev News archive and extracts interview
   names.
6. `process_contributors.py` normalizes names, email addresses, and dates, then
   merges records using email as the primary identity. A name-only record is
   attached only if exactly one email identity has that name.
7. `identify_candidates.py` excludes interviewed names and flags uncertain
   name matches for `manual_review.csv`.
8. `rank_candidates.py` sorts by latest activity; contribution-type diversity
   only breaks ties. It does not award invented activity points.
9. `database.py` stores the merged records in SQLite so repeated runs do not
   add duplicate rows. `main.py` writes the reports, and `verify.py` checks
   outputs and repeat-run behavior.

If a fetch fails, read the warning and traceback printed by the command. Do not
replace missing source records with guessed names, emails, or dates. The
mailing-list fetcher uses the official Git archive clone rather than trying to
work around an HTTP access restriction.

## Libraries to learn

The project uses the packages in [`requirements.txt`](requirements.txt):

- **Requests** (`requests`): HTTP requests, timeouts, status codes, and
  downloading archive pages. Learn this first if you want to understand how
  website data is fetched.
- **Beautiful Soup** (`beautifulsoup4`): parsing HTML and finding links and
  headings in the interview archive.
- **GitPython**: opening Git repositories and reading commits, authors, and
  dates. Basic Git concepts such as commits, branches, and remotes are useful
  too.
- **pandas**: building and exporting the candidate and review CSV reports.

You will also encounter Python's standard library: `json` for source files,
`sqlite3` for the database, `email` and `datetime` for message identities and
dates, `subprocess` for Git commands, and `pathlib` for file paths. These do not
need separate package installation.

### Suggested learning order

1. Python functions, lists, dictionaries, modules, and exceptions.
2. Reading and writing JSON and CSV files.
3. Git basics, then GitPython and the repository history.
4. HTTP requests and HTML parsing with Requests and Beautiful Soup.
5. SQLite basics, then the project's `database.py`.
6. pandas basics for reading and writing CSV files.

Useful documentation:

- [Python tutorial](https://docs.python.org/3/tutorial/)
- [Requests documentation](https://requests.readthedocs.io/)
- [Beautiful Soup documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [GitPython documentation](https://gitpython.readthedocs.io/)
- [pandas getting started](https://pandas.pydata.org/docs/getting_started/)
- [Git book](https://git-scm.com/book/en/v2)

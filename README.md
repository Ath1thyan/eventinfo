# eventinfo

![tests](https://github.com/Ath1thyan/eventinfo/actions/workflows/tests.yml/badge.svg)

A command-line helper that answers crew questions about one event, from a
simple `event.json` file. It is the first piece of Huddro's crew assistant:
later it becomes an API, then a crew assistant that shows its sources.

The sample data is for **Huddro Docklands Day, a made-up example event**.

![eventinfo in the terminal](docs/terminal.png)

## Features

- Shows the event schedule as a clean table
- Answers questions by keywords, and shows which FAQ the answer came from
- Says "I don't know" instead of guessing
- Organisers can add new FAQs; they are saved in `event.json`
- Checks `event.json` before using it, and never crashes on a damaged file
- Keeps the Huddro crew shape (org, teams, roles, shifts, crew, assignments) safe in `event.json`
- Answers who is on shift from a private roster.csv, with the source row
- 85 automated tests, run on every push with GitHub Actions

## Run it

```bash
git clone git@github.com:Ath1thyan/eventinfo.git
cd eventinfo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 src/eventinfo.py
```

## Run the checks

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
pip-audit -r requirements.txt
gitleaks git -v --redact
```

## Project structure

| File | What it does |
| --- | --- |
| `src/eventinfo.py` | The menu you talk to |
| `src/event_core.py` | The logic: checking, matching, saving and loading |
| `event.json` | The example event: schedule, FAQs and a made-up crew |
| `tests/test_event_core.py` | Automated tests for `src/event_core.py` |
| `src/roster.py` | Reads and checks roster.csv, and answers roster questions |
| `roster.example.csv` | A made-up example roster |
| `tests/test_roster.py` | Automated tests for roster.py |


## Security

- No secrets in the repo. `.env` is in `.gitignore`, and the history is scanned with gitleaks.
- Dependencies are pinned, checked with pip-audit in CI, and watched by Dependabot.
- Everything in `event.json` is treated as untrusted: wrong shapes are skipped, and text is
  escaped before rich shows it.
- Never put real crew details (names, phones, emails) in `event.json` or anywhere else in a public repo.
- roster.csv is personal data: Git ignores it, and it is never committed or pasted into an AI chat.

## What I learned

- Python basics: variables, lists, loops, functions, dictionaries
- Files, JSON, and checking data you did not write
- Virtual environments, pip, rich and pip-audit
- Git, GitHub, branches, pull requests, tests, CI and secret scanning

## Next

- Rung 2: turn this into a web API with FastAPI
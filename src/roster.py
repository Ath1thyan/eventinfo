"""Read a crew roster.csv, check every row, and answer roster questions.

roster.csv is personal data. Git ignores it, and nothing here ever prints a phone number.
"""

import csv
import re
from pathlib import Path

from event_core import I_DONT_KNOW

COLUMNS = ["name", "phone", "team", "role", "start", "end", "place"]
REQUIRED = ["name", "phone", "team", "role", "start", "end"]
MAX_ROWS = 2000
MAX_TEXT = 100


def parse_time(text: str) -> int | None:
    """Turn '2pm', '2:30 pm' or '14:00' into minutes after midnight, or None."""
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", text.strip().lower())
    if match is None:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    suffix = match.group(3)
    if minute > 59:
        return None
    if suffix is None:
        if match.group(2) is None or hour > 23:
            return None
    else:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if suffix == "pm" else 0)
    return hour * 60 + minute


def format_time(minutes: int) -> str:
    hour, minute = divmod(minutes, 60)
    suffix = "am" if hour < 12 else "pm"
    hour = hour % 12 or 12
    return f"{hour}:{minute:02d} {suffix}"


def clean_phone(text: str) -> str | None:
    """Return an Australian mobile as '04xx xxx xxx', or None if it is not one."""
    digits = re.sub(r"[ \-()]", "", text.strip())
    if digits.startswith("+61"):
        digits = "0" + digits[3:]
    if re.fullmatch(r"04\d{8}", digits) is None:
        return None
    return f"{digits[:4]} {digits[4:7]} {digits[7:]}"


def check_row(record: dict, line_number: int) -> tuple[dict | None, str | None]:
    """Return (row, None) for a good row, or (None, problem) for a bad one."""
    values = {key: (record.get(key) or "").strip() for key in COLUMNS}
    for key in REQUIRED:
        if values[key] == "":
            return None, f"missing {key}"
    if any(len(value) > MAX_TEXT for value in values.values()):
        return None, f"a cell is longer than {MAX_TEXT} characters"
    phone = clean_phone(values["phone"])
    if phone is None:
        return None, "bad phone format (use 04xx xxx xxx or +61 4xx xxx xxx)"
    start = parse_time(values["start"])
    end = parse_time(values["end"])
    if start is None or end is None:
        return None, "cannot read the start or end time (try 8:00 am or 14:00)"
    if end <= start:
        return None, "the shift must end after it starts"
    row = {
        "line": line_number,
        "name": values["name"],
        "phone": phone,
        "team": values["team"],
        "role": values["role"],
        "start": start,
        "end": end,
        "place": values["place"],
    }
    return row, None


def load_roster(path: Path) -> tuple[list, list]:
    """Return (good rows, problems). Bad rows are skipped, never guessed."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            missing = [column for column in REQUIRED if column not in (reader.fieldnames or [])]
            if missing:
                return [], [f"{path.name} needs these columns: {', '.join(COLUMNS)}"]
            records = []
            for record in reader:
                records.append(record)
                if len(records) > MAX_ROWS:
                    return [], [f"{path.name} has more than {MAX_ROWS} rows, so it was not read"]
    except FileNotFoundError:
        return [], [f"No {path.name} yet. Copy roster.example.csv to {path.name} to try it."]
    except (OSError, UnicodeDecodeError, csv.Error):
        return [], [f"{path.name} could not be read. Save it as a UTF-8 CSV file."]
    rows = []
    problems = []
    seen = {}
    for index, record in enumerate(records):
        line_number = index + 2
        row, problem = check_row(record, line_number)
        if row is None:
            problems.append(f"Skipped row {line_number}: {problem}")
            continue
        key = (row["name"].lower(), row["start"])
        if key in seen:
            problems.append(
                f"Skipped row {line_number}: duplicate, that person already starts a shift "
                f"at {format_time(row['start'])} on row {seen[key]}"
            )
            continue
        seen[key] = line_number
        rows.append(row)
    return rows, problems


def describe(row: dict) -> str:
    place = f" at {row['place']}" if row["place"] else ""
    return (
        f"{row['name']}, {row['team']} team, {row['role']}, "
        f"{format_time(row['start'])} to {format_time(row['end'])}{place} "
        f"(From roster.csv row {row['line']})"
    )


def find_team(rows: list, question: str) -> str | None:
    for team in sorted({row["team"] for row in rows}):
        if re.search(rf"\b{re.escape(team.lower())}\b", question.lower()):
            return team
    return None


def answer_roster_question(rows: list, question: str) -> str:
    """Answer 'who is on shift at 2pm?' or 'who is on which shift?' from the rows."""
    if not rows:
        return "The roster is empty, so I cannot answer that."
    text = question.lower()
    team = find_team(rows, question)
    where = f" in the {team} team" if team else ""
    time_match = re.search(r"\b\d{1,2}(?::\d{2})?\s*(?:am|pm)\b|\b\d{1,2}:\d{2}\b", text)
    if time_match:
        minutes = parse_time(time_match.group(0))
        if minutes is None:
            return "I could not read that time. Try 2pm or 14:00."
        found = [
            row
            for row in rows
            if row["start"] <= minutes < row["end"] and (team is None or row["team"] == team)
        ]
        when = format_time(minutes)
        if not found:
            return f"Nobody is on shift at {when}{where}."
        heading = f"On shift at {when}{where}:"
    elif re.search(r"\bshifts?\b", text):
        found = [row for row in rows if team is None or row["team"] == team]
        heading = f"Shifts{where}:"
    else:
        return I_DONT_KNOW
    found.sort(key=lambda row: (row["team"], row["start"], row["name"], row["line"]))
    return "\n".join([heading] + [describe(row) for row in found])

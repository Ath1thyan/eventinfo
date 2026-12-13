"""Core logic for eventinfo.

This file has no input(). The menu in eventinfo.py talks to people,
and this file does the work, so we can test it with pytest.
"""

import json
import string
import sys
from pathlib import Path

MAX_QUESTION_LENGTH = 200
MAX_TEXT_LENGTH = 300
I_DONT_KNOW = "I don't know that yet. Please ask your team lead."
CREW_LISTS = {
    "teams": ["id", "name", "lead"],
    "roles": ["id", "name", "team"],
    "shifts": ["id", "role", "start", "end", "place"],
    "crew": ["id", "name", "status"],
    "assignments": ["id", "shift", "crew"],
}


def empty_event() -> dict:
    event = {"org": {"name": "My org"}, "event": {"name": "My event", "date": "", "venue": ""}}
    for key in CREW_LISTS:
        event[key] = []
    event["schedule"] = []
    event["faqs"] = []
    return event


def is_good_text(value, max_length: int) -> bool:
    return isinstance(value, str) and value.strip() != "" and len(value) <= max_length


def normalise(text: str) -> str:
    """Lower case, with punctuation turned into spaces and only single spaces."""
    cleaned = ""
    for char in text.lower():
        if char in string.punctuation:
            cleaned = cleaned + " "
        else:
            cleaned = cleaned + char
    return " ".join(cleaned.split())


def check_schedule_item(item) -> dict | None:
    if not isinstance(item, dict):
        return None
    clean = {}
    for key in ["time", "title", "place"]:
        if not is_good_text(item.get(key), MAX_TEXT_LENGTH):
            return None
        clean[key] = item[key].strip()
    return clean


def check_record(item, fields: list) -> dict | None:
    if not isinstance(item, dict):
        return None
    clean = {}
    for key in fields:
        if not is_good_text(item.get(key), MAX_TEXT_LENGTH):
            return None
        clean[key] = item[key].strip()
    return clean


def check_faq(item) -> dict | None:
    if not isinstance(item, dict):
        return None
    if not is_good_text(item.get("question"), MAX_QUESTION_LENGTH):
        return None
    if not is_good_text(item.get("answer"), MAX_TEXT_LENGTH):
        return None
    keywords = item.get("keywords")
    if not isinstance(keywords, list):
        return None
    clean_keywords = []
    for word in keywords:
        if is_good_text(word, MAX_QUESTION_LENGTH):
            clean_keywords.append(normalise(word))
    if len(clean_keywords) == 0:
        return None
    return {
        "question": item["question"].strip(),
        "answer": item["answer"].strip(),
        "keywords": clean_keywords,
    }


def get_list(data: dict, key: str) -> list:
    value = data.get(key, [])
    if isinstance(value, list):
        return value
    print(f"Warning: '{key}' in event.json should be a list. Ignoring it.")
    return []


def check_event(data) -> dict:
    """event.json comes from outside the program, so never trust it. Keep only good parts."""
    event = empty_event()
    if not isinstance(data, dict):
        print("Warning: event.json should hold one { } object. Using an empty event.")
        return event
    info = data.get("event")
    if isinstance(info, dict):
        for key in ["name", "date", "venue"]:
            if is_good_text(info.get(key), MAX_TEXT_LENGTH):
                event["event"][key] = info[key].strip()
    org = data.get("org")
    if isinstance(org, dict) and is_good_text(org.get("name"), MAX_TEXT_LENGTH):
        event["org"]["name"] = org["name"].strip()
    skipped = 0
    for item in get_list(data, "schedule"):
        clean = check_schedule_item(item)
        if clean is None:
            skipped = skipped + 1
        else:
            event["schedule"].append(clean)
    for item in get_list(data, "faqs"):
        clean = check_faq(item)
        if clean is None:
            skipped = skipped + 1
        else:
            event["faqs"].append(clean)
    for key, fields in CREW_LISTS.items():
        for item in get_list(data, key):
            clean = check_record(item, fields)
            if clean is None:
                skipped = skipped + 1
            else:
                event[key].append(clean)
    if skipped > 0:
        print(f"Warning: skipped {skipped} item(s) in event.json with the wrong shape.")
    return event


def load_event(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        print(f"No {path.name} yet. Starting with an empty event.")
        return empty_event()
    except json.JSONDecodeError as error:
        print(f"{path.name} is damaged near line {error.lineno}, column {error.colno}.")
        print("Nothing was changed. Fix the file, or undo with: git restore event.json")
        sys.exit(1)
    return check_event(data)


def save_event(event: dict, path: Path) -> None:
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8") as file:
        json.dump(event, file, indent=2, ensure_ascii=False)
        file.write("\n")
    temp.replace(path)


def score_faq(faq: dict, question: str) -> int:
    text = " " + normalise(question) + " "
    score = 0
    for keyword in faq["keywords"]:
        if " " + normalise(keyword) + " " in text:
            score = score + 1
    return score


def find_best_faq(faqs: list, question: str) -> dict | None:
    best_faq = None
    best_score = 0
    for faq in faqs:
        score = score_faq(faq, question)
        if score > best_score:
            best_faq = faq
            best_score = score
    return best_faq


def check_question(text: str) -> str:
    """Return the cleaned question, or raise ValueError with a friendly message."""
    text = text.strip()
    if text == "":
        raise ValueError("Please type a question.")
    if len(text) > MAX_QUESTION_LENGTH:
        raise ValueError(f"Please keep your question under {MAX_QUESTION_LENGTH} characters.")
    return text


def answer_question(faqs: list, question: str) -> str:
    faq = find_best_faq(faqs, question)
    if faq is None:
        return I_DONT_KNOW
    return f"{faq['answer']}\n(From the FAQ: {faq['question']})"


def make_faq(question: str, answer: str, keywords_text: str) -> dict:
    """Build a new FAQ, or raise ValueError with a friendly message."""
    keywords = []
    for word in keywords_text.split(","):
        word = normalise(word)
        if word != "" and word not in keywords:
            keywords.append(word)
    if len(keywords) == 0:
        raise ValueError("Please add at least one keyword, like: dog, dogs, pets")
    faq = check_faq({"question": question, "answer": answer, "keywords": keywords})
    if faq is None:
        raise ValueError("The question or answer is empty or too long.")
    return faq

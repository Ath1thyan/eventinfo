# eventinfo v0.4: clean tables with rich
import json
import string
import sys
from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.table import Table

DATA_FILE = Path(__file__).parent / "event.json"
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

console = Console()


def empty_event():
    event = {"org": {"name": "My org"}, "event": {"name": "My event", "date": "", "venue": ""}}
    for key in CREW_LISTS:
        event[key] = []
    event["schedule"] = []
    event["faqs"] = []
    return event


def is_good_text(value, max_length):
    return isinstance(value, str) and value.strip() != "" and len(value) <= max_length


def check_schedule_item(item):
    if not isinstance(item, dict):
        return None
    clean = {}
    for key in ["time", "title", "place"]:
        if not is_good_text(item.get(key), MAX_TEXT_LENGTH):
            return None
        clean[key] = item[key].strip()
    return clean


def check_record(item, fields):
    if not isinstance(item, dict):
        return None
    clean = {}
    for key in fields:
        if not is_good_text(item.get(key), MAX_TEXT_LENGTH):
            return None
        clean[key] = item[key].strip()
    return clean


def check_faq(item):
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


def get_list(data, key):
    value = data.get(key, [])
    if isinstance(value, list):
        return value
    print(f"Warning: '{key}' in event.json should be a list. Ignoring it.")
    return []


def check_event(data):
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


def load_event(path):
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


def save_event(event, path):
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8") as file:
        json.dump(event, file, indent=2, ensure_ascii=False)
        file.write("\n")
    temp.replace(path)


def normalise(text: str) -> str:
    """Lower case, with punctuation turned into spaces and only single spaces."""
    cleaned = ""
    for char in text.lower():
        if char in string.punctuation:
            cleaned = cleaned + " "
        else:
            cleaned = cleaned + char
    return " ".join(cleaned.split())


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


def show_schedule(event):
    info = event["event"]
    title = f"{info['name']}\n{info['date']} at {info['venue']}"
    table = Table(title=escape(title))
    table.add_column("Time")
    table.add_column("What")
    table.add_column("Where")
    for item in event["schedule"]:
        table.add_row(escape(item["time"]), escape(item["title"]), escape(item["place"]))
    console.print(table)


def list_faqs(faqs):
    if len(faqs) == 0:
        print("No FAQs yet. Choose 4 to add one.")
        return
    table = Table(title="Questions I can answer")
    table.add_column("#", justify="right")
    table.add_column("Question")
    table.add_column("Keywords")
    for i, faq in enumerate(faqs):
        table.add_row(str(i + 1), escape(faq["question"]), escape(", ".join(faq["keywords"])))
    console.print(table)


def ask_question(faqs):
    text = input("Your question: ").strip()
    if text == "":
        print("Please type a question.")
        return
    if len(text) > MAX_QUESTION_LENGTH:
        print(f"Please keep your question under {MAX_QUESTION_LENGTH} characters.")
        return
    faq = find_best_faq(faqs, text)
    if faq is None:
        print(I_DONT_KNOW)
        return
    print(faq["answer"])
    print(f"(From the FAQ: {faq['question']})")


def ask_text(prompt, max_length):
    while True:
        text = input(prompt).strip()
        if text == "":
            print("This cannot be empty.")
            continue
        if len(text) > max_length:
            print(f"Please keep it under {max_length} characters.")
            continue
        return text


def add_faq(event):
    question = ask_text("New question: ", MAX_QUESTION_LENGTH)
    answer = ask_text("Answer: ", MAX_TEXT_LENGTH)
    keywords_text = ask_text("Keywords, separated by commas: ", MAX_TEXT_LENGTH)
    keywords = []
    for word in keywords_text.split(","):
        word = normalise(word)
        if word != "" and word not in keywords:
            keywords.append(word)
    if len(keywords) == 0:
        print("Please add at least one keyword, like: dog, dogs, pets")
        return
    event["faqs"].append({"question": question, "answer": answer, "keywords": keywords})
    save_event(event, DATA_FILE)
    print(f"Added FAQ: {question}")
    print(f"Saved to {DATA_FILE.name}")


def show_menu():
    print()
    print("1) Show schedule")
    print("2) Ask a question")
    print("3) List FAQs")
    print("4) Add an FAQ")
    print("5) Quit")


def main():
    event = load_event(DATA_FILE)
    print(f"Loaded {len(event['faqs'])} FAQs for {event['event']['name']}")
    while True:
        show_menu()
        choice = input("Choose 1-5: ").strip()
        if choice == "1":
            show_schedule(event)
        elif choice == "2":
            ask_question(event["faqs"])
        elif choice == "3":
            list_faqs(event["faqs"])
        elif choice == "4":
            add_faq(event)
        elif choice == "5":
            print("Bye! Enjoy the event.")
            break
        else:
            print("Please type 1, 2, 3, 4 or 5.")


if __name__ == "__main__":
    main()
# eventinfo v0.5: the menu. The logic lives in event_core.py.
from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.table import Table

from event_core import (
    MAX_QUESTION_LENGTH,
    MAX_TEXT_LENGTH,
    answer_question,
    check_question,
    load_event,
    make_faq,
    save_event,
)

from roster import answer_roster_question, load_roster

DATA_FILE = Path(__file__).parent.parent / "event.json"
ROSTER_FILE = Path(__file__).parent.parent / "roster.csv"

console = Console()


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
    try:
        question = check_question(input("Your question: "))
    except ValueError as error:
        print(error)
        return
    print(answer_question(faqs, question))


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
    try:
        faq = make_faq(question, answer, keywords_text)
    except ValueError as error:
        print(error)
        return
    event["faqs"].append(faq)
    save_event(event, DATA_FILE)
    print(f"Added FAQ: {faq['question']}")
    print(f"Saved to {DATA_FILE.name}")


def ask_roster(roster):
    try:
        question = check_question(input("Roster question: "))
    except ValueError as error:
        print(error)
        return
    print(answer_roster_question(roster, question))


def show_menu():
    print()
    print("1) Show schedule")
    print("2) Ask a question")
    print("3) List FAQs")
    print("4) Add an FAQ")
    print("5) Ask about the crew roster")
    print("6) Quit")


def main():
    event = load_event(DATA_FILE)
    roster, roster_problems = load_roster(ROSTER_FILE)
    print(f"Loaded {len(event['faqs'])} FAQs for {event['event']['name']}")
    if roster:
        print(f"Roster: {len(roster)} rows loaded from {ROSTER_FILE.name}")
    for problem in roster_problems:
        print(f"  {problem}")
    while True:
        show_menu()
        choice = input("Choose 1-6: ").strip()
        if choice == "1":
            show_schedule(event)
        elif choice == "2":
            ask_question(event["faqs"])
        elif choice == "3":
            list_faqs(event["faqs"])
        elif choice == "4":
            add_faq(event)
        elif choice == "5":
            ask_roster(roster)
        elif choice == "6":
            print("Bye! Enjoy the event.")
            break
        else:
            print("Please type 1, 2, 3, 4, 5 or 6.")


if __name__ == "__main__":
    main()

# eventinfo v0.1: functions and a menu
# Example data for a made-up event, Huddro Docklands Day. It is not a real event.

MAX_QUESTION_LENGTH = 200
I_DONT_KNOW = "I don't know that yet. Please ask your team lead."


def make_schedule():
    return [
        "7:00 am  Crew check-in opens (Gate A)",
        "7:30 am  Team briefings (Crew Hub)",
        "9:00 am  Opening session (Main Stage)",
        "5:00 pm  Bump-out begins (starts at Gate C)",
        "6:00 pm  Event ends",
    ]


def show_schedule(schedule):
    print("--- Huddro Docklands Day (example event): schedule ---")
    for line in schedule:
        print(line)


def list_faqs(questions):
    print("--- Questions I can answer ---")
    for i in range(len(questions)):
        print(f"{i + 1}. {questions[i]}")


def clean_question(text: str) -> str:
    text = text.strip().lower()
    text = text.rstrip("?!. ")
    return text


def ask_question(questions, answers):
    text = input("Your question: ")
    if text.strip() == "":
        print("Please type a question.")
        return
    if len(text) > MAX_QUESTION_LENGTH:
        print(f"Please keep your question under {MAX_QUESTION_LENGTH} characters.")
        return
    question = clean_question(text)
    for i in range(len(questions)):
        if clean_question(questions[i]) == question:
            print(answers[i])
            return
    print(I_DONT_KNOW)


def show_menu():
    print()
    print("1) Show schedule")
    print("2) Ask a question")
    print("3) List FAQs")
    print("4) Quit")


def main():
    schedule = make_schedule()
    questions = [
        "Where is Gate C?",
        "Can I bring a water bottle?",
        "Where are the toilets?",
        "Do crew need a ticket?",
    ]
    answers = [
        "Gate C is the crew entry on the north side, next to the loading dock.",
        "Yes! Free water refill stations are at the Main Stage and the Crew Hub.",
        "Crew toilets, including an accessible toilet, are behind the Crew Hub.",
        "No. Show your Huddro crew pass at Gate C. Entry and crew meals are free.",
    ]
    print("Welcome to eventinfo!")
    while True:
        show_menu()
        choice = input("Choose 1-4: ").strip()
        if choice == "1":
            show_schedule(schedule)
        elif choice == "2":
            ask_question(questions, answers)
        elif choice == "3":
            list_faqs(questions)
        elif choice == "4":
            print("Bye! Enjoy the event.")
            break
        else:
            print("Please type 1, 2, 3 or 4.")


if __name__ == "__main__":
    main()
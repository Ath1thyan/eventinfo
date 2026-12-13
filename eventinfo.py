# eventinfo v0.2: schedule and FAQs as dictionaries, with keyword matching
# Example data for a made-up event, Huddro Docklands Day. It is not a real event.
import string

MAX_QUESTION_LENGTH = 200
MAX_TEXT_LENGTH = 300
I_DONT_KNOW = "I don't know that yet. Please ask your team lead."


def make_schedule():
    return [
        {"time": "7:00 am", "title": "Crew check-in opens", "place": "Gate A"},
        {"time": "7:30 am", "title": "Team briefings", "place": "Crew Hub"},
        {"time": "9:00 am", "title": "Opening session", "place": "Main Stage"},
        {
            "time": "5:00 pm",
            "title": "Bump-out begins",
            "place": "Gate C",
        },
        {"time": "6:00 pm", "title": "Event ends", "place": "All gates"},
    ]


def make_faqs():
    return [
        {
            "question": "Where is Gate C?",
            "answer": "Gate C is the crew entry on the north side, next to the loading dock. "
            "Bump-out starts there at 5:00 pm.",
            "keywords": ["gate c", "crew entry"],
        },
        {
            "question": "Can I bring a water bottle?",
            "answer": "Yes! Free water refill stations are at the Main Stage and the Crew Hub.",
            "keywords": ["water", "bottle", "drink", "drinks"],
        },
        {
            "question": "Where are the toilets?",
            "answer": "Crew toilets, including an accessible toilet, are behind the Crew Hub.",
            "keywords": ["toilet", "toilets", "bathroom", "restroom"],
        },
        {
            "question": "Do crew need a ticket?",
            "answer": "No. Show your Huddro crew pass at Gate C. Entry and crew meals are free.",
            "keywords": ["free", "cost", "price", "ticket", "tickets", "pay"],
        },
        {
            "question": "Is there parking?",
            "answer": "There is no crew parking. The nearest train station is a 10-minute walk, "
            "and there are bike racks at Gate A.",
            "keywords": ["parking", "car", "train", "bike", "transport"],
        },
        {
            "question": "What if it rains?",
            "answer": "Light rain: the event goes ahead and crew keep their posts. Storms: your team lead posts an update at 2 pm "
            "on the day.",
            "keywords": ["rain", "rains", "raining", "weather", "cancelled"],
        },
        {
            "question": "I lost something or someone. What do I do?",
            "answer": "Lost property is at the Info Desk next to Gate A. If a child is lost, or anyone needs help, "
            "tell your team lead right away. In an emergency, call 000.",
            "keywords": ["lost", "missing", "info desk", "first aid", "emergency"],
        },
    ]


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


def show_schedule(schedule):
    print("--- Huddro Docklands Day (example event): schedule ---")
    for item in schedule:
        print(f"{item['time']}  {item['title']} ({item['place']})")


def list_faqs(faqs):
    print("--- Questions I can answer ---")
    for i, faq in enumerate(faqs):
        print(f"{i + 1}. {faq['question']}")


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


def add_faq(faqs):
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
    faqs.append({"question": question, "answer": answer, "keywords": keywords})
    print(f"Added FAQ: {question}")


def show_menu():
    print()
    print("1) Show schedule")
    print("2) Ask a question")
    print("3) List FAQs")
    print("4) Add an FAQ")
    print("5) Quit")


def main():
    schedule = make_schedule()
    faqs = make_faqs()
    print("Welcome to eventinfo!")
    while True:
        show_menu()
        choice = input("Choose 1-5: ").strip()
        if choice == "1":
            show_schedule(schedule)
        elif choice == "2":
            ask_question(faqs)
        elif choice == "3":
            list_faqs(faqs)
        elif choice == "4":
            add_faq(faqs)
        elif choice == "5":
            print("Bye! Enjoy the event.")
            break
        else:
            print("Please type 1, 2, 3, 4 or 5.")


if __name__ == "__main__":
    main()
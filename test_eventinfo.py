from eventinfo import find_best_faq, normalise

SAMPLE_FAQS = [
    {
        "question": "Where is Gate C?",
        "answer": "North side.",
        "keywords": ["gate c", "crew entry"],
    },
    {
        "question": "Where are the toilets?",
        "answer": "Behind the Crew Hub.",
        "keywords": ["toilets"],
    },
]


def test_normalise_removes_case_and_punctuation():
    assert normalise("  Where's   GATE C?? ") == "where s gate c"


def test_find_best_faq_picks_the_right_faq():
    faq = find_best_faq(SAMPLE_FAQS, "where are the toilets?")
    assert faq["question"] == "Where are the toilets?"


def test_find_best_faq_returns_none_when_nothing_matches():
    assert find_best_faq(SAMPLE_FAQS, "Can I bring my dog?") is None
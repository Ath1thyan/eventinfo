import json
from pathlib import Path

import pytest

from event_core import (
    I_DONT_KNOW,
    answer_question,
    check_event,
    check_question,
    find_best_faq,
    load_event,
    make_faq,
    normalise,
    save_event,
)

EVENT_FILE = Path(__file__).parent.parent / "event.json"


def sample_faqs():
    return [
        {
            "question": "Where is Gate C?",
            "answer": "North side.",
            "keywords": ["gate c", "crew entry"],
        },
        {
            "question": "Where are the toilets?",
            "answer": "Behind the trucks.",
            "keywords": ["toilets"],
        },
    ]


def real_faqs():
    return load_event(EVENT_FILE)["faqs"]


def test_normalise_removes_case_and_punctuation():
    assert normalise("  Where's   GATE C?? ") == "where s gate c"


def test_find_best_faq_picks_the_right_one():
    faq = find_best_faq(sample_faqs(), "where are the toilets?")
    assert faq["question"] == "Where are the toilets?"


def test_find_best_faq_returns_none_when_nothing_matches():
    assert find_best_faq(sample_faqs(), "Can I bring my dog?") is None


def test_keyword_must_be_a_whole_word():
    # "gate c" must not match "gate cafe"
    assert find_best_faq(sample_faqs(), "is there a gate cafe") is None


@pytest.mark.parametrize(
    "question, expected",
    [
        ("Where is Gate C?", "Where is Gate C?"),
        ("where's gate c", "Where is Gate C?"),
        ("Where is the crew entry?", "Where is Gate C?"),
        ("Can I bring my water bottle?", "Can I bring a water bottle?"),
        ("Is there drinking water?", "Can I bring a water bottle?"),
        ("where are the toilets", "Where are the toilets?"),
        ("Is there a bathroom?", "Where are the toilets?"),
        ("Do I need a ticket?", "Do crew need a ticket?"),
        ("Can I park my car? Is there parking?", "Is there parking?"),
        ("What happens if it rains?", "What if it rains?"),
        ("I lost my phone", "I lost something or someone. What do I do?"),
    ],
)
def test_real_event_answers(question, expected):
    answer = answer_question(real_faqs(), question)
    assert answer.endswith(f"(From the FAQ: {expected})")


@pytest.mark.parametrize(
    "question",
    ["Can I fly a drone?", "Where is Gate A?", "What is the wifi password?"],
)
def test_unknown_questions_get_i_dont_know(question):
    assert answer_question(real_faqs(), question) == I_DONT_KNOW


def test_check_question_rejects_empty_and_too_long():
    with pytest.raises(ValueError):
        check_question("   ")
    with pytest.raises(ValueError):
        check_question("a" * 201)
    assert check_question("  Where is Gate C?  ") == "Where is Gate C?"


def test_make_faq_cleans_keywords():
    faq = make_faq("Can I bring my dog?", "Only assistance dogs.", "Dog, dogs, PETS, dog, ")
    assert faq["keywords"] == ["dog", "dogs", "pets"]


def test_make_faq_needs_a_keyword():
    with pytest.raises(ValueError):
        make_faq("Can I bring my dog?", "Only assistance dogs.", " , ,")


def test_save_then_load_keeps_a_new_faq(tmp_path):
    path = tmp_path / "event.json"
    event = check_event({"event": {"name": "Test night"}, "schedule": [], "faqs": []})
    event["faqs"].append(make_faq("Can I bring my dog?", "Only assistance dogs.", "dog"))
    save_event(event, path)
    loaded = load_event(path)
    assert loaded["faqs"][0]["question"] == "Can I bring my dog?"
    assert loaded["event"]["name"] == "Test night"


def test_missing_file_gives_an_empty_event(tmp_path):
    event = load_event(tmp_path / "nothing.json")
    assert event["faqs"] == []
    assert event["schedule"] == []


def test_broken_file_stops_and_is_not_changed(tmp_path):
    path = tmp_path / "event.json"
    path.write_text('{"faqs": [', encoding="utf-8")
    with pytest.raises(SystemExit):
        load_event(path)
    assert path.read_text(encoding="utf-8") == '{"faqs": ['


def test_bad_items_are_skipped():
    data = {
        "schedule": [{"time": "6 pm", "title": "Doors open", "place": "Hall"}, {"time": "7 pm"}],
        "faqs": [{"question": "Food?", "answer": 42, "keywords": ["food"]}, "hello"],
    }
    event = check_event(data)
    assert len(event["schedule"]) == 1
    assert event["faqs"] == []


def test_wrong_shapes_do_not_crash():
    assert check_event([1, 2])["faqs"] == []
    assert check_event({"faqs": "oops"})["faqs"] == []


def test_real_event_file_is_clean(capsys):
    event = load_event(EVENT_FILE)
    assert len(event["faqs"]) >= 7
    assert "Warning" not in capsys.readouterr().out


def test_tamil_text_is_saved_as_real_letters(tmp_path):
    path = tmp_path / "event.json"
    event = check_event({"faqs": []})
    event["faqs"].append(make_faq("கழிப்பறை எங்கே?", "Behind the food trucks.", "கழிப்பறை"))
    save_event(event, path)
    assert "கழிப்பறை" in path.read_text(encoding="utf-8")
    assert (
        json.loads(path.read_text(encoding="utf-8"))["faqs"][0]["answer"]
        == "Behind the food trucks."
    )


def test_crew_data_survives_save_and_load(tmp_path):
    path = tmp_path / "event.json"
    event = load_event(EVENT_FILE)
    save_event(event, path)
    loaded = load_event(path)
    assert loaded["crew"] == event["crew"]
    assert loaded["shifts"] == event["shifts"]
    assert loaded["assignments"] == event["assignments"]


def test_bad_crew_records_are_skipped():
    data = {
        "crew": [{"id": "p1", "name": "Maya Chen", "status": "claimed"}, {"id": "p2"}, "hello"],
        "shifts": "oops",
    }
    event = check_event(data)
    assert len(event["crew"]) == 1
    assert event["shifts"] == []


def test_every_assignment_points_at_a_real_shift_and_person():
    event = load_event(EVENT_FILE)
    shift_ids = {shift["id"] for shift in event["shifts"]}
    crew_ids = {person["id"] for person in event["crew"]}
    for assignment in event["assignments"]:
        assert assignment["shift"] in shift_ids
        assert assignment["crew"] in crew_ids

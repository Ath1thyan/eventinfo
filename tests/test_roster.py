from pathlib import Path

import pytest

from event_core import I_DONT_KNOW
from roster import (
    answer_roster_question,
    check_row,
    clean_phone,
    format_time,
    load_roster,
    parse_time,
)

EXAMPLE_FILE = Path(__file__).parent.parent / "roster.example.csv"
HEADER = "name,phone,team,role,start,end,place\n"
GOOD_ROW = "Maya Chen,0491 570 006,Info,Info host,8:00 am,12:00 pm,Info Desk\n"


def write_roster(tmp_path, *lines):
    path = tmp_path / "roster.csv"
    path.write_text(HEADER + "".join(lines), encoding="utf-8")
    return path


def good_record(**changes):
    record = {
        "name": "Maya Chen",
        "phone": "0491 570 006",
        "team": "Info",
        "role": "Info host",
        "start": "8:00 am",
        "end": "12:00 pm",
        "place": "Info Desk",
    }
    record.update(changes)
    return record


@pytest.fixture
def rows():
    rows, problems = load_roster(EXAMPLE_FILE)
    assert problems == []
    return rows


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2pm", 840),
        ("2:30 pm", 870),
        ("12 am", 0),
        ("12:00 pm", 720),
        ("14:00", 840),
        ("9:05 AM", 545),
    ],
)
def test_parse_time_reads_good_times(text, expected):
    assert parse_time(text) == expected


@pytest.mark.parametrize("text", ["", "2", "25:00", "13pm", "0am", "9:75 am", "noon"])
def test_parse_time_refuses_bad_times(text):
    assert parse_time(text) is None


def test_format_time_is_the_reverse_of_parse_time():
    for text in ["12:00 am", "7:00 am", "12:00 pm", "2:30 pm", "11:59 pm"]:
        assert format_time(parse_time(text)) == text


@pytest.mark.parametrize(
    "text",
    ["0491 570 006", "0491570006", "+61 491 570 006", "+61491570006", "(0491) 570-006"],
)
def test_clean_phone_gives_one_tidy_shape(text):
    assert clean_phone(text) == "0491 570 006"


@pytest.mark.parametrize(
    "text", ["", "12345", "03 5550 1234", "0491 570 00", "0491 570 0066", "abc"]
)
def test_clean_phone_refuses_other_numbers(text):
    assert clean_phone(text) is None


def test_check_row_accepts_a_good_row():
    row, problem = check_row(good_record(), 2)
    assert problem is None
    assert row["name"] == "Maya Chen"
    assert row["start"] == 480
    assert row["end"] == 720
    assert row["line"] == 2


@pytest.mark.parametrize(
    "changes, problem",
    [
        ({"name": ""}, "missing name"),
        ({"phone": "  "}, "missing phone"),
        ({"team": ""}, "missing team"),
        ({"phone": "12345"}, "bad phone format"),
        ({"start": "late"}, "cannot read the start or end time"),
        ({"start": "3:00 pm", "end": "1:00 pm"}, "must end after it starts"),
        ({"end": "8:00 am"}, "must end after it starts"),
    ],
)
def test_check_row_explains_bad_rows(changes, problem):
    row, message = check_row(good_record(**changes), 5)
    assert row is None
    assert problem in message


def test_place_is_optional():
    row, problem = check_row(good_record(place=""), 2)
    assert problem is None
    assert row["place"] == ""


def test_example_roster_loads_all_9_rows(rows):
    assert len(rows) == 9


def test_missing_file_is_a_friendly_problem(tmp_path):
    rows, problems = load_roster(tmp_path / "roster.csv")
    assert rows == []
    assert "No roster.csv yet" in problems[0]


def test_missing_columns_are_reported(tmp_path):
    path = tmp_path / "roster.csv"
    path.write_text("name,phone\nMaya Chen,0491 570 006\n", encoding="utf-8")
    rows, problems = load_roster(path)
    assert rows == []
    assert "needs these columns" in problems[0]


def test_bad_rows_are_skipped_and_explained(tmp_path):
    path = write_roster(
        tmp_path,
        GOOD_ROW,
        "Sam Lee,12345,Info,Info host,9:00 am,1:00 pm,Info Desk\n",
        ",0491 570 313,Stage,Stage hand,8:00 am,2:00 pm,Main Stage\n",
        "Tom Okafor,0491 570 156,Info,Info host,12:00 pm,4:00 pm,Info Desk\n",
    )
    rows, problems = load_roster(path)
    assert [row["name"] for row in rows] == ["Maya Chen", "Tom Okafor"]
    assert len(problems) == 2
    assert problems[0].startswith("Skipped row 3: bad phone format")
    assert problems[1] == "Skipped row 4: missing name"


def test_duplicates_are_skipped_and_point_at_the_first_row(tmp_path):
    path = write_roster(tmp_path, GOOD_ROW, GOOD_ROW.replace("Maya Chen", "MAYA CHEN"))
    rows, problems = load_roster(path)
    assert len(rows) == 1
    assert "duplicate" in problems[0]
    assert "on row 2" in problems[0]


def test_the_same_person_may_work_two_different_shifts(tmp_path):
    second = "Maya Chen,0491 570 006,Info,Info host,2:00 pm,6:00 pm,Info Desk\n"
    rows, problems = load_roster(write_roster(tmp_path, GOOD_ROW, second))
    assert len(rows) == 2
    assert problems == []


def test_a_bom_from_excel_is_handled(tmp_path):
    path = tmp_path / "roster.csv"
    path.write_text(HEADER + GOOD_ROW, encoding="utf-8-sig")
    rows, problems = load_roster(path)
    assert len(rows) == 1
    assert problems == []


def test_quoted_commas_stay_in_one_cell(tmp_path):
    line = '"Chen, Maya",0491 570 006,Info,Info host,8:00 am,12:00 pm,Info Desk\n'
    rows, _ = load_roster(write_roster(tmp_path, line))
    assert rows[0]["name"] == "Chen, Maya"


def test_problem_messages_never_contain_phone_numbers(tmp_path):
    path = write_roster(
        tmp_path,
        "Sam Lee,0491 570 313,Info,Info host,3:00 pm,1:00 pm,Info Desk\n",
        "Sam Lee,0491 570 313x,Info,Info host,9:00 am,1:00 pm,Info Desk\n",
        GOOD_ROW,
        GOOD_ROW,
    )
    _, problems = load_roster(path)
    assert len(problems) == 3
    for problem in problems:
        assert "0491" not in problem
        assert "570" not in problem


def test_who_is_on_shift_at_2pm_in_the_info_team(rows):
    answer = answer_roster_question(rows, "Who's on shift at 2pm in the Info team?")
    lines = answer.splitlines()
    assert lines[0] == "On shift at 2:00 pm in the Info team:"
    assert len(lines) == 3
    assert "Tom Okafor" in lines[1]
    assert "Priya Raman" in lines[2]
    assert "Maya Chen" not in answer


def test_every_answer_line_shows_its_source_row(rows):
    answer = answer_roster_question(rows, "Who's on shift at 2pm in the Info team?")
    assert "(From roster.csv row 3)" in answer
    assert "(From roster.csv row 4)" in answer


def test_a_shift_ends_exactly_when_the_next_one_starts(rows):
    at_noon = answer_roster_question(rows, "who is on shift at 12:00 pm in the Info team")
    assert "Tom Okafor" in at_noon
    assert "Maya Chen" not in at_noon


def test_the_whole_team_is_on_shift_at_8am_on_stage(rows):
    answer = answer_roster_question(rows, "who is on shift at 8am in the stage team?")
    assert "Noah Williams" in answer
    assert "Zoe Papadakis" in answer
    assert "Ben Nguyen" not in answer


def test_who_is_on_which_shift_lists_everyone(rows):
    answer = answer_roster_question(rows, "Who's on which shift?")
    assert answer.splitlines()[0] == "Shifts:"
    assert len(answer.splitlines()) == 10
    assert answer.count("(From roster.csv row") == 9


def test_shifts_can_be_filtered_by_team(rows):
    answer = answer_roster_question(rows, "what shifts are in the Gates team?")
    assert answer.splitlines()[0] == "Shifts in the Gates team:"
    assert len(answer.splitlines()) == 3


def test_team_names_match_whole_words_only(rows):
    answer = answer_roster_question(rows, "who is on shift at 2pm for information?")
    assert answer.startswith("On shift at 2:00 pm:")


def test_nobody_on_shift_gives_a_clear_answer(rows):
    answer = answer_roster_question(rows, "who is on shift at 3am?")
    assert answer == "Nobody is on shift at 3:00 am."


def test_an_unreadable_time_is_not_a_crash(rows):
    assert "could not read that time" in answer_roster_question(rows, "who is on shift at 25:00")


def test_unknown_questions_get_the_i_dont_know_answer(rows):
    assert answer_roster_question(rows, "what is the wifi password?") == I_DONT_KNOW


def test_an_empty_roster_never_guesses():
    assert "empty" in answer_roster_question([], "who is on shift at 2pm?")

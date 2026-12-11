from eventinfo import clean_question


def test_clean_question_removes_spaces_capitals_and_marks():
    assert clean_question("  Where is GATE C?? ") == "where is gate c"
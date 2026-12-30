"""Run with python -m pytest tests/test_grading.py from the project folder."""
from decimal import Decimal

import pytest

import cli
import storage
from grading import DEFAULT_SCALE, MAX_SUBJECTS, advice, analyze, number, parse_mark


def student(*marks):
    subjects = [{"name": f"Course {i}", "mark": mark}
                for i, mark in enumerate(marks, start=1)]
    return {"student": "Ananya Sharma", "roll": "024", "subjects": subjects}


def test_example_report():
    report, errors = analyze(student(92, 85, 88, 76, 91))
    assert errors == {}
    assert report["roll"] == "024"
    assert report["total"] == 432
    assert report["maximum"] == 500
    assert report["average"] == Decimal("86.4")
    assert report["grade"] == "A"
    assert report["status"] == "PASS"
    assert [row["grade"] for row in report["subjects"]] == ["A+", "A", "A", "B", "A+"]
    assert report["strongest"] == ["Course 1"]
    assert report["weakest"] == ["Course 4"]
    assert report["target"] == "A+"
    assert report["needed"] == 18


@pytest.mark.parametrize("mark, grade", [
    (0, "F"), (39, "F"), (39.99, "F"), (40, "E"), (49.9, "E"),
    (50, "D"), (59.99, "D"), (60, "C"), (69.99, "C"), (70, "B"),
    (79.99, "B"), (80, "A"), (89.9, "A"), (90, "A+"), (100, "A+"),
])
def test_boundaries(mark, grade):
    report, errors = analyze(student(mark))
    assert not errors
    expected_status = "FAIL" if grade == "F" else "PASS"
    assert report["grade"] == report["subjects"][0]["grade"] == grade
    assert report["status"] == report["subjects"][0]["status"] == expected_status


def test_one_failed_subject_overrides_high_average():
    report, _ = analyze(student(100, 100, 100, 100, 39))
    assert report["average"] == Decimal("87.8")
    assert report["failed"] == ["Course 5"]
    assert report["grade"] == "F"
    assert report["status"] == "FAIL"
    assert report["subjects"][0]["status"] == "PASS"
    assert report["subjects"][4]["status"] == "FAIL"
    assert report["target"] == "A"
    assert report["needed"] == 1


def test_recovery_requires_every_failed_subject_to_pass():
    report, _ = analyze(student(10, "39.5", 70))
    assert report["failed"] == ["Course 1", "Course 2"]
    assert report["needed"] == Decimal("30.5")
    assert report["target"] == "D"


def test_grading_uses_unrounded_average():
    report, _ = analyze(student(90, 90, "89.99"))
    assert number(report["average"]) == "90"
    assert report["grade"] == "A"
    assert report["needed"] == Decimal("0.01")


def test_top_grade_and_tied_subjects():
    report, _ = analyze(student(100, 80, 100, 80))
    assert report["strongest"] == ["Course 1", "Course 3"]
    assert report["weakest"] == ["Course 2", "Course 4"]
    assert report["target"] is None
    assert report["needed"] == 0
    assert advice(report, DEFAULT_SCALE) == "Highest grade reached."


def test_changed_thresholds_apply_to_pass_and_next_grade():
    scale = {**DEFAULT_SCALE, "E": 45, "A+": 95}
    failed, _ = analyze(student(44), scale)
    assert failed["grade"] == "F"
    assert failed["needed"] == 1
    passed, _ = analyze(student(90, 94), scale)
    assert passed["grade"] == "A"
    assert passed["needed"] == 6


@pytest.mark.parametrize("value, message", [
    ("", "Enter a mark"), ("   ", "Enter a mark"), ("absent", "number"),
    ("NaN", "number"), ("1e2", "number"), ("-0.1", "negative"),
    (101, "maximum"), ("100.01", "maximum"), ("34.123", "decimal"),
])
def test_invalid_mark_points_to_the_correct_row(value, message):
    report, errors = analyze(student(78, value))
    assert report is None
    assert set(errors) == {"mark-1"}
    assert message in errors["mark-1"]


def test_blank_is_different_from_zero():
    assert parse_mark(" 0 ") == 0
    with pytest.raises(ValueError):
        parse_mark("")


def test_multiple_inline_errors_and_duplicate_subject_names():
    data = student(85, 78, "")
    data["student"] = " "
    data["subjects"][0]["name"] = "Social   Studies"
    data["subjects"][1]["name"] = " social STUDIES "
    data["subjects"][2]["name"] = ""
    report, errors = analyze(data)
    assert report is None
    assert set(errors) == {"student", "name-1", "name-2", "mark-2"}


def test_subject_count_limits():
    for count in [0, MAX_SUBJECTS + 1]:
        report, errors = analyze(student(*([70] * count)))
        assert report is None
        assert "subjects" in errors
    report, errors = analyze(student(*([70] * MAX_SUBJECTS)))
    assert not errors
    assert report["total"] == 70 * MAX_SUBJECTS


def test_cli_retries_bad_input_and_prints_report(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(cli, "connect", lambda: storage.connect(tmp_path / "test.sqlite3"))
    answers = iter(["Riya", "007", "m", "Math", "101", "89.9", "math", "Art", "40", ""])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    cli.main()
    output = capsys.readouterr().out
    assert "maximum is 100" in output
    assert "already listed" in output
    assert "Riya  007  |  Mid-term" in output
    assert "Total: 129.9/200" in output
    assert "Average: 64.95%  |  C  |  PASS" in output
    assert "10.1 more marks for B." in output

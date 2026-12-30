from pathlib import Path

import pytest

from csv_tools import read_csv, write_csv
from grading import DEFAULT_SCALE

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_sample_has_both_terms_and_round_trips():
    reports, errors = read_csv((EXAMPLES / "sample.csv").read_bytes(), DEFAULT_SCALE)
    assert not errors and len(reports) == 6
    assert {r["term"] for r in reports} == {"Mid-term", "Final"}
    assert reports[1]["total"] == 432 and reports[1]["roll"] == "024"
    assert reports[-1]["maximum"] == 400
    exported = write_csv(reports)
    assert exported.startswith("\ufeffStudent,Roll,Term,")
    assert read_csv(exported.encode(), DEFAULT_SCALE) == (reports, [])


def test_rejected_lines_do_not_block_later_records():
    reports, errors = read_csv((EXAMPLES / "mixed.csv").read_bytes(), DEFAULT_SCALE)
    assert [r["roll"] for r in reports] == ["030", "035"]
    assert len(errors) == 4
    for line, reason in enumerate(["number", "maximum", "Enter a mark", "negative"], 3):
        assert f"Line {line}" in errors[line - 3]
        assert reason in errors[line - 3]


@pytest.mark.parametrize("data, reason", [
    (b"", "Line 1"),
    (b"\xff\xfe", "UTF-8"),
    (b"Student,Roll,Term,Science,", "Subject names"),
    (b"Student,Roll,Term,Art, art ", "Duplicate subject"),
    (b"Student,Roll,Term,Math", "Line 2"),
    (b"Student,Roll,Term,Math\nJai,01,Final", "columns"),
    (b"Student,Roll,Term,Math\nJai,01,Final,-", "at least one subject"),
    (b'Student,Roll,Term,Math\nJai,01,Final,"80', "Invalid CSV"),
])
def test_invalid_csv(data, reason):
    reports, errors = read_csv(data, DEFAULT_SCALE)
    assert not reports and reason in errors[0]


def test_unicode_quoted_names_and_custom_scale():
    data = 'Student,Roll,Term,Art\n"Chloé, A.",007,Final,44'
    reports, errors = read_csv(data.encode(), {**DEFAULT_SCALE, "E": 45})
    assert not errors and reports[0]["status"] == "FAIL"
    assert reports[0]["student"] == "Chloé, A."


def test_spreadsheet_formulas_export_as_text():
    reports, _ = read_csv(b"Student,Roll,Term,=1+2\n+Name,@roll,Final,80", DEFAULT_SCALE)
    exported = write_csv(reports)
    assert "'=1+2" in exported and "'+Name,'@roll" in exported
    assert read_csv(exported.encode(), DEFAULT_SCALE) == (reports, [])

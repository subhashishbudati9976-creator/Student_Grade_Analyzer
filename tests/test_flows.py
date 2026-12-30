"""Exercise grading settings, class results, imports and comparisons through Flask."""
from io import BytesIO
from pathlib import Path

import pytest

from app import app
from csv_tools import read_csv
from grading import DEFAULT_SCALE

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "TESTING", True)
    monkeypatch.setitem(app.config, "DATABASE", tmp_path / "class.sqlite3")
    return app.test_client()


def upload(client, filename):
    contents = (EXAMPLES / filename).read_bytes()
    response = client.post("/import", data={"file": (BytesIO(contents), filename)})
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_scale_changes_saved_grades_and_can_be_reset(client):
    client.post("/save", data={"student": "Riya", "name": "Art", "mark": "44"})
    assert b'id="status">PASS' in client.get("/report/1").data
    custom = {**DEFAULT_SCALE, "E": 45}
    assert client.post("/scale", data=custom).json["scale"] == custom
    assert b'id="status">FAIL' in client.get("/report/1").data
    for invalid in ("50", "-1", "", "abc"):
        response = client.post("/scale", data={**custom, "E": invalid})
        assert response.status_code == 422 and response.json["error"]
    assert b'id="status">FAIL' in client.get("/report/1").data
    client.post("/scale", data={"action": "reset"})
    assert b'id="status">PASS' in client.get("/report/1").data


def test_class_view_after_import(client):
    assert b"No Final reports yet" in client.get("/class").data
    assert "6 reports imported" in upload(client, "sample.csv")
    page = client.get("/class").get_data(as_text=True)
    assert page.count("<td>1</td>") == 2 and "<td>3</td>" in page
    assert "80.6<small>%</small>" in page and "66.67<small>%</small>" in page
    assert 'aria-label="Grade A"></progress><b>2</b>' in page
    assert "Subject toppers" in page and "Mathematics" in page
    assert b"Mid-term ranking" in client.get("/class?term=Mid-term").data
    assert client.get("/class?term=Unknown").status_code == 400


def test_csv_import_rejections_and_export(client):
    assert client.get("/sample.csv").data == (EXAMPLES / "sample.csv").read_bytes()
    assert b"Choose a CSV file" in client.post("/import").data
    page = upload(client, "mixed.csv")
    assert "2 reports imported" in page
    for line in range(3, 7):
        assert f"Line {line}" in page
    export = client.get("/export.csv")
    assert export.mimetype == "text/csv"
    assert "attachment" in export.headers["Content-Disposition"]
    reports, errors = read_csv(export.data, DEFAULT_SCALE)
    assert not errors and [row["roll"] for row in reports] == ["030", "035"]


def test_printed_report_includes_signatures(client):
    page = client.get("/").get_data(as_text=True)
    assert "signatures print-only" in page
    assert "Teacher signature" in page and "Parent or guardian signature" in page


def test_compare_imported_subjects_from_either_term(client):
    upload(client, "sample.csv")
    for report_id in (1, 2):
        page = client.get(f"/compare/{report_id}").get_data(as_text=True)
        assert "Ananya Sharma" in page and "Mathematics" in page
        assert "<td>86</td>" in page and "<td>92</td>" in page and "+6" in page


def test_missing_exam_and_missing_subject(client):
    student = {"student": "Tara", "roll": "007", "term": "Final"}
    client.post("/save", data={**student, "name": "Art", "mark": "71"})
    page = client.get("/compare/1").get_data(as_text=True)
    assert "No matching Mid-term report" in page and "/new?from=1" in page
    blank = client.get("/new?from=1").get_data(as_text=True)
    assert "Tara" in blank and "selected>Mid-term" in blank and 'value="71"' not in blank
    client.post("/save", data={**student, "term": "Mid-term",
                               "name": ["Art", "History"], "mark": ["73", "80"]})
    page = client.get("/compare/1").get_data(as_text=True)
    assert "-2" in page and "History" in page and "<td>—</td>" in page

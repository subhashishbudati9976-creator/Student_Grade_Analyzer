"""Test the Flask forms against a fresh SQLite file for each test."""
from contextlib import closing

import pytest

import storage
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "TESTING", True)
    monkeypatch.setitem(app.config, "DATABASE", tmp_path / "test.sqlite3")
    return app.test_client()


def form(**changes):
    data = {"student": "Tara Sen", "roll": "007", "term": "Final",
            "name": ["Art", "History"], "mark": ["92", "80.5"]}
    data.update(changes)
    return data


def records():
    with closing(storage.connect(app.config["DATABASE"])) as db:
        return storage.all_reports(db)


def test_live_preview_does_not_save(client):
    assert client.get("/").status_code == 200
    assert client.get("/new").status_code == 200
    preview = client.post("/preview", data=form()).get_json()
    assert not preview["errors"]
    assert "172.5" in preview["html"] and "86.25" in preview["html"]
    assert "PASS" in preview["html"].upper()
    failed = client.post("/preview", data=form(mark=["92", "39"])).get_json()
    assert "FAIL" in failed["html"].upper()
    assert records() == []


@pytest.mark.parametrize("changes, field", [
    ({"student": " "}, "student"),
    ({"name": [], "mark": []}, "subjects"),
    ({"name": ["", "History"]}, "name-0"),
    ({"name": ["Art", " ART "]}, "name-1"),
    ({"mark": ["", "70"]}, "mark-0"),
    ({"mark": ["oops", "70"]}, "mark-0"),
    ({"mark": ["80", "-1"]}, "mark-1"),
    ({"mark": ["80", "100.01"]}, "mark-1"),
])
def test_invalid_entries_show_field_errors_and_cannot_be_saved(client, changes, field):
    data = form(**changes)
    assert field in client.post("/preview", data=data).get_json()["errors"]
    client.post("/save", data=data)
    assert records() == []


def test_search_and_edit(client):
    client.post("/save", data=form())
    client.post("/save", data=form(student="Arya Roy", roll="009"))
    for query in ("tara", "007"):
        page = client.get("/saved", query_string={"q": query}).get_data(as_text=True)
        assert "Tara Sen" in page and "Arya Roy" not in page
    assert b"Tara Sen" in client.get("/report/1").data
    client.post("/report/1", data=form(mark=["70", "90"]))
    client.post("/report/1", data=form(mark=["-1", "90"]))
    saved = records()
    assert len(saved) == 2
    tara = next(row for row in saved if row["id"] == 1)
    assert tara["subjects"][0]["mark"] == "70"


def test_duplicate_and_delete_leave_original_intact(client):
    client.post("/save", data=form())
    client.post("/report/1/duplicate")
    copies = records()
    assert len(copies) == 2
    assert copies[0]["subjects"] == copies[1]["subjects"]
    client.post("/report/2/delete")
    assert [row["id"] for row in records()] == [1]

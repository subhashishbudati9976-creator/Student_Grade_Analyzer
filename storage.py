"""SQLite stores inputs. Recalculate results when reading so one scale applies everywhere."""
import json
import sqlite3
from pathlib import Path

from grading import DEFAULT_SCALE, number

DATABASE = Path(__file__).with_name("instance") / "markbook.sqlite3"


def connect(path=DATABASE):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student TEXT NOT NULL,
            roll TEXT NOT NULL,
            term TEXT NOT NULL,
            subjects TEXT NOT NULL,
            updated TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (
            name TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
    """)
    return db


def get_scale(db):
    row = db.execute("SELECT value FROM settings WHERE name = 'scale'").fetchone()
    return json.loads(row["value"]) if row else DEFAULT_SCALE.copy()


def save_scale(db, scale):
    db.execute("INSERT OR REPLACE INTO settings (name, value) VALUES ('scale', ?)",
               (json.dumps(scale),))


def unpack(row):
    data = dict(row)
    data["subjects"] = json.loads(data["subjects"])
    return data


def find(db, report_id):
    row = db.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    return unpack(row) if row else None


def all_reports(db):
    rows = db.execute("SELECT * FROM reports ORDER BY updated DESC, id DESC")
    return [unpack(row) for row in rows]


def save(db, report, report_id=None):
    subjects = [{"name": row["name"], "mark": number(row["mark"])}
                for row in report["subjects"]]
    values = (report["student"], report["roll"], report["term"], json.dumps(subjects))
    if report_id is None:
        cursor = db.execute("""
            INSERT INTO reports (student, roll, term, subjects, updated)
            VALUES (?, ?, ?, ?, strftime('%Y-%m-%d %H:%M:%f', 'now'))
        """, values)
        return cursor.lastrowid
    db.execute("""
        UPDATE reports SET student=?, roll=?, term=?, subjects=?,
            updated=strftime('%Y-%m-%d %H:%M:%f', 'now') WHERE id=?
    """, (*values, report_id))
    return report_id

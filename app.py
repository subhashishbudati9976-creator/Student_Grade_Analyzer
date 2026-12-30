"""Markbook's local Flask application."""
import os
import secrets
from itertools import zip_longest

from flask import (Flask, Response, abort, flash, g, jsonify, redirect,
                   render_template, request, send_from_directory, url_for)

import storage
from class_view import class_summary, compare_terms
from csv_tools import read_csv, write_csv
from grading import DEFAULT_SCALE, TERMS, advice, analyze, number, read_scale

app = Flask(__name__)
app.config.update(SECRET_KEY=secrets.token_hex(32),
                  DATABASE=os.getenv("MARKBOOK_DB", storage.DATABASE),
                  MAX_CONTENT_LENGTH=2 * 1024 * 1024)
app.jinja_env.filters["num"] = number
app.jinja_env.globals.update(terms=TERMS, advice=advice)

EXAMPLE = {
    "student": "Ananya Sharma", "roll": "024", "term": "Final",
    "subjects": [{"name": "Mathematics", "mark": "92"},
                 {"name": "English", "mark": "85"},
                 {"name": "Science", "mark": "88"},
                 {"name": "Social Studies", "mark": "76"},
                 {"name": "Computer Science", "mark": "91"}]
}


@app.before_request
def open_database():
    if request.endpoint == "static":
        return
    if request.method == "POST" and request.headers.get("Sec-Fetch-Site") == "cross-site":
        abort(403)
    g.db = storage.connect(app.config["DATABASE"])
    g.scale = storage.get_scale(g.db)


@app.teardown_request
def close_database(error):
    if "db" in g:
        g.db.close()


def read_form():
    names = request.form.getlist("name")
    marks = request.form.getlist("mark")
    return {"student": request.form.get("student", ""),
            "roll": request.form.get("roll", ""),
            "term": request.form.get("term", "Final"),
            "subjects": [{"name": name, "mark": mark}
                         for name, mark in zip_longest(names, marks, fillvalue="")]}


def get_record(report_id):
    record = storage.find(g.db, report_id)
    if not record:
        abort(404)
    return record


def editor(data, report_id=None, fresh=False):
    report, errors = analyze(data, g.scale)
    return render_template("analyzer.html", data=data, report=report,
                           errors={} if fresh else errors, report_id=report_id)


@app.get("/")
def home():
    return editor(EXAMPLE)


@app.get("/new")
def new():
    source = request.args.get("from", type=int)
    if source is not None:
        data = get_record(source)
        data["term"] = "Final" if data["term"] == "Mid-term" else "Mid-term"
        for row in data["subjects"]:
            row["mark"] = ""
        return editor(data, fresh=True)
    rows = [{"name": row["name"], "mark": ""} for row in EXAMPLE["subjects"]]
    return editor({"student": "", "roll": "", "term": "Final", "subjects": rows}, fresh=True)


@app.post("/preview")
def preview():
    report, errors = analyze(read_form(), g.scale)
    html = render_template("_report.html", report=report)
    return jsonify(html=html, errors=errors)


@app.get("/report/<int:report_id>")
def open_report(report_id):
    return editor(get_record(report_id), report_id)


@app.post("/save")
@app.post("/report/<int:report_id>")
def save(report_id=None):
    if report_id is not None:
        get_record(report_id)
    data = read_form()
    report, errors = analyze(data, g.scale)
    if errors:
        return editor(data, report_id), 422
    with g.db:
        saved_id = storage.save(g.db, report, report_id)
    flash("Report updated." if report_id else "Report saved.")
    return redirect(url_for("open_report", report_id=saved_id))


def analyzed_reports(query=""):
    reports = []
    for record in storage.all_reports(g.db):
        text = " ".join([record["student"], record["roll"], record["term"]])
        if query.casefold() in text.casefold():
            report, _ = analyze(record, g.scale)
            report["id"] = record["id"]
            reports.append(report)
    return reports


@app.get("/saved")
def saved():
    query = request.args.get("q", "").strip()
    return render_template("saved.html", reports=analyzed_reports(query), query=query)


@app.post("/report/<int:report_id>/duplicate")
def duplicate(report_id):
    report, _ = analyze(get_record(report_id), g.scale)
    with g.db:
        copy_id = storage.save(g.db, report)
    flash("Copy saved. You can edit it without changing the original.")
    return redirect(url_for("open_report", report_id=copy_id))


@app.post("/report/<int:report_id>/delete")
def delete(report_id):
    get_record(report_id)
    with g.db:
        g.db.execute("DELETE FROM reports WHERE id = ?", (report_id,))
    flash("Report deleted.")
    return redirect(url_for("saved"))


@app.post("/scale")
def scale():
    try:
        rules = DEFAULT_SCALE if request.form.get("action") == "reset" else read_scale(request.form)
    except ValueError as error:
        return jsonify(error=str(error)), 422
    with g.db:
        storage.save_scale(g.db, rules)
    return jsonify(scale=rules)


@app.get("/class")
def class_view():
    term = request.args.get("term", "Final")
    if term not in TERMS:
        abort(400)
    summary = class_summary(analyzed_reports(), term, g.scale)
    return render_template("class.html", summary=summary, term=term)


@app.route("/import", methods=["GET", "POST"])
def import_reports():
    if request.method == "GET":
        return render_template("import.html", count=None)
    upload = request.files.get("file")
    if not upload:
        return render_template("import.html", count=0, rejected=["Choose a CSV file."])
    reports, rejected = read_csv(upload.read(), g.scale)
    with g.db:
        for report in reports:
            storage.save(g.db, report)
    return render_template("import.html", count=len(reports), rejected=rejected)


@app.errorhandler(413)
def too_large(error):
    if request.path == "/import":
        return render_template("import.html", count=0, rejected=["Use a file under 2 MB."]), 413
    return "The submitted form is too large.", 413


@app.get("/export.csv")
def export_reports():
    # Importing the oldest entries first keeps the latest result last in a round trip.
    rows = analyzed_reports()
    if not rows:
        flash("Save at least one report before exporting.")
        return redirect(url_for("saved"))
    return Response(write_csv(rows[::-1]), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=markbook.csv"})


@app.get("/sample.csv")
def sample():
    return send_from_directory("examples", "sample.csv", as_attachment=True)


@app.get("/compare/<int:report_id>")
def compare(report_id):
    record = get_record(report_id)
    comparison = compare_terms(analyzed_reports(), report_id)
    return render_template("compare.html", record=record, comparison=comparison)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8765)

"""One student and exam per CSV row, with one column per subject."""
import csv
from io import StringIO

from grading import analyze, clean, number

HEADER = ["Student", "Roll", "Term"]
FORMULA_PREFIXES = ("=", "+", "-", "@", "'")


def safe_text(text):
    # Spreadsheet apps can interpret names starting with these signs as formulas.
    return "'" + text if text.lstrip().startswith(FORMULA_PREFIXES) else text


def read_text(text):
    text = clean(text)
    if text.startswith("'") and text[1:].startswith(FORMULA_PREFIXES):
        return text[1:]
    return text


def read_csv(file_bytes, scale):
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], ["Save the file as UTF-8 CSV and try again."]
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    try:
        header = [read_text(cell) for cell in next(reader, [])]
    except csv.Error as error:
        return [], [f"Line 1 — Invalid CSV header ({error})."]
    if len(header) < 4 or [name.title() for name in header[:3]] != HEADER:
        return [], ["Line 1 — Start with Student,Roll,Term and at least one subject."]
    names = header[3:]
    seen = set()
    for name in names:
        if not name or len(name) > 36:
            return [], ["Line 1 — Subject names must contain 1 to 36 characters."]
        if name.casefold() in seen:
            return [], [f"Line 1 — Duplicate subject “{name}”."]
        seen.add(name.casefold())

    reports, rejected = [], []
    while True:
        line = reader.line_num + 1
        try:
            row = next(reader)
        except StopIteration:
            break
        except csv.Error as error:
            rejected.append(f"Line {line} — Invalid CSV ({error}).")
            continue
        if not row:
            continue
        if len(row) != len(header):
            rejected.append(f"Line {line} — Expected {len(header)} columns, found {len(row)}.")
            continue
        subjects = [{"name": name, "mark": mark}
                    for name, mark in zip(names, row[3:]) if mark.strip() != "-"]
        data = {"student": read_text(row[0]), "roll": read_text(row[1]),
                "term": row[2].strip(), "subjects": subjects}
        report, errors = analyze(data, scale)
        if report:
            reports.append(report)
        else:
            reasons = []
            for field, message in errors.items():
                if field.startswith("mark-"):
                    index = int(field.split("-")[1])
                    message = subjects[index]["name"] + " — " + message
                reasons.append(message)
            rejected.append(f"Line {line} — " + " ".join(reasons))
    if not reports and not rejected:
        rejected.append("Line 2 — Add a student row below the header.")
    return reports, rejected


def write_csv(reports):
    columns = {}
    for report in reports:
        for row in report["subjects"]:
            columns.setdefault(row["name"].casefold(), row["name"])

    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(HEADER + [safe_text(name) for name in columns.values()])
    for report in reports:
        marks = {row["name"].casefold(): number(row["mark"]) for row in report["subjects"]}
        identity = [safe_text(report["student"]), safe_text(report["roll"]), report["term"]]
        writer.writerow(identity + [marks.get(key, "-") for key in columns])
    return "\ufeff" + output.getvalue()

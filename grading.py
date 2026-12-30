"""Shared grading rules for the website, CSV importer and terminal."""
import re
from decimal import Decimal

DEFAULT_SCALE = {"A+": 90, "A": 80, "B": 70, "C": 60, "D": 50, "E": 40}
TERMS = ("Mid-term", "Final")
MAX_SUBJECTS = 20


def read_scale(fields):
    """The minimum E grade is also the pass mark for each subject."""
    scale = {}
    previous = 101
    for letter in DEFAULT_SCALE:
        value = str(fields.get(letter, "")).strip()
        if not re.fullmatch(r"[0-9]{1,3}", value) or not 1 <= int(value) <= 100:
            raise ValueError(f"Enter a whole number from 1 to 100 for {letter}.")
        if int(value) >= previous:
            raise ValueError(f"The {letter} cutoff must be lower than {previous}.")
        previous = int(value)
        scale[letter] = previous
    return scale


def clean(text):
    return " ".join(text.split())


def number(value):
    """Display at most two decimal places without unnecessary zeroes."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def parse_mark(value):
    text = str(value).strip()
    if not text:
        raise ValueError("Enter a mark.")
    if not re.fullmatch(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", text):
        raise ValueError("Enter a number.")
    if len(text.partition(".")[2]) > 2:
        raise ValueError("Use at most two decimal places.")
    mark = Decimal(text)
    if mark < 0:
        raise ValueError("Marks cannot be negative.")
    if mark > 100:
        raise ValueError("The maximum is 100.")
    return abs(mark)


def grade_for(percentage, scale=DEFAULT_SCALE):
    for letter, cutoff in scale.items():
        if percentage >= cutoff:
            return letter
    return "F"


def next_target(rows, total, grade, scale):
    # A high average cannot compensate for a subject below the pass mark.
    if grade == "F":
        deficit = sum(scale["E"] - row["mark"] for row in rows if row["status"] == "FAIL")
        return grade_for((total + deficit) / len(rows), scale), deficit

    letters = list(scale)
    if grade == letters[0]:
        return None, 0
    target = letters[letters.index(grade) - 1]
    return target, scale[target] * len(rows) - total


def analyze(data, scale=DEFAULT_SCALE):
    """Return (report, errors). Error keys identify fields on the grade sheet."""
    student = clean(data.get("student", ""))
    roll = clean(data.get("roll", ""))
    term = data.get("term", "Final")
    subjects = data.get("subjects", [])
    errors = {}
    if not student:
        errors["student"] = "Enter the student's name."
    elif len(student) > 60:
        errors["student"] = "Use at most 60 characters."
    if len(roll) > 24:
        errors["roll"] = "Use at most 24 characters."
    if term not in TERMS:
        errors["term"] = "Choose Mid-term or Final."
    if not subjects:
        errors["subjects"] = "Add at least one subject."
    elif len(subjects) > MAX_SUBJECTS:
        errors["subjects"] = f"Use at most {MAX_SUBJECTS} subjects."

    names = set()
    rows = []
    for index, subject in enumerate(subjects):
        name = clean(subject.get("name", ""))
        if not name:
            errors[f"name-{index}"] = "Enter a subject name."
        elif len(name) > 36:
            errors[f"name-{index}"] = "Use at most 36 characters."
        elif name.casefold() in names:
            errors[f"name-{index}"] = "This subject is already listed."
        names.add(name.casefold())
        try:
            mark = parse_mark(subject.get("mark", ""))
        except ValueError as error:
            errors[f"mark-{index}"] = str(error)
            continue
        rows.append({"name": name, "mark": mark, "grade": grade_for(mark, scale),
                     "status": "PASS" if mark >= scale["E"] else "FAIL"})

    if errors:
        return None, errors

    marks = [row["mark"] for row in rows]
    total = sum(marks)
    average = total / len(rows)
    failed = [row["name"] for row in rows if row["status"] == "FAIL"]
    grade = "F" if failed else grade_for(average, scale)
    target, needed = next_target(rows, total, grade, scale)
    highest, lowest = max(marks), min(marks)
    report = {
        "student": student, "roll": roll, "term": term, "subjects": rows,
        "total": total, "maximum": 100 * len(rows), "average": average,
        "grade": grade, "status": "FAIL" if failed else "PASS", "failed": failed,
        "strongest": [row["name"] for row in rows if row["mark"] == highest],
        "weakest": [row["name"] for row in rows if row["mark"] == lowest],
        "target": target, "needed": needed,
    }
    return report, {}


def advice(report, scale):
    if not report["target"]:
        return "Highest grade reached."
    amount = number(report["needed"])
    unit = "mark" if report["needed"] == 1 else "marks"
    message = f'{amount} more {unit} for {report["target"]}.'
    if report["failed"]:
        message += f' Bring each failed subject up to {scale["E"]}.'
    return message

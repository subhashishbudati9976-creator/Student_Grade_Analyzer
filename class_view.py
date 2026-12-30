"""Class statistics and comparisons use reports from grading.analyze, newest first."""
from decimal import Decimal

from grading import TERMS


def student_key(report):
    if report["roll"]:
        return "roll", report["roll"].casefold()
    return "name", report["student"].casefold()


def subject_toppers(reports):
    best = {}
    for report in reports:
        for row in report["subjects"]:
            key = row["name"].casefold()
            mark = row["mark"]
            if key not in best or mark > best[key]["mark"]:
                best[key] = {"subject": row["name"], "mark": mark,
                             "students": [report["student"]]}
            elif mark == best[key]["mark"]:
                best[key]["students"].append(report["student"])
    return [best[key] for key in sorted(best)]


def class_summary(reports, term, scale):
    latest = {}
    for report in reports:
        key = student_key(report)
        if report["term"] == term and key not in latest:
            latest[key] = report

    ordered = sorted(latest.values(), key=lambda item: item["average"], reverse=True)
    ranking = []
    distribution = dict.fromkeys([*scale, "F"], 0)
    passed = 0
    previous = None
    rank = 0
    for position, report in enumerate(ordered, start=1):
        # Equal averages share a rank. The next rank uses the actual position.
        if report["average"] != previous:
            rank = position
        previous = report["average"]
        ranking.append(dict(report, rank=rank))
        distribution[report["grade"]] += 1
        if report["status"] == "PASS":
            passed += 1

    count = len(ranking)
    return {
        "ranking": ranking,
        "average": sum(row["average"] for row in ranking) / count if count else None,
        "pass_percentage": Decimal(passed * 100) / count if count else None,
        "distribution": distribution,
        "toppers": subject_toppers(ranking),
    }


def compare_terms(reports, report_id):
    selected = next((row for row in reports if row["id"] == report_id), None)
    if not selected:
        return None
    for other in reports:
        if student_key(other) == student_key(selected) and other["term"] != selected["term"]:
            break
    else:
        return None

    mid, final = (selected, other) if selected["term"] == TERMS[0] else (other, selected)
    subjects = {}
    for term, report in [("mid", mid), ("final", final)]:
        for row in report["subjects"]:
            key = row["name"].casefold()
            if key not in subjects:
                subjects[key] = {"subject": row["name"], "mid": None, "final": None, "change": None}
            subjects[key][term] = row["mark"]

    for row in subjects.values():
        if row["mid"] is not None and row["final"] is not None:
            row["change"] = row["final"] - row["mid"]
    return {"mid": mid, "final": final, "rows": list(subjects.values())}

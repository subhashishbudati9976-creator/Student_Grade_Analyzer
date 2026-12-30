from decimal import Decimal

from class_view import class_summary, compare_terms
from grading import DEFAULT_SCALE, analyze


def record(report_id, name, marks, roll="", term="Final"):
    subjects = [{"name": label, "mark": mark} for label, mark in marks.items()]
    report, errors = analyze({"student": name, "roll": roll, "term": term, "subjects": subjects})
    assert not errors
    report["id"] = report_id
    return report


def test_empty_class_has_no_invented_statistics():
    summary = class_summary([], "Final", DEFAULT_SCALE)
    assert summary["ranking"] == summary["toppers"] == []
    assert summary["average"] is None
    assert summary["pass_percentage"] is None
    assert summary["distribution"] == {"A+": 0, "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0}


def test_ranks_class_average_and_failed_subject_override():
    reports = [
        record(3, "Dia", {"Art": 90, "Math": 70}),
        record(2, "Ben", {"Art": 80}),
        record(1, "Asha", {"Art": 100, "Math": 0}),
    ]
    summary = class_summary(reports, "Final", DEFAULT_SCALE)
    assert [row["rank"] for row in summary["ranking"]] == [1, 1, 3]
    assert summary["average"] == 70
    assert summary["pass_percentage"] == Decimal(200) / 3
    assert summary["distribution"]["A"] == 2
    assert summary["distribution"]["F"] == 1
    assert "rank" not in reports[0]


def test_rank_does_not_use_rounded_averages():
    reports = [record(2, "Anu", {"A": 90, "B": 90, "C": "89.99"}),
               record(1, "Bo", {"A": 90})]
    ranking = class_summary(reports, "Final", DEFAULT_SCALE)["ranking"]
    assert [(row["id"], row["rank"]) for row in ranking] == [(1, 1), (2, 2)]


def test_newest_per_student_and_exam_and_tied_subject_toppers():
    reports = [
        record(6, "Mo", {"Art": 100}, term="Mid-term"),
        record(5, "Mo", {"Art": 82, "Science": 70}),
        record(4, "MO", {"Art": 95}),
        record(3, "Ravi", {"art": 82, "Science": 90}, "B7"),
        record(2, "Ravi Singh", {"Art": 99}, "b7"),
        record(1, "Ravi", {"Art": 67}, "007"),
    ]
    summary = class_summary(reports, "Final", DEFAULT_SCALE)
    assert [row["id"] for row in summary["ranking"]] == [3, 5, 1]
    art, science = summary["toppers"]
    assert art["subject"].casefold() == "art"
    assert art["mark"] == 82
    assert sorted(art["students"]) == ["Mo", "Ravi"]
    assert science == {"subject": "Science", "mark": 90, "students": ["Ravi"]}


def test_compare_keeps_selected_version_and_latest_opposite_term():
    reports = [
        record(4, "Riya", {"Art": 55}, "007"),
        record(3, "Riya", {"Art": 95}, "008", "Mid-term"),
        record(2, "Riya S", {"Art": 50, "English": 0, "Music": 76}, "007", "Mid-term"),
        record(1, "Riya", {"art": "42.5", "English": 10, "Coding": 95}, "007"),
        record(0, "Riya", {"Art": 41}, "007", "Mid-term"),
    ]
    result = compare_terms(reports, 1)
    assert result["mid"]["id"] == 2
    assert result["final"]["id"] == 1
    assert result["rows"] == [
        {"subject": "Art", "mid": 50, "final": Decimal("42.5"), "change": Decimal("-7.5")},
        {"subject": "English", "mid": 0, "final": 10, "change": 10},
        {"subject": "Music", "mid": 76, "final": None, "change": None},
        {"subject": "Coding", "mid": None, "final": 95, "change": None},
    ]
    assert compare_terms(reports, 0)["rows"][0]["change"] == 14
    assert compare_terms(reports, 3) is None
    assert compare_terms(reports, 999) is None


def test_compare_matches_names_only_when_both_rolls_are_blank():
    reports = [record(3, "Kiran", {"Art": 89}, "K1"),
               record(2, "KIRAN", {"Art": 45}),
               record(1, "Kiran", {"Art": 45}, term="Mid-term")]
    assert compare_terms(reports, 1)["rows"][0]["change"] == 0
    assert compare_terms(reports, 3) is None

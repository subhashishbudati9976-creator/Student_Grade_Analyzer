"""Run python cli.py to analyze a student in the terminal."""
from grading import MAX_SUBJECTS, TERMS, advice, analyze, clean, number, parse_mark
from storage import connect, get_scale


def ask_term():
    while True:
        answer = input("Mid-term or Final? [m/F] ").strip().lower()
        if answer in ("m", "mid-term", "midterm"):
            return TERMS[0]
        if answer in ("", "f", "final"):
            return TERMS[1]
        print("Enter m for Mid-term or f for Final.")


def ask_subjects():
    subjects = []
    while len(subjects) < MAX_SUBJECTS:
        name = clean(input("Subject (blank to finish): "))
        if not name and subjects:
            return subjects
        if not name or len(name) > 36:
            print("Enter a subject name of 1 to 36 characters.")
            continue
        if any(row["name"].casefold() == name.casefold() for row in subjects):
            print("That subject is already listed.")
            continue
        while True:
            try:
                mark = parse_mark(input(f"{name} mark out of 100: "))
                break
            except ValueError as error:
                print(error)
        subjects.append({"name": name, "mark": mark})
    return subjects


def main():
    db = connect()
    scale = get_scale(db)
    db.close()
    print("Markbook | Student grade analyzer")
    print(f'Pass mark per subject: {scale["E"]}/100')
    data = {
        "student": input("Student name: "),
        "roll": input("Roll number (optional): "),
        "term": ask_term(),
        "subjects": ask_subjects(),
    }
    report, errors = analyze(data, scale)
    while errors:
        for field, message in errors.items():
            print(message)
            data[field] = input(f"{field.title()}: ")
        report, errors = analyze(data, scale)

    print(f'\n{report["student"]}  {report["roll"]}  |  {report["term"]}')
    for row in report["subjects"]:
        print(f'{row["name"]:<36} {number(row["mark"]):>6}  {row["grade"]:<2}  {row["status"]}')
    print(f'Total: {number(report["total"])}/{report["maximum"]}')
    print(f'Average: {number(report["average"])}%  |  {report["grade"]}  |  {report["status"]}')
    print("Strongest:", ", ".join(report["strongest"]))
    print("Weakest:", ", ".join(report["weakest"]))
    print(advice(report, scale))


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nSession ended.")

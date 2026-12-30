# Markbook — Student Grade Analyzer

Markbook turns subject marks into a live report card. It runs locally with Python, Flask, Jinja and SQLite. The browser and terminal use the same grading functions. No API key or build step is needed.

<p align="center">
  <img src="./images/Screenshot 2026-12-30 164837.png" alt="Markbook Dashboard" width="900">
</p>
<p align="center">
  <img src="./images/Screenshot 2026-12-30 220439.png" alt="Markbook Dashboard" width="900">
</p>
<p align="center">
  <img src="./images/Screenshot 2026-12-30 220515.png" alt="Markbook Dashboard" width="900">
</p>
<p align="center">
  <img src="./images/Screenshot 2026-12-30 220823.png" alt="Markbook Dashboard" width="900">
</p>
<p align="center">
  <img src="./images/Screenshot 2026-12-30 220837.png" alt="Markbook Dashboard" width="900">
</p>
<p align="center">
  <img src="./images/Screenshot 2026-12-30 220841.png" alt="Markbook Dashboard" width="900">
</p>
<p align="center">
  <img src="./images/Screenshot 2026-12-30 220851.png" alt="Markbook Dashboard" width="900">
</p>

## Run locally

Install **Python 3.10 or newer** and extract the ZIP. On Windows, double-click **Start Markbook.bat** to set up the virtual environment and start Flask. The first setup needs internet access to install packages.

For manual setup, open a terminal in the `student-grade-analyzer` folder.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS/Linux. Use `python3` to create the environment if needed.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [Markbook](http://127.0.0.1:8765/) and leave the terminal running. Press **Ctrl+C** to stop the server. From the same environment, run `python cli.py` for a one-student terminal report or `python -m pytest -q` for the tests.

## Try the app

- **Analyzer** opens with a fictional example. Choose **New student**, enter a name, select an exam and add, rename or remove subjects. Inline errors explain invalid entries. Each report shows subject grades and results, strongest and weakest subjects, and marks needed for the next grade. **Print** produces an A4 layout with signature lines.
- **Saved reports** lets you search by name, roll number or exam, open and edit a report, duplicate it or confirm deletion. **Compare** pairs the selected report with the latest opposite exam and shows Final minus Mid-term for each shared subject.
- **Class view** uses the latest saved report per student for the selected exam. It shows average percentage, pass rate, grade counts, rankings and subject toppers. Equal averages share a rank, so two first-place students are followed by rank 3.

Use a consistent, unique roll number across exams. Without one, Markbook matches students by name, ignoring case. Students sharing a name and no roll number will count as one.

## Grading rules

Enter 1–20 distinct subjects, each marked from 0 to 100 with up to two decimal places. Subjects carry equal weight. Total marks divided by the number of subjects gives the percentage.

Default minimums are **A+ 90**, **A 80**, **B 70**, **C 60**, **D 50** and **E 40**. A mark below 40 in any subject gives **F and FAIL** overall. Otherwise the unrounded average determines the grade. **Grading scale** lets you edit or restore the cutoffs. The E minimum sets the pass mark. Changes also apply to saved reports.

The sample marks 92, 85, 88, 76 and 91 give **432/500 · 86.4% · A · PASS**. Reaching A+ takes 450 marks, or 18 more. Changing 92 to 39 gives 75.8% but fails Mathematics.

## Import and export CSV

In **Saved reports**, choose **Import CSV**. Try [sample.csv](examples/sample.csv) for three students across two exams or [mixed.csv](examples/mixed.csv) for two accepted and four rejected rows.

In a spreadsheet, set the Roll column to text to preserve leading zeroes. Save a UTF-8 CSV under 2 MB with one row per student and exam.

```csv
Student,Roll,Term,Mathematics,English
Tara Sen,007,Mid-term,82.5,75
Tara Sen,007,Final,90,-
```

A hyphen means the student did not take that subject. A blank mark is an error. Valid rows are saved immediately. Correct only rejected rows and upload them with the header to avoid duplicates. **Export CSV** downloads all saved marks.

## How the code works

1. `app.py` collects form fields into a dictionary. Its subjects are a list of dictionaries, each with a name and mark.
2. `grading.py` loops through the subjects, checks each mark using `Decimal` and returns either field errors or a report. The browser sends edits to Flask, which renders the updated Jinja template. `cli.py` calls the same Python functions.
3. `storage.py` saves raw marks and settings in `instance/markbook.sqlite3`. Recalculating from raw marks keeps the current scale consistent. `class_view.py` groups and compares records. `csv_tools.py` reads and writes spreadsheet data.

The local database contains student records. Keep it private and use fictional data in shared screenshots.

## Screenshots

- **Analyzer** — Insert the sample report card screenshot here.
- **Class view** — Insert the rankings and grade distribution screenshot here.

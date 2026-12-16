# Student Academic Management - Benha University, Faculty of Computers and AI (Desktop)

Idea #2 *Course Registration System* + #10 *Gradebook* from the Final Project Catalog.
Python 3.10+ · CustomTkinter · SQLite · ReportLab.

## Run
```
pip install -r requirements.txt
py main.py                     # creates app.db on first run (empty - no sample data)
py tests/test_console.py       # console tests (or: pytest)
```
There is **no default username or password**. On the first launch the app asks you to create your own account; after that you sign in with it. More staff accounts can be added from the **Settings** tab. Every account has the same permissions.

## Look & feel
Design follows the faculty letterhead: official logos and blue swooshes (cut from the faculty statement, stored in `assets/`), blue theme, tabs centered in the top bar. The transcript PDF uses the same letterhead (logos, blue line, swooshes, footer with website/address).

## First-time setup (no sample data is included)
1. **Settings** tab: the three faculty departments exist (add more if needed). Set the **current semester** name and start date (Drop is allowed during the first 2 weeks after the start date).
2. **Courses** -> add the courses (code like CS101, credits, capacity, prerequisite, day/time slot).
3. **Students** -> add students. 4. **Enrollments** -> enroll / drop. 5. **Grades** -> record marks, export the transcript.

## 3-tier structure (separate files)
| Tier | Files | Responsibility |
|---|---|---|
| UI | `ui/app.py`, `pages.py`, `widgets.py`, `branding.py`, `theme.py` (+ `assets/` images) | Screens only. Calls services, shows toasts (they play the role of gr.Error / gr.Info / gr.Warning). No SQL, no rules |
| Logic | `logic/models.py`, `services.py`, `reports.py`, `security.py`, `exceptions.py`, `constants.py` | OOP classes, business rules, validation (`ValidationError`), CSV/PDF |
| Data | `data/schema.sql`, `database.py`, `repository.py` | Tables, constraints, every SQL query |

## Database (8 tables, PK/FK/UNIQUE/CHECK)
`departments`, `roles`, `role_permissions`, `users`, `students`, `courses` (prereq_code -> courses), `enrollments` (UNIQUE student+course+semester), `settings`.

## Business rules
| ID | Rule | Message |
|---|---|---|
| R1 | Reject when course is full | Course is full |
| R2 | Prerequisite must be passed | Prerequisite CSxxx not passed |
| R3 | Max 18 credits per semester | Maximum 18 credit hours per semester |
| R4 | No double enrollment in a semester | Already enrolled |
| R5 | Drop only before week 3 | Drop deadline passed |
| R6 | Min 12 credits for full-time | Below full-time load (warning) |
| R7 | No time-slot clash | Schedule clash with CSxxx |
| R8 | Capacity never below enrolled | Capacity below enrolled |
| G1 | Mark 0-100: A 90+, B 80+, C 70+, D 50+, F | Mark must be between 0 and 100 |

GPA = credit-weighted average (A=4 ... F=0). Passwords: PBKDF2-SHA256 + random salt (never stored in plain text).

## Delivery checklist
Code · README · 4 diagrams in `diagrams/` · console tests (3 required + 8 extra, each builds its own data) · CSV exports + PDF transcript.

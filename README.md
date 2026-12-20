# Student Academic Management System

<p align="center">
  <strong>Benha University</strong><br>
  Faculty of Computers and Artificial Intelligence
</p>

<p align="center">
  A desktop-based academic management system for organizing students, courses,
  semester registrations, grades, and academic reports.
</p>

---

## Overview

**Student Academic Management** is a Python desktop application developed for the
Faculty of Computers and Artificial Intelligence at Benha University.

The system provides a centralized interface for managing core academic
operations, from maintaining student and course records to registering students
in courses, recording marks, calculating GPA, and generating academic reports.

The application uses a layered architecture to keep the user interface,
business rules, and database operations organized and maintainable.

## Key Features

- **User authentication** — create the first administrator account on initial
  launch, then sign in and sign out securely.
- **Dashboard** — view an overview of the system's academic records.
- **Student management** — add, update, search, and remove student records.
- **Course management** — manage course details, credit hours, capacity,
  prerequisites, and scheduled time slots.
- **Course registration** — enroll students, review active registrations, and
  drop courses when the academic rules allow it.
- **Grade management** — record marks and calculate letter grades and GPA.
- **Academic reports** — view student transcripts and export records to CSV
  and PDF.
- **Faculty identity** — interface branding and transcript styling based on
  Benha University and the Faculty of Computers and Artificial Intelligence.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.10+ |
| Desktop interface | CustomTkinter |
| Database | SQLite |
| PDF generation | ReportLab |
| Automated testing | pytest |

## Application Architecture

The project follows a three-layer architecture:

| Layer | Main files | Responsibility |
|---|---|---|
| Presentation | `ui/` | Windows, pages, widgets, navigation, and visual branding |
| Business logic | `logic/` | Models, authentication, validation, academic rules, grading, and reports |
| Data access | `data/` | SQLite database connection, SQL queries, repository operations, and schema |

The main dependency flow is:

```text
User
  |
  v
CustomTkinter UI
  |
  v
Business Logic & Services
  |
  v
Repository
  |
  v
SQLite Database
```

This separation keeps SQL operations out of the interface and centralizes
academic validation in the business-logic layer.

## Project Structure

```text
Student_Academic_Management/
│
├── assets/                 # University and faculty branding assets
│
├── data/
│   ├── database.py         # SQLite database connection and execution
│   ├── repository.py       # Data access operations
│   └── schema.sql          # Database tables and constraints
│
├── diagrams/               # System analysis and design diagrams
│
├── logic/
│   ├── constants.py        # Shared academic constants and permissions
│   ├── exceptions.py       # Custom validation exceptions
│   ├── models.py           # Core data models
│   ├── reports.py          # CSV and PDF report generation
│   ├── security.py         # Password hashing and verification
│   └── services.py         # Application services and business rules
│
├── tests/
│   └── test_console.py     # Console-based tests
│
├── ui/
│   ├── app.py              # Main application window and navigation
│   ├── branding.py         # University/faculty branding
│   ├── pages.py            # Application pages
│   ├── theme.py            # Colors and interface styling
│   └── widgets.py          # Reusable interface components
│
├── main.py                 # Application entry point
├── seed.py                 # Initial roles, departments, and settings
├── requirements.txt        # Python dependencies
├── API_Reference.pdf       # Internal API and architecture documentation
└── README.md
```

## Installation & Setup

### 1. Requirements

- Python **3.10 or newer**
- Windows, macOS, or Linux with a working Tkinter installation

### 2. Clone the repository

```bash
git clone <repository-url>
cd Student_Academic_Management
```

If you already have the project files, open a terminal in the project directory
instead.

### 3. Create a virtual environment

**Windows (PowerShell):**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Run the application

```bash
python main.py
```

On Windows, you can also use:

```powershell
py main.py
```

## First Launch

No default username or password is provided.

When the application is launched for the first time:

1. The SQLite database file `app.db` is created automatically if it does not
   already exist.
2. The initial application role, faculty departments, and semester settings
   are prepared.
3. The application asks you to create the first account.
4. Use the account you created to sign in.

Additional staff accounts can be created from the **Settings** page. In the
current implementation, all signed-in accounts have the same permissions.

## Initial Academic Setup

The project does not insert sample students, courses, or registrations. Add
your own academic data through the application.

A recommended setup sequence is:

1. Open **Settings** and review the current semester and its start date.
2. Open **Courses** and add the courses, including credits, capacity,
   prerequisites, and schedule.
3. Open **Students** and add the student records.
4. Open **Enrollments** to register students in courses.
5. Open **Grades** to record marks and review academic results.

The three faculty departments are initialized automatically:

- Computer Science
- Information Systems
- Artificial Intelligence

## Academic Rules

The business-logic layer enforces the following registration rules:

| Rule | Description |
|---|---|
| Course capacity | A student cannot register in a course that has reached its capacity. |
| Prerequisites | Required prerequisite courses must be passed before registration. |
| Credit-hour limit | A student cannot exceed 18 credit hours in one semester. |
| Duplicate registration | A student cannot register in the same course more than once in the same semester. |
| Drop period | A course can only be dropped during the first 14 days of the semester, and not after a grade has been recorded. |
| Full-time load | A registration load below 12 credit hours triggers a warning. |
| Schedule conflicts | Conflicting course time slots are not allowed. |
| Capacity updates | Course capacity cannot be reduced below the number of active registrations. |

### Grading & GPA

Marks are entered on a scale from **0 to 100** and converted to letter grades:

| Mark | Letter grade | Grade points |
|---:|:---:|---:|
| 90–100 | A | 4.0 |
| 80–89 | B | 3.0 |
| 70–79 | C | 2.0 |
| 50–69 | D | 1.0 |
| 0–49 | F | 0.0 |

GPA is calculated as a credit-weighted average of grade points.

## Database

The application uses a local SQLite database named `app.db`.

The database contains eight related tables:

- `departments`
- `roles`
- `role_permissions`
- `users`
- `students`
- `courses`
- `enrollments`
- `settings`

Primary keys, foreign keys, unique constraints, and check constraints are used
to protect data integrity.

**Important:** `app.db` contains the application's saved records and account
information. Do not delete it while you need to keep your data. Back it up
regularly, and do not publish real student information or passwords.

## Security

- User passwords are not stored as plain text.
- Passwords are processed using PBKDF2-HMAC-SHA256 with a random salt.
- Database operations use the repository/data-access layer.
- SQLite foreign-key enforcement is enabled.

## Running Tests

From the project root, run:

```bash
python tests/test_console.py
```

Or, using pytest:

```bash
pytest
```

## Documentation

The project includes **`API_Reference.pdf`**, which documents the internal
Python API, service layer, repository operations, database schema, validation
rules, and report-generation functions.

The `diagrams/` directory contains the system design diagrams.

## Project Scope

This application is a local desktop academic management project. It is not an
HTTP/REST API or a cloud-hosted student information system. Its current
implementation focuses on student records, course management, registration,
grading, authentication, and academic reporting.

---

<p align="center">
  <strong>Student Academic Management System</strong><br>
  Benha University · Faculty of Computers and Artificial Intelligence
</p>

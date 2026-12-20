PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS departments (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT    NOT NULL UNIQUE
);



CREATE TABLE IF NOT EXISTS roles (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT    NOT NULL UNIQUE
);



CREATE TABLE IF NOT EXISTS role_permissions (
    role_id     INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission  TEXT    NOT NULL,

    PRIMARY KEY (role_id, permission)
);




CREATE TABLE IF NOT EXISTS users (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    username       TEXT    NOT NULL UNIQUE,
    password_hash  TEXT    NOT NULL,
    salt           TEXT    NOT NULL,
    role_id        INTEGER NOT NULL REFERENCES roles(id)
);



CREATE TABLE IF NOT EXISTS students (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    year           INTEGER NOT NULL CHECK (year BETWEEN 1 AND 4),
    email          TEXT    NOT NULL UNIQUE,
    department_id  INTEGER NOT NULL REFERENCES departments(id),
    gpa            REAL    NOT NULL DEFAULT 0
);



CREATE TABLE IF NOT EXISTS courses (
    code           TEXT    PRIMARY KEY,
    title          TEXT    NOT NULL,
    credits        INTEGER NOT NULL CHECK (credits > 0),
    capacity       INTEGER NOT NULL CHECK (capacity > 0),
    department_id  INTEGER NOT NULL REFERENCES departments(id),
    prereq_code    TEXT    REFERENCES courses(code),
    day            TEXT    NOT NULL,
    slot           TEXT    NOT NULL
);



CREATE TABLE IF NOT EXISTS enrollments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_code  TEXT    NOT NULL REFERENCES courses(code),
    semester     TEXT    NOT NULL,
    status       TEXT    NOT NULL DEFAULT 'active'
                         CHECK (status IN ('active', 'dropped')),
    mark         REAL    CHECK (mark IS NULL OR mark BETWEEN 0 AND 100),
    grade        TEXT,
    enrolled_on  TEXT    NOT NULL,

    -- The same student cannot take the same course twice in one semester.
    UNIQUE (student_id, course_code, semester)
);



CREATE TABLE IF NOT EXISTS settings (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);



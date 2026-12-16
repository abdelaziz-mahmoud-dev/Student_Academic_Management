"""Logic tier - business rules. UI calls these; these call the Repository."""
import re
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from .constants import (ALL_PERMISSIONS, DROP_DAYS, GRADE_POINTS, MAX_CREDITS, MIN_FULLTIME,
                        ROLE_PERMISSIONS)
from .exceptions import ValidationError
from .models import Course, Student
from .security import hash_password, verify_password


@dataclass
class Session:
    user_id: int
    username: str
    role: str
    permissions: frozenset

    def can(self, perm):
        return perm in self.permissions

    def require(self, perm):
        if not self.can(perm):
            raise ValidationError("Not allowed for your role")

    @classmethod
    def superuser(cls):
        return cls(0, "system", "admin", frozenset(ALL_PERMISSIONS))


class AuthService:
    """Accounts are created by the people who use the app - nothing is pre-installed."""

    def __init__(self, repo):
        self.repo = repo

    def has_users(self):
        return self.repo.user_count() > 0

    def usernames(self):
        return self.repo.usernames()

    def login(self, username, password):
        user = self.repo.get_user((username or "").strip().lower())
        if not user or not verify_password(password or "", user["password_hash"], user["salt"]):
            raise ValidationError("Invalid username or password")
        return Session(user["id"], user["username"], user["role"],
                       frozenset(self.repo.permissions(user["role_id"])))

    def create_account(self, username, password, confirm=None, session=None):
        """First run (no accounts yet): anyone can create the first one. Afterwards a signed-in user is needed."""
        if self.has_users():
            if session is None:
                raise ValidationError("Sign in first")
            session.require("users.manage")
        username = (username or "").strip().lower()
        if not re.fullmatch(r"[a-z0-9_.-]{3,30}", username):
            raise ValidationError("Username must be 3-30 characters: letters, numbers, dot, dash or underscore")
        if confirm is not None and password != confirm:
            raise ValidationError("Passwords do not match")
        if len(password or "") < 8 or not any(c.isalpha() for c in password) \
                or not any(c.isdigit() for c in password):
            raise ValidationError("Password needs 8+ characters with letters and numbers")
        pw_hash, salt = hash_password(password)
        try:
            self.repo.add_user(username, pw_hash, salt, self.repo.role_id("admin"))
        except sqlite3.IntegrityError:
            raise ValidationError("Username already exists")


class SettingsService:
    def __init__(self, repo, session):
        self.repo, self.session = repo, session

    def current(self):
        return self.repo.get_setting("current_semester"), self.repo.get_setting("semester_start")

    def set_semester(self, name, start):
        self.session.require("settings.manage")
        name, start = (name or "").strip(), (start or "").strip()
        if len(name) < 3:
            raise ValidationError("Semester name is required (e.g. Spring 2027)")
        try:
            date.fromisoformat(start)
        except ValueError:
            raise ValidationError("Start date must look like 2027-02-14")
        self.repo.set_setting("current_semester", name)
        self.repo.set_setting("semester_start", start)


class DepartmentService:
    def __init__(self, repo, session):
        self.repo, self.session = repo, session

    def add(self, name):
        self.session.require("departments.manage")
        name = (name or "").strip()
        if len(name) < 3:
            raise ValidationError("Department name is required")
        try:
            return self.repo.add_department(name)
        except sqlite3.IntegrityError:
            raise ValidationError("Department already exists")

    def all(self):
        return self.repo.departments()


class StudentService:
    def __init__(self, repo, session):
        self.repo, self.session = repo, session

    def add(self, name, year, dept_id, email):
        self.session.require("students.manage")
        s = Student(name, year, dept_id, email)
        try:
            return self.repo.add_student(s.name, s.year, s.department_id, s.email)
        except sqlite3.IntegrityError:
            raise ValidationError("Email already registered")

    def update(self, sid, name, year, dept_id, email):
        self.session.require("students.manage")
        s = Student(name, year, dept_id, email, sid)
        try:
            self.repo.update_student(sid, s.name, s.year, s.department_id, s.email)
        except sqlite3.IntegrityError:
            raise ValidationError("Email already registered")

    def delete(self, sid):
        self.session.require("students.manage")
        self.repo.delete_student(sid)

    def search(self, text="", dept_id=None):
        return self.repo.find_students(text, dept_id)


class CourseService:
    def __init__(self, repo, session):
        self.repo, self.session = repo, session

    @property
    def semester(self):
        return self.repo.get_setting("current_semester")

    def add(self, **f):
        self.session.require("courses.manage")
        c = Course(**f)
        if c.prereq_code and not self.repo.get_course(c.prereq_code):
            raise ValidationError("Prerequisite course does not exist")
        try:
            self.repo.add_course(c)
        except sqlite3.IntegrityError:
            raise ValidationError("Course code already exists")

    def update(self, **f):
        self.session.require("courses.manage")
        c = Course(**f)
        if not self.repo.get_course(c.code):
            raise ValidationError("Course not found")
        if c.prereq_code and not self.repo.get_course(c.prereq_code):
            raise ValidationError("Prerequisite course does not exist")
        if c.capacity < self.repo.count_enrolled(c.code, self.semester):     # R8
            raise ValidationError("Capacity below enrolled")
        self.repo.update_course(c)

    def delete(self, code):
        self.session.require("courses.manage")
        try:
            self.repo.delete_course(code)
        except sqlite3.IntegrityError:
            raise ValidationError("Course is used by enrollments or as a prerequisite")

    def search(self, text=""):
        return self.repo.list_courses(self.semester, text)


class RegistrationService:
    def __init__(self, repo, session, today=None):
        self.repo, self.session, self.today = repo, session, today

    @property
    def semester(self):
        return self.repo.get_setting("current_semester")

    def _today(self):
        return self.today or date.today()

    def credits_for(self, sid, semester=None):
        return sum(r["credits"] for r in self.repo.active_enrollments(sid, semester or self.semester))

    # ----- individual rule checks -----
    def check_capacity(self, course, semester):                              # R1
        if self.repo.count_enrolled(course["code"], semester) >= course["capacity"]:
            raise ValidationError("Course is full")

    def check_prereq(self, sid, course):                                     # R2
        pre = course["prereq_code"]
        if pre and pre not in self.repo.passed_courses(sid):
            raise ValidationError(f"Prerequisite {pre} not passed")

    def check_credits(self, sid, course, semester):                          # R3
        if self.credits_for(sid, semester) + course["credits"] > MAX_CREDITS:
            raise ValidationError(f"Maximum {MAX_CREDITS} credit hours per semester")

    def check_clash(self, sid, course, semester):                            # R7
        for e in self.repo.active_enrollments(sid, semester):
            if e["day"] == course["day"] and e["slot"] == course["slot"]:
                raise ValidationError(f"Schedule clash with {e['course_code']}")

    def _load_warning(self, sid, semester):                                  # R6
        total = self.credits_for(sid, semester)
        if total < MIN_FULLTIME:
            return [f"Below full-time load ({total} of {MIN_FULLTIME} credits)"]
        return []

    # ----- actions -----
    def enroll(self, student_id, code, semester=None):
        self.session.require("enroll.manage")
        semester = semester or self.semester
        if not self.repo.get_student(student_id):
            raise ValidationError("Choose a student first")
        course = self.repo.get_course(code)
        if not course:
            raise ValidationError("Choose a course first")
        existing = self.repo.get_enrollment(student_id, code, semester)
        if existing and existing["status"] == "active":                      # R4
            raise ValidationError("Already enrolled")
        self.check_capacity(course, semester)
        self.check_prereq(student_id, course)
        self.check_credits(student_id, course, semester)
        self.check_clash(student_id, course, semester)
        self.repo.enroll(student_id, code, semester, self._today().isoformat())
        return self._load_warning(student_id, semester)

    def drop(self, student_id, code, semester=None):
        self.session.require("enroll.manage")
        semester = semester or self.semester
        row = self.repo.get_enrollment(student_id, code, semester)
        if not row or row["status"] != "active":
            raise ValidationError("Student is not enrolled in this course")
        start = date.fromisoformat(self.repo.get_setting("semester_start"))
        if self._today() > start + timedelta(days=DROP_DAYS):                # R5
            raise ValidationError("Drop deadline passed")
        if row["mark"] is not None:
            raise ValidationError("A graded course cannot be dropped")
        self.repo.drop(student_id, code, semester)
        return self._load_warning(student_id, semester)

    def catalog(self, student_id):
        """Courses with a per-student status: Enrolled / Full / Prereq / Open."""
        sem, out = self.semester, []
        passed = self.repo.passed_courses(student_id) if student_id else set()
        for c in self.repo.list_courses(sem):
            row = self.repo.get_enrollment(student_id, c["code"], sem) if student_id else None
            if row and row["status"] == "active":
                status = "Enrolled"
            elif c["enrolled"] >= c["capacity"]:
                status = "Full"
            elif c["prereq_code"] and c["prereq_code"] not in passed:
                status = "Prereq"
            else:
                status = "Open"
            out.append({**dict(c), "status": status})
        return out

    def timetable(self, student_id):
        return {(r["day"], r["slot"]): r for r in self.repo.active_enrollments(student_id, self.semester)}


class GradeService:
    def __init__(self, repo, session):
        self.repo, self.session = repo, session

    @staticmethod
    def mark_to_grade(mark):
        try:
            mark = float(mark)
        except (TypeError, ValueError):
            raise ValidationError("Mark must be a number")
        if not 0 <= mark <= 100:
            raise ValidationError("Mark must be between 0 and 100")
        for limit, grade in ((90, "A"), (80, "B"), (70, "C"), (50, "D")):
            if mark >= limit:
                return grade
        return "F"

    def record_mark(self, student_id, code, mark, semester=None):
        self.session.require("grades.record")
        grade = self.mark_to_grade(mark)
        semester = semester or self.repo.get_setting("current_semester")
        row = self.repo.get_enrollment(student_id, code, semester)
        if not row or row["status"] != "active":
            raise ValidationError("Student is not enrolled in this course")
        self.repo.set_mark(student_id, code, semester, float(mark), grade)
        self.repo.set_gpa(student_id, self.gpa(student_id))
        return grade

    def gpa(self, student_id):
        rows = [r for r in self.repo.transcript(student_id) if r["grade"]]
        credits = sum(r["credits"] for r in rows)
        if not credits:
            return 0.0
        return round(sum(GRADE_POINTS[r["grade"]] * r["credits"] for r in rows) / credits, 2)

    def credits_earned(self, student_id):
        return sum(r["credits"] for r in self.repo.transcript(student_id)
                   if r["grade"] and r["grade"] != "F")

    def transcript(self, student_id):
        return self.repo.transcript(student_id)

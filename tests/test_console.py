"""Console tests - run with:  python tests/test_console.py   (or pytest)
The app ships with NO sample data, so every test builds its own small fixture in an in-memory database."""
import os, sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database
from data.repository import Repository
from logic.exceptions import ValidationError
from logic.models import Student
from logic.services import (AuthService, CourseService, GradeService, RegistrationService, Session,
                            SettingsService, StudentService)
from seed import seed


def make():
    repo = Repository(Database(":memory:"))
    seed(repo)
    s = Session.superuser()
    students, courses = StudentService(repo, s), CourseService(repo, s)
    reg, grades = RegistrationService(repo, s), GradeService(repo, s)
    for i in range(1, 5):
        students.add(f"Test Student {i}", 2, 1, f"s{i}@test.com")
    def course(code, cr, cap, pre, day, slot):
        courses.add(code=code, title=f"Course {code}", credits=cr, capacity=cap, department_id=1,
                    prereq_code=pre, day=day, slot=slot)
    course("CS101", 3, 40, None, "Sun", "9-11")
    course("CS201", 3, 2, "CS101", "Mon", "9-11")      # capacity 2
    course("CS305", 3, 30, "CS201", "Tue", "11-13")
    course("MA101", 4, 50, None, "Tue", "9-11")
    for sid, mark in ((1, 88), (2, 75)):                # students 1 and 2 passed CS101 last term
        repo.enroll(sid, "CS101", "Old term", "2026-01-01")
        grades.record_mark(sid, "CS101", mark, "Old term")
    return repo, students, courses, reg, grades


def expect(fn, text):
    try:
        fn()
    except ValidationError as e:
        assert text in e.message, f"expected '{text}' but got '{e.message}'"
        return
    raise AssertionError(f"expected ValidationError containing '{text}'")


# ---- the 3 tests required by the agenda ----
def test_full_course_rejected():
    repo, _, _, reg, _ = make()
    reg.enroll(1, "CS201"); reg.enroll(2, "CS201")          # capacity 2 reached
    expect(lambda: reg.enroll(3, "CS201"), "Course is full")


def test_missing_prerequisite_rejected():
    repo, _, _, reg, _ = make()
    expect(lambda: reg.enroll(4, "CS305"), "Prerequisite CS201 not passed")


def test_19_credits_rejected():
    repo, _, courses, reg, _ = make()
    slots = [("Sun", "14-16"), ("Mon", "11-13"), ("Wed", "11-13"), ("Wed", "14-16")]
    for i in range(3):
        courses.add(code=f"XX{i}01", title=f"Big course {i}", credits=6, capacity=10, department_id=1,
                    day=slots[i][0], slot=slots[i][1])
        reg.enroll(4, f"XX{i}01")
    courses.add(code="XX901", title="One more", credits=1, capacity=10, department_id=1,
                day=slots[3][0], slot=slots[3][1])
    expect(lambda: reg.enroll(4, "XX901"), "Maximum 18 credit hours")


# ---- extra tests ----
def test_bad_input_rejected():
    expect(lambda: Student("", 2, 1, "a@b.com"), "name")
    expect(lambda: Student("Valid Name", 9, 1, "a@b.com"), "between 1 and 4")
    expect(lambda: Student("Valid Name", 2, 1, "not-an-email"), "valid email")
    expect(lambda: GradeService.mark_to_grade(105), "between 0 and 100")
    expect(lambda: GradeService.mark_to_grade("abc"), "must be a number")


def test_duplicate_enrollment_and_clash():
    repo, _, _, reg, _ = make()
    reg.enroll(1, "CS201")
    expect(lambda: reg.enroll(1, "CS201"), "Already enrolled")                    # R4
    reg.enroll(3, "CS101")
    repo.db.run("UPDATE courses SET day='Sun', slot='9-11' WHERE code='MA101'")
    expect(lambda: reg.enroll(3, "MA101"), "Schedule clash with CS101")           # R7


def test_drop_deadline_and_capacity_rule():
    repo, _, courses, reg, _ = make()
    reg.enroll(1, "CS201"); reg.enroll(2, "CS201")
    expect(lambda: courses.update(code="CS201", title="Course CS201", credits=3, capacity=1, department_id=1,
                                  day="Mon", slot="9-11", prereq_code="CS101"), "Capacity below enrolled")  # R8
    reg.today = date.today() + timedelta(days=30)
    expect(lambda: reg.drop(1, "CS201"), "Drop deadline passed")                  # R5
    reg.today = None
    reg.drop(1, "CS201")


def test_grades_and_gpa():
    assert GradeService.mark_to_grade(90) == "A" and GradeService.mark_to_grade(49.9) == "F"
    repo, _, _, reg, grades = make()
    assert grades.gpa(1) == 3.0                    # CS101 88 -> B (3 credits)
    reg.enroll(1, "MA101")
    grades.record_mark(1, "MA101", 95)             # A (4 credits)
    assert grades.gpa(1) == 3.57                   # (3*3 + 4*4) / 7


def test_no_default_account_and_first_run_creation():
    repo, *_ = make()
    assert repo.user_count() == 0                          # nothing is pre-installed
    auth = AuthService(repo)
    assert auth.has_users() is False
    expect(lambda: auth.login("admin", "admin123"), "Invalid username or password")
    auth.create_account("Aziz.M", "MyPass2026", "MyPass2026")
    assert auth.login("aziz.m", "MyPass2026").username == "aziz.m"


def test_account_rules():
    repo, *_ = make()
    auth = AuthService(repo)
    expect(lambda: auth.create_account("ab", "MyPass2026"), "Username")
    expect(lambda: auth.create_account("valid.user", "short1"), "8+ characters")
    expect(lambda: auth.create_account("valid.user", "MyPass2026", "Different1"), "do not match")
    auth.create_account("valid.user", "MyPass2026")
    row = repo.get_user("valid.user")
    assert row["password_hash"] != "MyPass2026" and len(row["salt"]) == 32      # hashed + salted
    expect(lambda: auth.create_account("other.user", "MyPass2026"), "Sign in first")
    sess = auth.login("valid.user", "MyPass2026")
    expect(lambda: auth.create_account("valid.user", "OtherPass22", session=sess), "already exists")
    auth.create_account("second.user", "OtherPass22", session=sess)
    expect(lambda: auth.login("second.user", "wrong"), "Invalid username or password")


def test_permission_guard_and_empty_start():
    repo, *_ = make()
    nobody = Session(9, "x", "none", frozenset())
    expect(lambda: StudentService(repo, nobody).add("New Student", 1, 1, "n@x.com"), "Not allowed")
    fresh = Repository(Database(":memory:")); seed(fresh)           # a brand-new install is empty
    assert fresh.find_students() == [] and fresh.list_courses("x") == [] and fresh.user_count() == 0
    assert len(fresh.departments()) == 3


def test_semester_setting():
    repo, *_ = make()
    svc = SettingsService(repo, Session.superuser())
    expect(lambda: svc.set_semester("Spring 2027", "14/02/2027"), "Start date must look like")
    svc.set_semester("Spring 2027", "2027-02-14")
    assert svc.current() == ("Spring 2027", "2027-02-14")


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL  {name}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    sys.exit(1 if failed else 0)

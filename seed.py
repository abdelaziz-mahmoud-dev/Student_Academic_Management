"""First-run setup: the role, the faculty departments and the semester setting.
No accounts, students, courses or enrollments are created - the team enters the real data and
creates its own account on the first launch."""
from datetime import date

from data.repository import Repository
from logic.constants import ROLE_PERMISSIONS

DEPARTMENTS = ("Computer Science", "Information Systems", "Artificial Intelligence")


def default_semester(today):
    m = today.month
    if m >= 9:
        return f"Fall {today.year}"
    if m == 1:
        return f"Fall {today.year - 1}"
    return f"Spring {today.year}" if m <= 6 else f"Summer {today.year}"


def seed(repo: Repository):
    if repo.get_setting("seeded"):
        return
    for role, perms in ROLE_PERMISSIONS.items():
        repo.add_role(role, perms)
    for name in DEPARTMENTS:
        repo.add_department(name)
    repo.set_setting("current_semester", default_semester(date.today()))
    repo.set_setting("semester_start", date.today().isoformat())
    repo.set_setting("seeded", "1")

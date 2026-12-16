MAX_CREDITS = 18          # R3
MIN_FULLTIME = 12         # R6
DROP_DAYS = 14            # R5: drop allowed only before week 3
DAYS = ("Sun", "Mon", "Tue", "Wed", "Thu")
SLOTS = ("9-11", "11-13", "14-16")
GRADE_POINTS = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "F": 0.0}
ALL_PERMISSIONS = ("students.manage", "courses.manage", "enroll.manage", "grades.record",
                   "reports.export", "departments.manage", "settings.manage", "users.manage")
ROLE_PERMISSIONS = {"admin": ALL_PERMISSIONS}      # one role: every signed-in user can do everything

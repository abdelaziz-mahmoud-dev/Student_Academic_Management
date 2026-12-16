"""Data tier - every SQL statement of the app lives here (CRUD + queries)."""


class Repository:
    def __init__(self, db):
        self.db = db

    # ---------- settings ----------
    def get_setting(self, key, default=None):
        row = self.db.one("SELECT value FROM settings WHERE key=?", (key,))
        return row["value"] if row else default

    def set_setting(self, key, value):
        self.db.run("INSERT INTO settings(key,value) VALUES(?,?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

    # ---------- users / roles ----------
    def add_role(self, name, permissions):
        rid = self.db.run("INSERT INTO roles(name) VALUES(?)", (name,)).lastrowid
        for p in permissions:
            self.db.run("INSERT INTO role_permissions(role_id,permission) VALUES(?,?)", (rid, p))
        return rid

    def role_id(self, name):
        row = self.db.one("SELECT id FROM roles WHERE name=?", (name,))
        return row["id"] if row else None

    def add_user(self, username, pw_hash, salt, role_id):
        return self.db.run("INSERT INTO users(username,password_hash,salt,role_id) VALUES(?,?,?,?)",
                           (username, pw_hash, salt, role_id)).lastrowid

    def get_user(self, username):
        return self.db.one("SELECT u.*, r.name AS role FROM users u JOIN roles r ON r.id=u.role_id "
                           "WHERE u.username=?", (username,))

    def user_count(self):
        return self.db.one("SELECT COUNT(*) AS n FROM users")["n"]

    def usernames(self):
        return [r["username"] for r in self.db.all("SELECT username FROM users ORDER BY username")]

    def permissions(self, role_id):
        return {r["permission"] for r in self.db.all(
            "SELECT permission FROM role_permissions WHERE role_id=?", (role_id,))}

    # ---------- departments ----------
    def add_department(self, name):
        return self.db.run("INSERT INTO departments(name) VALUES(?)", (name,)).lastrowid

    def departments(self):
        return self.db.all(
            "SELECT d.id, d.name, "
            "(SELECT COUNT(*) FROM students s WHERE s.department_id=d.id) AS students, "
            "(SELECT COUNT(*) FROM courses c WHERE c.department_id=d.id) AS courses "
            "FROM departments d ORDER BY d.name")

    # ---------- students ----------
    def add_student(self, name, year, dept_id, email):
        return self.db.run("INSERT INTO students(name,year,department_id,email) VALUES(?,?,?,?)",
                           (name, year, dept_id, email)).lastrowid

    def update_student(self, sid, name, year, dept_id, email):
        self.db.run("UPDATE students SET name=?, year=?, department_id=?, email=? WHERE id=?",
                    (name, year, dept_id, email, sid))

    def delete_student(self, sid):
        self.db.run("DELETE FROM students WHERE id=?", (sid,))

    def get_student(self, sid):
        return self.db.one("SELECT s.*, d.name AS department FROM students s "
                           "JOIN departments d ON d.id=s.department_id WHERE s.id=?", (sid,))

    def find_students(self, text="", dept_id=None):
        like = f"%{text.strip()}%"
        return self.db.all(
            "SELECT s.*, d.name AS department FROM students s JOIN departments d ON d.id=s.department_id "
            "WHERE (s.name LIKE ? OR s.email LIKE ? OR CAST(s.id AS TEXT)=?) "
            "AND (? IS NULL OR s.department_id=?) ORDER BY s.name",
            (like, like, text.strip(), dept_id, dept_id))

    def set_gpa(self, sid, gpa):
        self.db.run("UPDATE students SET gpa=? WHERE id=?", (gpa, sid))

    # ---------- courses ----------
    def add_course(self, c):
        self.db.run("INSERT INTO courses(code,title,credits,capacity,department_id,prereq_code,day,slot) "
                    "VALUES(?,?,?,?,?,?,?,?)",
                    (c.code, c.title, c.credits, c.capacity, c.department_id, c.prereq_code, c.day, c.slot))

    def update_course(self, c):
        self.db.run("UPDATE courses SET title=?, credits=?, capacity=?, department_id=?, prereq_code=?, "
                    "day=?, slot=? WHERE code=?",
                    (c.title, c.credits, c.capacity, c.department_id, c.prereq_code, c.day, c.slot, c.code))

    def delete_course(self, code):
        self.db.run("DELETE FROM courses WHERE code=?", (code,))

    def get_course(self, code):
        return self.db.one("SELECT c.*, d.name AS department FROM courses c "
                           "JOIN departments d ON d.id=c.department_id WHERE c.code=?", (code,))

    def list_courses(self, semester, text=""):
        like = f"%{text.strip()}%"
        return self.db.all(
            "SELECT c.*, d.name AS department, "
            "(SELECT COUNT(*) FROM enrollments e WHERE e.course_code=c.code AND e.semester=? "
            " AND e.status='active') AS enrolled "
            "FROM courses c JOIN departments d ON d.id=c.department_id "
            "WHERE c.code LIKE ? OR c.title LIKE ? ORDER BY c.code", (semester, like, like))

    # ---------- enrollments ----------
    def count_enrolled(self, code, semester):
        return self.db.one("SELECT COUNT(*) AS n FROM enrollments WHERE course_code=? AND semester=? "
                           "AND status='active'", (code, semester))["n"]

    def passed_courses(self, sid):
        return {r["course_code"] for r in self.db.all(
            "SELECT course_code FROM enrollments WHERE student_id=? AND status='active' "
            "AND grade IS NOT NULL AND grade!='F'", (sid,))}

    def get_enrollment(self, sid, code, semester):
        return self.db.one("SELECT * FROM enrollments WHERE student_id=? AND course_code=? AND semester=?",
                           (sid, code, semester))

    def active_enrollments(self, sid, semester):
        return self.db.all(
            "SELECT e.*, c.title, c.credits, c.day, c.slot FROM enrollments e "
            "JOIN courses c ON c.code=e.course_code "
            "WHERE e.student_id=? AND e.semester=? AND e.status='active' ORDER BY e.course_code",
            (sid, semester))

    def enroll(self, sid, code, semester, today_iso):
        row = self.get_enrollment(sid, code, semester)
        if row:   # re-enroll after a drop
            self.db.run("UPDATE enrollments SET status='active', mark=NULL, grade=NULL, enrolled_on=? "
                        "WHERE id=?", (today_iso, row["id"]))
        else:
            self.db.run("INSERT INTO enrollments(student_id,course_code,semester,enrolled_on) "
                        "VALUES(?,?,?,?)", (sid, code, semester, today_iso))

    def drop(self, sid, code, semester):
        self.db.run("UPDATE enrollments SET status='dropped' WHERE student_id=? AND course_code=? "
                    "AND semester=?", (sid, code, semester))

    def transcript(self, sid):
        return self.db.all(
            "SELECT e.*, c.title, c.credits FROM enrollments e JOIN courses c ON c.code=e.course_code "
            "WHERE e.student_id=? AND e.status='active' ORDER BY e.semester, e.course_code", (sid,))

    def set_mark(self, sid, code, semester, mark, grade):
        self.db.run("UPDATE enrollments SET mark=?, grade=? WHERE student_id=? AND course_code=? "
                    "AND semester=?", (mark, grade, sid, code, semester))

    def recent_enrollments(self, limit=8):
        return self.db.all(
            "SELECT e.enrolled_on, e.course_code, e.semester, s.name FROM enrollments e "
            "JOIN students s ON s.id=e.student_id WHERE e.status='active' "
            "ORDER BY e.id DESC LIMIT ?", (limit,))

    def stats(self, semester):
        one = self.db.one
        return {
            "students": one("SELECT COUNT(*) n FROM students")["n"],
            "courses": one("SELECT COUNT(*) n FROM courses")["n"],
            "enrollments": one("SELECT COUNT(*) n FROM enrollments WHERE semester=? AND status='active'",
                               (semester,))["n"],
            "avg_gpa": round(one("SELECT COALESCE(AVG(gpa),0) g FROM students WHERE gpa>0")["g"], 2),
        }

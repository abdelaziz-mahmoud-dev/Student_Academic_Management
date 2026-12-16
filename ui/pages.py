"""UI tier - one class per screen. Pages only call services; no SQL and no business rules here."""
from tkinter import filedialog, messagebox

import customtkinter as ctk

from logic import reports
from logic.constants import DAYS, MAX_CREDITS, SLOTS
from . import theme as T
from .widgets import (DataTable, StatCard, button, card, entry, field, label, menu)


class Page(ctk.CTkFrame):
    title, subtitle = "", ""

    def __init__(self, app):
        super().__init__(app.content, fg_color="transparent")
        self.app = app
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", pady=(0, 14))
        label(head, self.title, font=T.F_TITLE, anchor="w").pack(anchor="w")
        label(head, self.subtitle, muted=True, anchor="w").pack(anchor="w")

    def refresh(self):
        pass

    def gate(self, widget, perm):
        if not self.app.session.can(perm):
            widget.configure(state="disabled")

    def save_dialog(self, name, ext):
        return filedialog.asksaveasfilename(defaultextension=ext, initialfile=name,
                                            filetypes=[(ext.upper().strip("."), f"*{ext}")])


def pick(value):
    """'12 · Omar' -> 12"""
    try:
        return int(str(value).split(" · ")[0])
    except ValueError:
        return None


# ------------------------------------------------------------------ Dashboard
class DashboardPage(Page):
    title = "Dashboard"

    def __init__(self, app):
        self.subtitle = f"Welcome back, {app.session.username.title()} - here is how the semester looks"
        super().__init__(app)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x")
        self.cards = {}
        for i, (key, title, color) in enumerate([("students", "Students", T.PRIMARY),
                                                  ("courses", "Courses", "#6FA0D8"),
                                                  ("enrollments", "Active enrollments", T.WARN),
                                                  ("avg_gpa", "Average GPA", T.OK)]):
            c = StatCard(row, title, color)
            c.grid(row=0, column=i, padx=(0 if i == 0 else 12, 0), sticky="ew")
            row.columnconfigure(i, weight=1)
            self.cards[key] = c
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, pady=(14, 0))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)
        left, right = card(body), card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        label(left, "Seat occupancy", font=T.F_H2, anchor="w").pack(anchor="w", padx=20, pady=(16, 4))
        self.seats = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self.seats.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        label(right, "Recent enrollments", font=T.F_H2, anchor="w").pack(anchor="w", padx=20, pady=(16, 4))
        self.recent = ctk.CTkScrollableFrame(right, fg_color="transparent")
        self.recent.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def refresh(self):
        sem = self.app.reg.semester
        for k, v in self.app.repo.stats(sem).items():
            self.cards[k].set(f"{v:.2f}" if k == "avg_gpa" else v)
        for w in self.seats.winfo_children() + self.recent.winfo_children():
            w.destroy()
        for c in self.app.courses.search():
            ratio = c["enrolled"] / c["capacity"]
            line = ctk.CTkFrame(self.seats, fg_color="transparent")
            line.pack(fill="x", pady=6, padx=8)
            label(line, f"{c['code']}  {c['title']}", anchor="w").pack(side="left")
            label(line, f"{c['enrolled']}/{c['capacity']}", muted=True).pack(side="right")
            bar = ctk.CTkProgressBar(self.seats, height=8, corner_radius=4, fg_color=T.SOFT,
                                     progress_color=T.DANGER if ratio >= 1 else T.WARN if ratio >= .8 else T.PRIMARY)
            bar.set(min(ratio, 1))
            bar.pack(fill="x", padx=8)
        for r in self.app.repo.recent_enrollments(9):
            line = ctk.CTkFrame(self.recent, fg_color=T.ROW_ALT, corner_radius=10)
            line.pack(fill="x", pady=4, padx=6)
            label(line, r["name"], anchor="w", font=T.F_BOLD).pack(anchor="w", padx=12, pady=(8, 0))
            label(line, f"{r['course_code']} · {r['semester']}", muted=True, font=T.F_SMALL,
                  anchor="w").pack(anchor="w", padx=12, pady=(0, 8))


# ------------------------------------------------------------------ Students
class StudentsPage(Page):
    title, subtitle = "Students", "Register, search and manage student records"

    def __init__(self, app):
        super().__init__(app)
        self.sel, self.depts = None, {}
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 10))
        self.q = entry(bar, "Search by name, email or ID", width=300)
        self.q.pack(side="left")
        self.flt = menu(bar, ["All departments"], command=lambda v: self.load(), width=210)
        self.flt.pack(side="left", padx=10)
        self.btn_csv = button(bar, "Export CSV", self.export, "ghost")
        self.btn_csv.pack(side="right")
        self.gate(self.btn_csv, "reports.export")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        self.table = DataTable(body, [("id", "ID", 50, "center"), ("name", "Name", 180, "w"),
                                      ("year", "Year", 70, "center"), ("dept", "Department", 170, "w"),
                                      ("email", "Email", 210, "w"), ("gpa", "GPA", 60, "center")],
                               on_select=self.on_select)
        self.table.pack(side="left", fill="both", expand=True)
        form = card(body, width=300)
        form.pack(side="right", fill="y", padx=(14, 0))
        form.pack_propagate(False)
        label(form, "Student details", font=T.F_H2, anchor="w").pack(anchor="w", padx=18, pady=(16, 0))
        self.f_name = field(form, "Full name", entry(form))
        self.f_email = field(form, "Email", entry(form))
        self.f_year = field(form, "Year", menu(form, ["1", "2", "3", "4"], width=260))
        self.f_dept = field(form, "Department", menu(form, [""], width=260))
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(18, 6))
        self.b_add = button(row, "Add", self.add, width=75)
        self.b_upd = button(row, "Update", self.update, "ghost", width=75)
        self.b_del = button(row, "Delete", self.delete, "danger", width=75)
        for b in (self.b_add, self.b_upd, self.b_del):
            b.pack(side="left", padx=(0, 6))
            self.gate(b, "students.manage")
        button(form, "Clear form", self.clear, "ghost", width=264).pack(padx=18, pady=(4, 0))
        self.q.bind("<KeyRelease>", lambda e: self.load())

    def refresh(self):
        self.depts = {d["name"]: d["id"] for d in self.app.depts.all()}
        names = list(self.depts)
        self.flt.configure(values=["All departments"] + names)
        self.f_dept.configure(values=names)
        if names and self.f_dept.get() not in names:
            self.f_dept.set(names[0])
        self.load()

    def load(self):
        rows = self.app.students.search(self.q.get(), self.depts.get(self.flt.get()))
        self.table.load([(str(r["id"]), (r["id"], r["name"], f"Year {r['year']}", r["department"],
                                         r["email"], f"{r['gpa']:.2f}"), None) for r in rows])

    def on_select(self, iid):
        if not iid:
            return
        s = self.app.repo.get_student(int(iid))
        self.sel = s["id"]
        for w, v in ((self.f_name, s["name"]), (self.f_email, s["email"])):
            w.delete(0, "end")
            w.insert(0, v)
        self.f_year.set(str(s["year"]))
        self.f_dept.set(s["department"])

    def values(self):
        return (self.f_name.get(), self.f_year.get(), self.depts.get(self.f_dept.get()), self.f_email.get())

    def add(self):
        ok, _ = self.app.run(lambda: self.app.students.add(*self.values()), "Student added")
        if ok:
            self.clear()
            self.load()

    def update(self):
        if not self.sel:
            return self.app.toast.show("Select a student from the table first", "warn")
        ok, _ = self.app.run(lambda: self.app.students.update(self.sel, *self.values()), "Student updated")
        if ok:
            self.load()

    def delete(self):
        if not self.sel:
            return self.app.toast.show("Select a student from the table first", "warn")
        if messagebox.askyesno("Delete student", "Delete this student and all of their enrollments?"):
            ok, _ = self.app.run(lambda: self.app.students.delete(self.sel), "Student deleted")
            if ok:
                self.clear()
                self.load()

    def clear(self):
        self.sel = None
        self.f_name.delete(0, "end")
        self.f_email.delete(0, "end")
        self.table.clear_selection()

    def export(self):
        path = self.save_dialog("students.csv", ".csv")
        if path:
            rows = self.app.students.search(self.q.get(), self.depts.get(self.flt.get()))
            self.app.run(lambda: reports.export_csv(path, ["ID", "Name", "Year", "Department", "Email", "GPA"],
                         [[r["id"], r["name"], r["year"], r["department"], r["email"], r["gpa"]] for r in rows]),
                         "Students exported")


# ------------------------------------------------------------------ Courses
class CoursesPage(Page):
    title, subtitle = "Courses", "Catalog, capacity, prerequisites and weekly schedule"

    def __init__(self, app):
        super().__init__(app)
        self.sel, self.depts = None, {}
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 10))
        self.q = entry(bar, "Search by code or title", width=300)
        self.q.pack(side="left")
        b = button(bar, "Export CSV", self.export, "ghost")
        b.pack(side="right")
        self.gate(b, "reports.export")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        self.table = DataTable(body, [("code", "Code", 70, "center"), ("title", "Title", 190, "w"),
                                      ("cr", "Cr", 40, "center"), ("dept", "Department", 150, "w"),
                                      ("pre", "Prereq", 70, "center"), ("time", "Schedule", 100, "center"),
                                      ("seats", "Seats", 70, "center")], on_select=self.on_select)
        self.table.pack(side="left", fill="both", expand=True)
        form = card(body, width=300)
        form.pack(side="right", fill="y", padx=(14, 0))
        form.pack_propagate(False)
        label(form, "Course details", font=T.F_H2, anchor="w").pack(anchor="w", padx=18, pady=(16, 0))
        self.f_code = field(form, "Code (e.g. CS101)", entry(form))
        self.f_title = field(form, "Title", entry(form))
        two = ctk.CTkFrame(form, fg_color="transparent")
        two.pack(fill="x", padx=18, pady=(10, 0))
        left, right = ctk.CTkFrame(two, fg_color="transparent"), ctk.CTkFrame(two, fg_color="transparent")
        left.pack(side="left", expand=True, fill="x", padx=(0, 5))
        right.pack(side="left", expand=True, fill="x", padx=(5, 0))
        label(left, "Credits", muted=True, font=T.F_SMALL, anchor="w").pack(fill="x")
        self.f_cr = menu(left, [str(i) for i in range(1, 7)], width=120)
        self.f_cr.pack(fill="x")
        label(right, "Capacity", muted=True, font=T.F_SMALL, anchor="w").pack(fill="x")
        self.f_cap = entry(right)
        self.f_cap.pack(fill="x")
        self.f_dept = field(form, "Department", menu(form, [""], width=260))
        self.f_pre = field(form, "Prerequisite", menu(form, ["None"], width=260))
        three = ctk.CTkFrame(form, fg_color="transparent")
        three.pack(fill="x", padx=18, pady=(10, 0))
        self.f_day = menu(three, list(DAYS), width=110)
        self.f_day.pack(side="left")
        self.f_slot = menu(three, list(SLOTS), width=110)
        self.f_slot.pack(side="right")
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(18, 6))
        for text, cmd, kind in (("Add", self.add, "primary"), ("Update", self.update, "ghost"),
                                ("Delete", self.delete, "danger")):
            b = button(row, text, cmd, kind, width=75)
            b.pack(side="left", padx=(0, 6))
            self.gate(b, "courses.manage")
        self.q.bind("<KeyRelease>", lambda e: self.load())

    def refresh(self):
        self.depts = {d["name"]: d["id"] for d in self.app.depts.all()}
        self.f_dept.configure(values=list(self.depts))
        if self.depts and self.f_dept.get() not in self.depts:
            self.f_dept.set(next(iter(self.depts)))
        self.f_pre.configure(values=["None"] + [c["code"] for c in self.app.courses.search()])
        self.load()

    def load(self):
        rows = self.app.courses.search(self.q.get())
        self.table.load([(r["code"], (r["code"], r["title"], r["credits"], r["department"],
                                      r["prereq_code"] or "-", f"{r['day']} {r['slot']}",
                                      f"{r['enrolled']}/{r['capacity']}"),
                          "full" if r["enrolled"] >= r["capacity"] else None) for r in rows])

    def on_select(self, code):
        if not code:
            return
        c = self.app.repo.get_course(code)
        self.sel = code
        for w, v in ((self.f_code, c["code"]), (self.f_title, c["title"]), (self.f_cap, c["capacity"])):
            w.delete(0, "end")
            w.insert(0, str(v))
        self.f_cr.set(str(c["credits"]))
        self.f_dept.set(c["department"])
        self.f_pre.set(c["prereq_code"] or "None")
        self.f_day.set(c["day"])
        self.f_slot.set(c["slot"])

    def values(self):
        return dict(code=self.f_code.get(), title=self.f_title.get(), credits=self.f_cr.get(),
                    capacity=self.f_cap.get(), department_id=self.depts.get(self.f_dept.get()),
                    prereq_code=self.f_pre.get(), day=self.f_day.get(), slot=self.f_slot.get())

    def add(self):
        ok, _ = self.app.run(lambda: self.app.courses.add(**self.values()), "Course added")
        if ok:
            self.refresh()

    def update(self):
        if not self.sel:
            return self.app.toast.show("Select a course from the table first", "warn")
        ok, _ = self.app.run(lambda: self.app.courses.update(**{**self.values(), "code": self.sel}),
                             "Course updated")
        if ok:
            self.load()

    def delete(self):
        if not self.sel:
            return self.app.toast.show("Select a course from the table first", "warn")
        if messagebox.askyesno("Delete course", f"Delete course {self.sel}?"):
            ok, _ = self.app.run(lambda: self.app.courses.delete(self.sel), "Course deleted")
            if ok:
                self.sel = None
                self.refresh()

    def export(self):
        path = self.save_dialog("courses.csv", ".csv")
        if path:
            rows = self.app.courses.search(self.q.get())
            self.app.run(lambda: reports.export_csv(
                path, ["Code", "Title", "Credits", "Department", "Prereq", "Day", "Slot", "Enrolled", "Capacity"],
                [[r["code"], r["title"], r["credits"], r["department"], r["prereq_code"] or "", r["day"],
                  r["slot"], r["enrolled"], r["capacity"]] for r in rows]), "Courses exported")


# ------------------------------------------------------------------ Enrollments
class EnrollmentsPage(Page):
    title, subtitle = "Enrollments", "Enroll or drop courses - every rule is checked before saving"

    def __init__(self, app):
        super().__init__(app)
        self.students = {}
        top = card(self)
        top.pack(fill="x", pady=(0, 12))
        label(top, "Student", muted=True, font=T.F_SMALL).pack(side="left", padx=(18, 8), pady=14)
        self.stu = menu(top, [""], command=lambda v: self.load(), width=260)
        self.stu.pack(side="left", pady=14)
        self.sem = label(top, "", font=T.F_BOLD, text_color=T.PRIMARY)
        self.sem.pack(side="left", padx=24)
        self.meter_text = label(top, "", font=T.F_BOLD)
        self.meter_text.pack(side="right", padx=18)
        self.meter = ctk.CTkProgressBar(top, width=170, height=10, fg_color=T.SOFT, progress_color=T.PRIMARY)
        self.meter.pack(side="right")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        left = ctk.CTkFrame(body, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True)
        self.table = DataTable(left, [("code", "Code", 70, "center"), ("title", "Title", 200, "w"),
                                      ("cr", "Cr", 40, "center"), ("time", "Schedule", 100, "center"),
                                      ("seats", "Seats", 70, "center"), ("status", "Status", 90, "center")])
        self.table.pack(fill="both", expand=True)
        row = ctk.CTkFrame(left, fg_color="transparent")
        row.pack(fill="x", pady=(10, 0))
        self.b_enroll = button(row, "Enroll in selected", self.enroll, width=170)
        self.b_drop = button(row, "Drop selected", self.drop, "danger", width=140)
        self.b_enroll.pack(side="left")
        self.b_drop.pack(side="left", padx=10)
        self.gate(self.b_enroll, "enroll.manage")
        self.gate(self.b_drop, "enroll.manage")
        self.grid_card = card(body, width=420)
        self.grid_card.pack(side="right", fill="y", padx=(14, 0))
        self.grid_card.pack_propagate(False)
        label(self.grid_card, "Weekly timetable", font=T.F_H2, anchor="w").pack(anchor="w", padx=18, pady=(16, 6))
        self.grid = ctk.CTkFrame(self.grid_card, fg_color="transparent")
        self.grid.pack(fill="x", padx=14)
        label(self.grid_card, "Teal = enrolled · soft = free slot", muted=True, font=T.F_SMALL).pack(pady=10)

    def refresh(self):
        self.students = {f"{s['id']} · {s['name']}": s["id"] for s in self.app.students.search()}
        keys = list(self.students)
        self.stu.configure(values=keys or [""])
        if self.stu.get() not in self.students and keys:
            self.stu.set(keys[0])
        self.sem.configure(text=self.app.reg.semester)
        self.load()

    def sid(self):
        return self.students.get(self.stu.get())

    def load(self):
        sid = self.sid()
        tags = {"Full": "full", "Prereq": "warn", "Enrolled": "ok", "Open": None}
        self.table.load([(c["code"], (c["code"], c["title"], c["credits"], f"{c['day']} {c['slot']}",
                                      f"{c['enrolled']}/{c['capacity']}", c["status"]), tags[c["status"]])
                         for c in self.app.reg.catalog(sid)])
        total = self.app.reg.credits_for(sid) if sid else 0
        self.meter.set(min(total / MAX_CREDITS, 1))
        self.meter_text.configure(text=f"{total} of {MAX_CREDITS} credits  ")
        for w in self.grid.winfo_children():
            w.destroy()
        tt = self.app.reg.timetable(sid) if sid else {}
        for j, slot in enumerate(SLOTS):
            label(self.grid, slot, muted=True, font=T.F_SMALL).grid(row=0, column=j + 1, pady=4)
        for i, day in enumerate(DAYS):
            label(self.grid, day, muted=True, font=T.F_SMALL).grid(row=i + 1, column=0, padx=(0, 6))
            for j, slot in enumerate(SLOTS):
                e = tt.get((day, slot))
                ctk.CTkLabel(self.grid, text=e["course_code"] if e else "", width=96, height=42, corner_radius=10,
                             fg_color=T.PRIMARY if e else T.SOFT, text_color="white", font=T.F_BOLD
                             ).grid(row=i + 1, column=j + 1, padx=3, pady=3)

    def act(self, fn, ok_text):
        code = self.table.selected()
        if not code:
            return self.app.toast.show("Select a course from the table first", "warn")
        ok, _ = self.app.run(lambda: fn(self.sid(), code), ok_text)
        if ok:
            self.load()

    def enroll(self):
        self.act(self.app.reg.enroll, "Enrolled successfully")

    def drop(self):
        self.act(self.app.reg.drop, "Course dropped")


# ------------------------------------------------------------------ Grades
class GradesPage(Page):
    title, subtitle = "Grades & Transcript", "Record marks (0-100), see the GPA and export the transcript"

    def __init__(self, app):
        super().__init__(app)
        self.students = {}
        top = card(self)
        top.pack(fill="x", pady=(0, 12))
        label(top, "Student", muted=True, font=T.F_SMALL).pack(side="left", padx=(18, 8), pady=14)
        self.stu = menu(top, [""], command=lambda v: self.load(), width=260)
        self.stu.pack(side="left", pady=14)
        self.gpa = label(top, "GPA -", font=T.F_H2, text_color=T.PRIMARY)
        self.gpa.pack(side="left", padx=26)
        self.cred = label(top, "", muted=True)
        self.cred.pack(side="left")
        for text, cmd in (("PDF", self.pdf), ("CSV", self.csv)):
            b = button(top, f"Export {text}", cmd, "ghost", width=100)
            b.pack(side="right", padx=(0, 14))
            self.gate(b, "reports.export")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        self.table = DataTable(body, [("sem", "Semester", 100, "center"), ("code", "Code", 70, "center"),
                                      ("title", "Title", 220, "w"), ("cr", "Cr", 40, "center"),
                                      ("mark", "Mark", 60, "center"), ("grade", "Grade", 60, "center")])
        self.table.pack(side="left", fill="both", expand=True)
        form = card(body, width=300)
        form.pack(side="right", fill="y", padx=(14, 0))
        form.pack_propagate(False)
        label(form, "Record a mark", font=T.F_H2, anchor="w").pack(anchor="w", padx=18, pady=(16, 0))
        self.f_course = field(form, "Course (current semester)", menu(form, [""], width=260))
        self.f_mark = field(form, "Mark (0-100)", entry(form))
        b = button(form, "Save mark", self.record, width=264)
        b.pack(padx=18, pady=(18, 8))
        self.gate(b, "grades.record")
        label(form, "Scale:  A 90+  ·  B 80+  ·  C 70+\nD 50+  ·  F below 50", muted=True,
              font=T.F_SMALL, justify="left").pack(padx=18, pady=10, anchor="w")

    def refresh(self):
        self.students = {f"{s['id']} · {s['name']}": s["id"] for s in self.app.students.search()}
        keys = list(self.students)
        self.stu.configure(values=keys or [""])
        if self.stu.get() not in self.students and keys:
            self.stu.set(keys[0])
        self.load()

    def sid(self):
        return self.students.get(self.stu.get())

    def load(self):
        sid = self.sid()
        rows = self.app.grades.transcript(sid) if sid else []
        self.table.load([(str(r["id"]), (r["semester"], r["course_code"], r["title"], r["credits"],
                                         "" if r["mark"] is None else f"{r['mark']:g}", r["grade"] or "-"),
                          "full" if r["grade"] == "F" else None) for r in rows])
        self.gpa.configure(text=f"GPA {self.app.grades.gpa(sid):.2f}" if sid else "GPA -")
        self.cred.configure(text=f"{self.app.grades.credits_earned(sid)} credits earned" if sid else "")
        sem = self.app.reg.semester
        codes = [r["course_code"] for r in self.app.repo.active_enrollments(sid, sem)] if sid else []
        self.f_course.configure(values=codes or ["(no enrollments)"])
        self.f_course.set(codes[0] if codes else "(no enrollments)")

    def record(self):
        ok, grade = self.app.run(lambda: self.app.grades.record_mark(self.sid(), self.f_course.get(),
                                                                      self.f_mark.get()), None)
        if ok:
            self.app.toast.show(f"Mark saved - grade {grade}")
            self.f_mark.delete(0, "end")
            self.load()

    def _data(self):
        sid = self.sid()
        if not sid:
            self.app.toast.show("Choose a student first", "warn")
            return None, [], None
        return self.app.repo.get_student(sid), self.app.grades.transcript(sid), sid

    def csv(self):
        stu, rows, sid = self._data()
        if not sid:
            return
        path = self.save_dialog(f"transcript_{sid}.csv", ".csv")
        if path:
            self.app.run(lambda: reports.export_csv(path, reports.TRANSCRIPT_HEADERS,
                                                    reports.transcript_table(rows)), "Transcript CSV exported")

    def pdf(self):
        stu, rows, sid = self._data()
        if not sid:
            return
        path = self.save_dialog(f"transcript_{sid}.pdf", ".pdf")
        if path:
            self.app.run(lambda: reports.export_transcript_pdf(
                path, stu, rows, self.app.grades.gpa(sid), self.app.grades.credits_earned(sid)),
                "Transcript PDF exported")


# ------------------------------------------------------------------ Settings
class SettingsPage(Page):
    title, subtitle = "Settings", "Departments, the current semester and staff accounts"

    def __init__(self, app):
        super().__init__(app)
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        self.table = DataTable(body, [("name", "Department", 260, "w"), ("st", "Students", 90, "center"),
                                      ("co", "Courses", 90, "center")])
        self.table.pack(side="left", fill="both", expand=True)
        col = ctk.CTkScrollableFrame(body, width=300, fg_color="transparent")
        col.pack(side="right", fill="y", padx=(14, 0))
        dep = card(col)
        dep.pack(fill="x", pady=(0, 12))
        label(dep, "New department", font=T.F_H2, anchor="w").pack(anchor="w", padx=18, pady=(16, 0))
        self.f_name = field(dep, "Name", entry(dep))
        b = button(dep, "Add department", self.add, width=250)
        b.pack(padx=18, pady=(16, 18))
        self.gate(b, "departments.manage")
        sem = card(col)
        sem.pack(fill="x", pady=(0, 12))
        label(sem, "Current semester", font=T.F_H2, anchor="w").pack(anchor="w", padx=18, pady=(16, 0))
        self.s_name = field(sem, "Semester name", entry(sem, "e.g. Spring 2027"))
        self.s_start = field(sem, "Start date (YYYY-MM-DD)", entry(sem, "e.g. 2027-02-14"))
        b2 = button(sem, "Save semester", self.save_sem, width=250)
        b2.pack(padx=18, pady=(16, 8))
        self.gate(b2, "settings.manage")
        label(sem, "A new semester name starts a new term: seats and timetables are counted per semester. "
                   "Courses can be dropped during the first 2 weeks after the start date.",
              muted=True, font=T.F_SMALL, justify="left", wraplength=250).pack(padx=18, pady=(0, 16))
        acc = card(col)
        acc.pack(fill="x")
        label(acc, "Staff accounts", font=T.F_H2, anchor="w").pack(anchor="w", padx=18, pady=(16, 0))
        self.a_user = field(acc, "Username", entry(acc, "e.g. mohamed"))
        self.a_pass = field(acc, "Password", entry(acc, "8+ characters, letters + numbers", show="•"))
        self.a_pass2 = field(acc, "Confirm password", entry(acc, "", show="•"))
        b3 = button(acc, "Add account", self.add_account, width=250)
        b3.pack(padx=18, pady=(16, 8))
        self.gate(b3, "users.manage")
        self.a_list = label(acc, "", muted=True, font=T.F_SMALL, justify="left", wraplength=250)
        self.a_list.pack(padx=18, pady=(0, 16), anchor="w")

    def refresh(self):
        self.table.load([(str(d["id"]), (d["name"], d["students"], d["courses"]), None)
                         for d in self.app.depts.all()])
        name, start = self.app.settings.current()
        for w, v in ((self.s_name, name), (self.s_start, start)):
            w.delete(0, "end")
            w.insert(0, v or "")
        self.a_list.configure(text="Accounts: " + ", ".join(self.app.auth.usernames()))

    def add(self):
        ok, _ = self.app.run(lambda: self.app.depts.add(self.f_name.get()), "Department added")
        if ok:
            self.f_name.delete(0, "end")
            self.refresh()

    def save_sem(self):
        ok, _ = self.app.run(lambda: self.app.settings.set_semester(self.s_name.get(), self.s_start.get()),
                             "Semester saved")
        if ok:
            self.refresh()

    def add_account(self):
        ok, _ = self.app.run(lambda: self.app.auth.create_account(
            self.a_user.get(), self.a_pass.get(), self.a_pass2.get(), session=self.app.session), "Account added")
        if ok:
            for w in (self.a_user, self.a_pass, self.a_pass2):
                w.delete(0, "end")
            self.refresh()

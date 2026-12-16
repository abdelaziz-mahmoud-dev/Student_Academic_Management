"""UI tier - main window: first-run account setup, login, shell with centered horizontal navigation."""
import customtkinter as ctk

from logic.exceptions import ValidationError
from logic.services import (AuthService, CourseService, DepartmentService, GradeService,
                            RegistrationService, SettingsService, StudentService)
from . import theme as T
from .branding import FAC_EN, UNI_EN, LoginCanvas, brand_logos
from .pages import (CoursesPage, DashboardPage, EnrollmentsPage, GradesPage, SettingsPage,
                    StudentsPage)
from .widgets import Toast, button, card, entry, label, setup_style

NAV = [("Dashboard", DashboardPage), ("Students", StudentsPage), ("Courses", CoursesPage),
       ("Enrollments", EnrollmentsPage), ("Grades", GradesPage), ("Settings", SettingsPage)]


class App(ctk.CTk):
    def __init__(self, repo):
        super().__init__()
        ctk.set_appearance_mode("light")
        self.repo, self.auth, self.session = repo, AuthService(repo), None
        self.title(f"{UNI_EN} - {FAC_EN} - Student Academic Management")
        self.geometry("1320x800")
        self.minsize(1240, 720)
        self.configure(fg_color=T.BG)
        setup_style()
        self.stage = ctk.CTkFrame(self, fg_color=T.BG)
        self.stage.pack(fill="both", expand=True)
        self.toast = Toast(self)
        self.show_login()

    # ---------- helpers ----------
    def clear(self):
        for w in self.stage.winfo_children():
            w.destroy()

    def run(self, fn, ok_text=None):
        """Run a service call; show a toast for success / warning / error. Returns (ok, result)."""
        try:
            result = fn()
        except ValidationError as e:
            self.toast.show(e.message, "error")
            return False, None
        except Exception as e:                      # never crash the window
            self.toast.show(f"Unexpected error: {e}", "error")
            return False, None
        if isinstance(result, list) and result and all(isinstance(x, str) for x in result):
            self.toast.show(f"{ok_text or 'Done'} · {result[0]}", "warn")
        elif ok_text:
            self.toast.show(ok_text)
        return True, result

    def _front_card(self, width, height):
        self.clear()
        canvas = LoginCanvas(self.stage)
        canvas.pack(fill="both", expand=True)
        box = card(canvas, width=width, height=height)
        box.pack_propagate(False)
        canvas.attach(box)
        return box

    # ---------- login / first-run setup ----------
    def show_login(self):
        self.session = None
        if not self.auth.has_users():
            return self.show_setup()
        box = self._front_card(420, 320)
        label(box, "Sign in", font=T.F_TITLE, anchor="w").pack(anchor="w", padx=34, pady=(30, 2))
        label(box, "Use your staff account to continue", muted=True, anchor="w").pack(anchor="w", padx=34)
        self.u = entry(box, "Username")
        self.u.pack(fill="x", padx=34, pady=(22, 10))
        self.p = entry(box, "Password", show="•")
        self.p.pack(fill="x", padx=34)
        self.p.bind("<Return>", lambda e: self.do_login())
        self.u.bind("<Return>", lambda e: self.p.focus())
        button(box, "Sign in", self.do_login, width=352).pack(padx=34, pady=24)
        self.u.focus()

    def do_login(self):
        ok, session = self.run(lambda: self.auth.login(self.u.get(), self.p.get()))
        if ok:
            self.session = session
            self.show_shell()

    def show_setup(self):
        box = self._front_card(440, 420)
        label(box, "Create your account", font=T.F_TITLE, anchor="w").pack(anchor="w", padx=34, pady=(30, 2))
        label(box, "First launch: choose the username and password you will use to sign in.",
              muted=True, anchor="w", justify="left", wraplength=372).pack(anchor="w", padx=34)
        self.u = entry(box, "Username (e.g. aziz)")
        self.u.pack(fill="x", padx=34, pady=(20, 10))
        self.p = entry(box, "Password (8+ characters, letters and numbers)", show="•")
        self.p.pack(fill="x", padx=34)
        self.p2 = entry(box, "Confirm password", show="•")
        self.p2.pack(fill="x", padx=34, pady=(10, 0))
        self.p2.bind("<Return>", lambda e: self.do_setup())
        button(box, "Create account", self.do_setup, width=372).pack(padx=34, pady=24)
        self.u.focus()

    def do_setup(self):
        ok, _ = self.run(lambda: self.auth.create_account(self.u.get(), self.p.get(), self.p2.get()))
        if ok:
            ok, session = self.run(lambda: self.auth.login(self.u.get(), self.p.get()), "Account created")
            if ok:
                self.session = session
                self.show_shell()

    # ---------- main shell ----------
    def show_shell(self):
        s = self.session
        self.students = StudentService(self.repo, s)
        self.courses = CourseService(self.repo, s)
        self.reg = RegistrationService(self.repo, s)
        self.grades = GradeService(self.repo, s)
        self.depts = DepartmentService(self.repo, s)
        self.settings = SettingsService(self.repo, s)
        self.clear()
        bar = ctk.CTkFrame(self.stage, fg_color="white", corner_radius=0, height=72)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        brand = ctk.CTkFrame(bar, fg_color="transparent")
        brand.pack(side="left", padx=(18, 0))
        brand_logos(brand, 44).pack(side="left")
        txt = ctk.CTkFrame(brand, fg_color="transparent")
        txt.pack(side="left", padx=10)
        label(txt, UNI_EN, font=(T.FONT, 14, "bold"), anchor="w").pack(anchor="w")
        label(txt, "Faculty of Computers & AI", muted=True, font=(T.FONT, 11), anchor="w").pack(anchor="w")
        button(bar, "Logout", self.show_login, "ghost", width=90).pack(side="right", padx=(10, 22))
        label(bar, s.username, font=T.F_BOLD).pack(side="right")
        nav = ctk.CTkFrame(bar, fg_color="transparent")          # exactly in the middle of the bar
        nav.place(relx=0.5, rely=0.5, anchor="center")
        self.nav_buttons = {}
        for name, _ in NAV:
            b = ctk.CTkButton(nav, text=name, width=100, height=38, corner_radius=19, font=T.F_BOLD,
                              fg_color="transparent", text_color=T.MUTED, hover_color=T.SOFT,
                              command=lambda n=name: self.go(n))
            b.pack(side="left", padx=3)
            self.nav_buttons[name] = b
        ctk.CTkFrame(self.stage, fg_color=T.BORDER, height=1, corner_radius=0).pack(fill="x")
        self.content = ctk.CTkFrame(self.stage, fg_color=T.BG)
        self.content.pack(fill="both", expand=True, padx=28, pady=22)
        self.pages, self.current = {}, None
        self.go("Dashboard")

    def go(self, name):
        if self.current:
            self.pages[self.current].pack_forget()
        if name not in self.pages:
            self.pages[name] = dict(NAV)[name](self)
        for n, b in self.nav_buttons.items():
            on = n == name
            b.configure(fg_color=T.PRIMARY if on else "transparent", text_color="white" if on else T.MUTED)
        self.current = name
        self.pages[name].pack(fill="both", expand=True)
        self.pages[name].refresh()

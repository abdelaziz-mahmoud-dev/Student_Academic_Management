import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from . import theme as T


def setup_style():
    st = ttk.Style()
    st.theme_use("clam")
    st.configure("Treeview", background="white", fieldbackground="white", foreground=T.TEXT,
                 rowheight=34, borderwidth=0, font=(T.FONT, 11))
    st.configure("Treeview.Heading", background=T.SOFT, foreground=T.TEXT, relief="flat",
                 font=(T.FONT, 11, "bold"), padding=(8, 9))
    st.map("Treeview", background=[("selected", T.PRIMARY)], foreground=[("selected", "white")])
    st.map("Treeview.Heading", background=[("active", T.SOFT)])
    st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    st.configure("Vertical.TScrollbar", background=T.SOFT, troughcolor="white", borderwidth=0,
                 arrowsize=0, relief="flat")


def card(master, **kw):
    return ctk.CTkFrame(master, fg_color=T.CARD, corner_radius=16, border_width=1,
                        border_color=T.BORDER, **kw)


def button(master, text, command, kind="primary", width=120):
    styles = {"primary": dict(fg_color=T.PRIMARY, hover_color=T.PRIMARY_HOVER, text_color="white"),
              "ghost": dict(fg_color=T.SOFT, hover_color=T.HOVER_SOFT, text_color=T.DEEP,
                            border_width=2, border_color=T.PRIMARY),
              "danger": dict(fg_color="#FBEDED", hover_color="#F3D3D3", text_color="#A94B4B",
                             border_width=2, border_color=T.DANGER)}
    return ctk.CTkButton(master, text=text, command=command, width=width, height=36,
                         corner_radius=10, font=T.F_BOLD, **styles[kind])


def label(master, text, muted=False, font=T.F_BODY, **kw):
    kw.setdefault("text_color", T.MUTED if muted else T.TEXT)
    return ctk.CTkLabel(master, text=text, font=font, **kw)


def entry(master, placeholder="", show=None, **kw):
    return ctk.CTkEntry(master, placeholder_text=placeholder, show=show, height=38, corner_radius=10, border_width=2,
                        border_color=T.INPUT_BORDER, fg_color="#FBFCFB", text_color=T.TEXT, font=T.F_BODY, **kw)


def menu(master, values, command=None, width=200):
    return ctk.CTkOptionMenu(master, values=values or [""], command=command, width=width, height=36,
                             corner_radius=10, fg_color=T.SOFT, button_color=T.PRIMARY,
                             button_hover_color=T.PRIMARY_HOVER, text_color=T.TEXT, font=T.F_BODY,
                             dropdown_fg_color="white", dropdown_text_color=T.TEXT,
                             dropdown_hover_color=T.SOFT, dropdown_font=T.F_BODY)


def field(parent, text, widget):
    """Stack a small caption above a widget inside a form card."""
    label(parent, text, muted=True, font=T.F_SMALL, anchor="w").pack(fill="x", padx=18, pady=(10, 2))
    widget.pack(fill="x", padx=18)
    return widget


class Toast(ctk.CTkFrame):
    COLORS = {"ok": ("#E1F0E8", "#2F6B4F"), "warn": ("#FBF0DA", "#8A6414"), "error": ("#F7E1E1", "#9A3E3E")}

    def __init__(self, master):
        super().__init__(master, corner_radius=12, border_width=1)
        self.lbl = ctk.CTkLabel(self, text="", font=T.F_BOLD)
        self.lbl.pack(padx=20, pady=10)
        self._job = None

    def show(self, msg, kind="ok"):
        bg, fg = self.COLORS[kind]
        self.configure(fg_color=bg, border_color=fg)
        self.lbl.configure(text=msg, text_color=fg)
        self.place(relx=0.5, rely=0.97, anchor="s")
        self.lift()
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(4200, self.place_forget)


class DataTable(ctk.CTkFrame):
    """Styled Treeview. columns = [(key, title, width, anchor)]"""

    def __init__(self, master, columns, on_select=None):
        super().__init__(master, fg_color="white", corner_radius=16, border_width=1, border_color=T.BORDER)
        self.tree = ttk.Treeview(self, columns=[c[0] for c in columns], show="headings", selectmode="browse")
        for key, title, width, anchor in columns:
            self.tree.heading(key, text=title, anchor=anchor)
            self.tree.column(key, width=width, anchor=anchor, stretch=True)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        sb.pack(side="right", fill="y", pady=8, padx=(0, 4))
        self.tree.tag_configure("alt", background=T.ROW_ALT)
        self.tree.tag_configure("full", background=T.ROW_FULL)
        self.tree.tag_configure("warn", background=T.ROW_WARN)
        self.tree.tag_configure("ok", background=T.ROW_OK)
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", lambda e: on_select(self.selected()))

    def load(self, rows):
        """rows = [(iid, values, tag_or_None)]"""
        keep = self.selected()
        self.tree.delete(*self.tree.get_children())
        for i, (iid, values, tag) in enumerate(rows):
            self.tree.insert("", "end", iid=iid, values=values, tags=(tag or ("alt" if i % 2 else ""),))
        if keep and self.tree.exists(keep):
            self.tree.selection_set(keep)

    def selected(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def clear_selection(self):
        self.tree.selection_remove(self.tree.selection())


class StatCard(ctk.CTkFrame):
    def __init__(self, master, title, accent=T.PRIMARY):
        super().__init__(master, fg_color=T.CARD, corner_radius=16, border_width=1, border_color=T.BORDER)
        ctk.CTkFrame(self, width=6, height=46, fg_color=accent, corner_radius=3).pack(side="left", padx=(16, 4), pady=18)
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.pack(side="left", padx=10, pady=14)
        label(box, title, muted=True, font=T.F_SMALL, anchor="w").pack(anchor="w")
        self.value = ctk.CTkLabel(box, text="-", font=T.F_BIG, text_color=T.TEXT)
        self.value.pack(anchor="w")

    def set(self, v):
        self.value.configure(text=str(v))

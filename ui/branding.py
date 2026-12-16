"""Benha University / Faculty of Computers and AI identity: names, logos and the paper-style login background.
Logo and swoosh images live in assets/ (cut from the faculty's official letterhead)."""
import tkinter as tk
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageTk

from . import theme as T

UNI_EN = "Benha University"
FAC_EN = "Faculty of Computers & Artificial Intelligence"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
LETTER_BLUE = "#2F6FE8"
_cache = {}


def asset(name):
    if name not in _cache:
        try:
            _cache[name] = Image.open(ASSETS / name).convert("RGBA")
        except (OSError, ValueError):
            _cache[name] = None
    return _cache[name]


def scaled(name, height):
    img = asset(name)
    if img is None:
        return None
    r = height / img.height
    return img.resize((max(1, int(img.width * r)), max(1, int(height))), Image.LANCZOS)


def brand_logos(parent, height=44):
    """The two logos side by side for the top bar (falls back to a 'BU' badge if assets are missing)."""
    box = ctk.CTkFrame(parent, fg_color="transparent")
    shown = False
    for name in ("fcai_logo.png", "benha_logo.png"):
        img = asset(name)
        if img is not None:
            w = int(img.width * height / img.height)
            ctk.CTkLabel(box, text="", image=ctk.CTkImage(light_image=img, size=(w, height))).pack(side="left", padx=2)
            shown = True
    if not shown:
        ctk.CTkLabel(box, text="BU", width=height, height=height, corner_radius=12, fg_color=T.PRIMARY,
                     text_color="white", font=(T.FONT, int(height * 0.42), "bold")).pack(side="left")
    return box


class LoginCanvas(tk.Canvas):
    """White page like the faculty letterhead: logos, blue line, blue swooshes in two corners, card in the middle.
    The card is placed with create_window (raw pixels) so Windows display scaling can never push it off-centre."""

    def __init__(self, master):
        super().__init__(master, bg="white", highlightthickness=0, bd=0)
        self.box, self._refs = None, []
        self.bind("<Configure>", self._draw)

    def attach(self, box):
        self.box = box

    def _put(self, pil, x, y, anchor):
        if pil is None:
            return
        ph = ImageTk.PhotoImage(pil)
        self._refs.append(ph)
        self.create_image(x, y, image=ph, anchor=anchor)

    def _draw(self, e):
        w, h = e.width, e.height
        if w < 200 or h < 200:
            return
        s = max(1.0, self.winfo_fpixels("1i") / 96)
        self.delete("all")
        self._refs = []
        cx, lh = w / 2, int(84 * s)
        logo_y = 22 * s
        cap_y = logo_y + lh + 16 * s
        line_y = cap_y + 22 * s
        sw_h = int(min(0.46 * h, 430 * s))
        # blue line first, so the swoosh (drawn after) covers its end, like on the letterhead
        self.create_rectangle(0, line_y, w - sw_h * 0.55, line_y + 6 * s, fill=LETTER_BLUE, outline="")
        self._put(scaled("swoosh_tr.png", sw_h), w, 0, "ne")
        self._put(scaled("swoosh_bl.png", sw_h), 0, h, "sw")

        fcai_img = scaled("fcai_logo.png", lh)
        benha_img = scaled("benha_logo.png", lh)

        # توسيط شعار الكلية فوق نص "Faculty of Computers & Artificial Intelligence" بالظبط
        left_margin = 24 * s
        fcai_cx = left_margin + 135 * s
        self._put(fcai_img, fcai_cx, logo_y, "n")
        self.create_text(fcai_cx, cap_y, text=FAC_EN, fill=LETTER_BLUE, font=(T.FONT, 10, "bold"), anchor="n")

        right_edge = w - sw_h * 0.55 - 125 * s
        benha_w = benha_img.width if benha_img is not None else lh
        benha_cx = right_edge - benha_w / 2
        self._put(benha_img, benha_cx, logo_y, "n")
        self.create_text(benha_cx, cap_y, text=UNI_EN, fill=LETTER_BLUE, font=(T.FONT, 10, "bold"), anchor="n")

        title_y = line_y + 50 * s
        self.create_text(cx, title_y, text="Student Academic Management", fill=T.DEEP, font=(T.FONT, 24, "bold"))
        if self.box is not None:
            top = title_y + 30 * s
            bh = self.box.winfo_reqheight()
            cy = max(top + bh / 2 + 8 * s, (top + h) / 2)
            self.create_window(cx, cy, window=self.box, anchor="center")
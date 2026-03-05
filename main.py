import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.colorchooser import askcolor
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import (
    SquareModuleDrawer,
    GappedSquareModuleDrawer,
    CircleModuleDrawer,
    RoundedModuleDrawer,
    VerticalBarsDrawer,
    HorizontalBarsDrawer,
)
from qrcode.image.styles.colormasks import (
    SolidFillColorMask,
    RadialGradiantColorMask,
    SquareGradiantColorMask,
    HorizontalGradiantColorMask,
    VerticalGradiantColorMask,
)
from PIL import Image, ImageTk
import os

# ── Theme ──────────────────────────────────────────────────────────────
BG       = "#0f0f1a"
CARD     = "#1a1a2e"
CARD2    = "#16213e"
ACCENT   = "#7c3aed"
ACCENT2  = "#a855f7"
FG       = "#f1f5f9"
FG_SUB   = "#64748b"
ENTRY_BG = "#0a0a14"
SEP      = "#2a2a4a"
TILE_SEL = "#3b1d6e"
TILE_NRM = "#12122a"

FONT_H1  = ("Segoe UI", 20, "bold")
FONT_H2  = ("Segoe UI", 10, "bold")
FONT_SM  = ("Segoe UI", 9)
FONT_BTN = ("Segoe UI", 10, "bold")

# ── Module style descriptors ───────────────────────────────────────────
STYLES = [
    ("Squares",    "■■\n■■", SquareModuleDrawer),
    ("Rounded",    "▣▣\n▣▣", RoundedModuleDrawer),
    ("Dots",       "●●\n●●", CircleModuleDrawer),
    ("Gapped",     "□□\n□□", GappedSquareModuleDrawer),
    ("V-Bars",     "▐▐\n▐▐", VerticalBarsDrawer),
    ("H-Bars",     "▬▬\n▬▬", HorizontalBarsDrawer),
]

EYE_STYLES = [
    ("Square",   "⬛", SquareModuleDrawer),
    ("Rounded",  "🟪", RoundedModuleDrawer),
    ("Circle",   "⬤",  CircleModuleDrawer),
    ("Gapped",   "⬜", GappedSquareModuleDrawer),
]

FILLS = [
    ("Solid",      "solid"),
    ("Radial",     "radial"),
    ("H-Gradient", "hgrad"),
    ("V-Gradient", "vgrad"),
    ("Square Grad","sgrad"),
]

EC_MAP = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}


def hex_to_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


class StyleTile(tk.Frame):
    """Clickable style tile with icon + label."""
    def __init__(self, parent, label, icon, on_select, **kw):
        super().__init__(parent, bg=TILE_NRM, bd=0, cursor="hand2",
                         highlightthickness=1, highlightbackground=SEP, **kw)
        self.on_select = on_select
        self._selected = False

        tk.Label(self, text=icon, font=("Segoe UI", 16),
                 bg=TILE_NRM, fg=FG).pack(pady=(8, 2))
        tk.Label(self, text=label, font=FONT_SM,
                 bg=TILE_NRM, fg=FG_SUB).pack(pady=(0, 8))

        self.bind("<Button-1>", self._click)
        for w in self.winfo_children():
            w.bind("<Button-1>", self._click)

    def _click(self, _=None):
        self.on_select(self)

    def select(self):
        self._selected = True
        self.config(bg=TILE_SEL, highlightbackground=ACCENT2)
        for w in self.winfo_children():
            w.config(bg=TILE_SEL)

    def deselect(self):
        self._selected = False
        self.config(bg=TILE_NRM, highlightbackground=SEP)
        for w in self.winfo_children():
            w.config(bg=TILE_NRM)


class QRCodeMaker(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("QR Code Maker")
        self.resizable(False, False)
        self.configure(bg=BG)

        self.qr_image    = None
        self.tk_preview  = None
        self.fg1_color   = "#000000"
        self.fg2_color   = "#000000"
        self.bg_color    = "#ffffff"
        self.style_index = 0          # selected STYLES index
        self.eye_index   = 0          # selected EYE_STYLES index
        self.fill_var    = tk.StringVar(value="solid")
        self._style_tiles = []
        self._eye_tiles   = []

        self._build_ui()
        self._center_window()

    # ── UI ────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Header ────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=28, pady=(22, 0))
        tk.Label(hdr, text="QR Code Maker", font=FONT_H1,
                 bg=BG, fg=FG).pack(side="left")

        tk.Label(self, text="Static QR codes — they never expire.",
                 font=FONT_SM, bg=BG, fg=FG_SUB).pack(anchor="w", padx=28)
        tk.Frame(self, bg=SEP, height=1).pack(fill="x", padx=28, pady=(10, 0))

        # ── Body (left + right) ───────────────────────────────────────
        body = tk.Frame(self, bg=BG)
        body.pack(padx=28, pady=18)

        left  = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="y", padx=(0, 18))

        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="y")

        # ════════════════════════════════════════════════════════════
        # LEFT COLUMN
        # ════════════════════════════════════════════════════════════

        # ── Content ───────────────────────────────────────────────────
        self._section(left, "Content / URL")
        self.content_text = tk.Text(
            left, height=4, width=36,
            bg=ENTRY_BG, fg=FG, insertbackground=FG,
            font=("Consolas", 10), relief="flat",
            padx=8, pady=8, wrap="word",
            highlightthickness=1,
            highlightbackground=SEP,
            highlightcolor=ACCENT,
        )
        self.content_text.pack(fill="x", pady=(4, 14))
        self.content_text.insert("1.0", "https://example.com")

        # ── Module Shape ──────────────────────────────────────────────
        self._section(left, "Module Shape")
        grid = tk.Frame(left, bg=BG)
        grid.pack(fill="x", pady=(6, 14))

        for i, (label, icon, _drawer) in enumerate(STYLES):
            tile = StyleTile(grid, label, icon,
                             on_select=lambda t, idx=i: self._select_style(t, idx))
            tile.grid(row=i // 3, column=i % 3, padx=4, pady=4, ipadx=6)
            self._style_tiles.append(tile)
        self._style_tiles[0].select()

        # ── Corner Style ──────────────────────────────────────────────
        self._section(left, "Corner Style")
        eye_grid = tk.Frame(left, bg=BG)
        eye_grid.pack(fill="x", pady=(6, 14))

        for i, (label, icon, _drawer) in enumerate(EYE_STYLES):
            tile = StyleTile(eye_grid, label, icon,
                             on_select=lambda t, idx=i: self._select_eye(t, idx))
            tile.grid(row=0, column=i, padx=4, pady=4, ipadx=6)
            self._eye_tiles.append(tile)
        self._eye_tiles[0].select()

        # ── Color Fill ────────────────────────────────────────────────
        self._section(left, "Color Fill")
        fill_frame = tk.Frame(left, bg=BG)
        fill_frame.pack(fill="x", pady=(4, 14))
        for i, (label, val) in enumerate(FILLS):
            rb = tk.Radiobutton(
                fill_frame, text=label, variable=self.fill_var, value=val,
                bg=BG, fg=FG_SUB, selectcolor=CARD2,
                activebackground=BG, activeforeground=FG,
                font=FONT_SM, indicatoron=False,
                relief="flat", bd=0, padx=8, pady=5,
                cursor="hand2",
                highlightthickness=1, highlightbackground=SEP,
                command=self._update_color_ui,
            )
            rb.grid(row=0, column=i, padx=3, in_=fill_frame)
        fill_frame.columnconfigure(list(range(len(FILLS))), weight=1)

        # style the selected radio on change
        self.fill_var.trace_add("write", lambda *_: self._restyle_fills(fill_frame))
        self._fill_rb_widgets = fill_frame.winfo_children()

        # ── Colors ────────────────────────────────────────────────────
        self._section(left, "Colors")
        self.color_row = tk.Frame(left, bg=BG)
        self.color_row.pack(fill="x", pady=(6, 0))
        self._build_color_row()

        # ════════════════════════════════════════════════════════════
        # RIGHT COLUMN
        # ════════════════════════════════════════════════════════════

        # ── Error Correction ─────────────────────────────────────────
        self._section(right, "Error Correction")
        self.correction_var = tk.StringVar(value="L")
        ec_row = tk.Frame(right, bg=BG)
        ec_row.pack(anchor="w", pady=(4, 14))
        for label, val in [("L – 7%", "L"), ("M – 15%", "M"),
                            ("Q – 25%", "Q"), ("H – 30%", "H")]:
            tk.Radiobutton(
                ec_row, text=label, variable=self.correction_var, value=val,
                bg=BG, fg=FG_SUB, selectcolor=CARD2,
                activebackground=BG, activeforeground=FG,
                font=FONT_SM,
            ).pack(side="left", padx=(0, 10))

        # ── Size ──────────────────────────────────────────────────────
        self._section(right, "Box Size  (px / module)")
        self.box_size_var = tk.IntVar(value=10)
        self._slider_row(right, self.box_size_var, 4, 20, "10")

        self._section(right, "Border  (quiet-zone modules)")
        self.border_var = tk.IntVar(value=4)
        self._slider_row(right, self.border_var, 1, 10, "4")

        # ── Generate ──────────────────────────────────────────────────
        tk.Button(
            right, text="Generate QR Code", font=FONT_BTN,
            bg=ACCENT, fg="white",
            activebackground=ACCENT2, activeforeground="white",
            relief="flat", cursor="hand2", pady=10,
            command=self._generate,
        ).pack(fill="x", pady=(16, 0))

        # ── Preview ───────────────────────────────────────────────────
        self._section(right, "Preview")
        self.canvas = tk.Canvas(
            right, width=320, height=320,
            bg=ENTRY_BG, bd=0, relief="flat",
            highlightthickness=1, highlightbackground=SEP,
        )
        self.canvas.pack(pady=(4, 14))
        self.canvas.create_text(160, 160, text="Preview will appear here",
                                fill=FG_SUB, font=FONT_SM)

        # ── Save ──────────────────────────────────────────────────────
        sv = tk.Frame(right, bg=BG)
        sv.pack(fill="x")
        tk.Button(sv, text="Save as PNG", font=FONT_BTN,
                  bg="#0ea5e9", fg="white",
                  activebackground="#0284c7", activeforeground="white",
                  relief="flat", cursor="hand2", pady=8,
                  command=lambda: self._save("PNG")).pack(side="left", fill="x",
                                                          expand=True, padx=(0, 6))
        tk.Button(sv, text="Save as JPG", font=FONT_BTN,
                  bg="#f59e0b", fg="white",
                  activebackground="#d97706", activeforeground="white",
                  relief="flat", cursor="hand2", pady=8,
                  command=lambda: self._save("JPEG")).pack(side="left", fill="x",
                                                           expand=True)

        # ── Status ────────────────────────────────────────────────────
        self.status_var = tk.StringVar(value="Ready — enter content and click Generate.")
        tk.Label(self, textvariable=self.status_var, font=FONT_SM,
                 bg=BG, fg=FG_SUB, anchor="w").pack(padx=28, pady=(4, 14), anchor="w")

    # ── Helpers ───────────────────────────────────────────────────────
    def _section(self, parent, text):
        tk.Label(parent, text=text.upper(), font=FONT_H2,
                 bg=parent["bg"], fg=FG_SUB).pack(anchor="w")

    def _slider_row(self, parent, var, lo, hi, default):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(4, 14))
        lbl = tk.Label(row, text=default, font=FONT_SM,
                       bg=BG, fg=FG, width=3)
        ttk.Scale(row, from_=lo, to=hi, variable=var,
                  orient="horizontal", length=240,
                  command=lambda _: lbl.config(text=str(var.get()))
                  ).pack(side="left")
        lbl.pack(side="left", padx=6)

    def _build_color_row(self):
        for w in self.color_row.winfo_children():
            w.destroy()

        fill = self.fill_var.get()
        is_gradient = fill != "solid"

        self._color_swatch(self.color_row,
                           "Primary" if not is_gradient else "Color 1",
                           self.fg1_color, self._pick_fg1)

        if is_gradient:
            self._color_swatch(self.color_row, "Color 2",
                               self.fg2_color, self._pick_fg2)

        self._color_swatch(self.color_row, "Background",
                           self.bg_color, self._pick_bg)

    def _color_swatch(self, parent, label, color, cmd):
        col = tk.Frame(parent, bg=BG)
        col.pack(side="left", padx=(0, 14))
        tk.Label(col, text=label, font=FONT_SM,
                 bg=BG, fg=FG_SUB).pack(anchor="w")
        tk.Button(col, bg=color, width=5, height=2,
                  relief="flat", cursor="hand2", bd=0,
                  highlightthickness=2,
                  highlightbackground=SEP,
                  command=cmd).pack(anchor="w", pady=3)

    def _restyle_fills(self, fill_frame):
        sel = self.fill_var.get()
        for rb in fill_frame.winfo_children():
            active = rb.cget("value") == sel
            rb.config(
                fg=FG if active else FG_SUB,
                highlightbackground=ACCENT if active else SEP,
            )

    def _update_color_ui(self):
        self._build_color_row()

    def _center_window(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"+{x}+{y}")

    # ── Style selection ───────────────────────────────────────────────
    def _select_style(self, tile, idx):
        for t in self._style_tiles:
            t.deselect()
        tile.select()
        self.style_index = idx

    def _select_eye(self, tile, idx):
        for t in self._eye_tiles:
            t.deselect()
        tile.select()
        self.eye_index = idx

    # ── Color pickers ─────────────────────────────────────────────────
    def _pick_fg1(self):
        c = askcolor(color=self.fg1_color, title="Primary Color")[1]
        if c:
            self.fg1_color = c
            self._build_color_row()

    def _pick_fg2(self):
        c = askcolor(color=self.fg2_color, title="Color 2")[1]
        if c:
            self.fg2_color = c
            self._build_color_row()

    def _pick_bg(self):
        c = askcolor(color=self.bg_color, title="Background Color")[1]
        if c:
            self.bg_color = c
            self._build_color_row()

    # ── Generate ──────────────────────────────────────────────────────
    def _generate(self):
        data = self.content_text.get("1.0", "end").strip()
        if not data:
            messagebox.showwarning("Empty Content", "Please enter text or a URL.")
            return

        ec     = EC_MAP[self.correction_var.get()]
        box    = max(4, self.box_size_var.get())
        border = max(1, self.border_var.get())
        drawer     = STYLES[self.style_index][2]()
        eye_drawer = EYE_STYLES[self.eye_index][2]()
        fill   = self.fill_var.get()
        fg1    = hex_to_rgb(self.fg1_color)
        fg2    = hex_to_rgb(self.fg2_color)
        bg     = hex_to_rgb(self.bg_color)

        if fill == "solid":
            mask = SolidFillColorMask(front_color=fg1, back_color=bg)
        elif fill == "radial":
            mask = RadialGradiantColorMask(
                back_color=bg, center_color=fg1, edge_color=fg2)
        elif fill == "hgrad":
            mask = HorizontalGradiantColorMask(
                back_color=bg, left_color=fg1, right_color=fg2)
        elif fill == "vgrad":
            mask = VerticalGradiantColorMask(
                back_color=bg, top_color=fg1, bottom_color=fg2)
        else:  # sgrad
            mask = SquareGradiantColorMask(
                back_color=bg, center_color=fg1, edge_color=fg2)

        qr = qrcode.QRCode(version=None, error_correction=ec,
                           box_size=box, border=border)
        qr.add_data(data)
        qr.make(fit=True)

        img = qr.make_image(image_factory=StyledPilImage,
                            module_drawer=drawer,
                            eye_drawer=eye_drawer,
                            color_mask=mask).convert("RGBA").convert("RGB")
        self.qr_image = img

        preview = img.copy()
        preview.thumbnail((320, 320), Image.LANCZOS)
        self.tk_preview = ImageTk.PhotoImage(preview)
        self.canvas.delete("all")
        self.canvas.create_image(160, 160, image=self.tk_preview)

        modules = qr.modules_count
        size_px = (modules + border * 2) * box
        style_name = STYLES[self.style_index][0]
        self.status_var.set(
            f"Generated  ·  {style_name}  ·  {fill}  ·  "
            f"{modules}×{modules} modules  ·  {size_px}×{size_px} px"
        )

    # ── Save ──────────────────────────────────────────────────────────
    def _save(self, fmt: str):
        if self.qr_image is None:
            messagebox.showwarning("No QR Code", "Generate a QR code first.")
            return

        ext   = "png" if fmt == "PNG" else "jpg"
        ftype = [("PNG image", "*.png")] if fmt == "PNG" else \
                [("JPEG image", "*.jpg *.jpeg")]

        path = filedialog.asksaveasfilename(
            defaultextension=f".{ext}", filetypes=ftype,
            title=f"Save QR Code as {fmt}", initialfile=f"qrcode.{ext}",
        )
        if not path:
            return

        if fmt == "JPEG":
            out = Image.new("RGB", self.qr_image.size, (255, 255, 255))
            out.paste(self.qr_image)
            out.save(path, format="JPEG", quality=95)
        else:
            self.qr_image.save(path, format="PNG")

        self.status_var.set(f"Saved  →  {os.path.basename(path)}")
        messagebox.showinfo("Saved", f"QR code saved:\n{path}")


if __name__ == "__main__":
    app = QRCodeMaker()
    app.mainloop()

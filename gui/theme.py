"""theme.py - colours, fonts and the dark ttk style shared by every window."""
import tkinter as tk
from tkinter import ttk

# -- Colour Palette ----------------------------------------------------------
BG        = "#0f1117"
PANEL     = "#1a1d27"
CARD      = "#21253a"
ACCENT    = "#11aaaf"
ACCENT2   = "#e05c8a"
TEXT      = "#e8eaf0"
TEXT_DIM  = "#7a7f99"
BORDER    = "#2e3452"
SUCCESS   = "#3ecf8e"
FONT_H    = ("Courier New", 13, "bold")
FONT_B    = ("Courier New", 11)
FONT_S    = ("Courier New", 10)
FONT_L    = ("Courier New", 14, "bold")
FONT_XL   = ("Courier New", 18, "bold")

# -- Per-signal style choices ---------------------------------------------------
# "auto" lets the plotting code pick a sensible default (cycling through its palette,
# solid line for single-axis/bode, or solid/dashed per axis for twin-axes).  Any other
# matplotlib colour name / hex code / linestyle can be typed straight into the combobox.
COLOR_CHOICES = ["auto", "tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple",
                 "tab:brown", "tab:pink", "tab:gray", "Other..."]
LINESTYLE_CHOICES = ["auto", "-", "--", "-.", ":", "Other..."]
OTHER_LABEL = "Other..."

PLOT_STYLES = ["seaborn-talk", "science", "science-ieee"]


def setup_dark_ttk_style(root):
    """Make ttk.Combobox match the dark theme.  Call once per Tk root, before creating
    any comboboxes on it."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")  # 'clam' actually honors fieldbackground/background
    except tk.TclError:
        pass
    style.configure("Dark.TCombobox",
                    fieldbackground=CARD, background=CARD, foreground=TEXT,
                    arrowcolor=TEXT, bordercolor=BORDER,
                    lightcolor=CARD, darkcolor=CARD,
                    selectbackground=CARD, selectforeground=TEXT,
                    insertcolor=TEXT)
    style.map("Dark.TCombobox",
              fieldbackground=[("readonly", CARD), ("disabled", CARD), ("active", CARD)],
              foreground=[("disabled", TEXT_DIM)],
              background=[("active", CARD), ("!active", CARD)])
    # the dropdown list of a Combobox is a plain tk.Listbox, styled via the option database
    root.option_add("*TCombobox*Listbox.background", CARD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", BG)
    root.option_add("*TCombobox*Listbox.font", FONT_S)

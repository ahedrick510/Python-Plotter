"""widgets.py - small helpers that build pre-styled Tk widgets."""
import tkinter as tk
from tkinter import ttk

from gui.theme import (BG, PANEL, CARD, ACCENT, ACCENT2, TEXT, TEXT_DIM, BORDER,
                       FONT_H, FONT_B, FONT_S, OTHER_LABEL)


def make_entry(parent, textvariable=None, width=20, **kw):
    return tk.Entry(parent, textvariable=textvariable, width=width,
                    bg=CARD, fg=TEXT, insertbackground=TEXT,
                    relief="flat", font=FONT_B,
                    highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=ACCENT, **kw)


def make_combobox(parent, textvariable, values, width=10, other_label=OTHER_LABEL, **kw):
    """A dark ttk.Combobox that is still freely editable (type any value) AND has an
    explicit 'Other...' entry at the end of the dropdown.  Picking 'Other...' clears
    the field and focuses it, ready to type a custom value."""
    cb = ttk.Combobox(parent, textvariable=textvariable, values=values,
                      width=width, font=FONT_S, style="Dark.TCombobox", **kw)

    def _on_select(event):
        if textvariable.get() == other_label:
            textvariable.set("")
            cb.focus_set()
            cb.icursor(0)

    cb.bind("<<ComboboxSelected>>", _on_select)
    return cb


def make_option_menu(parent, variable, options, bg=BG, font=FONT_S, command=None):
    """A dark tk.OptionMenu (drop-down list)."""
    om = tk.OptionMenu(parent, variable, *options, command=command)
    om.configure(bg=bg, fg=TEXT, font=font,
                 activebackground=BORDER, highlightthickness=0, relief="flat")
    om["menu"].configure(bg=bg, fg=TEXT, font=font)
    return om


def make_button(parent, text, command, accent=False, small=False, **kw):
    c = ACCENT if accent else CARD
    f = FONT_S if small else FONT_B
    b = tk.Button(parent, text=text, command=command,
                  bg=c, fg=TEXT, activebackground=ACCENT2,
                  activeforeground=TEXT, relief="flat", font=f,
                  cursor="hand2", padx=12, pady=6, **kw)
    b.bind("<Enter>", lambda e: b.configure(bg=ACCENT2 if accent else BORDER))
    b.bind("<Leave>", lambda e: b.configure(bg=c))
    return b


def make_checkbutton(parent, text, variable, command=None):
    return tk.Checkbutton(parent, text=text, variable=variable, command=command,
                          bg=PANEL, fg=TEXT, selectcolor=BG,
                          activebackground=PANEL, font=FONT_B,
                          highlightthickness=0)


def dim_label(parent, text, bg=PANEL, **kw):
    """Small grey label used for field names."""
    return tk.Label(parent, text=text, bg=bg, fg=TEXT_DIM, font=FONT_S, **kw)


def section_label(parent, text):
    frm = tk.Frame(parent, bg=PANEL)
    tk.Label(frm, text=text, bg=PANEL, fg=ACCENT, font=FONT_H).pack(side="left")
    tk.Frame(frm, bg=BORDER, height=1).pack(side="left", fill="x", expand=True, padx=(8, 0))
    return frm


def scrollable_frame(parent):
    """Returns (outer_frame, inner_frame) - pack/grid outer, add widgets to inner."""
    outer = tk.Frame(parent, bg=PANEL)
    canvas = tk.Canvas(outer, bg=PANEL, highlightthickness=0)
    sb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview,
                      bg=PANEL, troughcolor=BG, activebackground=ACCENT)
    inner = tk.Frame(canvas, bg=PANEL)
    inner.bind("<Configure>",
               lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    def _on_mousewheel(event):
        # bind_all delivers wheel events from every widget in the app.  If the pointer is
        # over a Combobox or its open dropdown list, let that widget scroll itself
        # instead of hijacking the scroll for the whole page.
        try:
            cls = event.widget.winfo_class()
        except Exception:
            cls = ""
        if cls in ("TCombobox", "Listbox"):
            return
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    return outer, inner

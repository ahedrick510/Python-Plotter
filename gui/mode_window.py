"""mode_window.py - screen 1: choose what kind of plot to make."""
import tkinter as tk

from gui.theme import BG, PANEL, ACCENT, TEXT, TEXT_DIM, BORDER, FONT_H, FONT_S
from gui.widgets import make_button


class ModeSelectWindow(tk.Tk):
    MODES = [
        ("plot_pickle",      "[PKL]  Plot from Pickle",   "Replot a previously saved plot configuration"),
        ("plot_single_axis", "[Y1]   Single Axis Plot",   "Plot one or more signals on a shared Y-axis"),
        ("plot_twin_axes",   "[Y2]   Twin Axes Plot",     "Plot signals on two independent Y-axes"),
        ("plot_bode",        "[FFT]  Bode Plot",          "Frequency-domain magnitude & phase from chirp data"),
    ]

    def __init__(self):
        super().__init__()
        self.result = None        # the chosen mode, or None if the window was just closed
        self.title("Plotter")
        self.configure(bg=BG)
        self.resizable(False, False)
        self._mode = tk.StringVar(value="plot_single_axis")
        self._build()
        self.eval('tk::PlaceWindow . center')

    def _build(self):
        hdr = tk.Frame(self, bg=ACCENT, pady=16)
        hdr.pack(fill="x")
        tk.Label(hdr, text="PYTHON PLOTTER", bg=ACCENT, fg=BG,
                 font=("Courier New", 22, "bold")).pack()
        tk.Label(hdr, text="quickly visualize data in python",
                 bg=ACCENT, fg=BG, font=FONT_S).pack()

        body = tk.Frame(self, bg=BG, padx=32, pady=24)
        body.pack(fill="both")

        tk.Label(body, text="SELECT PLOT MODE", bg=BG, fg=TEXT_DIM,
                 font=FONT_H).pack(anchor="w", pady=(0, 12))

        for val, title, desc in self.MODES:
            card = tk.Frame(body, bg=PANEL, pady=10, padx=14,
                            highlightthickness=1, highlightbackground=BORDER,
                            cursor="hand2")
            card.pack(fill="x", pady=5)

            tk.Radiobutton(card, variable=self._mode, value=val,
                           bg=PANEL, activebackground=PANEL,
                           selectcolor=BG, fg=ACCENT,
                           highlightthickness=0).pack(side="left")
            tk.Label(card, text=title, bg=PANEL, fg=TEXT,
                     font=FONT_H).pack(side="left", padx=4)
            tk.Label(card, text=desc, bg=PANEL, fg=TEXT_DIM,
                     font=FONT_S).pack(side="left", padx=8)

            # clicking anywhere on the card selects it
            card.bind("<Button-1>", lambda e, v=val: self._mode.set(v))
            for child in card.winfo_children():
                child.bind("<Button-1>", lambda e, v=val: self._mode.set(v))

        make_button(body, "CONTINUE  >>", self._continue,
                    accent=True).pack(pady=(20, 0), fill="x")

    def _continue(self):
        self.result = self._mode.get()
        self.destroy()

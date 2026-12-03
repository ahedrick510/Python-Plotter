"""
pickle_panel.py - the "plot from pickle" part of the configure screen.

Lists the .pkl files in <data folder>/Pickles.  Selecting one loads it, hands it to the
window (so the title / limits / font boxes can be pre-filled with the saved values),
and shows an editable row per saved signal (label, colour, linestyle, alpha).
"""
import os
import tkinter as tk

from column_specs import SignalSpec, build_entry, parse_entry
from pickle_io import load_plotter_pickle
from gui.theme import BG, PANEL, ACCENT, ACCENT2, TEXT, TEXT_DIM, FONT_H, FONT_B, FONT_S, COLOR_CHOICES, LINESTYLE_CHOICES
from gui.widgets import make_entry, make_combobox, section_label, dim_label


class PicklePanel:
    def __init__(self, body, folder, on_loaded):
        """on_loaded(plotter) is called each time a pickle is selected and loaded."""
        self.body = body
        self.folder = folder
        self.on_loaded = on_loaded
        self.plot_type = "unknown"
        self._rows = {}                    # file -> list of row dicts
        self._pickle_var = tk.StringVar()

        section_label(body, "PICKLE FILE").pack(fill="x", pady=(0, 10))
        tk.Label(body, text="Pickle files are loaded from the 'Pickles' subfolder inside your data folder.",
                 bg=PANEL, fg=TEXT_DIM, font=FONT_S, wraplength=700,
                 justify="left").pack(anchor="w", pady=(0, 8))

        pickle_dir = os.path.join(folder, "Pickles")
        pickles = sorted(f for f in os.listdir(pickle_dir) if f.endswith('.pkl')) if os.path.isdir(pickle_dir) else []

        if not pickles:
            tk.Label(body, text="[!] No pickle files found in 'Pickles' subfolder.",
                     bg=PANEL, fg=ACCENT2, font=FONT_B).pack(anchor="w")
            self._labels_frame = None
            return

        self._pickle_var.set(pickles[0])
        for p in pickles:
            tk.Radiobutton(body, text=p, variable=self._pickle_var, value=p,
                           bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                           font=FONT_B, highlightthickness=0,
                           command=self._on_select).pack(anchor="w")

        # editable-signals area, rebuilt on each selection
        self._labels_frame = tk.Frame(body, bg=PANEL)
        self._labels_frame.pack(fill="x", pady=(12, 0))
        self._on_select()

    # ------------------------------------------------------------------
    # answers for the window
    # ------------------------------------------------------------------
    def selected_path(self):
        name = self._pickle_var.get()
        return os.path.join(self.folder, "Pickles", name) if name else None

    def load_selected(self):
        """A fresh copy of the selected Plotter (or None if nothing is selected)."""
        path = self.selected_path()
        return load_plotter_pickle(path) if path else None

    def columns(self):
        """The (possibly edited) signal entries, or None if there is nothing to override."""
        if not self._rows:
            return None
        columns = {}
        for fname, rows in self._rows.items():
            entries = []
            for rd in rows:
                spec = SignalSpec(col=rd["col"],
                                  label=rd["label_var"].get().strip() or rd["col"],
                                  color=rd["color_var"].get().strip() or "auto",
                                  linestyle=rd["linestyle_var"].get().strip() or "auto",
                                  alpha=rd["alpha_var"].get().strip() or "1.0",
                                  axis=rd["axis"], in_file=rd["in_file"], in_col=rd["in_col"])
                entries.append(build_entry(self.plot_type, spec))
            columns[fname] = tuple(entries)
        return columns

    # ------------------------------------------------------------------
    # selection handling
    # ------------------------------------------------------------------
    def _on_select(self):
        for w in self._labels_frame.winfo_children():
            w.destroy()
        self._rows = {}

        path = self.selected_path()
        if not path:
            return
        try:
            obj = load_plotter_pickle(path)
        except Exception as ex:
            tk.Label(self._labels_frame, text=f"[!] Could not load pickle: {ex}",
                     bg=PANEL, fg=ACCENT2, font=FONT_S).pack(anchor="w")
            return

        self.plot_type = getattr(obj, "plot_type", "unknown")
        self.on_loaded(obj)          # lets the window pre-fill title / limits / fonts / ...

        columns = getattr(obj, "columns", None)
        if not columns:
            tk.Label(self._labels_frame, text="(No column data found in this pickle.)",
                     bg=PANEL, fg=TEXT_DIM, font=FONT_S).pack(anchor="w")
            return

        section_label(self._labels_frame, "COLUMN STYLE").pack(fill="x", pady=(0, 8))
        for fname, entries in columns.items():
            tk.Label(self._labels_frame, text=fname, bg=PANEL, fg=ACCENT,
                     font=FONT_H).pack(anchor="w", pady=(4, 2))
            self._rows[fname] = [self._add_row(parse_entry(self.plot_type, e)) for e in entries]

    def _add_row(self, spec):
        row = tk.Frame(self._labels_frame, bg=PANEL)
        row.pack(fill="x", pady=2)

        col_display = spec.col + (f"  [axis {spec.axis}]" if spec.axis is not None else "")
        tk.Label(row, text=col_display, bg=PANEL, fg=TEXT, font=FONT_B,
                 width=26, anchor="w").grid(row=0, column=0, sticky="w")

        dim_label(row, "Label:").grid(row=0, column=1, sticky="w", padx=(4, 4))
        label_var = tk.StringVar(value=spec.label)
        make_entry(row, textvariable=label_var, width=22).grid(row=0, column=2, sticky="w")

        dim_label(row, "Color:").grid(row=1, column=1, sticky="w", padx=(4, 4), pady=(2, 0))
        color_var = tk.StringVar(value=spec.color)
        make_combobox(row, color_var, COLOR_CHOICES, width=10).grid(row=1, column=2, sticky="w", pady=(2, 0))

        dim_label(row, "Style:").grid(row=1, column=3, sticky="w", padx=(8, 4), pady=(2, 0))
        linestyle_var = tk.StringVar(value=spec.linestyle)
        make_combobox(row, linestyle_var, LINESTYLE_CHOICES, width=8).grid(row=1, column=4, sticky="w", pady=(2, 0))

        dim_label(row, "Alpha:").grid(row=1, column=5, sticky="w", padx=(8, 4), pady=(2, 0))
        alpha_var = tk.StringVar(value=str(spec.alpha))
        make_entry(row, textvariable=alpha_var, width=5).grid(row=1, column=6, sticky="w", pady=(2, 0))

        if spec.in_file is not None:      # bode: show (read-only) which input signal this curve used
            dim_label(row, f"input: {spec.in_file} :: {spec.in_col}").grid(
                row=2, column=1, columnspan=6, sticky="w", padx=(4, 0), pady=(2, 0))

        return {"col": spec.col, "axis": spec.axis, "in_file": spec.in_file, "in_col": spec.in_col,
                "label_var": label_var, "color_var": color_var,
                "linestyle_var": linestyle_var, "alpha_var": alpha_var}

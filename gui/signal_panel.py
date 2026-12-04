"""
signal_panel.py - the part of the configure screen where you pick columns.

  * X-AXIS section (single / twin-axes plots)
  * one card per data file with a row per plotted signal
  * BODE PARAMETERS (bode plots)

SignalPanel owns its own widgets and variables.  The window just builds it and later
asks it for the answers:   panel.columns()   panel.x_source()   panel.bode_params()
"""
import tkinter as tk

from column_specs import SignalSpec, build_entry
from gui.theme import BG, PANEL, CARD, ACCENT, BORDER, TEXT, FONT_H, FONT_S, COLOR_CHOICES, LINESTYLE_CHOICES
from gui.widgets import (make_entry, make_combobox, make_option_menu, make_button,
                         section_label, dim_label)

PLOT_TYPE_OF_MODE = {"plot_single_axis": "single_axis",
                     "plot_twin_axes": "twin_axes",
                     "plot_bode": "bode"}
INPUT_SEPARATOR = " :: "


class SignalPanel:
    def __init__(self, body, mode, selected_files, dataframes):
        self.body = body
        self.mode = mode
        self.plot_type = PLOT_TYPE_OF_MODE[mode]
        self.selected_files = selected_files
        self.dataframes = dataframes

        self._x_file = tk.StringVar()
        self._x_col = tk.StringVar()
        self._y_rows = {}          # file -> list of row dicts (one dict per signal)
        self._start_freq = tk.StringVar(value="50")
        self._end_freq = tk.StringVar(value="200")
        self._sample_rate = tk.StringVar(value="10000")

        # bode: every "file :: column" that can serve as an input signal
        self._input_options = {f"{f}{INPUT_SEPARATOR}{c}": (f, c)
                               for f, df in dataframes.items() for c in df.columns}

        if self.plot_type != "bode":
            self._build_x_section()
        self._build_y_section()
        if self.plot_type == "bode":
            self._build_bode_params()

    # ------------------------------------------------------------------
    # answers for the window
    # ------------------------------------------------------------------
    def x_source(self):
        """(file, column) chosen for the shared x-axis (single / twin plots)."""
        return self._x_file.get(), self._x_col.get()

    def columns(self):
        """dict: file -> tuple of signal entries, in the format Plotter.columns uses."""
        columns = {}
        for fname, rows in self._y_rows.items():
            entries = []
            for rd in rows:
                col = rd["col"].get()
                spec = SignalSpec(col=col,
                                  label=rd["label"].get().strip() or col,
                                  color=rd["color"].get().strip() or "auto",
                                  linestyle=rd["linestyle"].get().strip() or "auto",
                                  alpha=rd["alpha"].get().strip() or "1.0")
                if self.plot_type == "twin_axes":
                    spec.axis = rd["axis"].get()
                elif self.plot_type == "bode":
                    spec.in_file, spec.in_col = self._input_options[rd["input"].get()]
                entries.append(build_entry(self.plot_type, spec))
            columns[fname] = tuple(entries)
        return columns

    def first_bode_input(self):
        """(file, column) of the first signal's input - kept on the Plotter for older code paths."""
        for rows in self._y_rows.values():
            for rd in rows:
                return self._input_options[rd["input"].get()]
        return None

    def bode_params(self):
        """(start_freq, end_freq, sampling_rate) as floats."""
        return (float(self._start_freq.get()), float(self._end_freq.get()),
                float(self._sample_rate.get()))

    # ------------------------------------------------------------------
    # X-axis
    # ------------------------------------------------------------------
    def _build_x_section(self):
        section_label(self.body, "X-AXIS").pack(fill="x", pady=(0, 10))

        row = tk.Frame(self.body, bg=PANEL)
        row.pack(fill="x", pady=(0, 4))
        dim_label(row, "Source file:", width=14, anchor="w").pack(side="left")
        file_opts = self.selected_files if self.selected_files else ["(none)"]
        self._x_file.set(file_opts[0])
        make_option_menu(row, self._x_file, file_opts, bg=CARD, font=FONT_S,
                         command=lambda _val: self._refresh_x_col_menu()).pack(side="left")

        row2 = tk.Frame(self.body, bg=PANEL)
        row2.pack(fill="x", pady=(0, 16))
        dim_label(row2, "Column:", width=14, anchor="w").pack(side="left")
        self._x_col_menu_frame = tk.Frame(row2, bg=PANEL)
        self._x_col_menu_frame.pack(side="left")
        self._refresh_x_col_menu()

    def _refresh_x_col_menu(self):
        for w in self._x_col_menu_frame.winfo_children():
            w.destroy()
        fname = self._x_file.get()
        if fname in self.dataframes:
            cols = list(self.dataframes[fname].columns)
            self._x_col.set(cols[0])
            make_option_menu(self._x_col_menu_frame, self._x_col, cols, bg=CARD).pack()

    # ------------------------------------------------------------------
    # Y-axis / signals
    # ------------------------------------------------------------------
    def _build_y_section(self):
        is_bode = self.plot_type == "bode"
        section_label(self.body, "INPUT / OUTPUT SIGNALS" if is_bode else "Y-AXIS SIGNALS"
                      ).pack(fill="x", pady=(8, 10))

        for fname in self.selected_files:
            cols = list(self.dataframes[fname].columns)
            self._y_rows[fname] = []

            card = tk.Frame(self.body, bg=CARD, padx=12, pady=10,
                            highlightthickness=1, highlightbackground=BORDER)
            card.pack(fill="x", pady=6)
            tk.Label(card, text=fname, bg=CARD, fg=ACCENT, font=FONT_H).pack(anchor="w", pady=(0, 6))
            rows_frame = tk.Frame(card, bg=CARD)
            rows_frame.pack(fill="x")

            self._add_y_row(fname, cols, rows_frame)
            make_button(card, "+  Add Signal",
                        lambda f=fname, c=cols, r=rows_frame: self._add_y_row(f, c, r),
                        small=True).pack(anchor="w", pady=(6, 0))

    def _add_style_row(self, row, row_dict, row_bg):
        """Color / Linestyle / Alpha controls on grid row 1 of a signal row."""
        color_var = tk.StringVar(value="auto")
        linestyle_var = tk.StringVar(value="auto")
        alpha_var = tk.StringVar(value="1.0")

        dim_label(row, "Color:", bg=row_bg, width=6, anchor="w").grid(row=1, column=0, sticky="w", pady=(2, 0))
        make_combobox(row, color_var, COLOR_CHOICES, width=10).grid(row=1, column=1, sticky="w", padx=(0, 8), pady=(2, 0))
        dim_label(row, "Style:", bg=row_bg, width=6, anchor="w").grid(row=1, column=2, sticky="w", pady=(2, 0))
        make_combobox(row, linestyle_var, LINESTYLE_CHOICES, width=8).grid(row=1, column=3, sticky="w", padx=(0, 8), pady=(2, 0))
        dim_label(row, "Alpha:", bg=row_bg, width=6, anchor="w").grid(row=1, column=4, sticky="w", pady=(2, 0))
        make_entry(row, textvariable=alpha_var, width=5).grid(row=1, column=5, sticky="w", pady=(2, 0))

        row_dict.update(color=color_var, linestyle=linestyle_var, alpha=alpha_var)

    def _add_y_row(self, fname, cols, rows_frame):
        row_bg = CARD
        row = tk.Frame(rows_frame, bg=row_bg, pady=4)
        row.pack(fill="x")

        col_var = tk.StringVar(value=cols[0])
        label_var = tk.StringVar(value="")
        row_dict = {"col": col_var, "label": label_var}

        if self.plot_type == "bode":
            dim_label(row, "Output col:", bg=row_bg, width=10, anchor="w").grid(row=0, column=0, sticky="w")
            make_option_menu(row, col_var, cols).grid(row=0, column=1, sticky="w", padx=(0, 8))

            # The input signal can come from ANY loaded file.  A new row starts with the same
            # input as the previous row, since curves usually share one chirp.
            options = list(self._input_options)
            previous = [rd["input"].get() for rows in self._y_rows.values() for rd in rows]
            input_var = tk.StringVar(value=previous[-1] if previous else options[0])
            dim_label(row, "Input col:", bg=row_bg, width=9, anchor="w").grid(row=0, column=2, sticky="w")
            make_option_menu(row, input_var, options).grid(row=0, column=3, sticky="w", padx=(0, 8))

            dim_label(row, "Label:", bg=row_bg, width=6, anchor="w").grid(row=0, column=4, sticky="w")
            make_entry(row, textvariable=label_var, width=22).grid(row=0, column=5, sticky="w", padx=(0, 6))
            row_dict["input"] = input_var

        elif self.plot_type == "twin_axes":
            axis_var = tk.IntVar(value=1)
            dim_label(row, "Column:", bg=row_bg, width=8, anchor="w").grid(row=0, column=0, sticky="w")
            make_option_menu(row, col_var, cols).grid(row=0, column=1, sticky="w", padx=(0, 8))
            dim_label(row, "Label:", bg=row_bg, width=6, anchor="w").grid(row=0, column=2, sticky="w")
            make_entry(row, textvariable=label_var, width=20).grid(row=0, column=3, padx=(0, 8))
            dim_label(row, "Axis:", bg=row_bg).grid(row=0, column=4, sticky="w")
            for val, txt in [(1, "Left (1)"), (2, "Right (2)")]:
                tk.Radiobutton(row, text=txt, variable=axis_var, value=val,
                               bg=row_bg, fg=TEXT, selectcolor=BG,
                               activebackground=row_bg, font=FONT_S,
                               highlightthickness=0).grid(row=0, column=4 + val, sticky="w", padx=2)
            row_dict["axis"] = axis_var

        else:  # single axis
            dim_label(row, "Column:", bg=row_bg, width=8, anchor="w").grid(row=0, column=0, sticky="w")
            make_option_menu(row, col_var, cols).grid(row=0, column=1, sticky="w", padx=(0, 8))
            dim_label(row, "Label:", bg=row_bg, width=6, anchor="w").grid(row=0, column=2, sticky="w")
            make_entry(row, textvariable=label_var, width=26).grid(row=0, column=3)

        self._add_style_row(row, row_dict, row_bg)
        self._y_rows[fname].append(row_dict)

    # ------------------------------------------------------------------
    # Bode parameters
    # ------------------------------------------------------------------
    def _build_bode_params(self):
        section_label(self.body, "BODE PARAMETERS").pack(fill="x", pady=(12, 8))
        grid = tk.Frame(self.body, bg=PANEL)
        grid.pack(anchor="w")
        for i, (lbl, var) in enumerate([("Start Freq (Hz)", self._start_freq),
                                        ("End Freq (Hz)", self._end_freq),
                                        ("Sampling Rate of Input (Hz)", self._sample_rate)]):
            dim_label(grid, lbl).grid(row=0, column=i * 2, sticky="w", padx=(0, 4), pady=2)
            make_entry(grid, textvariable=var, width=10).grid(row=0, column=i * 2 + 1, padx=(0, 16))

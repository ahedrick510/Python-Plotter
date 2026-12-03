"""
config_window.py - screen 3: choose columns, set plot properties, pick what to save.

This file is only the *window*: it lays out the widgets, reads their values, and hands
plain values to the non-GUI code (PlotterClass, plot_output).  The column pickers live
in signal_panel.py / pickle_panel.py.
"""
import tkinter as tk
import traceback
from tkinter import messagebox

import matplotlib.pyplot as plt
import numpy as np

from PlotterClass import Plotter
from plot_output import SaveOptions, save_outputs
from gui.pickle_panel import PicklePanel
from gui.signal_panel import SignalPanel, PLOT_TYPE_OF_MODE
from gui.theme import BG, PANEL, CARD, FONT_B, FONT_S, PLOT_STYLES, TEXT_DIM, setup_dark_ttk_style, ACCENT, FONT_H
from gui.widgets import (make_button, make_checkbutton, make_entry, make_option_menu,
                         scrollable_frame, section_label, dim_label)

TWO_Y_AXIS_MODES = ("plot_twin_axes", "plot_bode", "plot_pickle")


class ConfigWindow(tk.Tk):
    def __init__(self, mode, folder, selected_files, dataframes):
        super().__init__()
        self.mode = mode
        self.folder = folder
        self.selected_files = selected_files
        self.dataframes = dataframes
        self._signals = None       # SignalPanel   (single / twin / bode)
        self._pickles = None       # PicklePanel   (pickle mode)
        self._y2_widgets = []      # widgets only shown when the plot has a second y-axis

        self.title("Plotter - Configure Plot")
        self.configure(bg=BG)
        self.geometry("820x780")
        self.eval('tk::PlaceWindow . center')
        setup_dark_ttk_style(self)

        # -- plot-property variables --
        S = tk.StringVar
        self._plotstyle = S(value="seaborn-talk")
        self._title, self._xlabel, self._ylabel1, self._ylabel2 = S(), S(), S(), S()
        self._xlim_lo, self._xlim_hi = S(), S()
        self._ylim1_lo, self._ylim1_hi = S(), S()
        self._ylim2_lo, self._ylim2_hi = S(), S()
        self._legend = tk.BooleanVar(value=True)
        self._verbose = tk.BooleanVar(value=False)
        self._display_plot = tk.BooleanVar(value=True)
        self._figw, self._figh = S(value="7"), S(value="4")
        self._title_fs, self._label_fs, self._tick_fs, self._legend_fs = S(), S(), S(), S()
        self._linewidth = S(value="2")

        # -- save-option variables --
        self._save_pickle = tk.BooleanVar(value=False)
        self._pickle_name = S()
        self._save_png = tk.BooleanVar(value=False)
        self._png_name = S()
        self._save_svg = tk.BooleanVar(value=False)
        self._svg_name = S()
        self._save_font_scale = S(value="1")

        self._build()

    # ------------------------------------------------------------------
    # layout
    # ------------------------------------------------------------------
    def _build(self):
        hdr = tk.Frame(self, bg=PANEL, pady=12, padx=20)
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"MODE: {self.mode.replace('_', ' ').upper()}",
                 bg=PANEL, fg=ACCENT, font=FONT_H).pack(anchor="w")
        tk.Label(hdr, text="Step 2 of 2  -  Configure columns & plot properties",
                 bg=PANEL, fg=TEXT_DIM, font=FONT_S).pack(anchor="w")

        outer, body = scrollable_frame(self)
        outer.pack(fill="both", expand=True)
        body.configure(padx=28, pady=16)

        if self.mode == "plot_pickle":
            self._pickles = PicklePanel(body, self.folder, on_loaded=self._apply_loaded_plotter)
        else:
            self._signals = SignalPanel(body, self.mode, self.selected_files, self.dataframes)

        self._build_props_section(body)
        self._build_display_toggles(body)
        self._build_save_section(body)

        foot = tk.Frame(self, bg=BG, pady=12, padx=28)
        foot.pack(fill="x", side="bottom")
        make_button(foot, ">>  GENERATE PLOT", self._run, accent=True).pack(fill="x")

    def _build_props_section(self, body):
        section_label(body, "PLOT PROPERTIES").pack(fill="x", pady=(16, 10))
        outer = tk.Frame(body, bg=PANEL)
        outer.pack(fill="x")

        def text_row(r, label, var):
            lbl = dim_label(outer, label, width=14, anchor="w")
            lbl.grid(row=r, column=0, sticky="w", pady=3)
            entry = make_entry(outer, textvariable=var, width=40)
            entry.grid(row=r, column=1, sticky="w")
            return lbl, entry

        def limit_row(r, label, lo, hi, hint="", pady=3):
            lbl = dim_label(outer, label, width=14, anchor="w")
            lbl.grid(row=r, column=0, sticky="w", pady=pady)
            frame = tk.Frame(outer, bg=PANEL)
            frame.grid(row=r, column=1, sticky="w")
            make_entry(frame, textvariable=lo, width=8).pack(side="left")
            dim_label(frame, " to ").pack(side="left")
            make_entry(frame, textvariable=hi, width=8).pack(side="left")
            if hint:
                dim_label(frame, hint).pack(side="left")
            return lbl, frame

        dim_label(outer, "Plot Style", width=14, anchor="w").grid(row=0, column=0, sticky="w", pady=3)
        make_option_menu(outer, self._plotstyle, PLOT_STYLES, bg=CARD).grid(row=0, column=1, sticky="w")

        text_row(1, "Title", self._title)
        text_row(2, "X Label", self._xlabel)
        text_row(3, "Y Label 1", self._ylabel1)
        if self.mode in TWO_Y_AXIS_MODES:
            self._y2_widgets += text_row(4, "Y Label 2", self._ylabel2)

        limit_row(10, "X Limits", self._xlim_lo, self._xlim_hi, "  (blank = auto limits)", pady=(10, 3))
        limit_row(11, "Y1 Limits", self._ylim1_lo, self._ylim1_hi)
        if self.mode in TWO_Y_AXIS_MODES:
            self._y2_widgets += limit_row(12, "Y2 Limits", self._ylim2_lo, self._ylim2_hi)

        if self.mode == "plot_pickle":      # shown once a pickle with two y-axes is selected
            self._set_y2_visible(False)

        # Figure size + font sizes
        section_label(body, "FIGURE & FONT SIZES (blank = defaults)").pack(fill="x", pady=(16, 8))
        sz = tk.Frame(body, bg=PANEL)
        sz.pack(anchor="w")
        items = [("Fig Width", self._figw), ("Fig Height", self._figh),
                 ("Title FS", self._title_fs), ("Label FS", self._label_fs),
                 ("Tick FS", self._tick_fs), ("Legend FS", self._legend_fs),
                 ("Line Width", self._linewidth)]
        per_row = 4
        for i, (lbl, var) in enumerate(items):
            r, c = divmod(i, per_row)
            dim_label(sz, lbl).grid(row=r, column=c * 2, sticky="w", padx=(0, 4), pady=2)
            make_entry(sz, textvariable=var, width=6).grid(row=r, column=c * 2 + 1, padx=(0, 12), pady=2)

    def _build_display_toggles(self, body):
        tog = tk.Frame(body, bg=PANEL, pady=8)
        tog.pack(anchor="w")
        for var, lbl in [(self._legend, "Show Legend"), (self._display_plot, "Display Plot")]:
            make_checkbutton(tog, lbl, var).pack(side="left", padx=(0, 20))

    def _build_save_section(self, body):
        section_label(body, "SAVE OPTIONS").pack(fill="x", pady=(16, 8))

        scale_row = tk.Frame(body, bg=PANEL)
        scale_row.pack(anchor="w", pady=(0, 10))
        tk.Label(scale_row, text="Save font scale:", bg=PANEL, fg=TEXT_DIM,
                 font=FONT_B, width=16, anchor="w").pack(side="left")
        make_entry(scale_row, textvariable=self._save_font_scale, width=6).pack(side="left")
        dim_label(scale_row, "  multiplies all font sizes for the saved PNG / SVG  (default 1)"
                  ).pack(side="left", padx=(6, 0))

        self._save_row(body, "Save settings as pickle", self._save_pickle, self._pickle_name, "(no spaces)", pady=(0, 4))
        self._save_row(body, "Save plot as PNG", self._save_png, self._png_name, "(blank = use plot title)")
        self._save_row(body, "Save plot as SVG", self._save_svg, self._svg_name, "(blank = use plot title)")

    def _save_row(self, body, text, flag_var, name_var, hint, pady=(4, 0)):
        """One 'tick box + file-name box' row.  The name box is only editable while ticked."""
        row = tk.Frame(body, bg=PANEL)
        row.pack(anchor="w", pady=pady)
        entry = make_entry(row, textvariable=name_var, width=24)

        def toggle():
            entry.configure(state="normal" if flag_var.get() else "disabled")

        make_checkbutton(row, text, flag_var, command=toggle).pack(side="left")
        entry.pack(side="left", padx=(10, 0))
        entry.configure(state="disabled")
        dim_label(row, hint).pack(side="left", padx=(6, 0))

    # ------------------------------------------------------------------
    # pickle mode: pre-fill every box from the loaded pickle
    # ------------------------------------------------------------------
    def _set_y2_visible(self, visible):
        for w in self._y2_widgets:
            w.grid() if visible else w.grid_remove()

    def _apply_loaded_plotter(self, obj):
        """Fill the property boxes with the pickle's own saved settings so that pressing
        GENERATE PLOT without touching anything reproduces what was plotted last time."""
        self._plotstyle.set(getattr(obj, "plotstyle", None) or "seaborn-talk")
        self._title.set(obj.title if getattr(obj, "title", False) else "")
        self._xlabel.set(getattr(obj, "xlabel", "") or "")
        self._ylabel1.set(getattr(obj, "ylabel1", "") or "")
        self._ylabel2.set(getattr(obj, "ylabel2", "") or "")

        def set_limits(lo_var, hi_var, limits):
            lo_var.set(str(limits[0]) if limits else "")
            hi_var.set(str(limits[1]) if limits else "")

        set_limits(self._xlim_lo, self._xlim_hi, getattr(obj, "xlimits", False))
        set_limits(self._ylim1_lo, self._ylim1_hi, getattr(obj, "ylimits1", False))
        set_limits(self._ylim2_lo, self._ylim2_hi, getattr(obj, "ylimits2", False))

        self._legend.set(bool(getattr(obj, "legend", True)))
        self._verbose.set(bool(getattr(obj, "verbose", False)))

        figsize = getattr(obj, "figsize", None)
        if figsize:
            self._figw.set(str(figsize[0]))
            self._figh.set(str(figsize[1]))

        def set_fs(var, value):
            var.set(str(value) if value not in (False, None) else "")

        set_fs(self._title_fs, getattr(obj, "title_fontsize", False))
        set_fs(self._label_fs, getattr(obj, "label_fontsize", False))
        set_fs(self._tick_fs, getattr(obj, "tick_fontsize", False))
        set_fs(self._legend_fs, getattr(obj, "legend_fontsize", False))
        self._linewidth.set(str(getattr(obj, "linewidth", 2)))

        self._set_y2_visible(getattr(obj, "plot_type", "") in ("twin_axes", "bode"))

    # ------------------------------------------------------------------
    # reading the widgets
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_float(s, default=False):
        s = s.strip()
        if not s:
            return default
        try:
            return float(s)
        except ValueError:
            return default

    def _parse_limits(self, lo_var, hi_var):
        lo, hi = self._parse_float(lo_var.get()), self._parse_float(hi_var.get())
        return False if lo is False or hi is False else (lo, hi)

    def _parse_fontsize(self, var):
        v = self._parse_float(var.get())
        return int(v) if v is not False else False

    def _plotter_kwargs(self):
        return dict(
            foldername=self.folder,
            plotstyle=self._plotstyle.get(),
            verbose=self._verbose.get(),
            title=self._title.get().strip() or False,
            xlabel=self._xlabel.get().strip(),
            ylabel1=self._ylabel1.get().strip(),
            ylabel2=self._ylabel2.get().strip(),
            xlimits=self._parse_limits(self._xlim_lo, self._xlim_hi),
            ylimits1=self._parse_limits(self._ylim1_lo, self._ylim1_hi),
            ylimits2=self._parse_limits(self._ylim2_lo, self._ylim2_hi),
            legend=self._legend.get(),
            figsize=(self._parse_float(self._figw.get(), 10), self._parse_float(self._figh.get(), 6)),
            title_fontsize=self._parse_fontsize(self._title_fs),
            label_fontsize=self._parse_fontsize(self._label_fs),
            tick_fontsize=self._parse_fontsize(self._tick_fs),
            legend_fontsize=self._parse_fontsize(self._legend_fs),
            linewidth=self._parse_float(self._linewidth.get(), default=2.0),
        )

    def _save_options(self):
        scale = self._parse_float(self._save_font_scale.get(), default=1.0)
        return SaveOptions(save_pickle=self._save_pickle.get(), pickle_name=self._pickle_name.get(),
                           save_png=self._save_png.get(), png_name=self._png_name.get(),
                           save_svg=self._save_svg.get(), svg_name=self._svg_name.get(),
                           font_scale=scale)

    # ------------------------------------------------------------------
    # building the Plotter and running
    # ------------------------------------------------------------------
    def _plotter_from_pickle(self, display_settings):
        plotter = self._pickles.load_selected()
        if plotter is None:
            messagebox.showerror("Error", "No pickle file selected.")
            return None
        plotter.update_display_settings(display_settings)   # GUI boxes win over the saved values
        columns = self._pickles.columns()                   # ...as do any edited labels / colours
        if columns is not None:
            plotter.columns = columns
        return plotter

    def _plotter_from_selection(self, plotter):
        plotter.dataframes = self.dataframes
        plotter.selected_files = self.selected_files
        plotter.plot_type = PLOT_TYPE_OF_MODE[self.mode]

        if self.mode == "plot_bode":
            plotter.start_freq, plotter.end_freq, plotter.sampling_rate = self._signals.bode_params()
            first_input = self._signals.first_bode_input()
            if first_input is None:
                messagebox.showerror("Error", "No output signals configured.")
                return None
            x_file, x_col = first_input   # kept so older code paths still find a shared input signal
        else:
            x_file, x_col = self._signals.x_source()

        plotter.x_data = x_col
        plotter.x_data_values = np.array(self.dataframes[x_file][x_col])
        plotter.columns = self._signals.columns()
        return plotter

    def _run(self):
        try:
            self._do_run()
        except Exception as ex:
            messagebox.showerror("Error", str(ex))
            traceback.print_exc()

    def _do_run(self):
        plotter = Plotter(**self._plotter_kwargs())
        if self.mode == "plot_pickle":
            plotter = self._plotter_from_pickle(plotter)
        else:
            plotter = self._plotter_from_selection(plotter)
        if plotter is None:
            return

        fig = plotter.build_figure()
        _saved, warnings = save_outputs(plotter, fig, self._save_options())   # save BEFORE show
        for w in warnings:
            messagebox.showwarning("Save", w)

        if self._display_plot.get():
            plt.show()
        else:
            plt.close(fig)

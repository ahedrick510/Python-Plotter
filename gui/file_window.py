"""file_window.py - screen 2: choose the data folder and which files to plot."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox

import data_io
from gui.theme import BG, PANEL, ACCENT, ACCENT2, TEXT, TEXT_DIM, FONT_H, FONT_B, FONT_S
from gui.widgets import make_entry, make_button, scrollable_frame


class FileSelectWindow(tk.Tk):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode
        self.result = None   # (folder, selected_files, dataframes) once the user continues
        self.title("Plotter - Select Data Files")
        self.configure(bg=BG)
        self.geometry("640x560")
        self._folder = tk.StringVar()
        self._file_vars = {}   # filename -> BooleanVar
        self._build()
        self.eval('tk::PlaceWindow . center')

    def _build(self):
        hdr = tk.Frame(self, bg=PANEL, pady=12, padx=20)
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"MODE: {self.mode.replace('_', ' ').upper()}",
                 bg=PANEL, fg=ACCENT, font=FONT_H).pack(anchor="w")
        tk.Label(hdr, text="Step 1 of 2  -  Choose data folder & files",
                 bg=PANEL, fg=TEXT_DIM, font=FONT_S).pack(anchor="w")

        body = tk.Frame(self, bg=BG, padx=28, pady=20)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="DATA FOLDER", bg=BG, fg=TEXT_DIM, font=FONT_H).pack(anchor="w")
        row = tk.Frame(body, bg=BG)
        row.pack(fill="x", pady=(4, 16))
        make_entry(row, textvariable=self._folder, width=46).pack(side="left", padx=(0, 8))
        make_button(row, "Browse", self._browse).pack(side="left")

        tk.Label(body, text="SELECT FILES TO PLOT", bg=BG, fg=TEXT_DIM, font=FONT_H).pack(anchor="w")
        tk.Label(body, text="(check all files you want to include)",
                 bg=BG, fg=TEXT_DIM, font=FONT_S).pack(anchor="w", pady=(0, 6))

        list_outer, self._list_inner = scrollable_frame(body)
        list_outer.pack(fill="both", expand=True)
        tk.Label(self._list_inner, text="Browse to a folder to list files",
                 bg=PANEL, fg=TEXT_DIM, font=FONT_S, pady=16).pack(fill="x")

        make_button(body, "CONTINUE  >>", self._continue,
                    accent=True).pack(pady=(16, 0), fill="x")

    def _browse(self):
        folder = filedialog.askdirectory(title="Select data folder")
        if not folder:
            return
        self._folder.set(folder)
        self._populate_files(folder)

    def _populate_files(self, folder):
        for w in self._list_inner.winfo_children():
            w.destroy()
        self._file_vars.clear()

        files = data_io.list_data_files(folder)
        if not files:
            tk.Label(self._list_inner, text="No .xlsx / .csv / .mat files found.",
                     bg=PANEL, fg=ACCENT2, font=FONT_S, pady=12).pack(fill="x")
            return

        for f in files:
            var = tk.BooleanVar(value=False)
            self._file_vars[f] = var
            row = tk.Frame(self._list_inner, bg=PANEL, pady=4, padx=10)
            row.pack(fill="x")
            tk.Checkbutton(row, variable=var, bg=PANEL, activebackground=PANEL,
                           selectcolor=BG, fg=ACCENT, highlightthickness=0).pack(side="left")
            tk.Label(row, text=f, bg=PANEL, fg=TEXT, font=FONT_B).pack(side="left")

    def _continue(self):
        folder = self._folder.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showerror("Error", "Please select a valid folder.")
            return

        selected = [f for f, v in self._file_vars.items() if v.get()]
        if not selected:
            messagebox.showerror("Error", "Please select at least one file.")
            return

        dataframes = {}
        for f in selected:
            try:
                dataframes[f] = data_io.load_file(folder, f)
            except Exception as ex:
                messagebox.showerror("Load Error", f"Could not load {f}:\n{ex}")
                return

        self.result = (folder, selected, dataframes)
        self.destroy()

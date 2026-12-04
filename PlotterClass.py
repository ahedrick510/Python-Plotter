######################################
# PLOTTER CLASS ######################
# BY: ALEXANDER HEDRICK ##############
######################################

# The goal of this class is to make plotting data as easy, quick, and customizable as possible,
# in particular for plotting recorded data vs data from video which might not match up in terms of length.
# Because of this, there is a SINGLE x-axis for all data, so all data should be recorded over the same amount of time.
# The script will take care of any differences in length.
#
# The user points the class to a folder with data files (xlsx, csv or mat) and then selects which files and columns to plot.
# The user can customize the plot with titles, axis labels, axis limits, and legend options.
#
# WHAT LIVES WHERE
#   PlotterClass.py  (this file)  the Plotter object: holds the settings + data, and the command-line prompts.
#                                 DO NOT RENAME THIS FILE OR CLASS - saved .pkl files refer to "PlotterClass.Plotter".
#   plot_drawing.py               all the matplotlib drawing code
#   bode_math.py                  FFT / transfer-function maths
#   column_specs.py               the format of each plotted signal (old + new pickles)
#   data_io.py                    reading xlsx / csv / mat files
#   pickle_io.py, plot_output.py  saving pickles, PNG and SVG

import os
import numpy as np
import matplotlib.pyplot as plt

import data_io
import plot_drawing
from column_specs import SignalSpec, build_entry
from pickle_io import load_plotter_pickle, save_plotter_pickle
from plot_output import safe_filename, save_svg


# Plotter class
class Plotter:
    # Default colour cycle (kept here so existing scripts that use Plotter.DEFAULT_COLORS still work)
    DEFAULT_COLORS = plot_drawing.DEFAULT_COLORS

    # Settings copied from one Plotter to another when re-plotting a pickle with new display settings
    DISPLAY_SETTINGS = ('foldername', 'plotstyle', 'verbose', 'title', 'xlabel', 'ylabel1', 'ylabel2',
                        'xlimits', 'ylimits1', 'ylimits2', 'legend', 'figsize', 'title_fontsize',
                        'label_fontsize', 'tick_fontsize', 'legend_fontsize', 'linewidth')

    # Values assumed for settings missing from pickles written by older versions
    _STATE_DEFAULTS = dict(ylabel2='', ylimits2=False, linewidth=2.0, title_fontsize=False,
                           label_fontsize=False, tick_fontsize=False, legend_fontsize=False)

    def __init__(self, foldername, plotstyle, verbose, title, xlabel, ylabel1, ylabel2, xlimits, ylimits1, ylimits2, legend, figsize, title_fontsize, label_fontsize, tick_fontsize, legend_fontsize, linewidth):
        self.foldername = foldername # folder name where the data is stored
        self.plotstyle = plotstyle # plot style to use
        self.title = title # title of the plot
        self.xlabel = xlabel # x-axis label
        self.ylabel1 = ylabel1 # y-axis label
        self.ylabel2 = ylabel2 # y-axis label for second y-axis (if applicable)
        self.xlimits = xlimits # x-axis limits
        self.ylimits1 = ylimits1 # y-axis limits for first y-axis (if applicable)
        self.ylimits2 = ylimits2 # y-axis limits for second y-axis (if applicable)
        self.legend = legend # whether to show legend
        self.verbose = verbose # whether to print data information
        self.figsize = figsize # figure size
        self.title_fontsize = title_fontsize # title font size
        self.label_fontsize = label_fontsize # label font size
        self.tick_fontsize = tick_fontsize # tick font size
        self.legend_fontsize = legend_fontsize # legend font size
        self.linewidth = linewidth # line width for plots

    # ------------------------------------------------------------------
    # pickling (what goes into / comes out of a .pkl file)
    # ------------------------------------------------------------------
    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop('save_data_plot', None)   # never store a stray override of the method below
        return state

    def __setstate__(self, state):
        state = dict(state)
        # Older GUI versions stored a do-nothing function here to silence the prompts.
        # Drop it so the real method is used (the GUI no longer needs the trick).
        state.pop('save_data_plot', None)
        for key, default in self._STATE_DEFAULTS.items():
            state.setdefault(key, default)
        self.__dict__.update(state)

    def update_display_settings(self, other):
        """Copy the display settings (title, labels, limits, fonts, ...) from another Plotter."""
        for name in self.DISPLAY_SETTINGS:
            setattr(self, name, getattr(other, name))

    # ------------------------------------------------------------------
    # drawing + saving
    # ------------------------------------------------------------------
    def build_figure(self):
        """Draw the plot and return the matplotlib Figure (no prompts, nothing saved)."""
        return plot_drawing.build_figure(self)

    def plot_data(self):
        """Draw the plot, then ask (command line) whether to save it."""
        fig = self.build_figure()
        self.save_data_plot()
        return fig

    def save_data_plot(self):
        # Asks user if they want to save the settings to a pickle file AND/OR save the plot as an image file.
        if input("Do you want to pickle the settings to easily plot later? (y/n): ").lower() == 'y':
            pickle_dir = os.path.join(self.foldername, 'Pickles')
            os.makedirs(pickle_dir, exist_ok=True)
            pickle_name = input("Enter name for pickle file (without .pkl extension, NO SPACES): ")
            save_plotter_pickle(self, os.path.join(pickle_dir, pickle_name + '.pkl'))
            print("Class pickled!")

        for ext in ('png', 'svg'):
            if input(f"Do you want to save the plot as an {ext} file? (y/n): ").lower() == 'y':
                plots_dir = os.path.join(self.foldername, 'Plots')
                os.makedirs(plots_dir, exist_ok=True)
                plot_name = input("Enter name for figure (or hit enter to save as title of plot): ")
                plot_name = safe_filename(plot_name or (self.title if self.title else 'plot'))
                path = os.path.join(plots_dir, f"{plot_name}.{ext}")
                if ext == 'svg':
                    save_svg(plt.gcf(), path)     # keeps text editable in Inkscape
                else:
                    plt.savefig(path, bbox_inches='tight', dpi=300)
                print(f"Plot saved to {plots_dir} as {plot_name}.{ext}")

    # ------------------------------------------------------------------
    # command-line workflows
    # ------------------------------------------------------------------
    def plot_pickle(self):
        # Load a previously saved pickle file containing a Plotter class instance
        # The folder in "foldername" should contain a "Pickles" subfolder with the pickle files.
        pickle_path = os.path.join(self.foldername, 'Pickles')
        pickles = [f for f in os.listdir(pickle_path) if f.endswith('.pkl')]

        for i, file in enumerate(pickles):
            print(f"Pickle {i}: {file}")
        pickle_idx = int(input("\nEnter index of pickle to load: "))
        plotpickle = load_plotter_pickle(os.path.join(pickle_path, pickles[pickle_idx]))

        plotpickle.update_display_settings(self)   # new settings win over the saved ones
        plotpickle.plot_data()

    def select_data(self):
        # Creates a list of files in the given folder that are xlsx, csv or mat files,
        # then prompts user to select which files to plot. Finally, the function
        # loads the selected files into pandas dataframes.

        # Print intro message
        print("\n\n")
        print("##############################################")
        print("#                                            #")
        print("#       WELCOME TO THE PLOTTING TOOL :)      #")
        print("#                                            #")
        print("##############################################")
        print("\n\n")

        # Make a list of data files
        path = self.foldername
        self.data_files = data_io.list_data_files(path)
        data_file_len = len(self.data_files)

        # Prompt user to select files
        print("Select files to plot (comma separated indices):")
        for i, file in enumerate(self.data_files):
            print(f"File {i}: {file}")

        temp_indices = input("\nEnter indices for data you want to plot (comma separated): ")
        try:
            self.selected_indices = [int(x) for x in temp_indices.split(',')]
            if not all(0 <= idx < data_file_len for idx in self.selected_indices):
                print("Invalid indices. Please try again.")
        except ValueError:
            print("Invalid input. Please enter comma separated indices.")

        # Load the selected data files into dataframes dictionary
        self.selected_files = [self.data_files[i] for i in self.selected_indices]
        self.dataframes = {file: data_io.load_file(path, file) for file in self.selected_files}

        # If verbose, print head of each dataframe
        if self.verbose:
            for file, df in self.dataframes.items():
                print(f"\nData from {file}:")
                print(df.head())
            print("\n\n\n\n")

    def _prompt_for_x_source(self, what="x-axis"):
        # Asks which dataframe + column supplies the shared x-axis (or the Bode input signal).
        for i, key in enumerate(self.dataframes):
            print(f"Key {i}: {key}")
        self.frame_with_x = int(input(f"\nEnter key of dataframe to use for {what}: "))
        x_key = list(self.dataframes.keys())[self.frame_with_x]

        print(f"\nColumns in {x_key}:")
        for i, col in enumerate(self.dataframes[x_key].columns):
            print(f"Column {i}: {col}")
        self.x_idx = int(input(f"\nEnter index of column to use for {what}: "))
        self.x_data = self.dataframes[x_key].columns[self.x_idx]
        self.x_data_values = np.array(self.dataframes[x_key][self.x_data])
        return x_key

    def _prompt_for_signals(self, plot_type, what="y-axis", x_key=None):
        # Asks which columns to plot (and how) from every loaded dataframe.
        self.columns = {}
        for file, df in self.dataframes.items():
            print(f"\nColumns in {file}:")
            for i, col in enumerate(df.columns):
                print(f"Column {i}: {col}")
            if plot_type == 'bode':
                y_idx = input(f"\nEnter index of column(s) to perform fft from {file} (comma separated): ")
            else:
                y_idx = input(f"\nEnter index of column(s) to plot on y-axis for {file} (comma separated): ")

            entries = []
            for idx in [int(x) for x in y_idx.split(',')]:
                noun = "signal" if plot_type == 'bode' else "column"
                label = input(f"\nEnter label for {noun} {idx} for {file} (or press Enter to use column name): ")
                axis = None
                if plot_type == 'twin_axes':
                    axis = int(input("\nIs this y-axis for the first or second axis? (Enter 1 or 2): "))
                color = input(f"Enter color for {noun} {idx} for {file} (or press Enter for auto): ")
                default_ls = 'auto' if plot_type == 'twin_axes' else "'-'"
                linestyle = input(f"Enter linestyle for {noun} {idx} for {file} (-, --, -., : | Enter for {default_ls}): ")
                alpha = input(f"Enter alpha (0-1) for {noun} {idx} for {file} (or press Enter for 1.0): ")
                spec = SignalSpec(col=df.columns[idx],
                                  label=label if label else df.columns[idx],
                                  color=color if color else 'auto',
                                  linestyle=linestyle if linestyle else ('auto' if plot_type == 'twin_axes' else '-'),
                                  alpha=alpha if alpha else 1.0,
                                  axis=axis,
                                  in_file=x_key if plot_type == 'bode' else None,
                                  in_col=self.x_data if plot_type == 'bode' else None)
                entries.append(build_entry(plot_type, spec))
            self.columns[file] = tuple(entries)

        if self.verbose:
            print("\nSelected columns for plotting:")
            for file, entries in self.columns.items():
                for entry in entries:
                    print(f"{file}: {entry}")
            print("\n\n\n\n")

    def plot_single_axis(self):
        self.select_data()
        self.plot_type = 'single_axis'
        x_key = self._prompt_for_x_source("x-axis")
        self._prompt_for_signals('single_axis', x_key=x_key)
        self.plot_data()

    def plot_twin_axes(self):
        self.select_data()
        self.plot_type = 'twin_axes'
        x_key = self._prompt_for_x_source("x-axis")
        self._prompt_for_signals('twin_axes', x_key=x_key)
        self.plot_data()

    def plot_bode(self, start_freq, end_freq, sampling_rate):
        # Prompts user to select which column is input and which column(s) are output for bode plot
        self.select_data()
        self.plot_type = 'bode'

        # Record frequency parameters
        self.start_freq = start_freq        # Hz, start frequency of chirp
        self.end_freq = end_freq            # Hz, end frequency of chirp
        self.sampling_rate = sampling_rate  # Hz, sampling rate of INPUT signal

        x_key = self._prompt_for_x_source("input signal")
        self._prompt_for_signals('bode', x_key=x_key)
        self.plot_data()

    def mat_struct_to_dataframe(self, path: str, file: str):
        # Kept for backwards compatibility; the real code lives in data_io.py
        return data_io.mat_struct_to_dataframe(path, file)

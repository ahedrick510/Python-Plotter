###################################### 
# PLOTTER CLASS ######################
# BY: ALEXANDER HEDRICK ##############
######################################

# The goal of this class is to make plotting data as easy, quick, and customizable as possible,
# in particular for plotting recorded data vs data from video which might not match up in terms of length. 
# Because of this, there is a SINGLE x-axis for all data, so all data should be recorded over the same amount of time.
# The script will take care of any differences in length.

# The user points the class to a folder with data files (xlsx or csv) and then selects which files and columns to plot.
# The user can customize the plot with titles, axis labels, axis limits, and legend options

import data
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import pickle
from scipy.io import loadmat
from scipy.interpolate import interp1d
import scienceplots

# Plotter class
class Plotter:
    # Default color cycle used whenever a dataset's color is left as "auto" (or blank).
    # Kept as a class attribute so both the CLI prompts and the GUI can reference the
    # same palette / cycle length.
    DEFAULT_COLORS = ['tab:blue', 'tab:orange', 'tab:green', 'tab:red', 'tab:purple',
                       'tab:brown', 'tab:pink', 'tab:gray', 'tab:olive', 'tab:cyan']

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

    def _resolve_style(self, color, linestyle, alpha, counter, default_color=None, default_linestyle='-'):
        # Resolves the per-dataset color/linestyle/alpha that should actually be used for
        # plotting. "auto" (or blank/None) color falls back to the default color cycle
        # (or an explicit default_color, e.g. for twin-axes), so a pickle that stored
        # "auto" will always reproduce the same colors on replot (same order = same result).
        if not color or color == 'auto':
            color = default_color if default_color else self.DEFAULT_COLORS[counter % len(self.DEFAULT_COLORS)]
        if not linestyle or linestyle == 'auto':
            linestyle = default_linestyle
        try:
            alpha = 1.0 if alpha in (None, '', 'auto') else float(alpha)
        except (TypeError, ValueError):
            alpha = 1.0
        return color, linestyle, alpha

    def plot_pickle(self):
        # Load a previously saved pickle file containing a Plotter class instance
        # The folder in "foldername" should contain a "Pickles" subfolder with the pickle files.
        pickle_path = os.path.join(self.foldername, 'Pickles')
        pickles = [f for f in os.listdir(pickle_path) if f.endswith('.pkl')]

        for i, file in enumerate(pickles):
            print(f"Pickle {i}: {file}")
        pickle_idx = int(input("\nEnter index of pickle to load: "))
        with open(os.path.join(pickle_path, pickles[pickle_idx]), 'rb') as f:
            plotpickle = pickle.load(f)

        plotpickle.foldername = self.foldername # update foldername in case moved
        plotpickle.plotstyle = self.plotstyle # update plotstyle
        plotpickle.verbose = self.verbose # update verbose setting
        plotpickle.title = self.title # update title
        plotpickle.xlabel = self.xlabel # update xlabel
        plotpickle.ylabel1 = self.ylabel1 # update ylabel1
        plotpickle.ylabel2 = self.ylabel2 # update ylabel2
        plotpickle.xlimits = self.xlimits # update xlimits
        plotpickle.ylimits1 = self.ylimits1 # update ylimits1
        plotpickle.ylimits2 = self.ylimits2 # update ylimits2
        plotpickle.legend = self.legend # update legend setting
        plotpickle.figsize = self.figsize # update figsize
        plotpickle.title_fontsize = self.title_fontsize # update title fontsize
        plotpickle.label_fontsize = self.label_fontsize # update label fontsize
        plotpickle.tick_fontsize = self.tick_fontsize # update tick fontsize
        plotpickle.legend_fontsize = self.legend_fontsize # update legend fontsize
        plotpickle.linewidth = self.linewidth # update linewidth (previously missing, so a
                                               # re-loaded pickle would silently keep the OLD
                                               # linewidth instead of picking up a new setting)

        plotpickle.plot_data()

    def select_data(self):
        # Creates a list of files in the given folder that are xlsx or csv files,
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
        self.data_files = [f for f in os.listdir(path) if f.endswith('.xlsx') or f.endswith('.csv') or f.endswith('.mat')]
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
        self.dataframes = {}
        for file in self.selected_files:
            name = file
            if file.endswith('.xlsx'):
                self.dataframes[name] = pd.read_excel(os.path.join(path, file))
            elif file.endswith('.csv'):
                self.dataframes[name] = pd.read_csv(os.path.join(path, file))
            elif file.endswith('.mat'):
                self.dataframes[name] = self.mat_struct_to_dataframe(path, file)
                print(self.dataframes[name].head())

        self.selected_files = [self.data_files[i] for i in self.selected_indices]

        # If verbose, print head of each dataframe
        if self.verbose:
            for file, df in self.dataframes.items():
                print(f"\nData from {file}:")
                print(df.head())
            print("\n\n\n\n")

    def plot_single_axis(self):
        self.select_data()
        self.plot_type = 'single_axis'

        # Obtain x-axis (common to all plots)
        for i, key in enumerate(self.dataframes):
            print(f"Key {i}: {key}")
        self.frame_with_x = int(input("\nEnter key of dataframe to use for x-axis: "))
        x_key = list(self.dataframes.keys())[self.frame_with_x]

        # Prompt user to select x-axis from selected dataframe
        print(f"\nColumns in {x_key}:")
        for i, col in enumerate(self.dataframes[x_key].columns):
            print(f"Column {i}: {col}")
        self.x_idx = int(input("\nEnter index of column to use for x-axis: "))
        self.x_data = self.dataframes[x_key].columns[self.x_idx]
        self.x_data_values = np.array(self.dataframes[x_key][self.x_data])

        # Prompt user to select y-axis from each dataframe
        self.columns = {}
        for file, df in self.dataframes.items():
            print(f"\nColumns in {file}:")
            for i, col in enumerate(df.columns):
                print(f"Column {i}: {col}")
            y_idx = input(f"\nEnter index of column(s) to plot on y-axis for {file} (comma separated): ")
            y_idx_int = [int(x) for x in y_idx.split(',')]

            cur_cols = []
            for idx in y_idx_int:
                label = input(f"\nEnter label for column {idx} for {file} (or press Enter to use column name): ")
                color = input(f"Enter color for column {idx} for {file} (or press Enter for auto): ")
                linestyle = input(f"Enter linestyle for column {idx} for {file} (-, --, -., : | Enter for '-'): ")
                alpha = input(f"Enter alpha (0-1) for column {idx} for {file} (or press Enter for 1.0): ")
                cur_cols.append((df.columns[idx], label if label else df.columns[idx],
                                  color if color else 'auto', linestyle if linestyle else '-',
                                  alpha if alpha else 1.0))
            
            # Store as list of tuples: (column, label, color, linestyle, alpha)
            self.columns[file] = tuple(cur_cols)

        if self.verbose:
            print("\nSelected columns for plotting:")
            for file, col in self.columns.items():
                for (y_col, lab, color, linestyle, alpha) in self.columns[file]:
                    print(f"{file}: y -> {y_col}, label -> {lab}, color -> {color}, linestyle -> {linestyle}, alpha -> {alpha}")
            print("\n\n\n\n")
        
        self.plot_data()

    def plot_twin_axes(self):
        self.select_data()
        # Prompts user to select which columns to plot on x and y axes for twin axes
        self.plot_type = 'twin_axes'

        # Obtain x-axis (common to both plots)
        for i, key in enumerate(self.dataframes):
            print(f"Key {i}: {key}")
        self.frame_with_x = int(input("\nEnter key of dataframe to use for x-axis: "))
        x_key = list(self.dataframes.keys())[self.frame_with_x]

        # Prompt user to select x-axis from selected dataframe
        print(f"\nColumns in {x_key}:")
        for i, col in enumerate(self.dataframes[x_key].columns):
            print(f"Column {i}: {col}")
        self.x_idx = int(input("\nEnter index of column to use for x-axis: "))
        self.x_data = self.dataframes[x_key].columns[self.x_idx]
        self.x_data_values = np.array(self.dataframes[x_key][self.x_data])

        # Prompt user to select y-axis from each dataframe
        self.columns = {}
        for file, df in self.dataframes.items():
            print(f"\nColumns in {file}:")
            for i, col in enumerate(df.columns):
                print(f"Column {i}: {col}")

            y_idx = input(f"\nEnter index of column(s) to plot on y-axis for {file} (comma separated): ")
            y_idx_int = [int(x) for x in y_idx.split(',')]

            cur_cols = []
            for idx in y_idx_int:
                label = input(f"\nEnter label for column {idx} for {file} (or press Enter to use column name): ")
                y_axis = int(input(f"\nIs this y-axis for the first or second axis? (Enter 1 or 2): "))
                color = input(f"Enter color for column {idx} for {file} (or press Enter for auto): ")
                linestyle = input(f"Enter linestyle for column {idx} for {file} (-, --, -., : | Enter for default): ")
                alpha = input(f"Enter alpha (0-1) for column {idx} for {file} (or press Enter for 1.0): ")
                cur_cols.append((df.columns[idx], y_axis, label if label else df.columns[idx],
                                  color if color else 'auto', linestyle if linestyle else 'auto',
                                  alpha if alpha else 1.0))
            
            # Store as list of tuples: (column, axis, label, color, linestyle, alpha)
            self.columns[file] = tuple(cur_cols)

        if self.verbose:
            print("\nSelected columns for plotting:")
            for file, col in self.columns.items():
                for (y_col, y_ax, lab, color, linestyle, alpha) in self.columns[file]:
                    print(f"{file}: y -> {y_col}, y-axis {y_ax}, label -> {lab}, color -> {color}, linestyle -> {linestyle}, alpha -> {alpha}")
            print("\n\n\n\n")

        self.plot_data()

    def plot_bode(self, start_freq, end_freq, sampling_rate):
        # Prompts user to select which column is input and which column(s) are output for bode plot
        self.select_data()
        self.plot_type = 'bode'

        # Record frequency parameters
        self.start_freq = start_freq        # Hz, start frequency of chirp
        self.end_freq = end_freq            # Hz, end frequency of chirp
        self.sampling_rate = sampling_rate  # Hz, sampling rate of INPUT signal

        # Obtain input signal 
        for i, key in enumerate(self.dataframes):
            print(f"Key {i}: {key}")
        self.frame_with_x = int(input("\nEnter key of dataframe to use for input signal: "))
        x_key = list(self.dataframes.keys())[self.frame_with_x]

        # Prompt user to select input from selected dataframe
        print(f"\nColumns in {x_key}:")
        for i, col in enumerate(self.dataframes[x_key].columns):
            print(f"Column {i}: {col}")
        self.x_idx = int(input("\nEnter index of column to use for input signal: "))
        self.x_data = self.dataframes[x_key].columns[self.x_idx]
        self.x_data_values = np.array(self.dataframes[x_key][self.x_data])

        # Prompt user to select signals to use as outputs for bode plot (signals to perform fft on)
        self.columns = {}
        for file, df in self.dataframes.items():
            print(f"\nColumns in {file}:")
            for i, col in enumerate(df.columns):
                print(f"Column {i}: {col}")
            y_idx = input(f"\nEnter index of column(s) to perform fft from {file} (comma separated): ")
            y_idx_int = [int(x) for x in y_idx.split(',')]

            cur_cols = []
            for idx in y_idx_int:
                label = input(f"\nEnter label for signal {idx} for {file} (or press Enter to use column name): ")
                color = input(f"Enter color for signal {idx} for {file} (or press Enter for auto): ")
                linestyle = input(f"Enter linestyle for signal {idx} for {file} (-, --, -., : | Enter for '-'): ")
                alpha = input(f"Enter alpha (0-1) for signal {idx} for {file} (or press Enter for 1.0): ")
                cur_cols.append((df.columns[idx], label if label else df.columns[idx],
                                  color if color else 'auto', linestyle if linestyle else '-',
                                  alpha if alpha else 1.0))
            
            # Store as list of tuples: (column, label, color, linestyle, alpha)
            self.columns[file] = tuple(cur_cols)

        if self.verbose:
            print("\nSelected columns for plotting:")
            for file, col in self.columns.items():
                for (y_col, lab, color, linestyle, alpha) in self.columns[file]:
                    print(f"{file}: y -> {y_col}, label -> {lab}, color -> {color}, linestyle -> {linestyle}, alpha -> {alpha}")
            print("\n\n\n\n")
        
        self.plot_data()

    def plot_data(self):
        # Plots the selected data with given customizations.

        plt.rcdefaults()

        # Set plot style
        if self.plotstyle == 'seaborn-talk':
            try:
                plt.style.use('seaborn-talk')
            except OSError:
                # matplotlib >= 3.6 renamed the built-in seaborn styles
                plt.style.use('seaborn-v0_8-talk')
        elif self.plotstyle == 'science':
            plt.style.use('science')
        elif self.plotstyle == 'science-ieee':
            plt.style.use(['science','ieee'])
            # ieee.mplstyle hard-codes font.size: 8, calibrated for its own
            # default figure width of 3.3in (a single column of a two-column
            # IEEE paper). axes.labelsize / xtick.labelsize / legend.fontsize
            # are all left unset by that style sheet, so they silently
            # inherit this same 8pt too. If a wider custom figsize is used
            # (very common here), that fixed 8pt becomes proportionally tiny
            # on the larger canvas - this is the "science-ieee fonts are
            # smaller than expected" issue. Rescale the base font size to the
            # actual figsize width so text keeps the same RELATIVE size the
            # style was designed to have, regardless of what figsize is used.
            IEEE_DEFAULT_WIDTH_IN = 3.3
            if self.figsize:
                scale = self.figsize[0] / IEEE_DEFAULT_WIDTH_IN
                plt.rcParams['font.size'] = plt.rcParams['font.size'] * scale
        else:
            print("Invalid plot style. Using default.")
            try:
                plt.style.use('seaborn-talk')
            except OSError:
                plt.style.use('seaborn-v0_8-talk')



        if self.plot_type == 'twin_axes':
            if not self.figsize:
                self.figsize = (10, 6)
            fig, ax1 = plt.subplots(figsize=self.figsize)
            ax2 = ax1.twinx()
            
            # Default (axis-based) colors/linestyles - used for spine/tick coloring and
            # as the "auto" fallback for any dataset that doesn't specify its own color.
            ax1_color = 'tab:blue'
            ax2_color = 'tab:orange'

            counter = 0
            for file, df in self.dataframes.items():
                for entry in self.columns[file]:
                    # Support both the new 6-tuple format (with style overrides) and the
                    # old 3-tuple format (col, axis, label) for backwards compatibility
                    # with pickles saved before this feature existed.
                    if len(entry) == 6:
                        y_col, y_ax, label, color, linestyle, alpha = entry
                    else:
                        y_col, y_ax, label = entry
                        color, linestyle, alpha = 'auto', 'auto', 1.0

                    default_color = ax1_color if y_ax == 1 else ax2_color
                    default_linestyle = '-' if y_ax == 1 else '--'
                    c, ls, a = self._resolve_style(color, linestyle, alpha, counter,
                                                    default_color=default_color,
                                                    default_linestyle=default_linestyle)
                    target_ax = ax1 if y_ax == 1 else ax2
                    target_ax.plot(np.linspace(self.x_data_values[0], self.x_data_values[-1], len(df[y_col])),
                                    df[y_col], color=c, alpha=a, linestyle=ls, label=label, lw=self.linewidth)
                    counter += 1

            # set axis (spine/tick/label) colors - these stay tied to the axis, not to
            # any individual dataset's color override
            ax1.yaxis.label.set_color(ax1_color)
            ax1.spines['left'].set_color(ax1_color)
            ax1.tick_params(axis='y', colors=ax1_color)

            ax2.yaxis.label.set_color(ax2_color)
            ax2.spines['right'].set_color(ax2_color)
            ax2.tick_params(axis='y', colors=ax2_color)
            if self.title:
                if self.title_fontsize is False:
                    ax1.set_title(self.title)
                else:
                    ax1.set_title(self.title, fontsize=self.title_fontsize)
            if self.label_fontsize is False:
                ax1.set_xlabel(self.xlabel)
                ax1.set_ylabel(self.ylabel1)
                ax2.set_ylabel(self.ylabel2)
            else:
                ax1.set_xlabel(self.xlabel, fontsize=self.label_fontsize)
                ax1.set_ylabel(self.ylabel1, fontsize=self.label_fontsize)
                ax2.set_ylabel(self.ylabel2, fontsize=self.label_fontsize)
            if self.tick_fontsize is False:
                ax1.tick_params(axis='x')  # Change x-axis tick label font size
                ax1.tick_params(axis='y')  # Change y-axis tick label font size
                ax2.tick_params(axis='y')  # Change y-axis tick label font size
            else:
                ax1.tick_params(axis='x', labelsize=self.tick_fontsize)  # Change x-axis tick label font size
                ax1.tick_params(axis='y', labelsize=self.tick_fontsize)  # Change y-axis tick label font size
                ax2.tick_params(axis='y', labelsize=self.tick_fontsize)  # Change y-axis tick label font size
            if self.xlimits:
                ax1.set_xlim(self.xlimits)
            if self.ylimits1:
                ax1.set_ylim(self.ylimits1)
            if self.ylimits2:
                ax2.set_ylim(self.ylimits2)

            if self.legend:
                # remove duplicate labels in legend
                handles1, labels1 = ax1.get_legend_handles_labels()
                handles2, labels2 = ax2.get_legend_handles_labels()
                by_label1 = dict(zip(labels1, handles1))
                by_label2 = dict(zip(labels2, handles2))
                if self.legend_fontsize is False:
                    ax1.legend(by_label1.values(), by_label1.keys(), loc ='lower left')
                    ax2.legend(by_label2.values(), by_label2.keys(), loc ='lower right')
                else:
                    ax1.legend(by_label1.values(), by_label1.keys(), loc ='lower left', fontsize=self.legend_fontsize)
                    ax2.legend(by_label2.values(), by_label2.keys(), loc ='lower right', fontsize=self.legend_fontsize)
            # ax1.grid()

            self.save_data_plot()
            # plt.show()

        elif self.plot_type == 'single_axis':
            if not self.figsize:
                self.figsize = (10, 6)
            plt.figure(figsize=self.figsize)

            color_counter = 0
            for file, df in self.dataframes.items():
                for entry in self.columns[file]:
                    # Support both the new 5-tuple format (with style overrides) and the
                    # old 2-tuple format (col, label) for backwards compatibility with
                    # pickles saved before this feature existed.
                    if len(entry) == 5:
                        y_col, label, color, linestyle, alpha = entry
                    else:
                        y_col, label = entry
                        color, linestyle, alpha = 'auto', '-', 1.0

                    c, ls, a = self._resolve_style(color, linestyle, alpha, color_counter)
                    plt.plot(np.linspace(self.x_data_values[0], self.x_data_values[-1], len(df[y_col])),
                              df[y_col], color=c, alpha=a, linestyle=ls, label=label, lw=self.linewidth)
                    color_counter += 1

            if self.title:
                if self.title_fontsize is False:
                    plt.title(self.title)
                else:
                    plt.title(self.title, fontsize=self.title_fontsize)
            if self.label_fontsize is False:
                plt.xlabel(self.xlabel)
                plt.ylabel(self.ylabel1)
            else:
                plt.xlabel(self.xlabel, fontsize=self.label_fontsize)
                plt.ylabel(self.ylabel1, fontsize=self.label_fontsize)
            if self.tick_fontsize is False:
                plt.tick_params(axis='x')  # Change x-axis tick label font size
                plt.tick_params(axis='y')  # Change y-axis tick label font size
            else:
                plt.tick_params(axis='x', labelsize=self.tick_fontsize)  # Change x-axis tick label font size
                plt.tick_params(axis='y', labelsize=self.tick_fontsize)  # Change y-axis tick label font size
            if self.xlimits:
                plt.xlim(self.xlimits)
            if self.ylimits1:
                plt.ylim(self.ylimits1)
            if self.legend:
                # remove duplicate labels in legend
                handles, labels = plt.gca().get_legend_handles_labels()
                by_label = dict(zip(labels, handles))
                if self.legend_fontsize is False:
                    plt.legend(by_label.values(), by_label.keys())
                else:
                    plt.legend(by_label.values(), by_label.keys(), fontsize=self.legend_fontsize)
            # plt.grid()

            self.save_data_plot()
            # plt.show()

        elif self.plot_type == 'bode':
            if not self.figsize:
                self.figsize = (10, 6)
            plt.figure(figsize=self.figsize)

            color_counter = 0
            for file, df in self.dataframes.items():
                for entry in self.columns[file]:
                    # Support both the new 5-tuple format (with style overrides) and the
                    # old 2-tuple format (col, label) for backwards compatibility with
                    # pickles saved before this feature existed.
                    if len(entry) == 5:
                        y_col, label, color, linestyle, alpha = entry
                    else:
                        y_col, label = entry
                        color, linestyle, alpha = 'auto', '-', 1.0
                    c, ls, a = self._resolve_style(color, linestyle, alpha, color_counter)

                    # Subtract mean to remove DC component and skip samples if specified
                    input_signal = self.x_data_values - np.mean(self.x_data_values)

                    # Create frequency array
                    n = len(input_signal)
                    d = 1 / self.sampling_rate  # Sampling interval
                    freq = np.fft.rfftfreq(n, d) # Frequency bins

                    # Resample output if necessary to match lengths
                    if n != len(df[y_col]):
                        # Interpolate to match lengths
                        f_interp = interp1d(np.linspace(0, 1, len(df[y_col])), df[y_col], kind='linear', fill_value="extrapolate")
                        output_resampled = f_interp(np.linspace(0, 1, n))
                        output_signal = output_resampled - np.mean(output_resampled)
                    else:
                        output_signal = df[y_col] - np.mean(df[y_col])

                    # Compute FFTs
                    input_fft = np.fft.rfft(input_signal)
                    output_fft = np.fft.rfft(output_signal)
                    H = output_fft / input_fft

                    # Smooth H
                    window_size = 7  # Must be odd
                    H_magnitude = np.abs(H)
                    H_phase = np.angle(H)
                    H_magnitude_smooth = np.convolve(H_magnitude, np.ones(window_size)/window_size, mode='same')
                    H_phase_smooth = np.convolve(H_phase, np.ones(window_size)/window_size, mode='same')
                    H = H_magnitude_smooth * np.exp(1j * H_phase_smooth)
                    print(f"Smoothing FFT data with moving average, window size = {window_size}")

                    # Compute magnitude and phase
                    # magnitude = 20 * np.log10(np.abs(H))
                    magnitude = np.abs(H)
                    phase = np.angle(H, deg=True)


                    # Plot Bode plots
                    plt.subplot(2, 1, 1, label = "bode_magnitude")
                    plt.plot(freq, magnitude, color=c, alpha=a, linestyle=ls, label=label, lw=self.linewidth)
                    # plt.ylabel('Magnitude (abs)')
                    if self.label_fontsize is False:
                        plt.ylabel('Magnitude (abs)')
                    else:
                        plt.ylabel('Magnitude (abs)', fontsize=self.label_fontsize)
                    plt.grid(which='both', axis='both')
                    if self.ylimits1:
                        plt.ylim(self.ylimits1)
                    plt.xlim(self.xlimits if self.xlimits else (self.start_freq, self.end_freq))

                    plt.subplot(2, 1, 2, label = "bode_phase")
                    plt.plot(freq, phase, color=c, alpha=a, linestyle=ls, label=label, lw=self.linewidth)
                    # plt.xlabel('Frequency (Hz)')
                    # plt.ylabel('Phase (deg)')
                    if self.label_fontsize is False:
                        plt.xlabel('Frequency (Hz)')
                        plt.ylabel('Phase (deg)')
                    else:
                        plt.xlabel('Frequency (Hz)', fontsize=self.label_fontsize)
                        plt.ylabel('Phase (deg)', fontsize=self.label_fontsize)
                    plt.grid(which='both', axis='both')
                    if self.ylimits2:
                        plt.ylim(self.ylimits2)
                    plt.xlim(self.xlimits if self.xlimits else (self.start_freq, self.end_freq))

                    color_counter += 1

            if self.title:
                if self.title_fontsize is False:
                    plt.title(self.title)
                else:
                    plt.title(self.title, fontsize=self.title_fontsize)
            if self.tick_fontsize is False:
                plt.tick_params(axis='x')  # Change x-axis tick label font size
                plt.tick_params(axis='y')  # Change y-axis tick label font size
            else:
                plt.tick_params(axis='x', labelsize=self.tick_fontsize)  # Change x-axis tick label font size
                plt.tick_params(axis='y', labelsize=self.tick_fontsize)  # Change y-axis tick label font size
            if self.legend:
                # remove duplicate labels in legend
                handles, labels = plt.gca().get_legend_handles_labels()
                by_label = dict(zip(labels, handles))
                if self.legend_fontsize is False:
                    plt.legend(by_label.values(), by_label.keys(), loc = 'lower right')
                else:
                    plt.legend(by_label.values(), by_label.keys(), fontsize=self.legend_fontsize)
            # plt.grid()

            self.save_data_plot()
            # plt.show()

        else:
            print("Error with plot type.")

    def save_data_plot(self):
        # Asks user if they want to save the data used for plotting to a pickle file AND/OR save the plot as an image file.
        save_data = input("Do you want to pickle the settings to easily plot later? (y/n): ")
        if save_data.lower() == 'y':
            # check if there is a folder called "Pickles" in the given folder, if not create it
            if not os.path.exists(self.foldername + '\\Pickles'):
                os.makedirs(self.foldername + '\\Pickles')

            pickle_name = input("Enter name for pickle file (without .pkl extension, NO SPACES): ")
            with open(self.foldername + '\\Pickles\\' + pickle_name + '.pkl', 'wb') as f:
                pickle.dump(self, f)
            print(f"Class pickled!")

        save_plot = input("Do you want to save the plot as an png file? (y/n): ")
        if save_plot.lower() == 'y':
            # check if there is a folder called "Plots" in the given folder, if not create it
            if not os.path.exists(self.foldername + '\\Plots'):
                os.makedirs(self.foldername + '\\Plots')
            plot_name = input("Enter name for figure (or hit enter to save as title of plot): ")
            if plot_name:
                plt.savefig(self.foldername + '\\Plots\\' + plot_name + '.png',bbox_inches='tight',dpi=300)
                print(f"Plot saved to {self.foldername} as {plot_name+ '.png'}")
            else:
                plt.savefig(self.foldername + '\\Plots\\' + self.title + '.png',bbox_inches='tight',dpi=300)
                print(f"Plot saved to {self.foldername} as {self.title + '.png'}")

    def mat_struct_to_dataframe(self, path: str, file: str) -> pd.DataFrame:
        #  Load a .mat file containing a struct and convert its double vector fields
        # into a DataFrame. Non-double fields (nested structs, etc.) are ignored

        mat = loadmat(os.path.join(path, file), squeeze_me=True)

        columns = {}
        for key, value in mat.items():
            # skip MATLAB metadata keys
            if key.startswith("__"):
                continue

            # keep only numpy arrays with a floating-point dtype
            if not isinstance(value, np.ndarray):
                continue
            if not np.issubdtype(value.dtype, np.floating):
                continue

            columns[key] = value.flatten()

        if not columns:
            raise ValueError("No double vector fields found in the .mat file.")

        lengths = {name: arr.size for name, arr in columns.items()}
        unique_lengths = set(lengths.values())
        if len(unique_lengths) > 1:
            raise ValueError(
                f"Double fields have mismatched lengths: {lengths}. "
                "Cannot build a rectangular DataFrame."
            )

        return pd.DataFrame(columns)
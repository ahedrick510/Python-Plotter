"""
plot_drawing.py - all the matplotlib drawing code (no prompts, no saving, no GUI).

    build_figure(plotter)  ->  matplotlib Figure

`plotter` is a PlotterClass.Plotter holding the settings and data.  One drawing
function per plot type keeps each of them short enough to read in one go.
"""
import numpy as np
import matplotlib.pyplot as plt

from bode_math import compute_bode
from column_specs import parse_entry

try:
    import scienceplots  # noqa: F401  (importing registers the 'science' / 'ieee' styles)
    HAVE_SCIENCEPLOTS = True
except ImportError:
    HAVE_SCIENCEPLOTS = False

# Default colour cycle used whenever a signal's colour is "auto"
DEFAULT_COLORS = ['tab:blue', 'tab:orange', 'tab:green', 'tab:red', 'tab:purple',
                  'tab:brown', 'tab:pink', 'tab:gray', 'tab:olive', 'tab:cyan']

DEFAULT_FIGSIZE = (10, 6)
IEEE_DEFAULT_WIDTH_IN = 3.3


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def resolve_style(color, linestyle, alpha, counter, default_color=None, default_linestyle='-'):
    """Work out the colour / linestyle / alpha actually used for one signal.
    "auto" (or blank) colour falls back to the default colour cycle (or an explicit
    default_color, used for twin axes), so a pickle that stored "auto" reproduces the
    same colours on replot."""
    if not color or color == 'auto':
        color = default_color if default_color else DEFAULT_COLORS[counter % len(DEFAULT_COLORS)]
    if not linestyle or linestyle == 'auto':
        linestyle = default_linestyle
    try:
        alpha = 1.0 if alpha in (None, '', 'auto') else float(alpha)
    except (TypeError, ValueError):
        alpha = 1.0
    return color, linestyle, alpha


def _fs(size):
    """kwargs for a font size; a size of False/None means 'leave at the style default'."""
    return {} if size is False or size is None else {'fontsize': size}


def _ls(size):
    """Same as _fs but for tick_params, whose keyword is `labelsize`."""
    return {} if size is False or size is None else {'labelsize': size}


def _x_for(plotter, n_points):
    """x-values for a signal with n_points samples: the shared x-axis, stretched or
    squeezed so that data recorded at different rates all span the same time."""
    x = plotter.x_data_values
    return np.linspace(x[0], x[-1], n_points)


def _legend_without_duplicates(ax, **kwargs):
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys(), **kwargs)


def apply_plot_style(plotter):
    """Reset matplotlib and apply the requested style sheet."""
    plt.rcdefaults()
    style = plotter.plotstyle

    def seaborn_talk():
        try:
            plt.style.use('seaborn-talk')
        except OSError:
            plt.style.use('seaborn-v0_8-talk')   # matplotlib >= 3.6 renamed the styles

    if style in ('science', 'science-ieee') and not HAVE_SCIENCEPLOTS:
        raise ImportError("The 'science' plot styles need the SciencePlots package:  "
                          "pip install SciencePlots")

    if style == 'seaborn-talk':
        seaborn_talk()
    elif style == 'science':
        plt.style.use('science')
    elif style == 'science-ieee':
        plt.style.use(['science', 'ieee'])
        # ieee.mplstyle hard-codes font.size = 8, tuned for its own 3.3in figure width.
        # Rescale it to the actual figure width so text keeps the same RELATIVE size.
        if plotter.figsize:
            plt.rcParams['font.size'] = plt.rcParams['font.size'] * plotter.figsize[0] / IEEE_DEFAULT_WIDTH_IN
    else:
        print("Invalid plot style. Using default.")
        seaborn_talk()


# ---------------------------------------------------------------------------
# single axis
# ---------------------------------------------------------------------------
def _draw_single_axis(p):
    fig, ax = plt.subplots(figsize=p.figsize)

    counter = 0
    for file, df in p.dataframes.items():
        for entry in p.columns.get(file, ()):
            s = parse_entry('single_axis', entry)
            c, ls, a = resolve_style(s.color, s.linestyle, s.alpha, counter)
            ax.plot(_x_for(p, len(df[s.col])), df[s.col],
                    color=c, alpha=a, linestyle=ls, label=s.label, lw=p.linewidth)
            counter += 1

    if p.title:
        ax.set_title(p.title, **_fs(p.title_fontsize))
    ax.set_xlabel(p.xlabel, **_fs(p.label_fontsize))
    ax.set_ylabel(p.ylabel1, **_fs(p.label_fontsize))
    ax.tick_params(axis='both', **_ls(p.tick_fontsize))
    if p.xlimits:
        ax.set_xlim(p.xlimits)
    if p.ylimits1:
        ax.set_ylim(p.ylimits1)
    if p.legend:
        _legend_without_duplicates(ax, **_fs(p.legend_fontsize))
    return fig


# ---------------------------------------------------------------------------
# twin axes
# ---------------------------------------------------------------------------
def _draw_twin_axes(p):
    fig, ax1 = plt.subplots(figsize=p.figsize)
    ax2 = ax1.twinx()

    # Axis colours: used for spines/ticks and as the "auto" colour of each axis' signals
    ax1_color, ax2_color = 'tab:blue', 'tab:orange'

    counter = 0
    for file, df in p.dataframes.items():
        for entry in p.columns.get(file, ()):
            s = parse_entry('twin_axes', entry)
            on_left = (s.axis == 1)
            c, ls, a = resolve_style(s.color, s.linestyle, s.alpha, counter,
                                     default_color=ax1_color if on_left else ax2_color,
                                     default_linestyle='-' if on_left else '--')
            (ax1 if on_left else ax2).plot(
                _x_for(p, len(df[s.col])), df[s.col],
                color=c, alpha=a, linestyle=ls, label=s.label, lw=p.linewidth)
            counter += 1

    # spine / tick / label colours stay tied to the axis, not to any signal's colour
    ax1.yaxis.label.set_color(ax1_color)
    ax1.spines['left'].set_color(ax1_color)
    ax1.tick_params(axis='y', colors=ax1_color)
    ax2.yaxis.label.set_color(ax2_color)
    ax2.spines['right'].set_color(ax2_color)
    ax2.tick_params(axis='y', colors=ax2_color)

    if p.title:
        ax1.set_title(p.title, **_fs(p.title_fontsize))
    ax1.set_xlabel(p.xlabel, **_fs(p.label_fontsize))
    ax1.set_ylabel(p.ylabel1, **_fs(p.label_fontsize))
    ax2.set_ylabel(p.ylabel2, **_fs(p.label_fontsize))
    ax1.tick_params(axis='x', **_ls(p.tick_fontsize))
    ax1.tick_params(axis='y', **_ls(p.tick_fontsize))
    ax2.tick_params(axis='y', **_ls(p.tick_fontsize))
    if p.xlimits:
        ax1.set_xlim(p.xlimits)
    if p.ylimits1:
        ax1.set_ylim(p.ylimits1)
    if p.ylimits2:
        ax2.set_ylim(p.ylimits2)
    if p.legend:
        _legend_without_duplicates(ax1, loc='lower left', **_fs(p.legend_fontsize))
        _legend_without_duplicates(ax2, loc='lower right', **_fs(p.legend_fontsize))
    return fig


# ---------------------------------------------------------------------------
# bode
# ---------------------------------------------------------------------------
def _bode_input_signal(p, spec):
    """The input signal for one Bode curve: the column recorded with the curve
    (newer pickles) or else the single shared input (older pickles)."""
    if spec.in_file in p.dataframes and spec.in_col in p.dataframes[spec.in_file].columns:
        return p.dataframes[spec.in_file][spec.in_col]
    return p.x_data_values


def _autoscale_to_band(ax, in_band_arrays):
    """Set y-limits from only the data inside the plotted frequency band.

    Matplotlib's own autoscale looks at ALL the data, including frequencies far outside
    the chirp where FFT(input) ~ 0 and H = FFT(out)/FFT(in) is huge.  Those out-of-band
    spikes stretch the y-axis so far that the real curves collapse onto a flat line and
    look like they were never drawn.  This is the 'second Bode plot disappears' bug."""
    values = [a[np.isfinite(a)] for a in in_band_arrays if a.size]
    values = [v for v in values if v.size]
    if not values:
        return
    lo = min(v.min() for v in values)
    hi = max(v.max() for v in values)
    pad = 0.05 * (hi - lo) if hi > lo else (abs(hi) * 0.05 or 1.0)
    ax.set_ylim(lo - pad, hi + pad)


def _draw_bode(p):
    fig, (ax_mag, ax_phase) = plt.subplots(2, 1, figsize=p.figsize)
    band = tuple(p.xlimits) if p.xlimits else (p.start_freq, p.end_freq)

    mags_in_band, phases_in_band = [], []
    counter = 0
    for file, df in p.dataframes.items():
        for entry in p.columns.get(file, ()):
            s = parse_entry('bode', entry)
            c, ls, a = resolve_style(s.color, s.linestyle, s.alpha, counter)

            freq, magnitude, phase = compute_bode(_bode_input_signal(p, s), df[s.col], p.sampling_rate)

            ax_mag.plot(freq, magnitude, color=c, alpha=a, linestyle=ls, label=s.label, lw=p.linewidth)
            ax_phase.plot(freq, phase, color=c, alpha=a, linestyle=ls, label=s.label, lw=p.linewidth)

            in_band = (freq >= band[0]) & (freq <= band[1])
            mags_in_band.append(magnitude[in_band])
            phases_in_band.append(phase[in_band])
            counter += 1
    if counter:
        print("Bode: smoothed FFT data with a moving average, window size = 7")

    ax_mag.set_ylabel('Magnitude (abs)', **_fs(p.label_fontsize))
    ax_phase.set_xlabel('Frequency (Hz)', **_fs(p.label_fontsize))
    ax_phase.set_ylabel('Phase (deg)', **_fs(p.label_fontsize))
    for ax in (ax_mag, ax_phase):
        ax.grid(which='both', axis='both')
        ax.set_xlim(band)
        ax.tick_params(axis='both', **_ls(p.tick_fontsize))

    # y-limits: user-supplied if given, otherwise fitted to the visible band
    if p.ylimits1:
        ax_mag.set_ylim(p.ylimits1)
    else:
        _autoscale_to_band(ax_mag, mags_in_band)
    if p.ylimits2:
        ax_phase.set_ylim(p.ylimits2)
    else:
        _autoscale_to_band(ax_phase, phases_in_band)

    if p.title:
        ax_mag.set_title(p.title, **_fs(p.title_fontsize))
    if p.legend:
        # one legend (on the phase axes, as before) listing every curve - no de-duplication,
        # so two signals that happen to share a name both still appear
        handles, labels = ax_mag.get_legend_handles_labels()
        ax_phase.legend(handles, labels, loc='lower right', **_fs(p.legend_fontsize))
    return fig


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------
_DRAWERS = {'single_axis': _draw_single_axis,
            'twin_axes': _draw_twin_axes,
            'bode': _draw_bode}


def build_figure(plotter):
    """Apply the style and draw the plot described by `plotter`; returns the Figure."""
    if plotter.plot_type not in _DRAWERS:
        raise ValueError(f"Unknown plot type: {plotter.plot_type!r}")
    apply_plot_style(plotter)
    if not plotter.figsize:
        plotter.figsize = DEFAULT_FIGSIZE
    return _DRAWERS[plotter.plot_type](plotter)

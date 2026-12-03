"""
column_specs.py - how one plotted signal is described.

Every signal on a plot is stored inside Plotter.columns as a plain tuple (this is
what ends up inside your .pkl files).  The tuple layout grew over time, so old
pickles contain shorter tuples than new ones.  Rather than sprinkling
`if len(entry) == 5 ... else ...` everywhere, all code goes through the two
functions below:

    parse_entry(plot_type, entry)  -> SignalSpec   (reads ANY old or new layout)
    build_entry(plot_type, spec)   -> tuple        (writes the current layout)

Layouts
    single_axis : (col, label)                                   [oldest]
                  (col, label, color, linestyle, alpha)
    twin_axes   : (col, axis, label)                             [oldest]
                  (col, axis, label, color, linestyle, alpha)
    bode        : (col, label)                                   [oldest]
                  (col, label, color, linestyle, alpha)
                  (col, label, color, linestyle, alpha, in_file, in_col)   [newest]
                  The last two entries record WHICH column was the input signal
                  for this particular curve (older bode pickles used one shared
                  input signal, Plotter.x_data_values, for every curve).
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class SignalSpec:
    col: str
    label: str
    color: str = "auto"
    linestyle: str = "auto"
    alpha: object = 1.0
    axis: Optional[int] = None       # twin_axes only (1 = left, 2 = right)
    in_file: Optional[str] = None    # bode only: file holding the input signal
    in_col: Optional[str] = None     # bode only: input-signal column


def parse_entry(plot_type, entry):
    """Turn a stored tuple (any historical layout) into a SignalSpec."""
    n = len(entry)
    if plot_type == "twin_axes":
        if n == 6:
            col, axis, label, color, linestyle, alpha = entry
        elif n == 3:
            col, axis, label = entry
            color, linestyle, alpha = "auto", "auto", 1.0
        else:
            raise ValueError(f"Unrecognised twin-axes signal entry: {entry!r}")
        return SignalSpec(col, label, color, linestyle, alpha, axis=axis)

    # single_axis, bode (and pickles whose plot_type is unknown)
    in_file = in_col = None
    if n == 7:
        col, label, color, linestyle, alpha, in_file, in_col = entry
    elif n == 5:
        col, label, color, linestyle, alpha = entry
    elif n == 2:
        col, label = entry
        color, linestyle, alpha = "auto", "auto", 1.0
    else:
        raise ValueError(f"Unrecognised signal entry: {entry!r}")
    return SignalSpec(col, label, color, linestyle, alpha, in_file=in_file, in_col=in_col)


def build_entry(plot_type, spec):
    """Turn a SignalSpec into the tuple that gets stored in Plotter.columns."""
    if plot_type == "twin_axes":
        return (spec.col, spec.axis, spec.label, spec.color, spec.linestyle, spec.alpha)
    if plot_type == "bode" and spec.in_file is not None and spec.in_col is not None:
        return (spec.col, spec.label, spec.color, spec.linestyle, spec.alpha,
                spec.in_file, spec.in_col)
    return (spec.col, spec.label, spec.color, spec.linestyle, spec.alpha)

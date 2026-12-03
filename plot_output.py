"""
plot_output.py - saving results to disk: the settings pickle, PNG and SVG images.
(No GUI code in here, so the command line and the GUI can share it.)
"""
import os
import re
from contextlib import contextmanager
from dataclasses import dataclass

from pickle_io import save_plotter_pickle


@dataclass
class SaveOptions:
    save_pickle: bool = False
    pickle_name: str = ""
    save_png: bool = False
    png_name: str = ""        # blank -> use the plot title
    save_svg: bool = False
    svg_name: str = ""        # blank -> use the plot title
    font_scale: float = 1.0   # multiplies every font size in the saved PNG/SVG


def safe_filename(name):
    """Replace characters Windows doesn't allow in file names."""
    return re.sub(r'[<>:"/\\|?*]', '_', name).strip() or "plot"


def _name_or_title(name, plotter):
    return safe_filename(name.strip() or (plotter.title if plotter.title else "plot"))


@contextmanager
def scaled_fonts(fig, scale):
    """Temporarily multiply every text size in `fig` by `scale`, then restore."""
    if not scale or scale == 1.0 or scale < 0:
        yield
        return

    fig.canvas.draw()   # make sure tick labels exist before we resize them
    texts = []
    for ax in fig.axes:
        texts += [ax.title,
                  ax.xaxis.label, ax.yaxis.label,
                  ax.xaxis.get_offset_text(), ax.yaxis.get_offset_text()]
        texts += ax.get_xticklabels() + ax.get_yticklabels()
        legend = ax.get_legend()
        if legend:
            texts += legend.get_texts() + [legend.get_title()]
    originals = [(t, t.get_fontsize()) for t in texts]
    try:
        for t, size in originals:
            t.set_fontsize(size * scale)
        yield
    finally:
        for t, size in originals:
            t.set_fontsize(size)


def save_outputs(plotter, fig, opts):
    """Write whatever `opts` asks for.  Returns (saved_paths, warnings)."""
    saved, warnings = [], []

    if opts.save_pickle:
        name = opts.pickle_name.strip()
        if not name:
            warnings.append("Pickle not saved: enter a filename for the pickle.")
        else:
            pkl_dir = os.path.join(plotter.foldername, "Pickles")
            os.makedirs(pkl_dir, exist_ok=True)
            path = os.path.join(pkl_dir, safe_filename(name) + ".pkl")
            save_plotter_pickle(plotter, path)
            saved.append(path)

    if opts.save_png or opts.save_svg:
        plots_dir = os.path.join(plotter.foldername, "Plots")
        os.makedirs(plots_dir, exist_ok=True)
        with scaled_fonts(fig, opts.font_scale):
            if opts.save_png:
                path = os.path.join(plots_dir, _name_or_title(opts.png_name, plotter) + ".png")
                fig.savefig(path, bbox_inches="tight", dpi=300)
                saved.append(path)
            if opts.save_svg:
                path = os.path.join(plots_dir, _name_or_title(opts.svg_name, plotter) + ".svg")
                fig.savefig(path, format="svg", bbox_inches="tight")
                saved.append(path)

    for p in saved:
        print(f"Saved: {p}")
    return saved, warnings

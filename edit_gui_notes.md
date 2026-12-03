# Plotter

Run the GUI:  `python PlotterGUI.py`   (keep all files and the `gui/` folder together)

## What lives where

| File | Job | Needs tkinter? |
|---|---|---|
| `PlotterGUI.py` | **Start here.** Only decides the order of the 3 screens | yes |
| `gui/mode_window.py` | Screen 1: pick the plot type | yes |
| `gui/file_window.py` | Screen 2: pick the folder + files | yes |
| `gui/config_window.py` | Screen 3: properties + SAVE OPTIONS + Generate | yes |
| `gui/signal_panel.py` | The column / signal pickers (single, twin, bode) | yes |
| `gui/pickle_panel.py` | The "plot from pickle" picker | yes |
| `gui/theme.py`, `gui/widgets.py` | Colours/fonts and small styled-widget helpers | yes |
| `PlotterClass.py` | The `Plotter` object (settings + data) and the command-line prompts | no |
| `plot_drawing.py` | **All matplotlib drawing**, one function per plot type | no |
| `bode_math.py` | FFT / transfer-function maths | no |
| `column_specs.py` | Reads/writes the per-signal tuples (old and new pickle layouts) | no |
| `data_io.py` | Loads .xlsx / .csv / .mat | no |
| `plot_output.py` | Saves PNG / SVG / pickle | no |
| `pickle_io.py` | Loads old and new pickles safely | no |

**Rule of thumb for GUI code:** a window should only (1) lay out widgets and (2) read their
values. Anything that *does* something with those values (drawing, maths, saving) lives in
a file with no tkinter, so it can be tested and reused without opening a window.

## Changing things

* Different look for a plot type -> `plot_drawing.py`
* New save format -> `plot_output.py` (+ one line in `gui/config_window.py`)
* New field in a window -> that window's file in `gui/`

## Pickles

Old pickles keep working. `PlotterClass.py` must keep its name and `Plotter` its class name,
because every `.pkl` stores the path `PlotterClass.Plotter`.

"""
pickle_io.py - saving and loading Plotter pickles.

Why a custom loader?  Pickles written by earlier versions of the GUI contain a
reference to a function called `_noop` that used to live in the GUI script
(`__main__._noop`).  A plain pickle.load() only works if that exact function exists
in whatever script you happen to be running.  The loader below maps any such
reference to a harmless stand-in, so OLD PICKLES KEEP LOADING no matter how the code
is organised.  New pickles no longer contain it at all.
"""
import pickle


def _noop(*args, **kwargs):
    """Stand-in for the old GUI's `_noop` (never actually called)."""
    return None


class _CompatUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if name == '_noop':
            return _noop
        if name == 'Plotter':
            # the class has always lived in PlotterClass.py, but be forgiving
            from PlotterClass import Plotter
            return Plotter
        return super().find_class(module, name)


def load_plotter_pickle(path):
    """Load a Plotter from a .pkl file written by any version of this tool."""
    with open(path, 'rb') as f:
        return _CompatUnpickler(f).load()


def save_plotter_pickle(plotter, path):
    with open(path, 'wb') as f:
        pickle.dump(plotter, f)

"""
data_io.py - reading data files (.xlsx / .csv / .mat) into pandas DataFrames.
Used by both the command-line prompts and the GUI.
"""
import os
import numpy as np
import pandas as pd
from scipy.io import loadmat

DATA_EXTENSIONS = ('.xlsx', '.csv', '.mat')


def list_data_files(folder):
    """Names of all loadable data files in `folder` (sorted)."""
    return sorted(f for f in os.listdir(folder) if f.endswith(DATA_EXTENSIONS))


def mat_struct_to_dataframe(path, file):
    """Load a .mat file and turn its floating-point vector fields into a DataFrame.
    Non-float fields (nested structs, etc.) are ignored."""
    mat = loadmat(os.path.join(path, file), squeeze_me=True)

    columns = {}
    for key, value in mat.items():
        if key.startswith("__"):          # MATLAB metadata
            continue
        if not isinstance(value, np.ndarray):
            continue
        if not np.issubdtype(value.dtype, np.floating):
            continue
        columns[key] = value.flatten()

    if not columns:
        raise ValueError("No double vector fields found in the .mat file.")

    lengths = {name: arr.size for name, arr in columns.items()}
    if len(set(lengths.values())) > 1:
        raise ValueError(
            f"Double fields have mismatched lengths: {lengths}. "
            "Cannot build a rectangular DataFrame."
        )
    return pd.DataFrame(columns)


def load_file(path, file):
    """Load one data file from folder `path` into a DataFrame."""
    if file.endswith('.xlsx'):
        return pd.read_excel(os.path.join(path, file))
    if file.endswith('.csv'):
        return pd.read_csv(os.path.join(path, file))
    if file.endswith('.mat'):
        return mat_struct_to_dataframe(path, file)
    raise ValueError(f"Unsupported file type: {file}")

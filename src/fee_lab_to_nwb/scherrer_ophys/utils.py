"""Utility functions for this dataset."""

from pathlib import Path

import numpy as np
from pandas import Series, read_csv, to_datetime


def get_timestamps_from_csv(file_path: str | Path) -> Series:
    """
    Extracts the acquisition times from the first column of a CSV file.
    """
    file_path = Path(file_path)

    assert file_path.suffix == ".csv", f"{file_path} should be a .csv"
    assert file_path.exists(), f"{file_path} does not exist"

    data = read_csv(file_path, sep=" ", header=None, usecols=[0])

    timestamps = to_datetime(data[0])
    return timestamps


def shift_timestamps_to_start_from_zero(timestamps: Series) -> np.ndarray:
    """
    Returns the elapsed time in seconds since the first timestamp.
    """
    elapsed_time_since_start = timestamps - timestamps[0]
    return elapsed_time_since_start.dt.total_seconds().to_numpy()

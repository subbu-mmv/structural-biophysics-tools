"""
Author: Subbarao MMV (mohanmopidevi@gmail.com)
Check out https://github.com/subbu-mmv/


For SpectraMax iD3:
Utilities for reading and preprocessing plate-reader export files.

This module provides helper functions for loading kinetic assay data
exported from the SpectraMax iD3 plate reader into pandas DataFrames
for downstream analysis and plotting.

Features
--------
- Reads tab-delimited plate-reader export files
- Extracts the primary measurement table automatically
- Converts plate-reader time strings into numeric values
- Supports time conversion to seconds, minutes, hours, or days
- Returns analysis-ready pandas DataFrames indexed by time

Supported Input Format
----------------------
Tested with:
    - SpectraMax iD3 export files

* Other SpectraMax versions may also work if they use the same
table structure and export formatting, but compatibility has
not been formally tested.

Example
-------
>>> df = read_plate_reader_file("experiment.txt", time_unit="h")
>>> print(df.head())
"""


from datetime import timedelta
from io import StringIO

import pandas as pd

def convert_time_string(time_string: str, output_unit: str = "h") -> float:
    """
    Convert a plate-reader style time string into a numeric duration.

    Supported input formats:
        HH:MM:SS      ->   "02:30:00"  -> 2 hours 30 minutes
        D.HH:MM:SS    -> "1.02:30:00"  -> 1 day, 2 hours, 30 minutes

    Parameters
    ----------
    time_string : str
        Time value to convert.

    output_unit : str, default="h"
        Options: "s", "m", "h", "d"

    """

    # Split optional day component from time component
    parts = time_string.split(".")

    if len(parts) == 2:
        day_part, clock_time = parts
        days = int(day_part)
    else:
        clock_time = parts[0]
        days = 0

    # Extract hours, minutes, seconds
    hours, minutes, seconds = map(int, clock_time.split(":"))

    # Build timedelta object
    duration = timedelta(days=days,
        hours=hours, minutes=minutes, seconds=seconds
    )

    total_seconds = duration.total_seconds()

    # Convert to requested output unit
    unit_conversion = {
        "s": total_seconds,
        "m": total_seconds / 60,
        "h": total_seconds / 3600,
        "d": total_seconds / (24 * 3600),
    }

    if output_unit not in unit_conversion:
        raise ValueError(
            "output_unit must be one of: 's', 'm', 'h', or 'd'"
        )

    return unit_conversion[output_unit]


def read_plate_reader_file(file_path, time_unit = "h", encoding = "UTF-16LE"):
    """
    Read and clean a plate-reader export file.

    The function:
    1. Extracts the tabular data section between:
           'Time\\t' and '~End'
    2. Loads the data into a pandas DataFrame.
    3. Removes empty rows and columns.
    4. Converts the 'Time' column into numeric values.
    5. Sets converted time as the DataFrame index.

    Parameters
    ----------
    file_path : str
        Path to the plate-reader export file.

    time_unit : str, default="h"
        Options: "s", "m", "h", "d"

    encoding : str, default="UTF-16LE"
        File encoding used when reading the export file.

    Returns
    -------
    pandas.DataFrame
        Cleaned plate-reader data indexed by converted time.
    """

    # Read full file content
    with open(file_path, "r", encoding=encoding) as file:
        raw_text = file.read()

    # Markers defining start/end of tabular section
    table_start_marker = "Time\t"
    table_end_marker = "~End"

    # Locate table boundaries
    table_start_index = raw_text.index(table_start_marker)
    table_end_index = (
        table_start_index
        + raw_text[table_start_index:].index(table_end_marker)
    )

    # Extract only the tabular data block
    table_text = raw_text[table_start_index:table_end_index]

    # Convert extracted text into a file-like buffer
    text_buffer = StringIO(table_text)

    # Read tab-separated values into DataFrame
    plate_df = pd.read_csv(text_buffer, sep="\t")

    # Remove completely empty rows and columns
    plate_df.dropna(axis=0, how="all", inplace=True)
    plate_df.dropna(axis=1, how="all", inplace=True)

    # Convert time column into numeric values
    converted_time_column = f"Time ({time_unit})"

    plate_df[converted_time_column] = plate_df["Time"].apply(
        lambda value: convert_time_string(value, output_unit=time_unit)
    )

    # Remove original string-based time column
    plate_df.drop(columns=["Time"], inplace=True)

    # Use converted time values as index
    plate_df.set_index(converted_time_column, inplace=True)

    temp_col = "Temperature(¡C)"
    if temp_col in plate_df.columns:
        temp = plate_df[temp_col]
        plate_df.drop(columns=[temp_col], inplace=True)
        temp_stats = temp.describe()[["min", "max", "mean", "std"]]
        print(f"Temperature statistics: \n{temp_stats}")

    return plate_df


if __name__ == "__main__":
    """
    Notes
    -----
    This module is intended to act as a reusable backend/helper utility.
    It is not designed to provide a standalone command-line interface (CLI).
    
    Typical usage:
        - Imported by plotting scripts
        - Used in data analysis workflows
        - Integrated into assay-processing pipelines
    """

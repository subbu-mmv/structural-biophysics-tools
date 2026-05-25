import os
import re
from io import StringIO
from datetime import datetime as DT
import pandas as pd

from time_utils import process_plate_reader_time

"""
Core parsing and processing logic for SpectraMax kinetic plate reader files.

This module contains no CLI code and can be imported directly for use in
scripts, notebooks, or other Python libraries.
"""

USE_COLOR = os.environ.get("GOOEY", False)

def highlight_string_differences(strings, raise_error=False,
                                 color="\033[91m", reset="\033[0m"):
    """
    Compare multiple strings and highlight differing characters.

    Used to ensure metadata consistency across multiple plate reader files.

    Parameters
    ----------
    strings : iterable of str
        Strings to compare.
    raise_error : bool, default False
        Raise AssertionError if differences are found.
    color : str
        ANSI color code for highlighting.
    reset : str
        ANSI reset code.

    Returns
    -------
    bool
        True if all strings match exactly.
    """

    if len(strings) < 2:
        raise ValueError("At least two strings are required")

    max_len = max(map(len, strings))
    padded = [s.ljust(max_len) for s in strings]

    highlighted_cols = []
    matched = True

    for chars in zip(*padded):
        if len(set(chars)) == 1:
            highlighted_cols.append(chars)
        else:
            matched = False
            if USE_COLOR:
                highlighted_cols.append(chars)
            else:
                highlighted_cols.append(
                    [f"{color}{ch}{reset}" if ch != " " else ch for ch in chars]
                )
            

    if matched:
        return True

    lines = [''.join(row).rstrip() for row in zip(*highlighted_cols)]
    msg = "Parameter mismatch found:\n" + "\n".join(lines)

    if raise_error:
        raise AssertionError(msg)
    print(msg)


def read_kinetic_plate(file, encoding="UTF-16LE", convert_to="s"):
    """
    Read a single SpectraMax kinetic plate reader export file.

    Parameters
    ----------
    file : str
        Path to the input file.
    encoding : str, default "UTF-16LE"
        Text encoding used by the export.
    convert_to : {"s", "m", "h", "d"}
        Unit for time conversion.

    Returns
    -------
    df : pandas.DataFrame
        Time-indexed measurement data.
    date_saved : datetime.datetime
        Timestamp when the file was last saved.
    plate_details : str
        Plate/experiment metadata string.
    """

    with open(file, "r", encoding=encoding) as f:
        filedata = f.read()

    date_match = re.search(
        r"Date Last Saved:\s*(\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2})",
        filedata
    )
    date_saved = (
        DT.strptime(date_match.group(1), "%d-%m-%Y %H:%M:%S")
        if date_match else None
    )

    idx_p = filedata.index("Plate:\t")
    plate_details = filedata[idx_p:].split("\n", 1)[0]

    idx_s = filedata.index("Time\t")
    idx_e = idx_s + filedata[idx_s:].index("~End")
    data = filedata[idx_s:idx_e]

    df = pd.read_table(StringIO(data))
    df = df.dropna(axis=0, how="all").dropna(axis=1, how="all")

    df["Time"] = process_plate_reader_time(df["Time"], convert_to)
    df.set_index("Time", inplace=True)

    return df, date_saved, plate_details


def make_processed_filename(files):
    """
    Generate an output filename based on the earliest (time-sorted) input file.

    The output file is saved in the same directory as the first processed file:
        {path}/{filename}_processed{ext}
    """

    first = files[0]                       # full path
    directory, name = os.path.split(first)
    stem, ext = os.path.splitext(name)

    return os.path.join(directory, f"{stem}_processed{ext}")


def process_files(files, encoding="UTF-16LE", convert_to="s"):
    """
    Read, validate, time-align, and merge multiple plate reader files.

    Parameters
    ----------
    files : list of str
        Input file paths.
    encoding : str
        File encoding.
    convert_to : {"s", "m", "h", "d"}
        Unit for time conversion.

    Returns
    -------
    df : pandas.DataFrame
        Combined and time-aligned data.
    sorted_files : list of str
        Input files sorted by save timestamp.
    """

    dfs = []
    dic_plate = {}
    lf = len(files)

    for file in files:
        try:
            df, date_saved, plate_details = read_kinetic_plate(file, encoding, "s")
        except Exception:
            print(f"Could not read: {file}")
            continue
            
        dic_plate[file] = plate_details
        dfs.append((file, date_saved, df))

    if lf > 1:
        highlight_string_differences(dic_plate.values(), raise_error=True)

    dfs.sort(key=lambda x: x[1])
    sorted_files = [x[0] for x in dfs]

    t0 = min(x[1] for x in dfs)

    shifted = []
    offsets = []

    for fname, dt, df in dfs:
        offset = (dt - t0).total_seconds()
        offsets.append(f"{fname}: Offset = {offset} seconds")

        tmp = df.copy()
        tmp.index = tmp.index + offset
        shifted.append(tmp)

    if lf > 1:
        highlight_string_differences(offsets)

    time_dic = {
        "s": 1,
        "m": 60,
        "h": 60 * 60, 
        "d": 60 * 60 * 24
        }

    df_concat = pd.concat(shifted).sort_index()
    df_concat.index /= time_dic[convert_to]
    df_concat.index.name = f"Time ({convert_to})"
    return df_concat, sorted_files


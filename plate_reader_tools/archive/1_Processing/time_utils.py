"""
Utilities for processing time strings exported by plate reader software.

This module is intentionally standalone so that the time-conversion logic
can be reused (like OriginLab) independently of file parsing or CLI execution.

------------------------------------------------------------------------------------------
Usage in OriginLab (Python Function)

- Column A: original time strings (HH:MM:SS or D.HH:MM:SS)
- Column B: processed elapsed time

Steps:
1. Select column B → Right-click → Set Column Values (Ctrl+Q)
2. Open the **Python Function** tab and paste this function there
3. Set the column formula to:
       py.process_plate_reader_time(A, "m")
4. Click Apply → OK

Units:
"s" = seconds (default), "m" = minutes, "h" = hours, "d" = days
------------------------------------------------------------------------------------------

"""

## Copy from here 

from datetime import datetime as DT

def process_plate_reader_time(time_array, convert_to="s", delimiter=":"):
    """
    Convert plate reader time strings into elapsed time.

    Parameters
    ----------
    time_array : iterable of str
        Time strings in "HH:MM:SS" or "D.HH:MM:SS" format.
    convert_to : {"s", "m", "h", "d"}, default "s"
        Output unit: seconds, minutes, hours, or days.
    delimiter : str, default ":"
        Time delimiter used in the input strings.

    Returns
    -------
    list of float
        Elapsed time values relative to the first entry.
    """

    scale_by = {
        "s": 1,
        "m": 60,
        "h": 60 * 60,
        "d": 60 * 60 * 24,
    }[convert_to.lower()]

    strptime = DT.strptime

    processed = []
    t0 = None

    for time_str in time_array:
        has_day = "." in time_str.split(delimiter, 1)[0]

        if has_day:
            dt = strptime(time_str, "%d.%H:%M:%S")
            dt = dt.replace(day=dt.day + 1)
        else:
            dt = strptime(time_str, "%H:%M:%S")

        if t0 is None:
            t0 = dt

        processed.append((dt - t0).total_seconds() / scale_by)

    return processed

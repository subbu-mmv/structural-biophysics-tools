"""
Utilities for reading, processing, and plotting plate-reader datasets.

This module provides helper functions for:
- Reading exported plate-reader files
- Visualizing full plate layouts
- Selecting wells using compact well-range syntax
- Performing buffer subtraction
- Calculating replicate statistics (mean/std)
- Plotting individual wells and processed samples

Currently supported instruments
-------------------------------
- SpectraMax iD3  ("id3")

Additional instruments can be added by registering new
reader functions in the READER_FUNCTIONS dictionary.

Well Range Syntax
-----------------
Examples:
    A1          -> single well
    A1:A3       -> well range
    A:C         -> full row range
    1:3         -> full column range
    A1:C3       -> rectangular selection
    :           -> all wells

Sample Layout Syntax
--------------------
Expected format:
    sample_wells, buffer_wells, sample_label

Examples:
    A1:A3, H1:H3, Control
    B1:B3, H1:H3, Drug_1
    C1:C3, NONE, Blank

Notes
-----
- Empty lines are ignored
- Lines beginning with '#' are ignored
- Buffer wells are averaged before subtraction
- Mean and standard deviation are calculated per sample
- Intended for reusable analysis workflows, not CLI usage
"""

import re
import pandas as pd
import matplotlib.pyplot as plt

import spectramax_iD3 as id3


READER_FUNCTIONS = {
    "id3": id3.read_plate_reader_file,
}

def read_plate_file(file_path, instrument="id3", **kwargs):
    """
    Read a plate-reader export file using the appropriate parser.

    Parameters
    ----------
    file_path : str
        Path to exported plate-reader file.

    instrument : str, default="id3"
        Instrument identifier.
        Currently supported:
            - "id3"

    **kwargs
        Passed directly to the reader function.

    Returns
    -------
    pandas.DataFrame
        Parsed plate-reader dataset.
    """

    instrument = instrument.strip().lower()

    if instrument not in READER_FUNCTIONS:
        supported = ", ".join(READER_FUNCTIONS)

        raise ValueError(
            f"Unsupported instrument '{instrument}'. "
            f"Supported instruments: {supported}"
        )

    reader = READER_FUNCTIONS[instrument]

    return reader(file_path, **kwargs)


def plot_plate(data, instrument="id3", indicate_well=True, **plot_kwargs):    
    """
    Plot all wells in physical plate layout.

    Each subplot corresponds to one well position.
    Useful for quickly inspecting raw well behavior.

    Parameters
    ----------
    data : str or pandas.DataFrame
        Either:
            - path to plate-reader export file
            - already loaded dataframe

    instrument : str, default="id3"
        Plate-reader instrument identifier.

    indicate_well : bool
        Show well labels inside each subplot.

    **plot_kwargs
        Passed directly to matplotlib plot().
    """

    # --------------------------------------------------
    # Load dataframe if file path was provided
    # --------------------------------------------------
    if isinstance(data, str):
        df = read_plate_file(
            data,
            instrument=instrument,
        )
    else:
        df = data

    wells = _get_wells(df, ":")
    
    wrows = set()
    wcols = set()
    for w in wells:
        wr, wc = parse_well(w)
        wrows.add(wr)
        wcols.add(wc)
    wrows = sorted(wrows)
    wcols = sorted(wcols)

    nrows = len(wrows)
    ncols = len(wcols)

    fig, AX = plt.subplots(nrows, ncols, figsize=(ncols*1.33, nrows*1), sharex=True, sharey=True,)
    ax = AX.flatten()
    
    for i,letter in enumerate(wrows):
        for j,number in enumerate(wcols):
            cax = AX[i,j]
            well = f"{letter}{number}"
            
            if i==0:
                cax.set_title(number, fontweight="bold", va="bottom")
            if j==0:
                cax.set_ylabel(letter, fontweight="bold", rotation=0, ha="right")
            
            if well not in wells:
                continue
                
            cax.plot(df[well], label=well, **plot_kwargs)
            if indicate_well:
                cax.text(0.02, 0.9, well, transform=cax.transAxes, ha="left", va="top", fontweight="normal")
    
    fig.supxlabel(df.index.name)
    fig.tight_layout()
    fig.subplots_adjust(wspace=0, hspace=0)
    plt.show()
    
    return df


def _get_wells(df, wells_range):
    """
    Return dataframe columns matching a well-range expression.
    """
    
    pattern = well_range_to_regex(wells_range)
    wells = [col for col in df.columns if pattern.fullmatch(col)]
    return wells



def parse_well(well_str):
    """
    Parse a well identifier into row and column components.

    Examples
    --------
    A5  -> ("A", 5)
    A   -> ("A", None)
    5   -> (None, 5)
    """
    
    well_str = well_str.strip().upper()
    
    if m := re.fullmatch(r"([A-Z]+)(\d+)", well_str):
        # for a full-well like "A5", "D8", ...
        wrow, wcol = m.groups()
        return wrow, int(wcol)

    elif m := re.fullmatch(r"([A-Z]+)", well_str):
        # for a representative row of wells like "A", "B", ...
        wrow, = m.groups()
        return wrow, None
        
    elif m := re.fullmatch(r"(\d+)", well_str):
        # for a representative column of wells like "1", "2", ...
        wcol, = m.groups()
        return None, int(wcol)

    
    if m is None:
        raise NameError(f"Provided key ({well_str}) does not correspond to recognised well format, like A5, D12 etc")




def well_range_to_regex(wells_range):
    """
    Convert a well range string into a regex pattern.

    Supported formats
    -----------------
    Single well:
        A5

    Row only:
        A
        A:D

    Column only:
        5
        5:7

    Rectangular well ranges:
        A5:D7
        A5:A7
        A5:D5

    Returns
    -------
    re.Pattern
        Compiled regex pattern.

    Notes
    -----
    Returned regex is designed for matching dataframe
    column names corresponding to well identifiers.
    """

    wells_range = wells_range.strip().upper()
    if wells_range == ":":
        pattern = f"^([A-Z]+)(\d+)$"
        return re.compile(pattern)
        
    splits = [w.strip() for w in wells_range.split(":")]

    if len(splits) == 1:
        start = end = splits[0]

    elif len(splits) == 2:
        start, end = splits

    else:
        raise ValueError("Invalid well range format.")

    start_row, start_col = parse_well(start)
    end_row, end_col = parse_well(end)

    # -----------------------------
    # ROW REGEX
    # -----------------------------
    if (start_row is None) and (end_row is None):
        row_regex = r"([A-Z]+)"

    elif (start_row is not None) and (end_row is not None):
        row_chars = [chr(code)for code in range(ord(start_row), ord(end_row) + 1)]
        row_regex = f"({'|'.join(row_chars)})"

    elif (start_row is not None) or (end_row is not None):
        start_row = end_row = (start_row or end_row)
        row_chars = [chr(code)for code in range(ord(start_row), ord(end_row) + 1)]
        row_regex = f"({'|'.join(row_chars)})"
    
    else:
        raise ValueError("Incompatible row specification.")

    # -----------------------------
    # COLUMN REGEX
    # -----------------------------
    if (start_col is None) and (end_col is None):
        col_regex = r"(\d+)"

    elif (start_col is not None) and (end_col is not None):
        col_vals = [str(i) for i in range(start_col, end_col + 1)]
        col_regex = f"({'|'.join(col_vals)})"

    elif (start_col is not None) or (end_col is not None):
        start_col = end_col = (start_col or end_col)
        col_vals = [str(i) for i in range(start_col, end_col + 1)]
        col_regex = f"({'|'.join(col_vals)})"
        
    else:
        raise ValueError("Incompatible column specification.")

    # -----------------------------
    # FINAL REGEX
    # -----------------------------
    pattern = f"^{row_regex}{col_regex}$"

    return re.compile(pattern)


def process_sample_layout(df, layout_string):
    """
    Parse sample definitions and generate processed sample data.

    Expected line format
    --------------------
    sample_wells, buffer_wells, sample_label

    Examples
    --------
    A1:A3, H1:H3, Control
    B1:B3, H1:H3, Drug_1
    C1:C3, NONE, Blank

    Returns
    -------
    pandas.DataFrame (MultiIndex dataframe):
        level 0 -> sample labels
        level 1 -> wells / mean / std
        
    Notes
    -----
    - Empty lines are ignored
    - Lines starting with '#' are ignored
    - If sample_label is omitted, sample_wells is used
    - Buffer wells are averaged before subtraction
    - Returns mean and std for each sample
    """

    sample_results = {}

    for line in layout_string.strip().splitlines():
        line = line.strip()

        # Skip comments / empty lines
        if not line or line.startswith("#"):
            continue

        # Parse line components
        parts = [p.strip() for p in line.split(",")]

        sample_range = parts[0]
        buffer_range = parts[1] if len(parts) >= 2 else None
        sample_label = parts[2] if (len(parts) >= 3 and parts[2]!="") else sample_range

        # Convert textual NONE -> None
        if buffer_range and buffer_range.upper() == "NONE":
            buffer_range = None

        # --------------------------------------------------
        # Extract sample wells
        # --------------------------------------------------
        sample_wells = _get_wells(df, sample_range)
        sample_df = df[sample_wells].copy()

        # --------------------------------------------------
        # Buffer subtraction
        # --------------------------------------------------
        if buffer_range:
            buffer_wells = _get_wells(df, buffer_range)

            # Mean buffer trace across wells
            buffer_mean = df[buffer_wells].mean(axis=1)

            # Subtract buffer from every sample well
            sample_df = sample_df.sub(buffer_mean, axis=0)

        # --------------------------------------------------
        # Calculate summary statistics
        # --------------------------------------------------
        stats = sample_df.agg(["mean", "std"], axis=1)
        sample_df = sample_df.merge(stats, left_index=True, right_index=True)
        
        sample_results[sample_label] = sample_df

    # Combine all samples into MultiIndex dataframe
    return pd.concat(sample_results, axis=1)


def plot_samples(df_samples,
    separate_subplots=False,
    show_mean=True,
    show_std=True,
    shaded_std=False,
    show_individual_wells=False,
    shared_yaxis=True,
    std_alpha=0.25,
    errorbar_capsize=2,
    **plot_kwargs,
):
    """
    Plot one or more samples from a plate-reader dataset.

    Expected dataframe structure
    ----------------------------
    MultiIndex columns:
        level 0 -> sample names
        level 1 -> well names / summary statistics

    Required summary columns per sample:
        - "mean"
        - "std"

    Parameters
    ----------
    separate_subplots : bool
        If True, each sample is plotted in its own subplot.

    show_mean : bool
        Plot mean trace for each sample.

    show_std : bool
        Show standard deviation around mean.

    shaded_std : bool
        If True, show std as shaded region.
        Otherwise show classic error bars.

    show_individual_wells : bool
        Plot individual replicate wells.

    shared_yaxis : bool
        Share y-axis across subplots.

    **plot_kwargs
        Passed directly to matplotlib plot().

    Returns
    -------
    (fig, axes)
        Matplotlib figure and axes objects.
    """

    sample_names = df_samples.columns.levels[0]
    n_samples = len(sample_names)

    ncols = n_samples if separate_subplots else 1

    fig, AX = plt.subplots(1, ncols, 
                           figsize=(6.4 * ncols, 4.8), 
                           sharey=shared_yaxis, 
                          )

    # Ensure AX is iterable
    if ncols == 1:
        AX = [AX]

    for i, sample_name in enumerate(sample_names):
        ax = AX[i] if separate_subplots else AX[0]

        # Extract single sample dataframe
        df_sample = df_samples[sample_name]

        x = df_sample.index
        y_mean = df_sample["mean"]
        y_std = df_sample["std"]

        # --------------------------------------------------
        # Plot mean trace
        # --------------------------------------------------
        if show_mean:

            line, = ax.plot(x, y_mean, label=sample_name, **plot_kwargs)
            color = line.get_color()

            # ----------------------------------------------
            # Plot standard deviation
            # ----------------------------------------------
            if show_std:

                if shaded_std:
                    ax.fill_between(x, y_mean - y_std, y_mean + y_std,
                                    color=color, alpha=std_alpha)

                else:
                    ax.errorbar(x, y_mean, yerr=y_std, fmt="none", ecolor=color, 
                                alpha=std_alpha, capsize=errorbar_capsize,)

        # --------------------------------------------------
        # Plot replicate wells
        # --------------------------------------------------
        if show_individual_wells:

            well_cols = _get_wells(df_sample, ":")

            df_sample[well_cols].plot(ax=ax, ls="--", lw=1.5, alpha=0.2)

        ax.set_xlabel(x.name)
        ax.legend()

    fig.tight_layout()
    return fig, AX


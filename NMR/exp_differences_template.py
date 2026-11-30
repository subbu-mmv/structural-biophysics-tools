"""
exp_differences.py
------------------
Utility functions for reading Bruker NMR spectra, flattening their
parameter dictionaries, building comparison tables in a pandas
DataFrame, and exporting an interactive HTML viewer.

Public helpers
~~~~~~~~~~~~~~
* flatten_dict          – recursively flatten nested dicts to tuple keys
* f_reduce_keys         – reduce tuple keys to N levels
* f_read2df             – read multiple spectra into a tidy MultiIndex DataFrame
"""

from __future__ import annotations

import sys
import json
import argparse
import webbrowser
from pathlib import Path
from typing import Sequence, Mapping, Any, Dict, Tuple, List

import pandas as pd
import basic_read_bruker as basic

# Resolve the absolute directory containing this Python script
SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH = SCRIPT_DIR / "template.html"


# ----------------------------------------------------------------------
# Helper-level utilities
# ----------------------------------------------------------------------

def _ensure_iterable(item: Any | None) -> list[Any] | None:
    """Ensure item is a list-like object. Scalars become single-item lists."""
    if item is None:
        return None
    if isinstance(item, (str, int, float)):
        return [item]
    return list(item)


def flatten_dict(
    d: Mapping[str, Any],
    parent_key: Tuple[str, ...] = (),
) -> Dict[Tuple[str, ...], Any]:
    """Recursively flatten a nested dictionary into {tuple_key: value}."""
    items = []
    for k, v in d.items():
        new_key = parent_key + (k,)
        if isinstance(v, Mapping):
            items.extend(flatten_dict(v, new_key).items())
        elif isinstance(v, list):
            for idx, elem in enumerate(v):
                items.append((new_key + (idx,), elem))
        else:
            items.append((new_key, v))
    return dict(items)


def f_reduce_keys(
    d: Mapping[Tuple[str, ...], Any],
    reduce_to: int = 2,
    delim: str = "",
) -> Dict[Tuple[str, ...], Any]:
    """Reduce overly long tuple-keys to reduce_to components."""
    if reduce_to < 1:
        raise ValueError("reduce_to must be >= 1")

    out = {}
    for key, val in d.items():
        if len(key) > reduce_to:
            head_len = reduce_to - 1
            new_key = (
                *key[:head_len],
                delim.join(map(str, key[head_len:])),
            )
        else:
            new_key = key

        if reduce_to == 1:
            new_key = new_key[0]
        out[new_key] = val

    return out


# ----------------------------------------------------------------------
# Bruker read helpers & DataFrame construction
# ----------------------------------------------------------------------

def f_read2df(
    exps: Sequence[str] | None = None,
    labels: Sequence[str] | None = None,
    procs: Sequence[str] | None = None,
) -> Tuple[pd.DataFrame, List[Dict[str, str]]]:
    """
    Build a tidy parameter comparison table from multiple Bruker spectra,
    loading both status (acqus/procs) and current (acqu/proc) parameter files.

    Returns
    -------
    tuple[pd.DataFrame, list[dict[str, str]]]
        - MultiIndex DataFrame ((File, Parameter) x column_keys)
        - Column metadata list: [{"key": col_id, "label": ..., "path": ..., "checkbox": ...}, ...]
    """
    raw_exps = _ensure_iterable(exps) or ["."]
    procs = _ensure_iterable(procs) or ["1"]

    spectra: List[Path] = []
    raw_exp_strs: List[str] = []
    
    for exp in raw_exps:
        for proc in procs:
            p = Path(exp)
            if "pdata" not in p.parts:
                p = p / "pdata" / str(proc)
            spectra.append(p)
            raw_exp_strs.append(p.as_posix())

    user_labels = _ensure_iterable(labels)
    if user_labels is not None and len(user_labels) != len(spectra):
        raise ValueError(
            f"Number of labels ({len(user_labels)}) does not match "
            f"number of spectra ({len(spectra)})."
        )

    # Build column metadata (unique internal keys prevent collisions if duplicate labels are given)
    col_meta: List[Dict[str, str]] = []
    for idx, exp_path_str in enumerate(raw_exp_strs):
        col_key = f"col_{idx}"
        if user_labels is not None:
            lbl = str(user_labels[idx])
            cb_text = f"{lbl} ({exp_path_str})" if lbl != exp_path_str else exp_path_str
        else:
            lbl = exp_path_str
            cb_text = exp_path_str

        col_meta.append({
            "key": col_key,
            "label": lbl,
            "path": exp_path_str,
            "checkbox": cb_text,
        })

    print("Reading spectra:", flush=True)
    dics = {}

    # Load all acqu* and proc* files (covers both status and current parameter files)
    for idx, (spec, meta) in enumerate(zip(spectra, col_meta)):
        print(f"Exp: {idx} : {meta['label']} | {spec}", flush=True)
        b = basic.f_read_bruker(
            spec,
            acqu_pattern="acqu*",
            proc_pattern="proc*",
        )
        flat = flatten_dict(b.dic)
        reduced = f_reduce_keys(flat)
        dics[meta["key"]] = reduced

    print("Done.")

    df = (
        pd.DataFrame(dics)
        .rename_axis(["File", "Parameter"], axis=0)
        .rename_axis("Experiments", axis=1)
        .sort_index()
    )

    # Convert DATE rows from Unix seconds to naive IST
    if "DATE" in df.index.get_level_values(1):
        time_conv = (
            df.loc[(slice(None), "DATE"), :]
            .apply(
                lambda col: pd.to_datetime(
                    col,
                    unit="s",
                    utc=True,
                )
                .dt.tz_convert("Asia/Kolkata")
                .dt.tz_localize(None),
                axis=0,
            )
        )
        df.loc[(slice(None), "DATE"), :] = time_conv

    return df, col_meta


# ----------------------------------------------------------------------
# Command-line interface
# ----------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    """Create and return the ArgumentParser for CLI use."""
    parser = argparse.ArgumentParser(
        prog="exp_differences",
        description="Compare Bruker NMR experiment parameters in an interactive HTML viewer.",
        epilog=(
            "Examples:\n"
            "  python exp_differences.py -e 100 101 -l 100mM 200mM\n"
            "  python exp_differences.py -e 100 -p 1 2\n"
            "  python exp_differences.py -H TD acqu2s.TD '!DATE'\n"
            "  python exp_differences.py -F acqus acqu2s -H 'CNST*'\n"
            "  python exp_differences.py -S . -d\n"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        "-e", "--exps",
        nargs="+",
        help="Experiment directories or numbers (e.g. 100 101).",
    )

    parser.add_argument(
        "-l", "--labels",
        nargs="+",
        help="Optional column headings for the spectra (defaults to experiment path).",
    )

    parser.add_argument(
        "-p", "--procs",
        nargs="+",
        default=["1"],
        help="proc numbers to compare (default: 1).",
    )

    parser.add_argument(
        "-H", "--highlight-parameters",
        nargs="+",
        metavar="PATTERN",
        default=[],
        help=(
            "Priority patterns pre-filled in HTML.\n"
            "Examples: TD, acqu2s.TD, 'CNST*', '!DATE'."
        ),
    )

    parser.add_argument(
        "-F", "--param-files",
        nargs="+",
        metavar="FILE",
        default=None,
        help=(
            "Initial parameter files ticked in HTML "
            "(e.g. acqus acqu2s). Overrides -S if specified."
        ),
    )

    parser.add_argument(
        "-S", "--file-suffix",
        choices=["s", ".", "all"],
        default="all",
        help=(
            "Initial parameter file group ticked in HTML: "
            "'s' for status (acqus), '.' for current (acqu), "
            "or 'all' for both (default: all)."
        ),
    )

    parser.add_argument(
        "-d", "--diff-only",
        action="store_false",
        help="Start the HTML viewer with 'Differences Only' selected.",
    )

    parser.add_argument(
        "-o", "--output",
        default="interactive_report.html",
        help="Output HTML file path (default: interactive_report.html).",
    )

    return parser


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for python exp_differences.py ..."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    # 1. Read spectra into MultiIndex DataFrame
    df, col_meta = f_read2df(
        exps=args.exps,
        labels=args.labels,
        procs=args.procs,
    )

    all_files = df.index.get_level_values("File").unique().tolist()

    # 2. Determine initially checked parameter files based on -F / -S
    if args.param_files:
        requested = {f.lower() for f in args.param_files}
        initial_files = [f for f in all_files if f.lower() in requested]
    elif args.file_suffix == "s":
        initial_files = [f for f in all_files if f.lower().endswith("s")]
    elif args.file_suffix == ".":
        initial_files = [f for f in all_files if not f.lower().endswith("s")]
    else:
        initial_files = list(all_files)

    # 3. Normalize -H patterns (convert legacy 'acqu2s-TD' to 'acqu2s.TD')
    normalized_highlights = []
    for pat in args.highlight_parameters:
        if "-" in pat and "." not in pat:
            prefix, rest = pat.split("-", 1)
            if prefix.lower() in {f.lower() for f in all_files}:
                pat = f"{prefix}.{rest}"
        normalized_highlights.append(pat)

    initial_state = {
        "selectedFiles": initial_files,
        "priorityInput": ", ".join(normalized_highlights),
        "filterMode": "diff" if args.diff_only else "all",
    }

    # 4. Serialize data and inject into template.html
    df_reset = df.reset_index()
    json_data = df_reset.to_json(orient="records", date_format="iso")

    html_template = TEMPLATE_PATH.read_text(encoding="utf-8")
    final_html = (
        html_template
        .replace("__DATA_PLACEHOLDER__", json_data)
        .replace("__COLUMNS_PLACEHOLDER__", json.dumps(col_meta))
        .replace("__FILES_PLACEHOLDER__", json.dumps(all_files))
        .replace("__INITIAL_STATE_PLACEHOLDER__", json.dumps(initial_state))
    )

    output_file = Path(args.output).resolve()
    output_file.write_text(final_html, encoding="utf-8")
    print(f"Writing output file ({output_file}) done.", end=" ")
    webbrowser.open(output_file.as_uri())
    print("Opened.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
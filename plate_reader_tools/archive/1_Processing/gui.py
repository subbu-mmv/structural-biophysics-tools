"""
Command-line interface for processing SpectraMax kinetic plate reader files.

This script handles argument parsing, invokes the core processing logic,
and saves the resulting dataframe to disk.
"""

import argparse
from reader import process_files, make_processed_filename
from gooey import Gooey, GooeyParser


@Gooey
def main():
    parser = GooeyParser(description="Process SpectraMax kinetic plate reader files")

    parser.add_argument(
        "files", nargs="+", widget="MultiFileChooser", 
        help="Input plate reader text files"
    )

    parser.add_argument(
        "-c", "--convert-to",
        choices=["s", "m", "h", "d"],
        default="s", 
        help="Time unit for conversion (default: s)"
    )

    parser.add_argument(
        "-e", "--encoding",
        default="UTF-16LE",
        help="File encoding (default: UTF-16LE)"
    )

    parser.add_argument(
        "-o", "--output", widget="FileSaver",
        help="Output filename (optional)"
    )

    args = parser.parse_args()

    df, sorted_files = process_files(
        args.files,
        encoding=args.encoding,
        convert_to=args.convert_to
    )

    output = args.output or make_processed_filename(sorted_files)
    df.to_csv(output, sep="\t")

    print(f"\nSaved processed file to: {output}")


if __name__ == "__main__":
    main()
    
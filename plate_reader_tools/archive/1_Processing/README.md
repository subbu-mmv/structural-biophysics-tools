# Plate Reader Kinetic Data Processor

A small Python tool for processing and time-aligning kinetic data exported from
SpectraMax plate readers.  
Supports terminal usage, a GUI (via Gooey), and reusable Python functions.

---

## Requirements

- Python ≥ 3.8  
- Developed and tested with Python 3.8.12

Install required third-party modules:

```bash
pip install -r requirements.txt
```

## Files
time_utils.py – Time conversion utilities (standalone, reusable; usable in OriginLab)
reader.py – Core logic for reading, validating, aligning, and merging plate-reader files
terminal_cli.py – Command-line interface
gui.py – Gooey-based graphical interface
PlateReaderGUI_For_MacOS.command – macOS double-click launcher for GUI
Examples/ – Example input files

### GUI Usage (macOS)
Double-click: PlateReaderGUI_For_MacOS.command
<!-- for MacOS, tested on Mojave 10.14 and  -->

### Command-line Usage:
python terminal_cli.py file1.txt file2.txt

### Options:
-c {s,m,h,d} – Time units (seconds, minutes, hours, days)
-e ENCODING – File encoding (default: UTF-16LE)
-o OUTPUT – Output filename

Example:
`python terminal_cli.py *.txt -c m`

Output:
Files are sorted by save time
Time axes are aligned to the earliest file

Output is saved as:
`<first_file>_processed.txt`

in the same directory unless an output name is specified

## Notes
ANSI colors are used in terminal output.
Colors are automatically disabled in GUI mode.
***Input files are never modified.***

## License
Internal lab utility

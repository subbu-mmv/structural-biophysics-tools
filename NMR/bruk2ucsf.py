#!/usr/bin/env python3
"""
bruk2ucsf.py
Convert Bruker (pdata) spectra to UCSF / Sparky *.ucsf files.

Usage examples
--------------
# convert one data-set
python bruk2ucsf.py -b /path/to/exp1  exp1.ucsf

# batch convert several, dry-run first
python bruk2ucsf.py \
    -b exp1  exp1.ucsf \
    -b exp2  exp2.ucsf \
    --check                # only read & validate, do not write
"""
from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path
from typing import Dict, List, Sequence

import nmrglue as ng
import basic_read_bruker as basic

LOG = logging.getLogger("bruk2ucsf")
SAVE_EXT = ".ucsf"
PDATA_RE = re.compile(r"([^/]+)/pdata/([^/]+)$")      # <exp>/pdata/<proc>


# -----------------------------------------------------------------------------#
#   Low-level helpers
# -----------------------------------------------------------------------------#

def write_ucsf(spec: BrukerSpectrum, outfile: Path, *, overwrite: bool = False) -> None:
    """Convert *spec* to UCSF format and write to *outfile*."""
    conv = ng.convert.converter()
    conv.from_bruker(spec.dic, spec.data.real, spec.udic)
    ucsf_dic, ucsf_data = conv.to_sparky()

    ng.sparky.write(str(outfile), ucsf_dic, ucsf_data, overwrite=overwrite)
    LOG.debug("Wrote %s", outfile)


# -----------------------------------------------------------------------------#
#   Conversion orchestration
# -----------------------------------------------------------------------------#
def _normalise_input_path(path: Path, proc: str) -> Path:
    """Ensure `<exp>/pdata/<proc>` is present in *path*; append if needed."""
    return path / "pdata" / proc if "pdata" not in path.parts else path


def convert_one(
    spectrum_path: Path,
    save_name: str,
    proc: str,
    save_dir: Path,
    *,
    overwrite: bool,
    dry_run: bool,
) -> bool:
    """Convert one spectrum.  Returns *True* on success."""
    try:
        in_path = _normalise_input_path(spectrum_path, proc).resolve()
        match = PDATA_RE.search(str(in_path))
        if not match:
            raise ValueError("Not a valid Bruker *pdata* directory")

        exp, proc_found = match.groups()
        outfile = save_dir / f"{Path(save_name).stem}_{exp}-{proc_found}{SAVE_EXT}"

        LOG.info("[%s] %s  →  %s", exp, in_path, outfile.name)

        spec = basic.f_read_bruker(in_path)
        LOG.debug("read OK")

        if not dry_run:
            write_ucsf(spec, outfile, overwrite=overwrite)
            LOG.info("written OK")
        else:
            LOG.info("check-only (no write)")

        return True

    except Exception as exc:  # noqa: BLE001  (surface to caller)
        LOG.error("ERROR: %s", exc)
        return False


# -----------------------------------------------------------------------------#
#   CLI
# -----------------------------------------------------------------------------#
def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Batch-convert Bruker spectra to UCSF format", 
        epilog=("Example:\n"
            "  python bruk2ucsf.py -b abc/100 sample-A_NH -b xyz/152 sample-A_CH \n"
            "  python bruk2ucsf.py -b abc/100 sample-A_NH -b xyz/152 sample-A_CH --p 2 -s ../ucsf_files/ -c -o -v"
        ),formatter_class=argparse.RawTextHelpFormatter,
    )
    
    p.add_argument("-b","--bruker",
        metavar=("SPECTRUM_PATH", "SAVE_NAME"),nargs=2,action="append",
        required=True,help="Repeatable pair: <spectrum_path> <save_name>",)
    p.add_argument("-p", "--proc", default="1", help="PROC number in pdata (default 1)")
    p.add_argument("-s","--save-direc",
        default=".",help="Where UCSF files are written (default: current dir)",)
    p.add_argument("-c", "--check",
        action="store_true",help="Dry-run: read and validate only, do not write files",)
    p.add_argument("-o","--overwrite",
        action="store_true",help="Overwrite existing *.ucsf files",)
    p.add_argument("-v","--verbose",
        action="count",default=0,help="-v INFO, -vv DEBUG",)
    return p.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)

    logging.basicConfig(
        level={0: logging.WARNING, 1: logging.INFO}.get(args.verbose, logging.DEBUG),
        format="%(levelname)s │ %(message)s",
    )

    save_dir = Path(args.save_direc).resolve()
    save_dir.mkdir(parents=True, exist_ok=True)

    LOG.info(
        "Input has %d spectra; output dir: %s",
        len(args.bruker),
        save_dir,
    )

    failures: List[int] = []
    for idx, (spec_path, save_name) in enumerate(args.bruker, 1):
        ok = convert_one(
            Path(spec_path),
            save_name,
            args.proc,
            save_dir,
            overwrite=args.overwrite,
            dry_run=args.check,
        )
        if not ok:
            failures.append(idx)

    # ---------------- summary ------------------------------------------------
    if failures:
        LOG.warning(
            "Conversion failed for positions: %s", ", ".join(map(str, failures))
        )
    else:
        LOG.info("All conversions completed successfully.")


if __name__ == "__main__":  # pragma: no cover
    main()

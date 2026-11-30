"""
basic.py
------------------
Basic utility functions for reading Bruker NMR Spectra and other Topspin files (like title, popt, etc)

"""

from glob import glob
from pathlib import Path
from dataclasses import dataclass
import nmrglue as ng
from typing import Dict, List


# ========== Helpers ==========

def f_find_files(pattern, root= "."):
    """
    Return a list of file paths matching *pattern* below *root*.

    Parameters
    ----------
    pattern : str
        A shell-style glob pattern, e.g. ``"acqu*s"``.

    root : str | Path, default "."
        Directory where the search starts (not recursed).

    Returns
    -------
    list[str]
        Sorted list of relative paths (str) matching the pattern.
    """
    return sorted(Path(root).glob(pattern))


# ========== Reading ==========

@dataclass
class BrukerSpectrum:
    """Container for a Bruker spectrum read with *nmrglue*."""
    dic: dict
    data: "np.ndarray"
    udic: dict
    uc: Dict[int, ng.fileiobase.unit_conversion]
    ppm: Dict[str, "np.ndarray"]


def f_read_bruker(path: Path, proc=1, acqu_pattern=None, proc_pattern=None) -> BrukerSpectrum:
    """Read one Bruker *pdata* directory and return parsed objects."""
    path = Path(path)
    if "pdata" not in path.parts: 
        path = path / "pdata" / f"{proc}"

    acqu_files = f_find_files(acqu_pattern, path / "../../") if acqu_pattern else None
    proc_files = f_find_files(proc_pattern, path) if proc_pattern else None

    dic, data = ng.bruker.read(path, acqus_files=acqu_files, procs_files=proc_files, read_pulseprogram=False)
    udic = ng.bruker.guess_udic(dic, data, strip_fake=True)

    ndim = udic["ndim"]
    axes_labels = "xyzabc"[:ndim][::-1]

    uc = {i: ng.fileiobase.uc_from_udic(udic, i) for i in range(ndim)}
    ppm = {lbl: uc[i].ppm_scale() for i, lbl in enumerate(axes_labels)}

    return BrukerSpectrum(dic, data, udic, uc, ppm)



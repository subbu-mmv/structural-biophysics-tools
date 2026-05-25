# plate_reader_tools

Utilities for reading, processing, and plotting plate-reader datasets.

Currently supports:
- SpectraMax iD3


## Features

- Well selection syntax
- Buffer subtraction
- Mean/std calculation
- Plate visualization
- Sample plotting

---

## Installation

Clone the repository:

```bash
git clone https://github.com/subbu-mmv/structural-biophysics-tools.git
cd structural-biophysics-tools/plate_reader_tools/
```

Install in editable mode (recommended for development and custom workflows):

```bash
pip install -e .
```

Or install normally:

```bash
pip install .
```

---

## Import, Read and Plate Overview

```python
import plate_reader_tools as prt

file = "./docs/test-1.xls"
df_plate = prt.read_plate_file(file,
    instrument="id3", time_unit="h")

fig, ax = prt.plot_plate(df_plate)
fig.savefig("01_plate_overview.png")
```

<p align="center">
  <img src="docs/test-images/01_plate_overview.png" width="600">
</p>

---

## Define Sample Layout

```python
df_samples = prt.process_sample_layout(df_plate, """
    # [Sample], [Buffer], [Label]
    C9:C11, B9:B11, Sample  50uM
    D9:D11, B9:B11, Sample 100uM
    """
)
```

---

## Visualization Options

<table>
<tr>

<td align="left">

### Classic Errorbars

```python
fig, ax = prt.plot_samples(df_samples)
fig.savefig("02_samples_errorbars.png")
```

<img src="docs/test-images/02_samples_errorbars.png" width="350">
</td>


<td align="left">

### Shaded Standard Deviation

```python
fig, ax = prt.plot_samples(df_samples, shaded_std=True)
fig.savefig("03_samples_shaded_std.png")
```

<img src="docs/test-images/03_samples_shaded_std.png" width="350">

</td>

</tr>
</table>

---

### Separate Subplots with Shaded Std

```python
fig, ax = prt.plot_samples(df_samples, separate_subplots=True, shaded_std=True)
fig.savefig("04_samples_subplots_shaded.png")
```

<p align="center">
  <img src="docs/test-images/04_samples_subplots_shaded.png" width="700">
</p>

---

### Individual Wells without Std

```python
fig, ax = prt.plot_samples(df_samples, separate_subplots=True, show_std=False, show_individual_wells=True)
fig.savefig("05_samples_individual_wells.png")
```

<p align="center">
  <img src="docs/test-images/05_samples_individual_wells.png" width="700">
</p>

---

<p align="center">
  <b>Happy plotting!</b>
</p>

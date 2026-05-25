# plate_reader_tools

Utilities for reading, processing, and plotting plate-reader datasets.

Currently supports:
- SpectraMax iD3

Features:
- Well selection syntax
- Buffer subtraction
- Mean/std calculation
- Plate visualization
- Sample plotting


<table>
<tr>
<td align="center">

**Classic Errorbars**

<img src="tests/images/02_samples_errorbars.png" width="400">

</td>
<td align="center">

**Shaded Standard Deviation**

<img src="tests/images/03_samples_shaded_std.png" width="400">

</td>
</tr>
</table>


---

## 4. Use collapsible sections if README gets long

GitHub supports this nicely:

```md
<details>
<summary><b>Show plotting example</b></summary>

```python
fig, ax = prt.plot_samples(
    df_samples,
    shaded_std=True,
)
</details>
```


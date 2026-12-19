# C16 · xarray · Correct centered rolling edge indices

## Baseline research

**Source and date.** xarray [#11900](https://github.com/pydata/xarray/commit/f0263c56203335161d35ecad84094c008870a8cf) · Nov 18.

**Area.** Numerical correctness. **Size.** Medium. **Grading.** `new_test`.

**C16 · pydata/xarray** · Snapshot [`adcd4e9821d64cdfea9a43f263d1f273075cad33`](https://github.com/pydata/xarray/commit/adcd4e9821d64cdfea9a43f263d1f273075cad33) (2026-11-19). Source event [Fix negative indices in rolling argmin/argmax at array edges (#11900)](https://github.com/pydata/xarray/commit/f0263c56203335161d35ecad84094c008870a8cf) (2026-11-18). [`rolling.py`](https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/computation/rolling.py#L763) · [`test_rolling.py`](https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/tests/test_rolling.py) · [`variable.py`](https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/core/variable.py).

**Baseline setup.** Python, NumPy, optional Dask.

**Audit disposition.** Drop current injection from authoring.

Rolling extrema results are converted from padded-window positions to indices relative to the real portion of the window. The current correction uses `window // 2` for centered left padding. The historical fix clipped a different failure caused by a padding sentinel tying with a real value. [tie fix](https://github.com/pydata/xarray/commit/f0263c56203335161d35ecad84094c008870a8cf) · [index correction](https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/computation/rolling.py#L763) · [tests](https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/tests/test_rolling.py) · [window construction](https://github.com/pydata/xarray/blob/adcd4e9821d64cdfea9a43f263d1f273075cad33/xarray/core/variable.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 3 | 5 | 3 | 1 | 2 | 2 |

Public event risk **high**. Proposed variant risk **high**. Setup cost runs from 1 (light) to 5 (heavy).

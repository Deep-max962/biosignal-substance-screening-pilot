# `src/`

| File | Purpose |
|---|---|
| `make_result_figures.py` | Draws `results/figures/*.png` from the final result tables in `lakehouse/reports/`. |

## Missing helper package: `teapipe`
All six notebooks import the project's helper package:

```python
from teapipe import analysis as A, biosignal as bs
```

`teapipe` contains the lakehouse loader, the signal-processing functions (synchronisation, ECG/EEG/eye features) and the plotting style. It was **not included in the project archive** this repository was built from, so it is not published here, and it has deliberately **not been re-written**: a reconstruction would not be the code that produced the results.

If the package becomes available, place it at the repository root as `teapipe/`.

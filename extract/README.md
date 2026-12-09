# Extraction tools

Turning a paper into layer 1 (`extracted/<paper>.yaml`).

- `digitise_bars.py` reads bar heights and error bars off a simple bar chart,
  so a chart can be checked against the text. It needs the y axis calibrated
  with two known values and their pixel rows; the figure's record keeps the
  exact command so anyone can rerun it.

Not built yet: the model prompt and code that draft a whole paper's results,
claims and dependencies (milestone 2). The first paper was extracted by a model
working by hand, with every item quoting its source; that file is the target
format the automated version should produce.

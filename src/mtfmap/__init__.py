"""
The multi-timeframe box map — weekly, daily and 15m boxes, read together. `MTF-MAP.md`.

```
WEEKLY  says WHERE, at the largest scale     updates when a week is over
DAILY   says WHERE, inside that              updates at 15:30
15m     says WHAT price is doing right now   updates every 15 minutes
```

There is one detector. Every timeframe is mapped by the same `boxes` engine, which
uses the same windows, the same scores and the same two-close acceptance. Only the
bars differ. Each timeframe moves on its own closes and on nothing else, so a weekly
box cannot change on a Tuesday.

## What this package is not

It is an **observation layer**. It describes location, and nothing in it is an
instruction. In particular:

- It is quarantined from the trading path in both directions. See
  `tests/test_mtfmap.py` and `tests/test_livemap_quarantine.py`.
- `mtfmap.gates_trades` must be `false`. The loader refuses to start otherwise.
- Its output uses the same closed vocabulary the live map does. `FORBIDDEN` words
  never appear.

None of it has outcome validation. Whether a daily edge near a 15m edge means anything
is a question for `tools/hypothesis.py` (net of costs, teach split only) and not for
this docstring. D-032.
"""

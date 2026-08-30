# Variance protocol and per-class noise bands

Protocol: every cell runs one discarded warmup invocation plus R = 3
repeats, each its own process. history.csv records the median and the
spread = (max − min) / median. The noise band of a CELL CLASS is the
largest spread observed on an unchanged binary across that class's
baseline cells, rounded up to the next percent.

PHASE3's accept rule uses these bands: an improvement smaller than the
band of its class is noise, not a win. PHASE3 re-measures the bands
when its baseline adoption fires and when cumulative accepted gain on a
bench passes ~30%.

Cell classes and bands (filled from the baseline matrix):

| class | band | basis |
|---|---|---|
| hot / quick / single-thread | TBD | |
| hot / full / single-thread | TBD | |
| cold / full / single-thread | TBD | |
| hot / quick / multi-thread | TBD | |
| write / file target | TBD | |
| write / buffer target | TBD | |

Bands are stated in relative terms; cold, MT and full cells spread far
wider than hot quick ST cells — one global band would mask or excuse
the wrong things.

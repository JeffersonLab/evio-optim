# Variance protocol and per-class noise bands

Protocol: every cell runs one discarded warmup invocation plus R
repeats (3 for full cells, 5 for quick cells — their sub-second walls
are the noisiest), each its own process. history.csv records the
median and the spread = (max − min) / median. A class's noise band is
the largest spread observed on the unchanged baseline library in that
class, rounded up.

PHASE3's accept rule uses these bands: an improvement smaller than the
band of its class is noise, not a win. PHASE3 re-measures the bands
when its baseline adoption fires and when cumulative accepted gain on
a bench passes ~30%.

Bands from the 2026-08-30 baseline matrix (write/copy cells at the
post-F30 library, lib_git_sha bbe1742d):

| class | band | basis (max spread observed, n cells) |
|---|---|---|
| hot / quick / ST reads | 10% | 0.093, n=16 (walls 0.05-0.75 s) |
| hot / quick / MT parse | 5% | 0.042, n=4 |
| hot / quick / MT raw | 30% | 0.266, n=4 — N threads saturate page-cache bandwidth; prefer parse for MT verdicts |
| hot / full / ST reads | 6% | 0.051, n=5 |
| partial / full / ST reads | 15% | 0.149, n=5 (4 GB files under cache pressure) |
| cold / full / ST reads | 12% | 0.115, n=10 |
| write / file target | 6% | 0.052, n=18 |
| write / buffer target | 2% | 0.010, n=2 |
| copy / quick | 5% | 0.049, n=4 |
| copy / full | 35% | 0.339, n=2 — writeback interplay; PHASE3 re-measures before relying on it |

Cells with walls under 20 ms (read_compact on w-sro-quick: ~6 ms)
cannot be banded and are excluded from verdicts — compact-path
verdicts on quick sets use w-small-quick (~95 ms).

## Addendum 2026-08-30 (D24) — write-cell bands under load history

After ~6 hours of continuous benching, unchanged-binary write cells
swing up to 15.5% BETWEEN cell invocations (file target; buffer cells
reached 16% across the afternoon) — far past the morning bands, while
within-cell spreads stay small. Rule for write-cell verdicts from here:
the band is taken from a contemporaneous unchanged-binary bandcheck
series (3 consecutive runs of the disputed cells), not from this
file's morning table. Read-cell bands were re-validated by the same
paired runs and stand.

## Addendum PHASE4 Step 0 (2026-08-30) — view cells

bench_read_view and bench_scan_select joined bench_quick.sh at Step 0.
They have NO bands yet (rule 2 of the D26 measurement rules): the
first back-to-back unchanged-binary paired series (labels p4step0c/
p4step0d, run after the instrument freeze) establishes their per-class
spreads before any verdict may use those cells. read_view on
w-sro-quick hot walls ~0.4 s and scan_select ~0.8-2.4 s — all well
above the 20 ms floor. read_view cells reuse the digest_raw pin, so
every view run re-proves borrowed/owned byte identity.

Bands from the p4step0c/p4step0d unchanged-binary pair (extended
loop, 5 reps per cell, back to back):

| cell class | band | evidence |
|---|---|---|
| read_view hot (all 4 quick sets) | 14% | within-cell spreads 0.05-0.14, between-series 3-6% |
| scan_select hot (2 uncompressed quick sets) | 5% | within-cell spreads 0.02-0.03, between-series <1% |

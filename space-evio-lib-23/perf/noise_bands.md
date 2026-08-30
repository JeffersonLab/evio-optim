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

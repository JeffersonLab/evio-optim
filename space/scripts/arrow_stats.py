"""Extract JANA2's per-arrow performance table from a run log.

JANA prints, at end of run, per arrow (source / unfolder / event tap):
    - Arrow name: ..., Events completed, Avg latency [ms/event], Throughput bottleneck [Hz]
This is the built-in per-component profile of the chain. Print it as one table row
per arrow, plus derived share-of-time percentages.

Usage: python3 arrow_stats.py <run.log> [more logs...]
"""
import re
import sys


def parse_arrows(path):
    text = open(path, errors="replace").read()
    arrows = []
    pattern = re.compile(
        r"Arrow name:\s+(\S+).*?"
        r"Events completed:\s+(\d+).*?"
        r"Avg latency \[ms/event\]:\s+([\d.eE+-]+).*?"
        r"Throughput bottleneck \[Hz\]:\s+([\d.eEinf+-]+)",
        re.S)
    for m in pattern.finditer(text):
        latency = m.group(3)
        arrows.append({
            "arrow": m.group(1),
            "events": int(m.group(2)),
            "latency_ms": float(latency) if latency not in ("-", "") else 0.0,  # '-' = arrow never ran
            "bottleneck_hz": m.group(4),
        })
    return arrows


def main():
    for path in sys.argv[1:]:
        arrows = parse_arrows(path)
        if not arrows:
            print(f"{path}: no arrow table found")
            continue
        total_busy = sum(a["events"] * a["latency_ms"] for a in arrows)
        print(f"\n=== {path} ===")
        print(f"{'arrow':<28}{'events':>10}{'ms/event':>12}{'busy_s':>10}{'share':>8}  bottleneck_Hz")
        for a in arrows:
            busy_s = a["events"] * a["latency_ms"] / 1000.0
            share = 100.0 * a["events"] * a["latency_ms"] / total_busy if total_busy else 0
            print(f"{a['arrow']:<28}{a['events']:>10}{a['latency_ms']:>12.3f}{busy_s:>10.1f}{share:>7.1f}%  {a['bottleneck_hz']}")


if __name__ == "__main__":
    main()

"""Append one performance measurement to space/perf/history.csv.

Called by run_perf.sh after each measured try. Parses the JANA run log for block,
frame and hit counts; computes throughput from the wall time measured by the
wrapper (not from JANA's internal timers, so reader open/close and RNTuple commit
are included).

Usage: record_perf.py <label> <log_file> <wall_seconds> <output_root> <threads> <notes> <input_file...>
"""
import csv
import datetime
import os
import re
import sys

HISTORY = "/work/space/perf/history.csv"
# frames_scanned = frames the unfolder examined (chain speed); frames = frames
# WRITTEN to output (selection-dependent - with a finder these differ a lot).
COLUMNS = ["date", "label", "blocks", "frames_scanned", "frames", "fadc_hits", "dcrb_hits",
           "wall_s", "scanned_per_s", "frames_per_s", "input_mb_per_s", "fadc_hits_per_s",
           "input_mb", "output_mb", "threads", "input_files", "notes"]


def parse_log(path):
    text = open(path, errors="replace").read()
    def grab(pattern):
        match = re.search(pattern, text)
        return int(match.group(1)) if match else 0
    blocks = grab(r"read (\d+) blocks")
    frames = grab(r"wrote (\d+) frames")
    fadc = grab(r"(\d+) fadc_hits")
    dcrb = grab(r"(\d+) dcrb_hits")
    emitted = re.search(r"emitted (\d+) of (\d+) frames", text)
    scanned = int(emitted.group(2)) if emitted else frames
    return blocks, scanned, frames, fadc, dcrb


def main():
    label, log_file, wall_seconds, output_root, threads, notes = sys.argv[1:7]
    input_files = sys.argv[7:]
    wall = float(wall_seconds)

    blocks, scanned, frames, fadc, dcrb = parse_log(log_file)
    # Bytes traversed = blocks x mean block size, correct for both nevents-limited
    # and full-file runs. Measured for sro_000791.evio.00000: 15549.6 MB / 7893
    # blocks = 1.9701 MB/block (space/notes/data-format-observed.md).
    read_mb = blocks * 1.9701
    output_mb = os.path.getsize(output_root) / 1e6 if os.path.exists(output_root) else 0

    row = {
        "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "label": label,
        "blocks": blocks,
        "frames_scanned": scanned,
        "frames": frames,
        "fadc_hits": fadc,
        "dcrb_hits": dcrb,
        "wall_s": round(wall, 1),
        "scanned_per_s": round(scanned / wall, 1) if wall > 0 else 0,
        "frames_per_s": round(frames / wall, 1) if wall > 0 else 0,
        "input_mb_per_s": round(read_mb / wall, 1) if wall > 0 else 0,
        "fadc_hits_per_s": round(fadc / wall) if wall > 0 else 0,
        "input_mb": round(read_mb, 1),
        "output_mb": round(output_mb, 1),
        "threads": threads,
        "input_files": ";".join(os.path.basename(p) for p in input_files),
        "notes": notes,
    }

    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    new_file = not os.path.exists(HISTORY)
    with open(HISTORY, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)
    print(f"recorded: {row['label']}  frames/s={row['frames_per_s']}  MB/s={row['input_mb_per_s']}  wall={row['wall_s']}s")


if __name__ == "__main__":
    main()

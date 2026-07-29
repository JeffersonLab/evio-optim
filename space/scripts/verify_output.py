"""Correctness gate for Phase-II experiments (evio6-phase2.md).

Compares two chain output files (RNTuples frames/fadc_hits/dcrb_hits):
  (a) the set of selected frame_numbers,
  (b) per-frame n_fadc_hits / n_dcrb_hits,
  (c) an order-insensitive SHA-256 over all hit rows (all columns).
Exit 0 = IDENTICAL, exit 1 = MISMATCH (experiment must be rejected).

Usage: uv run python scripts/verify_output.py <reference.root> <candidate.root>
       uv run python scripts/verify_output.py --hash <file.root>   # print hashes only
"""
import hashlib
import sys

import numpy as np
import uproot

FADC_COLS = ["frame_number", "rocid", "slot", "channel", "charge", "time_ticks",
             "detector", "sector", "io", "view", "strip"]
DCRB_COLS = ["frame_number", "rocid", "slot", "channel", "time_ticks",
             "sector", "region", "superlayer"]


def hit_table_hash(tree, columns):
    """Order-insensitive hash: lexicographically sort rows, hash the bytes."""
    arrays = tree.arrays(columns, library="np")
    n = len(arrays[columns[0]])
    if n == 0:
        return n, hashlib.sha256(b"empty").hexdigest()
    matrix = np.column_stack([arrays[c].astype(np.int64) for c in columns])
    order = np.lexsort(matrix.T[::-1])
    return n, hashlib.sha256(np.ascontiguousarray(matrix[order]).tobytes()).hexdigest()


def summarize(path):
    with uproot.open(path) as f:
        frames = f["frames"].arrays(["frame_number", "n_fadc_hits", "n_dcrb_hits"], library="np")
        order = np.argsort(frames["frame_number"])
        per_frame = {c: frames[c][order] for c in frames}
        n_fadc, fadc_hash = hit_table_hash(f["fadc_hits"], FADC_COLS)
        n_dcrb, dcrb_hash = hit_table_hash(f["dcrb_hits"], DCRB_COLS)
    return per_frame, (n_fadc, fadc_hash), (n_dcrb, dcrb_hash)


def main():
    if sys.argv[1] == "--hash":
        per_frame, fadc, dcrb = summarize(sys.argv[2])
        frame_hash = hashlib.sha256(np.column_stack(list(per_frame.values())).tobytes()).hexdigest()
        print(f"frames={len(per_frame['frame_number'])} frame_table_sha={frame_hash[:16]}")
        print(f"fadc_hits={fadc[0]} sha={fadc[1][:16]}")
        print(f"dcrb_hits={dcrb[0]} sha={dcrb[1][:16]}")
        return

    ref_path, cand_path = sys.argv[1], sys.argv[2]
    ref_pf, ref_fadc, ref_dcrb = summarize(ref_path)
    cand_pf, cand_fadc, cand_dcrb = summarize(cand_path)

    ok = True
    ref_set = set(ref_pf["frame_number"].tolist())
    cand_set = set(cand_pf["frame_number"].tolist())
    if ref_set != cand_set:
        ok = False
        print(f"FRAME SET MISMATCH: only-in-ref={sorted(ref_set - cand_set)[:10]} "
              f"only-in-cand={sorted(cand_set - ref_set)[:10]} "
              f"(ref {len(ref_set)} vs cand {len(cand_set)} frames)")
    else:
        for col in ("n_fadc_hits", "n_dcrb_hits"):
            if not np.array_equal(ref_pf[col], cand_pf[col]):
                ok = False
                bad = np.nonzero(ref_pf[col] != cand_pf[col])[0][:10]
                print(f"PER-FRAME {col} MISMATCH at frames "
                      f"{ref_pf['frame_number'][bad].tolist()}")
    for name, r, c in (("fadc_hits", ref_fadc, cand_fadc), ("dcrb_hits", ref_dcrb, cand_dcrb)):
        if r != c:
            ok = False
            print(f"{name} MISMATCH: ref n={r[0]} sha={r[1][:16]} vs cand n={c[0]} sha={c[1][:16]}")

    if ok:
        print(f"IDENTICAL: {len(ref_set)} frames, {ref_fadc[0]} fadc_hits (sha {ref_fadc[1][:16]}), "
              f"{ref_dcrb[0]} dcrb_hits (sha {ref_dcrb[1][:16]})")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

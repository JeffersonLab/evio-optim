#!/usr/bin/env python3
"""Two-way comparison of a gate run's results against the expected-results
ledger (gate_expected.yaml, plus the append-only gate_additive.yaml).

Inputs: one or more results files of tab-separated `id  verdict  signature`
lines (verdict PASS/FAIL/SKIP) produced by the ctest collector and the
harness. The comparison is an exact two-way set diff keyed by id:

  expected PASS  + run PASS                    -> ok
  expected XFAIL + run FAIL, same signature    -> ok (pinned failure)
  expected XFAIL + run FAIL, other signature   -> GATE FAIL (signature change)
  expected XFAIL + run PASS                    -> GATE FAIL, flagged XPASS
  expected SKIP  + run SKIP                    -> ok
  id missing from the run                      -> GATE FAIL (missing)
  id present only in the run                   -> GATE FAIL (new/unledgered)
  any other transition                         -> GATE FAIL

gate_additive.yaml entries may only be PASS; any other verdict there is
itself a gate failure (validated before comparison).

Exit 0 = gate green; 1 = any failure (each printed as one GATE line).
"""

import argparse
import os
import sys

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_ledger(path, additive=False):
    """id -> (verdict, finding, signature). Hand-parsed fixed-shape YAML."""
    entries = {}
    cur = {}
    if not os.path.exists(path):
        return entries
    for line in open(path):
        stripped = line.strip()
        if stripped.startswith("- id: "):
            if cur.get("id"):
                entries[cur["id"]] = cur
            cur = {"id": stripped[6:].strip('"'), "verdict": None, "finding": None, "signature": None, "tier": "quick"}
        elif stripped.startswith("verdict: ") and cur:
            cur["verdict"] = stripped[9:]
        elif stripped.startswith("finding: ") and cur:
            cur["finding"] = stripped[9:]
        elif stripped.startswith("signature: ") and cur:
            cur["signature"] = stripped[11:]
        elif stripped.startswith("tier: ") and cur:
            cur["tier"] = stripped[6:]
    if cur.get("id"):
        entries[cur["id"]] = cur
    for e in entries.values():
        if e["verdict"] not in ("PASS", "XFAIL", "SKIP"):
            sys.exit(f"ledger {path}: entry {e['id']} has verdict {e['verdict']} — not in PASS/XFAIL/SKIP")
        if additive and e["verdict"] != "PASS":
            sys.exit(f"additive ledger {path}: entry {e['id']} is {e['verdict']} — additive entries may only be PASS")
        if e["verdict"] in ("XFAIL", "SKIP") and not (e["finding"] and e["signature"]):
            sys.exit(f"ledger {path}: {e['verdict']} entry {e['id']} lacks finding or signature")
    return entries


def load_results(paths):
    results = {}
    for p in paths:
        for line in open(p):
            line = line.rstrip("\n")
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) != 3:
                sys.exit(f"malformed results line in {p}: {line!r}")
            rid, verdict, sig = parts
            if rid in results:
                sys.exit(f"duplicate result id: {rid}")
            results[rid] = (verdict, sig)
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="+", help="results files (id\\tverdict\\tsignature)")
    ap.add_argument("--expected", default=os.path.join(SPACE, "gate_expected.yaml"))
    ap.add_argument("--additive", default=os.path.join(SPACE, "gate_additive.yaml"))
    ap.add_argument("--tier", choices=["quick", "full"], default="full",
                    help="quick runs omit the ledger entries marked tier: full")
    args = ap.parse_args()

    expected = load_ledger(args.expected)
    for rid, e in load_ledger(args.additive, additive=True).items():
        if rid in expected:
            sys.exit(f"id {rid} appears in both ledgers")
        expected[rid] = e
    results = load_results(args.results)

    failures = []
    for rid, e in expected.items():
        if args.tier == "quick" and e.get("tier") == "full":
            continue
        if rid not in results:
            failures.append(f"GATE missing: {rid} (expected {e['verdict']}, absent from run)")
            continue
        verdict, sig = results.pop(rid)
        if e["verdict"] == "PASS":
            if verdict != "PASS":
                failures.append(f"GATE fail: {rid} expected PASS, got {verdict} sig={sig}")
        elif e["verdict"] == "XFAIL":
            if verdict == "PASS":
                failures.append(f"GATE XPASS: {rid} pinned XFAIL ({e['finding']}) now passes — behavior changed, ledger update needs a decision")
            elif verdict != "FAIL":
                failures.append(f"GATE fail: {rid} expected XFAIL, got {verdict}")
            elif sig != e["signature"]:
                failures.append(f"GATE signature change: {rid} ({e['finding']}) expected {e['signature']}, got {sig}")
        elif e["verdict"] == "SKIP":
            if verdict != "SKIP":
                failures.append(f"GATE fail: {rid} expected SKIP ({e['finding']}), got {verdict}")
    for rid, (verdict, sig) in results.items():
        if rid in expected:
            continue  # popped above; here only unledgered ids remain
        failures.append(f"GATE new id: {rid} ({verdict}) — not in any ledger")

    for f in failures:
        print(f)
    n_scoped = sum(1 for rid, e in expected.items() if args.tier == "full" or e.get("tier") != "full")
    print(f"GATE COMPARE: {len(failures)} failures over {n_scoped} ledger entries")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())

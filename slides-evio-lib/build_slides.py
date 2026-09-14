#!/usr/bin/env python
"""Build the evio-library optimization plan deck: evio_lib_plan.pptx (+ .pdf).

Rebuild: uv run --with python-pptx python build_slides.py [--no-pdf]

Number sources (all measured values, none invented):
- prior optimization run: /work/space/reports/phase2_reports/phase2_report.md
  and space/notes/PHASE2_EXPERIMENTS.md (waterfall, ceilings, wall times)
- library facts: space-evio-lib/notes/library-survey.md (survey, 2026-08-29)
- SRO data facts: space-evio-lib/notes/sro-format-and-converter.md (probed)
- PHASE 0 results: space-evio-lib/reports/phase0_report.md, phase0_findings.md,
  phase0_matrix.md, golden_manifest/corpus.yaml (run of 2026-08-29)
- plan content: evio-lib-phase1.md, evio-lib-phase1.5.md, evio-lib-phase2..3.md
  (planned work, labeled as planned)
- PHASE 1 onward — the LIVE workspace is space-evio-lib-23 (space-evio-lib is the
  frozen PHASE 0/1 record): reports/FINDINGS.md (the finding index and the single
  source for counts and statuses), reports/phase1_report.md, phase1_fixes.md,
  phase1_findings.md, campaign23_fixes.md, phase2_report.md,
  notes/PHASE3_EXPERIMENTS.md, notes/PHASE3_PROFILE.md, notes/DECISIONS.md,
  perf/ceilings.md, perf/history.csv, QUESTIONS.md
- PHASE 4: reports/phase4_report.md, phase4_architecture.md,
  phase4_api_changes.md, notes/PHASE4_EXPERIMENTS.md, QUESTIONS.md (Q17/Q18),
  plots/phase4_targets.png; numbers are the quiet-night fair re-run of
  2026-08-31 (labels p4night-* in perf/history.csv)
- code fragments on the detail slides: git show <sha> on the evio submodule
"""
import argparse, os
from slide_kit import *

# Palette — lineage B (matches space/slides/make_slides.py family)
INK    = RGBColor(0x22, 0x26, 0x33); MUTED = RGBColor(0x60, 0x66, 0x76)
TEAL   = RGBColor(0x18, 0xB8, 0xA6); TEAL_FILL   = RGBColor(0xD9, 0xF6, 0xF2)
PURPLE = RGBColor(0x7C, 0x4D, 0xD8); PURPLE_FILL = RGBColor(0xEF, 0xE8, 0xFB)
ORANGE = RGBColor(0xEE, 0x85, 0x4A); ORANGE_FILL = RGBColor(0xFD, 0xEC, 0xDF)
GREEN  = RGBColor(0x2F, 0x9E, 0x62); GREEN_FILL  = RGBColor(0xDF, 0xF3, 0xE8)
RED    = RGBColor(0xD6, 0x45, 0x45)
SLATE  = RGBColor(0x5A, 0x64, 0x72)          # arrows / connectors
LIGHT  = RGBColor(0xF3, 0xF4, 0xF6)          # neutral box fill
LIVE, LIVE_FILL = GREEN, GREEN_FILL          # exists / measured
PLAN, PLAN_FILL = RGBColor(0xB0, 0x64, 0x00), RGBColor(0xFD, 0xF2, 0xE2)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "evio_lib_plan.pptx")
missing = []

CODE = "Courier New"


def legend(slide, x, y, entries):
    """entries: list of (label, fill, line). Small chips with labels."""
    cx = x
    for label, fill, line in entries:
        chip = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                      Inches(cx), Inches(y), Inches(0.28), Inches(0.18))
        chip.adjustments[0] = 0.5
        chip.fill.solid(); chip.fill.fore_color.rgb = fill
        chip.line.color.rgb = line; chip.line.width = Pt(1.0)
        kill_shadow(chip)
        box, tf = txbox(slide, cx + 0.36, y - 0.02, 1.7, 0.25)
        set_run(tf.paragraphs[0].add_run(), label, Pt(11), MUTED)
        cx += 0.42 + 0.115 * len(label)


# ---------------------------------------------------------------- slides --

def s01_title(prs):
    s = new_slide(prs)
    box, tf = txbox(s, 0.9, 2.35, 11.5, 1.4)
    set_run(tf.paragraphs[0].add_run(), "Optimizing the evio library", Pt(44), INK, bold=True)
    p2 = tf.add_paragraph()
    set_run(p2.add_run(), "From a proof built from scratch to the production library — the plan",
            Pt(20), MUTED)
    rule = s.shapes.add_shape(1, Inches(0.9), Inches(2.25), Inches(4.2), Pt(3))
    rule.fill.solid(); rule.fill.fore_color.rgb = TEAL
    rule.line.fill.background(); rule.shadow.inherit = False
    box, tf = txbox(s, 0.9, 5.9, 11.0, 0.8)
    set_run(tf.paragraphs[0].add_run(), "Dmitry Romanov", Pt(16), INK)
    p = tf.add_paragraph()
    set_run(p.add_run(), "Streaming readout R&D — August 2026", Pt(13), MUTED)
    add_notes(s, "Plan talk: how the evio C++ library gets optimized for streaming-readout "
                 "throughput without endangering a production library. Four phases, each an "
                 "autonomous run with human-reviewed checkpoints between.")


def s02_jana(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Previous work — the JANA2 chain on the same SRO data", TEAL, txt=INK)

    def parallel_box(x, y, w, h, main, sub, badge):
        for off in (0.10, 0.05):
            back = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x + off),
                                      Inches(y - off), Inches(w), Inches(h))
            back.adjustments[0] = 0.14
            back.fill.solid(); back.fill.fore_color.rgb = GREEN_FILL
            back.line.color.rgb = GREEN; back.line.width = Pt(1.0); kill_shadow(back)
        bx = dia_box(s, x, y, w, h, main, GREEN_FILL, GREEN, INK, sub,
                     main_size=Pt(11.5), sub_size=Pt(9.5))
        box, tf = txbox(s, x, y + h + 0.04, w + 0.2, 0.22)
        set_run(tf.paragraphs[0].add_run(), badge, Pt(9.5), GREEN, bold=True)
        return bx

    # Row 1 — Phase I baseline, everything serial
    box, tf = txbox(s, 0.7, 1.28, 11.0, 0.3)
    set_run(tf.paragraphs[0].add_run(),
            "Baseline — everything on one thread: 95 MB/s, 163 s per file", Pt(13.5), INK, bold=True)
    y1, bh = 1.68, 0.95
    dia_box(s, 0.7, y1, 1.85, bh, "evio file", TEAL_FILL, TEAL, INK,
            "blocks of 11 frames,\n~2 MB each", main_size=Pt(11.5), sub_size=Pt(9.5))
    dia_box(s, 3.0, y1, 2.15, bh, "Reader + parser", ORANGE_FILL, ORANGE, INK,
            "fread copy; decodes\nevery hit of every frame", main_size=Pt(11.5), sub_size=Pt(9.5))
    dia_box(s, 5.6, y1, 2.15, bh, "Unfolder + finder", ORANGE_FILL, ORANGE, INK,
            "keeps 4.3% of frames,\nemits JANA events", main_size=Pt(11.5), sub_size=Pt(9.5))
    dia_box(s, 8.2, y1, 2.15, bh, "RNTuple writer", ORANGE_FILL, ORANGE, INK,
            "one Fill() per hit,\nsingle thread", main_size=Pt(11.5), sub_size=Pt(9.5))
    dia_box(s, 10.8, y1 + 0.1, 1.15, 0.75, "ROOT file", TEAL_FILL, TEAL, INK, main_size=Pt(10.5))
    for x1, x2 in [(2.55, 3.0), (5.15, 5.6), (7.75, 8.2), (10.35, 10.8)]:
        dia_arrow(s, x1, y1 + bh / 2, x2, y1 + bh / 2, SLATE)
    box, tf = txbox(s, 3.0, y1 + bh + 0.04, 7.4, 0.25)
    set_run(tf.paragraphs[0].add_run(), "orange = serial; parsing took 82% of the time", Pt(9.5), MUTED, italic=True)

    # Row 2 — final v8 topology
    box, tf = txbox(s, 0.7, 3.25, 11.5, 0.3)
    set_run(tf.paragraphs[0].add_run(),
            "After 8 gated experiments — serial walk, parallel everything else: 3.7 s hot / 5.2 s cold",
            Pt(13.5), INK, bold=True)
    y2 = 3.68
    dia_box(s, 0.7, y2, 1.85, bh, "evio file", TEAL_FILL, TEAL, INK,
            "mmap read-only\n(zero copy)", main_size=Pt(11.5), sub_size=Pt(9.5))
    dia_box(s, 3.0, y2, 1.7, bh, "Source", LIGHT, MUTED, INK,
            "header walk only,\n0.1 s per file", main_size=Pt(11.5), sub_size=Pt(9.5))
    parallel_box(5.15, y2, 1.85, bh, "Lazy parse", "ECAL banks only", "× 20 threads")
    dia_box(s, 7.5, y2, 1.7, bh, "Unfolder", ORANGE_FILL, ORANGE, INK,
            "finder — the last\nserial piece", main_size=Pt(11.5), sub_size=Pt(9.5))
    parallel_box(9.65, y2, 1.9, bh, "Decode + write", "per-thread RNTuple\nfill contexts", "× 20 threads")
    dia_box(s, 12.0, y2 + 0.1, 0.75, 0.75, "ROOT", TEAL_FILL, TEAL, INK, main_size=Pt(10.5))
    for x1, x2 in [(2.55, 3.0), (4.7, 5.15), (7.0, 7.5), (9.2, 9.65), (11.55, 12.0)]:
        dia_arrow(s, x1, y2 + bh / 2, x2, y2 + bh / 2, SLATE)
    box, tf = txbox(s, 3.0, y2 + bh + 0.3, 8.4, 0.25)
    set_run(tf.paragraphs[0].add_run(),
            "stacked green boxes = stage runs concurrently on worker threads", Pt(9.5), MUTED, italic=True)

    # Bottom band — the result, anchored
    stat_callout(s, 0.7, 5.55, 2.6, "44×", "hot cache\n163 s to 3.7 s", GREEN, MUTED, big_size=Pt(40), label_size=Pt(11.5))
    stat_callout(s, 3.4, 5.55, 2.6, "31×", "cold cache — 3.0 GB/s,\nthe disk's delivery rate", GREEN, MUTED, big_size=Pt(40), label_size=Pt(11.5))
    box, tf = txbox(s, 6.6, 5.7, 6.1, 1.3)
    for i, line in enumerate([
            "Same data, same protocol planned for the library:",
            "one hypothesis, one change, one measurement, one",
            "gate, one verdict — per experiment. Full ledger and",
            "waterfall: backup slide."]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        set_run(p.add_run(), line, Pt(13), INK, bold=(i == 0))
    add_notes(s, "Both schemas mirror the July progress deck (space/slides/make_slides.py "
                 "slides 3 and 6). Baseline: eager parse decoded 27.7k DCRB + 9k FADC hits "
                 "per frame then threw 95.7% of frames away — parse was 82% of wall time. "
                 "Final v8: mmap zero-copy source, lazy ECAL-only parse in parallel "
                 "Preprocess, serial finder, deferred decode + per-thread RNTuple fill at "
                 "20 threads; cluster commits serialize on one file mutex with compression "
                 "outside the lock. Cold runs equal a cold dd of the same file — the chain "
                 "saturates the kernel read path. The library work borrows the protocol, "
                 "and the parallelism levers here belonged to the chain — hence the "
                 "expectation framing two slides later.")


def s03_problem(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Library constraints — full surface, 3 languages, frozen API", TEAL, txt=INK)
    cards = [
        ("Full surface", "v4 + v6, read + write, LZ4/gzip,\ndictionaries, composite data,\nsplitting, append, both endians", PURPLE, PURPLE_FILL),
        ("Three implementations", "C++, Java, C must keep telling\none story about the same bytes\nabout every file", TEAL, TEAL_FILL),
        ("Frozen API", "CODA and the halls build on it —\nexisting headers and behavior stay;\nfast paths may only be added", PURPLE, PURPLE_FILL),
        ("Almost no net today", "one CI test wired in, three test\nprograms, zero assertions anywhere —\nregressions would pass silently", RED, LIGHT),
    ]
    x, w, gap = 0.7, 2.95, 0.13
    for i, (head, body, line, fill) in enumerate(cards):
        dia_box(s, x + i * (w + gap), 2.0, w, 1.85, head, fill, line, INK, body,
                main_size=Pt(15), sub_size=Pt(11.5), anchor=MSO_ANCHOR.TOP)
    box, tf = txbox(s, 0.7, 4.6, 12.0, 2.3)
    lines = [
        ("The prior chain owned its whole pipeline — the library serves everyone else's.", True),
        ("An optimization that breaks one edge case is worse than no optimization.", False),
        ("So the loop runs last. Three phases of instrumentation come first, and every", False),
        ("experiment must pass the full correctness net before its number counts.", False),
    ]
    for i, (line, bold) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        set_run(p.add_run(), line, Pt(16), INK, bold=bold)
    add_notes(s, "Survey facts: src/test/cpp holds three write-and-read-back programs; success "
                 "is exit code 0, values are printed and never checked; only one is registered "
                 "with ctest. gzip is even compiled out of cmake builds. The library serves "
                 "CODA DAQ, hall offline chains and external users — hence frozen-plus-additive "
                 "API policy.")


def s04_data(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "SRO data — v4 container, evio6 content: convert it", TEAL, txt=INK)
    # Left: what the files are
    dia_box(s, 0.6, 1.6, 3.6, 1.25, "sro_000791.evio.0000[0-3]", LIVE_FILL, LIVE, INK,
            "4 × 15.5 GB streaming files\nEVIO4 block headers,\nevio6 payload conventions", main_size=Pt(12.5))
    box, tf = txbox(s, 0.6, 3.1, 3.8, 3.2)
    quirks = [
        "v4 container, evio6 semantics: per its author,",
        "“the spirit of the format is EVIO6”",
        "aggregation-info entries: one stream copied 24× (bug)",
        "3 of 4 files end in a truncated block",
        "payload banks typed “unknown”",
    ]
    for i, q in enumerate(quirks):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        set_run(p.add_run(), ("• " if i != 1 else "   ") + q, Pt(12), INK if i != 1 else MUTED,
                italic=(i == 1))
    dia_arrow(s, 4.35, 2.2, 5.15, 2.2, SLATE)
    dia_box(s, 5.15, 1.6, 3.5, 1.25, "Finished converter", LIVE_FILL, LIVE, INK,
            "raw block walk, stream-copy;\n15.5 GB in 28 s (560 MB/s);\ntruncated tails salvaged", main_size=Pt(12.5))
    dia_arrow(s, 8.65, 2.2, 9.45, 2.2, SLATE)
    dia_box(s, 9.45, 1.6, 3.3, 1.25, "Pure evio6 corpus", LIVE_FILL, LIVE, INK,
            "4 stripes × uncompressed + LZ4\n110 GB, manifested, validated", main_size=Pt(12.5))
    # Bottom: why converter (locked decision) + validation
    box, tf = txbox(s, 5.15, 3.15, 7.6, 3.3)
    lines = [
        ("Why convert:", True, INK),
        ("stock readers swallow every deviation silently — including the complete", False, INK),
        ("events in each truncated tail. Converted, the files become the realistic", False, INK),
        ("large-event evio6 workload, with the tails salvaged.", False, INK),
        ("", False, INK),
        ("Delivered and validated:", True, INK),
        ("counts in = out, per-event digests identical on every stripe;", False, INK),
        ("00003 (clean tail) full end-to-end equality; independent Java", False, INK),
        ("conversion agrees; 20 tail events salvaged that stock readers drop.", False, INK),
    ]
    for i, (line, bold, col) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        set_run(p.add_run(), line, Pt(13), col, bold=bold)
    legend(s, 0.6, 5.6, [("delivered / measured", LIVE_FILL, LIVE)])
    add_notes(s, "Sergey Boyarinov: header may be a mistake, spirit is EVIO6. Probe-verified: "
                 "version word exactly 4, no bit-info flags, last-block bit never set; AIS value "
                 "= (rocid<<16)|status replicated 24x, varies per event; files 00000-2 truncated "
                 "(00000: 531 KB of a declared 1.9 MB tail — with ~2 complete salvageable "
                 "events), 00003 clean. Stock EvioReader reads these files (Jon's tools prove "
                 "it) but swallows the tail silently — the converter must not.")


def s05_today(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Library throughput today — and what to expect", TEAL, txt=INK)
    # Left: measured bar trio (sources: MEASUREMENTS.md, prior dd ceilings)
    bars = [  # label, GB/s, color, sublabel
        ("stock EvioReader full parse", 1.6, PURPLE, "SRO file, v4 path, 1 thread, hot cache — measured 2026-08-29"),
        ("cold-disk read ceiling", 3.0, SLATE, "kernel buffered-read path, 4 MiB blocks"),
        ("page-cache read ceiling", 19.1, SLATE, "hot, 4 MiB blocks — PHASE 2 re-measured this properly"),
    ]
    bx, bw, y0, row_h = 0.7, 6.0, 1.85, 1.05
    peak = 19.1
    for i, (label, gbs, color, sub) in enumerate(bars):
        yy = y0 + i * row_h
        box, tf = txbox(s, bx, yy - 0.35, 7.4, 0.3)
        set_run(tf.paragraphs[0].add_run(), label, Pt(13), INK, bold=(i == 0))
        w = max(0.25, bw * gbs / peak)
        bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(bx), Inches(yy), Inches(w), Inches(0.32))
        bar.fill.solid(); bar.fill.fore_color.rgb = color
        bar.line.fill.background(); kill_shadow(bar)
        box, tf = txbox(s, bx + w + 0.1, yy - 0.02, 1.3, 0.3)
        set_run(tf.paragraphs[0].add_run(), f"{gbs} GB/s", Pt(12.5), INK, font=CODE)
        box, tf = txbox(s, bx, yy + 0.34, 7.4, 0.28)
        set_run(tf.paragraphs[0].add_run(), sub, Pt(10.5), MUTED, italic=True)
    box, tf = txbox(s, 0.7, 5.15, 7.2, 1.3)
    lines = [
        ("~180 KB single-bank events are the friendliest profile a DOM parser", 0),
        ("can meet. PHASE 2 measured the small-event cost and the evio6 record", 0),
        ("path against re-measured ceilings — those numbers are on the PHASE 2", 0),
        ("results slide. Measurement here: bench_scan.cpp + MEASUREMENTS.md.", 0),
    ]
    for i, (t, lvl) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        set_run(p.add_run(), t, Pt(11.5), MUTED)
    # Right: expectation / floor / cost / upstream
    blocks = [
        ("Expectation", "another 44\u00d7 is the wrong yardstick — much of it was pipeline\nparallelism the chain owned. Targets: per-path fractions of the\nceilings; the biggest wins may land in new opt-in paths."),
        ("Floor outcome", "if the loop finds nothing: the library still gains a correctness\nnet, a capability matrix, and filed bugs with reproducers."),
        ("Cost", "four autonomous runs, hours to days each, human review between."),
        ("Upstream", "findings filed as issues; commits reviewed with the maintainers\nbefore any PR."),
    ]
    yy = 1.5
    for head, body in blocks:
        box, tf = txbox(s, 8.35, yy, 4.4, 1.5)
        set_run(tf.paragraphs[0].add_run(), head, Pt(13.5), INK, bold=True)
        for chunk in body.split("\n"):
            p = tf.add_paragraph(); p.space_after = Pt(1)
            set_run(p.add_run(), chunk, Pt(11.5), INK)
        yy += 0.62 + 0.24 * (body.count("\n") + 1)
    add_notes(s, "The ceilings on this slide are the PHASE 2 probes (hot page cache 19.1 GB/s, "
                 "cold buffered read 3.0 GB/s, 8 GiB probe, 4 MiB blocks); the deck's first version "
                 "carried an earlier dd figure of 15.5 GB/s for the hot path. "
                 "The 1.6 GB/s point is a real measurement from tonight (bench_scan, evio "
                 "2c18236f RelWithDebInfo, 20k events = 3.6 GB, second pass hot; first pass "
                 "1.14 GB/s). It reads the v4-header SRO file, i.e. the EvioReaderV4 path; "
                 "PHASE2 measures the v6 record path on the converted corpus properly. The "
                 "expectation block preempts the 44x arithmetic: API-frozen means existing "
                 "parseEvent callers keep the tree cost; added fast paths need caller "
                 "migration to pay off.")


def s06_plan(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "The plan — four phases, testing before any change", TEAL, txt=INK)
    phases = [
        ("PHASE 0", "Golden file set", "feature tree from the specs\ngolden files, 2 generators\ncapability matrix C++/Java/C\nconverter + SRO corpus"),
        ("PHASE 1", "Test framework", "canonical digests, 3 libraries\nCatch2 contract tests\nMT smoke + sanitizers\none-command gate"),
        ("PHASE 2", "Benchmark framework", "fixed workloads + manifests\ndigest-verified benchmarks\nhardware ceilings\nbaselines, then freeze"),
        ("PHASE 3", "Autoresearch loop", "one hypothesis at a time\ngate on the full net\nledger + waterfall\nupstreamable commits"),
    ]
    x, w, gap = 0.6, 2.9, 0.25
    for i, (tag, head, body) in enumerate(phases):
        xx = x + i * (w + gap)
        dia_box(s, xx, 1.6, w, 2.05, f"{tag} — {head}", PLAN_FILL, PLAN, INK, body,
                main_size=Pt(14), sub_size=Pt(11.5))
        if i < 3:
            dia_arrow(s, xx + w, 2.62, xx + w + gap, 2.62, SLATE)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(3.95),
                               Inches(12.15), Inches(0.5))
    strip.adjustments[0] = 0.5
    strip.fill.solid(); strip.fill.fore_color.rgb = LIVE_FILL
    strip.line.color.rgb = LIVE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(), "Prompts written + AI red-team reviewed: evio-lib-common.md + evio-lib-phase0…3.md",
            Pt(12.5), INK)
    box, tf = txbox(s, 0.6, 4.85, 12.2, 1.8)
    lines = [
        ("Each phase = one autonomous run with a written prompt, an early smoke-test milestone,", False),
        ("a frozen ruler, and a report. Answers to parked questions gate the next phase.", False),
        ("Later phases may not redefine what earlier phases froze.", True),
    ]
    for i, (line, bold) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        set_run(p.add_run(), line, Pt(14.5), INK, bold=bold)
    legend(s, 0.6, 6.75, [("prompts + surveys ready", LIVE_FILL, LIVE), ("runs planned", PLAN_FILL, PLAN)])
    add_notes(s, "The phase prompts exist (evio-lib-common.md + evio-lib-phase0..3.md) and were "
                 "reviewed by an expert panel. Each run follows the FIX/PARK/STOP protocol "
                 "proven in the July loop: unexpected findings become written questions, "
                 "answered between runs.")


def s07_phase0(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 0 delivered — golden set, canon tools, matrix", TEAL, txt=INK)
    for i, (big, label) in enumerate([("96", "feature leaves\nverified and frozen"),
                                      ("44", "golden cases, two\nindependent generators"),
                                      ("107/119", "cross-check cells OK,\nzero disagreements")]):
        stat_callout(s, 0.7 + i * 2.15, 1.4, 2.05, big, label, GREEN, MUTED,
                     big_size=Pt(36), label_size=Pt(11))
    box, tf = txbox(s, 7.35, 1.45, 5.4, 2.2)
    items = [
        ("3 canon tools (C++, Java, C) byte-identical on the trap set", 0),
        ("12 cross-check failures — each mapped to a finding or a documented hole", 0),
        ("converter + 110 GB pure-evio6 corpus, validated per stripe", 0),
        ("14 library findings; no library code changed", 0),
    ]
    for i, (t, lvl) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        set_run(p.add_run(), "• " + t, Pt(13.5), INK)
    rows = [
        ["Capability (matrix excerpt)", "C++", "Java", "C"],
        ["v6 read, file over 4 GiB", "NO — F11", "yes", "yes"],
        ["float/double from a byte-swapped file", "NO — F2", "yes", "yes"],
        ["file splitting on write", "NO — F10", "yes", "untested"],
        ["composite read, opposite endianness", "yes", "yes", "NO — F5"],
        ["v6 read gzip", "NO — F12", "yes", "no"],
    ]
    add_table(s, rows, 0.7, 3.75, 11.9, PURPLE, PURPLE_FILL, INK,
              col_widths=[0.46, 0.18, 0.18, 0.18], size=Pt(12.5), row_h=Inches(0.34))
    box, tf = txbox(s, 0.7, 6.05, 12.0, 1.0)
    set_run(tf.paragraphs[0].add_run(),
            "Every cell was filled by running the libraries against the golden set. "
            "\u201cNot implemented\u201d is itself a reported result.", Pt(13.5), INK)
    add_notes(s, "Run completed 2026-08-29 on branch ai/phase0-gold-set; report at "
                 "space-evio-lib/reports/phase0_report.md. 96 leaves are sections A-I (the "
                 "container features); section J (9 CODA payload leaves) is carried as "
                 "informational. The 44 golden cases include gzip, split, HIPO, buffer-dump, "
                 "trailer-index, append, huge-event, zero-event and a spec-derived v1-3 sample "
                 "with a block-spanning event; the 20 cases both generators produce are "
                 "CONTENT-identical. Golden data lives on /data, manifests in the repo, "
                 "regeneration proven byte-identical.")


def s08_tree_method(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "The feature tree — 105 leaves, 96 verified and frozen", TEAL, txt=INK)
    steps = [
        ("Two spec documents", "users guide, 101 pp.\nformat guide, 43 slides"),
        ("Read section by section", "every claim keeps\nits page citation"),
        ("105 numbered leaves", "10 sections, one distinct\nformat feature each"),
        ("Tagged by generation", "v6-only, shared,\nv4-and-older"),
    ]
    x, w, gap = 0.7, 2.85, 0.32
    for i, (head, sub) in enumerate(steps):
        dia_box(s, x + i * (w + gap), 1.35, w, 1.1, head, TEAL_FILL, TEAL, INK, sub,
                main_size=Pt(13), sub_size=Pt(11))
        if i < 3:
            dia_arrow(s, x + i * (w + gap) + w, 1.9, x + (i + 1) * (w + gap), 1.9, SLATE)
    rows = [["Section", "Leaves"],
            ["A  version and endianness detection", 5],
            ["B  v6 file header", 13],
            ["B' v6 record structure", 15],
            ["C  compression", 9],
            ["D  trailer and file reading", 5],
            ["E  append, splitting, streaming", 11],
            ["F  dictionary (XML)", 10],
            ["G  event data structures", 14],
            ["H  composite data", 7],
            ["I  EVIO4 container", 7],
            ["J  CODA payload conventions (informational)", 9]]
    add_table(s, rows, 0.7, 2.75, 6.0, TEAL, TEAL_FILL, INK,
              col_widths=[0.78, 0.22], size=Pt(11.5), row_h=Inches(0.29))
    box, tf = txbox(s, 0.7, 6.35, 6.0, 0.45)
    set_run(tf.paragraphs[0].add_run(),
            "space-evio-lib/notes/feature-tree-draft.md \u2014 every leaf carries its page citation",
            Pt(10.5), MUTED, font=CODE)
    for i, (big, label) in enumerate([("44", "v6-only"), ("42", "shared v4 + v6"), ("10", "v4 and older")]):
        stat_callout(s, 7.05 + i * 1.95, 2.75, 1.85, big, label, TEAL, MUTED,
                     big_size=Pt(34), label_size=Pt(11.5))
    box, tf = txbox(s, 7.05, 4.5, 5.75, 1.5)
    for i, line in enumerate([
            "The 42 shared leaves are why the net covers v4:",
            "shared code is the blast radius of every v6",
            "optimization — ByteBuffer and the structure",
            "layer sit under both generations."]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        set_run(p.add_run(), line, Pt(13), INK, bold=(i == 0))
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.05), Inches(5.95),
                               Inches(5.75), Inches(0.85))
    strip.adjustments[0] = 0.14
    strip.fill.solid(); strip.fill.fore_color.rgb = LIVE_FILL
    strip.line.color.rgb = LIVE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.14)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(), "PHASE 0 verified all 96 leaves in A\u2014I against the PDFs and froze "
            "the tree \u2014 plus a 4th spec contradiction.", Pt(11.5), INK)
    add_notes(s, "This is the artifact that turns 'protect the whole surface' into something "
                 "countable. Sections A-I are what a container implementation must handle "
                 "(96 leaves); section J is CODA payload semantics, carried as informational "
                 "because no golden case or gate consumes it. Draft lives in "
                 "space-evio-lib/notes/feature-tree-draft.md with per-leaf page citations.")


def s09_tree_use(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Each leaf becomes a golden file, a test, a matrix cell", TEAL, txt=INK)
    code_block(s, 0.7, 1.35, 6.35, 3.5, [
        ("leaf 46  [v6]       UG p. 82", TEAL),
        "  record discovery: file index, then",
        "  trailer position, then a full scan",
        "",
        ("leaf 79  [shared]   UG p. 85", TEAL),
        "  odd-count short and char banks round-trip",
        "  exactly \u2014 pad tells 3 shorts from 4",
        "",
        ("leaf 95  [v1\u20143]     UG pp. 71\u201472", TEAL),
        "  fixed 8192-word blocks, events span block",
        "  boundaries, Start/End header words",
    ], LIGHT, INK, size=Pt(11.5), font=CODE)
    box, tf = txbox(s, 0.7, 4.95, 6.35, 0.9)
    set_run(tf.paragraphs[0].add_run(),
            "Three of 105 — an access mechanism, a padding edge case that breaks silently, "
            "and a legacy path no library can even write.", Pt(12.5), MUTED)
    chain = [("a leaf", TEAL_FILL), ("a golden file case", TEAL_FILL),
             ("a test and a matrix cell", TEAL_FILL),
             ("covered \u2014 or a waiver with a number", LIVE_FILL)]
    yy = 1.45
    for i, (label, fill) in enumerate(chain):
        dia_box(s, 7.45, yy, 5.35, 0.62, label, fill,
                LIVE if i == len(chain) - 1 else TEAL, INK, main_size=Pt(13))
        if i < len(chain) - 1:
            dia_arrow(s, 10.12, yy + 0.62, 10.12, yy + 0.85, SLATE)
        yy += 0.87
    box, tf = txbox(s, 7.45, 4.95, 5.35, 0.9)
    set_run(tf.paragraphs[0].add_run(),
            "Leaf numbers are the vocabulary every later phase speaks: tests cite them, the "
            "capability matrix indexes them, the coverage map counts them.", Pt(12.5), INK)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(5.75),
                               Inches(12.1), Inches(0.8))
    strip.adjustments[0] = 0.16
    strip.fill.solid(); strip.fill.fore_color.rgb = ORANGE_FILL
    strip.line.color.rgb = ORANGE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(), "Reading them this closely found three places where the two documents "
            "contradict each other \u2014 record word 9, the file index granularity, one hex gloss. "
            "Readers accept both readings; writers emit the format guide's, and each resolution is recorded.",
            Pt(12.5), INK)
    add_notes(s, "The discrepancies are the evidence the reading was real: UG p.78 says record "
                 "word 9 is the padded whole record, FG 13 says index+user header+events without "
                 "pad2; the file index array is (length, count) pairs in UG p.74/FG 16 but reads "
                 "as lengths-only in UG p.75; and 0x43455248 is glossed 'HIPO' in one document, "
                 "'CERH' in the other. Each resolution is recorded in DECISIONS.md rather than "
                 "left for an autonomous run to guess mid-phase.")


def s10_findings(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 0 findings — 14 bugs before a line of library code changed", TEAL, txt=INK)
    box, tf = txbox(s, 0.7, 1.3, 12.1, 0.4)
    set_run(tf.paragraphs[0].add_run(),
            "The net was built by exercising the libraries against the golden set. "
            "Every finding carries a minimal reproducer and a root cause.", Pt(13.5), INK)
    rows = [
        ["", "Finding", "Consequence"],
        ["F11", "C++ v6 reader fails past the 4 GiB file offset",
         "no large v6 file is readable; blocks PHASE 2 big-file benchmarks"],
        ["F2", "getFloatData / getDoubleData corrupt byte-swapped values",
         "SWAP_32 on a float is a value conversion — silent zeros"],
        ["F5", "C library segfaults swapping composite banks in place",
         "opposite-endian composite files unreadable through evRead"],
        ["F10", "C++ file splitting segfaults in the async FileCloser",
         "files are written, then the process dies"],
        ["F14", "Java Evio6Converter is not a faithful converter",
         "drops the last event, strips bank headers"],
    ]
    add_table(s, rows, 0.7, 1.85, 12.1, PURPLE, PURPLE_FILL, INK,
              col_widths=[0.06, 0.42, 0.52], size=Pt(12), row_h=Inches(0.36), left_cols=[1, 2])
    box, tf = txbox(s, 0.7, 4.4, 12.1, 0.4)
    set_run(tf.paragraphs[0].add_run(),
            "Nine more: composite-write crash, record-count API disagreements, "
            "retained write buffer, zero-event close, gzip error mislabel, v1\u20143 first-event crash.",
            Pt(12.5), MUTED)
    for i, (big, label, col) in enumerate([
            ("5", "high severity", RED), ("5", "medium", ORANGE),
            ("4", "low", MUTED), ("31", "program-wide by PHASE 4", TEAL)]):
        stat_callout(s, 0.7 + i * 2.0, 5.0, 1.9, big, label, col, MUTED,
                     big_size=Pt(34), label_size=Pt(11.5))
    box, tf = txbox(s, 8.9, 5.05, 3.9, 1.5)
    for i, line in enumerate([
            "PHASE 0 rule: report, never fix.",
            "These 14 are the first of 31 — the",
            "later phases found 17 more, and",
            "27 of the 31 are fixed. The running",
            "count is on the second-act slides."]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        set_run(p.add_run(), line, Pt(12.5), INK, bold=(i == 0))
    add_notes(s, "F11 is the one to raise with the maintainers first: it means the C++ library "
                 "cannot read any v6 file past 4 GiB, which the SRO corpus exceeds — PHASE 0 "
                 "validated the big conversions with the Java canon because of it, and PHASE 2's "
                 "large-file read benchmarks are blocked unless it is fixed or worked around. "
                 "F2 is the most insidious: floats read from an opposite-endian file come back "
                 "as zeros with no error, because SWAP_32 casts the float to uint32 by value "
                 "instead of reinterpreting its bits. Full ledger with reproducers: "
                 "space-evio-lib/reports/phase0_findings.md. Severity buckets: the ledger "
                 "marks 4 findings high outright and F14 'high for anyone using it as a "
                 "converter' (counted high here); medium includes the one low-medium entry; "
                 "low covers the two low findings, the utility mislabel and the note-only CLI "
                 "quirk.")


def s11_replan(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "The plan after PHASE 0 — PHASE 1 also fixes, PHASE 1.5 adds CI", TEAL, txt=INK)
    box, tf = txbox(s, 0.6, 1.28, 12.15, 0.5)
    set_run(tf.paragraphs[0].add_run(),
            "PHASE 0 was written to find bugs and it found 14 — but the plan had nowhere to fix them, "
            "and nothing to keep them fixed. Two changes, both after the fact:", Pt(13.5), INK)
    phases = [
        ("PHASE 0", "Golden file set", "96 leaves, 44 cases\n107/119 cells OK\n14 findings",
         GREEN_FILL, GREEN, Pt(1.25)),
        ("PHASE 1", "Tests + fixes", "Catch2 contract tests\ncross-library gate\nfix the 14 findings\ntest first, then fix",
         PURPLE_FILL, PURPLE, Pt(2.5)),
        ("PHASE 1.5", "The net in CI", "GitHub Actions tiers\nper-PR + nightly\nlocal-only list stated",
         PURPLE_FILL, PURPLE, Pt(2.5)),
        ("PHASE 2", "Benchmark framework", "fixed workloads\ndigest-verified benches\nbaselines, then freeze",
         PLAN_FILL, PLAN, Pt(1.25)),
        ("PHASE 3", "Autoresearch loop", "one hypothesis at a time\ngate on the full net\nledger + waterfall",
         PLAN_FILL, PLAN, Pt(1.25)),
    ]
    x, w, gap = 0.62, 2.25, 0.2
    for i, (tag, head, body, fill, line, lw) in enumerate(phases):
        xx = x + i * (w + gap)
        dia_box(s, xx, 1.95, w, 1.95, f"{tag}\n{head}", fill, line, INK, body,
                main_size=Pt(13.5), sub_size=Pt(11), anchor=MSO_ANCHOR.TOP, line_w=lw)
        if i < 4:
            dia_arrow(s, xx + w, 2.92, xx + w + gap, 2.92, SLATE)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.62), Inches(4.15),
                               Inches(12.13), Inches(0.52))
    strip.adjustments[0] = 0.5
    strip.fill.solid(); strip.fill.fore_color.rgb = PURPLE_FILL
    strip.line.color.rgb = PURPLE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(),
            "The fix protocol: failing test first  \u2192  predict which ledger entries flip  \u2192  "
            "smallest fix  \u2192  exactly those flip, nothing else",
            Pt(12.5), INK)
    box, tf = txbox(s, 0.62, 4.95, 12.15, 1.8)
    lines = [
        ("PHASE 1 gains a second half. A net built around broken behavior pins the bugs in place: "
         "every finding first becomes", False),
        ("a test that fails, and the fix is accepted only when that test \u2014 and nothing else in the "
         "ledger \u2014 changes verdict.", False),
        ("PHASE 1.5 is new. A net that only runs on this project's machine protects the library for "
         "as long as this project lasts;", False),
        ("in GitHub Actions it protects every pull request. What a runner cannot hold is named in the "
         "report, not hidden.", False),
    ]
    for i, (line, bold) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        set_run(p.add_run(), line, Pt(13), INK, bold=bold)
    legend(s, 0.62, 6.75, [("done", GREEN_FILL, GREEN), ("changed after PHASE 0", PURPLE_FILL, PURPLE),
                           ("planned as written", PLAN_FILL, PLAN)])
    add_notes(s, "Slide 6 shows the plan as it was written before any run; this slide shows what "
                 "PHASE 0 changed about it. The fixing work was not in the original four phases at "
                 "all \u2014 PHASE 0 was explicitly forbidden to fix anything, so the findings had "
                 "nowhere to go. Folding them into PHASE 1 rather than making a separate phase is "
                 "deliberate: the test and the fix are one piece of work, and a fix without a test "
                 "that failed first is a claim. PHASE 1.5 came from the same review \u2014 the "
                 "maintainers get no value from a net that needs this container to run. Fixes stay "
                 "on the phase branch as proposals for the JeffersonLab maintainers; nothing is "
                 "pushed.")


def s12_phase1(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 1 — test framework, then fix the 14 findings", TEAL, txt=INK)
    box, tf = txbox(s, 0.7, 1.35, 12.0, 0.75)
    set_run(tf.paragraphs[0].add_run(),
            "Byte-identity is the wrong gate — the format allows the same content in different bytes. "
            "Loose comparison is worse. Three checks instead:", Pt(14.5), INK)
    dia_box(s, 0.7, 2.25, 3.85, 1.6, "API contract", TEAL_FILL, TEAL, INK,
            "Catch2 over public headers:\nround-trips, metadata, error\npaths — pins what the API promises.", main_size=Pt(13.5), sub_size=Pt(11.5))
    dia_box(s, 4.8, 2.25, 3.85, 1.6, "Cross-library equivalence", TEAL_FILL, TEAL, INK,
            "what C++ writes, Java must read\nto the same digest — and the\nreverse. The spec arbitrates.", main_size=Pt(13.5), sub_size=Pt(11.5))
    dia_box(s, 8.9, 2.25, 3.85, 1.6, "Framing lint", TEAL_FILL, TEAL, INK,
            "spec-derived header checks on all\nC++-written files — readers forgive\nwhat the spec forbids.", main_size=Pt(13.5), sub_size=Pt(11.5))
    box, tf = txbox(s, 0.7, 4.15, 12.1, 2.4)
    items = [
        ("Expected-results ledger: every test and matrix cell has a recorded verdict — PASS or", 0),
        ("XFAIL with a finding number. Green = reproduce the ledger exactly. A new pass on a", 1),
        ("known failure is also flagged: behavior changed, someone must look.", 1),
        ("Then the fixes, once the gate is proven able to go red: each of the 14 findings becomes an", 0),
        ("XFAIL, then a fix whose only effect is flipping that entry to PASS. One finding per commit,", 1),
        ("cherry-pickable by a maintainer. C++ first; the Java and C referees only where they block the net.", 1),
        ("MT smoke (WriterMT, concurrent readers) + thread/address-sanitizer passes recorded the same way.", 0),
        ("One command — run_gate.sh: quick tier inside experiments, full tier for accepted ones.", 0),
    ]
    for i, (t, lvl) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        set_run(p.add_run(), ("• " if lvl == 0 else "   ") + t, Pt(13.5), INK)
    add_notes(s, "Order matters and is enforced by the prompt: negative controls (planted faults "
                 "that must turn the gate red) come before the first fix, because a fix accepted by "
                 "an unproven gate proves nothing. The golden set stays append-only — existing "
                 "manifest rows record what the library produced at a recorded commit and remain "
                 "the evidence behind each finding. "
                 "The XFAIL ledger keeps the gate deterministic even with pre-existing bugs "
                 "(user expects bugs at this stage). C library participates where capable "
                 "(uncompressed v6, v4 read) — scoped cells, documented holes. Canonical form "
                 "is endianness-normalized so a BE and LE file with equal content digest "
                 "equally.")


def s13_phase2(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 2 — the benchmark and analysis framework", TEAL, txt=INK)
    rows = [
        ["Benchmark", "Path measured", "Workloads"],
        ["bench_read_parse", "EvioReader — full event trees", "SRO large-event + synthetic small-event"],
        ["bench_read_compact", "EvioCompactReader — node scan", "buffer, uncompressed (library limit — a PHASE 3 target)"],
        ["bench_read_raw", "Reader — record-level buffers", "both, uncompressed + LZ4"],
        ["bench_write", "EventWriter — memory to file", "both, none/LZ4, thread sweep"],
        ["bench_copy", "read + write pipeline", "SRO corpus"],
    ]
    add_table(s, rows, 0.7, 1.4, 11.9, ORANGE, ORANGE_FILL, INK,
              col_widths=[0.22, 0.36, 0.42], size=Pt(12.5), row_h=Inches(0.34), left_cols=[1, 2])
    box, tf = txbox(s, 0.7, 3.85, 12.1, 2.7)
    items = [
        ("Every benchmark digests what it reads and the digest must match the manifest —", True),
        ("a run that did not consume the data cannot produce a number.", True),
        ("Workloads, benchmarks and harness frozen by checksum manifest; the harness refuses to run on a mismatch.", False),
        ("Hot/cold cache protocol (fadvise), startup measured separately, medians over repeats with recorded variance.", False),
        ("Hardware ceilings (dd O_DIRECT, page cache, memcpy) recorded first — every later claim is a fraction of a ceiling.", False),
        ("Numbers exist only as history.csv rows tagged with the library commit — quoting an unrecorded run is a protocol violation.", False),
    ]
    for i, (t, bold) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(9)
        set_run(p.add_run(), ("• " if not (i == 1) else "   ") + t, Pt(14.5), INK, bold=bold)
    add_notes(s, "The anti-cheating design assumes the optimizer WILL eventually exploit any "
                 "shortcut the benchmarks permit — digest-verified consumption, frozen "
                 "checksummed harness, and ledger-only numbers close the known holes. Two data "
                 "profiles because per-event and per-byte costs optimize differently: SRO = "
                 "~180 KB events; synthetic = 1-4 KB events, nested, with composite data.")


def s14_phase3(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 3 — run the performance autoresearch loop", TEAL, txt=INK)
    steps = [("hypothesize", "in the ledger"),
             ("change", "one thing"),
             ("measure", "frozen benches"),
             ("gate", "full net"),
             ("verdict", "+ commit")]
    x, w, gap = 0.7, 2.15, 0.35
    for i, (head, sub) in enumerate(steps):
        is_gate = (head == "gate")
        dia_box(s, x + i * (w + gap), 1.5, w, 0.95, head,
                TEAL_FILL if not is_gate else TEAL,
                TEAL, INK if not is_gate else RGBColor(0xFF, 0xFF, 0xFF),
                sub, main_size=Pt(13), line_w=Pt(2.2) if is_gate else Pt(1.25))
        if i < 4:
            dia_arrow(s, x + i * (w + gap) + w, 1.97, x + (i + 1) * (w + gap), 1.97, SLATE)
    # Return path: down from "verdict", left along a rail, up into "hypothesize".
    vx = x + 4 * (w + gap) + w / 2          # center of "verdict"
    hx = x + w / 2                          # center of "hypothesize"
    rail_y = 2.85
    for (x1, y1, x2, y2) in [(vx, 2.45, vx, rail_y), (vx, rail_y, hx, rail_y)]:
        seg = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        seg.line.color.rgb = SLATE; seg.line.width = Pt(1.4); kill_shadow(seg)
    up = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(hx), Inches(rail_y), Inches(hx), Inches(2.5))
    up.line.color.rgb = SLATE; up.line.width = Pt(1.4); kill_shadow(up)
    ln = up.line._get_or_add_ln()
    ln.append(ln.makeelement(qn('a:tailEnd'), {'type': 'triangle', 'w': 'sm', 'len': 'sm'}))
    box, tf = txbox(s, 0.7, 3.25, 6.3, 3.0)
    set_run(tf.paragraphs[0].add_run(), "Seed hypotheses — from the code survey, each re-checked against a profile first", Pt(13.5), INK, bold=True)
    for t in ["read path copies each event ≥4× — collapse the cascade",
              "shared_ptr tree per event — arenas, reserve, fewer allocations",
              "compact/lazy path widened (files, compressed sources)",
              "records are independent units — parallel decompression",
              "write path: double buffer copy, per-word header assembly",
              "mmap zero-copy read (the prior loop's biggest reader win)"]:
        p = tf.add_paragraph(); p.space_after = Pt(4)
        set_run(p.add_run(), "\u2022 " + t, Pt(12.5), INK)
    box, tf = txbox(s, 7.3, 3.25, 5.4, 3.0)
    set_run(tf.paragraphs[0].add_run(), "Rules of the loop", Pt(13.5), INK, bold=True)
    for t in ["public API frozen — fast paths only added, with tests",
              "gate failure = REJECTED, whatever the speedup",
              "an accepted diff must be maintainer-reviewable",
              "two failed experiments per subsystem — record the ceiling, move on",
              "single-thread ceilings first, then the multithread track",
              "end artifact: ordered upstreamable commits, win + risk each"]:
        p = tf.add_paragraph(); p.space_after = Pt(4)
        set_run(p.add_run(), "\u2022 " + t, Pt(12.5), INK)
    banner = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(6.15), Inches(12.0), Inches(0.75))
    banner.adjustments[0] = 0.18
    banner.fill.solid(); banner.fill.fore_color.rgb = TEAL_FILL
    banner.line.color.rgb = TEAL; banner.line.width = Pt(1.0); kill_shadow(banner)
    tf = banner.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    p = tf.paragraphs[0]
    set_run(p.add_run(), "Done when every subsystem has a recorded ceiling, the multithread track is "
            "recorded, and the remaining gap to the hardware ceilings is explained by the profile.",
            Pt(13.5), INK, bold=True)
    add_notes(s, "Seeds come from tonight's library survey (copy cascade: RecordInput copy, "
                 "zero-filled vector copy, rawBytes copy, per-level EventParser copies) and the "
                 "proven prior-loop moves. The gate box is highlighted because it is the point: "
                 "no speedup survives a gate failure.")


def s15_reality(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "How the phases actually ran — plan versus outcome", TEAL, txt=INK)
    rows = [
        ["", "planned", "what happened"],
        ["PHASE 0", "golden file set, feature tree,\nSRO converter",
         "delivered in one run: 96 leaves frozen, 44 golden cases, 110 GB corpus — and 14 findings, none fixed by phase rule"],
        ["PHASE 1", "test framework, then fix\nthe 14 findings",
         "gate built (284 ledger entries, 45 test cases, 0 coverage gaps); writing the tests found 12 more defects; 15 findings closed"],
        ["PHASE 1.5", "move the net into\nGitHub Actions",
         "skipped — the campaign below took its place; the net still runs only on this machine"],
        ["campaign", "not in the plan",
         "user directive: fix every remaining finding. 10 more fixed, 3 new ones found on the way, TSAN race baseline emptied"],
        ["PHASE 2", "benchmark and analysis\nframework",
         "ceilings, 8 frozen workloads, 5 benches, full baseline matrix — and the write baselines found a crash (F30)"],
        ["PHASE 3", "the autoresearch\noptimization loop",
         "closed: 5 experiments, 2 accepted, 3 rejected with recorded ceilings — compressed parse +51% hot, +81% cold"],
        ["PHASE 4", "not in the plan",
         "written after PHASE 3 hit the frozen-API wall: 5 more experiments, all accepted — cold reads 2.8x to 4.3 GB/s, zero API breaks"],
    ]
    add_table(s, rows, 0.6, 1.35, 12.15, TEAL, TEAL_FILL, INK,
              col_widths=[0.10, 0.25, 0.65], size=Pt(11.5), row_h=Inches(0.47), left_cols=[1, 2])
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.45),
                               Inches(12.15), Inches(0.62))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = LIVE_FILL
    strip.line.color.rgb = LIVE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(),
            "31 findings, 27 fixed, 0 open — and every phase found defects the phase before it could not reach",
            Pt(13.5), INK, bold=True)
    box, tf = txbox(s, 0.6, 6.25, 12.15, 0.6)
    set_run(tf.paragraphs[0].add_run(),
            "Every slide before this one is the plan as it was written. Every slide after it is what the runs "
            "recorded — the order of the phases held, the scope did not.", Pt(12.5), MUTED)
    add_notes(s, "This is the honest accounting slide. Two departures from the written plan, both on the "
                 "record: PHASE 1.5 (the CI phase) was skipped, and an unplanned fix campaign was inserted "
                 "after PHASE 1 on a direct instruction — fix every open finding the way a library "
                 "maintained for decades would want them fixed, behavior fixes yes, gratuitous API breaks no. "
                 "The campaign is recorded as decision D19; its ledger is reports/campaign23_fixes.md. "
                 "The workspace also moved (space-evio-lib is the frozen PHASE 0/1 record; space-evio-lib-23 "
                 "carries everything after), which is why the prompts now address the workspace as a "
                 "placeholder rather than a fixed name. PHASE 4 was written between runs, after PHASE 3's "
                 "report measured what the frozen API costs; its prompt sets four throughput targets as "
                 "fractions of same-day hardware ceilings and allows API change through a documented "
                 "rider — which, in the end, was never needed.")


def s16_tally(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "31 findings — 27 fixed, 2 resolved, 0 open", TEAL, txt=INK)
    for i, (big, label, col) in enumerate([
            ("31", "findings recorded", INK), ("27", "fixed, each with a test", GREEN),
            ("2", "resolved — no defect", TEAL), ("2", "won't fix — off-branch tools", MUTED),
            ("0", "open", GREEN)]):
        stat_callout(s, 0.6 + i * 2.45, 1.3, 2.3, big, label, col, MUTED,
                     big_size=Pt(36), label_size=Pt(11))
    box, tf = txbox(s, 0.6, 2.75, 6.0, 0.35)
    set_run(tf.paragraphs[0].add_run(), "How each one was found", Pt(14.5), INK, bold=True)
    found = [
        ("14", "reading the specs and building the golden set", "F1—F14, PHASE 0"),
        ("8", "writing the unit tests", "F15—F20, F23, F29"),
        ("6", "the sanitizers — ASAN, UBSAN, TSAN", "F21, F22, F24—F27"),
        ("1", "the 15.5 GB large-file probe", "F28"),
        ("1", "running the write baselines", "F30"),
        ("1", "the PHASE 4 pipeline crashing on a node copy", "F31"),
    ]
    yy = 3.15
    for count, how, ids in found:
        box, tf = txbox(s, 0.6, yy, 0.5, 0.3)
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.RIGHT
        set_run(p.add_run(), count, Pt(14), TEAL, bold=True)
        box, tf = txbox(s, 1.2, yy + 0.02, 5.5, 0.3)
        set_run(tf.paragraphs[0].add_run(), how, Pt(12), INK)
        box, tf = txbox(s, 1.2, yy + 0.25, 5.5, 0.26)
        set_run(tf.paragraphs[0].add_run(), ids, Pt(10), MUTED, font=CODE)
        yy += 0.52
    box, tf = txbox(s, 7.0, 2.75, 5.8, 0.35)
    set_run(tf.paragraphs[0].add_run(), "What kind of defect", Pt(14.5), INK, bold=True)
    kinds = [
        ("8", "process crashes — segfault, abort, null dereference", RED),
        ("6", "silent wrong data — corrupted values or lost events", RED),
        ("5", "undefined behavior caught by a sanitizer", ORANGE),
        ("2", "concurrency — a lock that never locked, a shutdown race", ORANGE),
        ("8", "metadata, error paths, packaging", MUTED),
    ]
    yy = 3.2
    for count, kind, col in kinds:
        box, tf = txbox(s, 7.0, yy, 0.5, 0.3)
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.RIGHT
        set_run(p.add_run(), count, Pt(15), col, bold=True)
        box, tf = txbox(s, 7.6, yy + 0.02, 5.2, 0.5)
        set_run(tf.paragraphs[0].add_run(), kind, Pt(12.5), INK)
        yy += 0.62
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.35),
                               Inches(12.15), Inches(0.6))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = LIGHT
    strip.line.color.rgb = MUTED; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(),
            "21 issue drafts written for the maintainers — one per serious finding, each citing its "
            "reproducer and its fix commit",
            Pt(12.5), INK)
    add_notes(s, "Resolved means investigated and found not to be a defect: F8's suspected buffer "
                 "retention was refuted (the real trap — a wrap constructor that silently takes "
                 "ownership — was documented instead), and F16's record word 9 disagreement turned "
                 "out to be a Format Guide text error, since every existing file and both writers follow "
                 "the other convention; the lint now pins it. The two won't-fix entries are cosmetic "
                 "blemishes in tools on a branch this program does not own. The kind categories overlap and "
                 "do not sum to 31 — a dangling reference is both a crash and undefined behavior, "
                 "and the rest of the findings are metadata, error paths and packaging. The ledger "
                 "entry is the authority: reports/FINDINGS.md.")


def s17_severe(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "The severe bugs — root cause and fix", TEAL, txt=INK)
    rows = [
        ["", "the defect", "root cause", "fix", "commit"],
        ["F11", "no evio6 file past 4 GiB reads to the end",
         "record positions accumulated in a uint32_t", "widen to size_t", "a28f60d0"],
        ["F28", "buffer scans wrap at the same 4 GiB line",
         "two more uint32_t position accumulators", "widen to size_t", "fbc20bdc"],
        ["F24", 'a "synced" reader never synchronized',
         "if (synced) { lock_guard lock(mtx); } — guard dies at the brace", "hold a recursive mutex, 20 sites", "1658b608"],
        ["F18", "double banks corrupt on every byte order",
         "getDoubleData walked the payload through a float*", "read through a double*", "9cdd5085"],
        ["F2", "float and double garbage from swapped files",
         "SWAP_32 on a float is a numeric conversion", "swap the bit pattern", "4427a8d7"],
        ["F29", "split files lose events on indexed read",
         "the closer shared a vector the writer refills", "deep copy at hand-off", "1bc8f8f2"],
        ["F30", "MT compression crashes after ~100 MB",
         "ring items released while a write still reads them", "release once, sequentially", "bbe1742d"],
        ["F10", "file splitting segfaults after writing",
         "two null dereferences on the no-ring path", "null guards", "6c6e2530"],
        ["F26", "dangling reference on the buffer-scan path",
         "extractEventNode returns a reference to a local", "return by value", "6b0237fc"],
        ["F5", "C library segfaults on swapped composites",
         "the in-place path advances a NULL destination", "advance only when copying", "0b62563c"],
        ["F21", "reading a gzip record overreads the heap",
         "an #ifdef leaves the codec case empty", "throw before parsing", "7bf3e5ac"],
        ["F31", "copying a RecordInput crashes the process",
         "the copy constructor never allocates header before header->copy()", "allocate first", "a09c2a77"],
    ]
    add_table(s, rows, 0.55, 1.3, 12.25, PURPLE, PURPLE_FILL, INK,
              col_widths=[0.055, 0.275, 0.36, 0.19, 0.12], size=Pt(10.5),
              row_h=Inches(0.315), left_cols=[1, 2, 3])
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.62),
                               Inches(12.25), Inches(0.62))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = PURPLE_FILL
    strip.line.color.rgb = PURPLE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "Every row: a failing test first, the expected ledger changes written down, then the smallest "
            "fix — and the gate had to show exactly those changes and no others",
            Pt(13), INK, bold=True)
    box, tf = txbox(s, 0.55, 6.45, 12.25, 0.5)
    set_run(tf.paragraphs[0].add_run(),
            "Each is one commit a maintainer can take on its own. Five owe their discovery to a sanitizer "
            "(F21, F24, F26) or to a scale the test suite never reached (F28 at 15.5 GB, F30 past 100 MB).",
            Pt(12), MUTED)
    add_notes(s, "Severity here means a crash, silent wrong data, or a hard capability wall. Four of these "
                 "were found by the sanitizers rather than by a failing assertion, and two (F29, F30) were "
                 "found by work that was not looking for bugs at all — a split-naming test batch and the "
                 "write benchmarks. The 4 GiB pair is worth pointing at: the same 32-bit accumulator "
                 "mistake in two independent scan paths, found months apart in the same week.")


def s18_detail_a(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "In detail — the lock that never locked, and the 4 GiB wall", TEAL, txt=INK)

    box, tf = txbox(s, 0.6, 1.25, 6.1, 0.35)
    set_run(tf.paragraphs[0].add_run(), "F24 — EvioReaderV4 / V6, 20 methods", Pt(14), INK, bold=True)
    code_block(s, 0.6, 1.62, 6.1, 1.35, [
        ("// before", MUTED),
        "if (synchronized) {",
        "    const std::lock_guard<std::mutex> lock(mtx);",
        "}   // <- guard destroyed here; method runs unlocked",
    ], LIGHT, INK, size=Pt(10.5), font=CODE)
    code_block(s, 0.6, 3.05, 6.1, 1.15, [
        ("// after", MUTED),
        "std::unique_lock<std::recursive_mutex> lock(mtx, std::defer_lock);",
        "if (synchronized) lock.lock();",
    ], TEAL_FILL, INK, size=Pt(10.5), font=CODE)
    box, tf = txbox(s, 0.6, 4.3, 6.1, 2.2)
    for i, (label, text) in enumerate([
            ("Why it stayed invisible", "the code looks like a lock and compiles; a real whole-method lock would have "
                                        "deadlocked parseNextEvent, so a working version was never tried."),
            ("What it cost", "a shared reader advertised as thread-safe delivered 21 and 18 events where 18 were "
                             "written."),
            ("How the fix was proven", "8 of 8 plain runs and 6 of 6 thread-sanitizer runs deliver 18 of 18 — the "
                                       "race baseline went from 7 signatures to none.")]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        set_run(p.add_run(), label + ": ", Pt(12), INK, bold=True)
        set_run(p.add_run(), text, Pt(12), INK)

    box, tf = txbox(s, 7.15, 1.25, 5.65, 0.35)
    set_run(tf.paragraphs[0].add_run(), "F11 — Reader::scanFile (and F28, twice more)", Pt(14), INK, bold=True)
    code_block(s, 7.15, 1.62, 5.65, 1.35, [
        ("// before", MUTED),
        "uint32_t recordPosition = fileHeader.getLength();",
        "// ... recordPosition += len;  per record",
        "//     wraps at the 4 GiB file offset",
    ], LIGHT, INK, size=Pt(10.5), font=CODE)
    code_block(s, 7.15, 3.05, 5.65, 1.15, [
        ("// after", MUTED),
        "size_t recordPosition = fileHeader.getLength();",
        "",
    ], TEAL_FILL, INK, size=Pt(10.5), font=CODE)
    box, tf = txbox(s, 7.15, 4.3, 5.65, 2.2)
    for i, (label, text) in enumerate([
            ("Why it stayed invisible", "test files are small. The force-scan path already used size_t, so only the "
                                        "indexed path — the default — hit the wall."),
            ("What it cost", "every file in the streaming corpus is 15.5 GB: none could be read past 4 GiB, and the "
                             "reader blamed a bad magic word."),
            ("How the fix was proven", "a generated 4.4 GB file reads to its last event; the eight corpus comparison "
                                       "cells flipped from expected-failure to pass, and nothing else moved.")]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        set_run(p.add_run(), label + ": ", Pt(12), INK, bold=True)
        set_run(p.add_run(), text, Pt(12), INK)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.15),
                               Inches(12.2), Inches(0.6))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = TEAL_FILL
    strip.line.color.rgb = TEAL; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "Both fixes are one line. One needed a test that runs two threads and counts events; the other "
            "needed a file larger than anyone writes for a test",
            Pt(13), INK, bold=True)
    add_notes(s, "Both fixes are one line. Neither is findable by reading the code with good intentions — the "
                 "first needs a test that runs two threads against one reader and counts events, the second "
                 "needs a file bigger than most people generate for a test. F28 is the same 32-bit mistake in "
                 "the buffer-scan positions, found later by memory-mapping a 15.5 GB file for the compact "
                 "reader. The lock fix uses a recursive mutex because Java's synchronized is reentrant and the "
                 "guarded methods call each other.")


def s19_detail_b(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "In detail — physics values and whole events read back wrong", TEAL, txt=INK)

    box, tf = txbox(s, 0.6, 1.25, 6.1, 0.35)
    set_run(tf.paragraphs[0].add_run(), "F18 + F2 — BaseStructure double and float getters", Pt(14), INK, bold=True)
    code_block(s, 0.6, 1.62, 6.1, 1.55, [
        ("// before — two independent defects", MUTED),
        "auto pFlt = reinterpret_cast<float *>(rawBytes.data());",
        "double dat = *(pFlt++);        // F18: reads 4 bytes",
        "if (needSwap) dat = SWAP_64(dat);  // F2: converts",
    ], LIGHT, INK, size=Pt(10.5), font=CODE)
    code_block(s, 0.6, 3.25, 6.1, 1.35, [
        ("// after", MUTED),
        "auto pBits = reinterpret_cast<uint64_t *>(rawBytes.data());",
        "uint64_t bits = *(pBits++);",
        "if (needSwap) bits = SWAP_64(bits);",
        "double dat; std::memcpy(&dat, &bits, sizeof(double));",
    ], TEAL_FILL, INK, size=Pt(10.5), font=CODE)
    box, tf = txbox(s, 0.6, 4.70, 6.1, 1.9)
    for i, (label, text) in enumerate([
            ("Why it stayed invisible", "no exception, no warning — the getter returns numbers. The swap macros cast "
                                        "their argument to an integer type, so a float goes in and a different float comes out."),
            ("What it cost", "every double read through the public getter was wrong, in every byte order; floats "
                             "were wrong from any file written on the other endianness."),
            ("How the fix was proven", "round-trip tests over stored bit patterns, NaN payloads included — the "
                                       "values now survive both byte orders exactly.")]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        set_run(p.add_run(), label + ": ", Pt(10.5), INK, bold=True)
        set_run(p.add_run(), text, Pt(10.5), INK)

    box, tf = txbox(s, 7.15, 1.25, 5.65, 0.35)
    set_run(tf.paragraphs[0].add_run(), "F29 — EventWriter file splitting", Pt(14), INK, bold=True)
    code_block(s, 7.15, 1.62, 5.65, 1.55, [
        ("// before — handed to the async closer thread", MUTED),
        "recLengths = recordLengths;   // shared pointer",
        "// splitFile() then clears and refills the vector",
        "// for the NEXT file, before the closer writes it",
    ], LIGHT, INK, size=Pt(10.5), font=CODE)
    code_block(s, 7.15, 3.25, 5.65, 1.35, [
        ("// after", MUTED),
        "recLengths = std::make_shared<std::vector<uint32_t>>(",
        "                 *recordLengths);   // deep copy",
        "",
    ], TEAL_FILL, INK, size=Pt(10.5), font=CODE)
    box, tf = txbox(s, 7.15, 4.70, 5.65, 1.9)
    for i, (label, text) in enumerate([
            ("Why it stayed invisible", "the events are all in the file. Only the trailer index is empty, and the "
                                        "Java reader always rescans — so the reference implementation reads the "
                                        "file correctly."),
            ("What it cost", "a real splitting run gave back 1 event of 216 through the C++ default read path."),
            ("How the fix was proven", "216 of 216 conserved at two split sizes; the pinned expected failure "
                                       "flipped and nothing else did.")]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        set_run(p.add_run(), label + ": ", Pt(10.5), INK, bold=True)
        set_run(p.add_run(), text, Pt(10.5), INK)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.42),
                               Inches(12.2), Inches(0.58))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = ORANGE_FILL
    strip.line.color.rgb = ORANGE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "Both files read back with no error at all — which is why the gate compares content digests "
            "across three libraries instead of asking whether the reader threw",
            Pt(13), INK, bold=True)
    add_notes(s, "These two are the reason the project insists on cross-library digests rather than "
                 "'does it read back'. Both files read back without an error — one gives wrong numbers, the "
                 "other gives one event instead of 216 — and both pass any check that only asks whether the "
                 "reader threw. F29 also shows why a tolerant reference implementation hides defects: Java "
                 "force-scans every file, so it never consults the index that was left empty.")


def s20_phase2(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 2 measured — the ceilings and where the library sits", TEAL, txt=INK)
    box, tf = txbox(s, 0.6, 1.22, 7.6, 0.32)
    set_run(tf.paragraphs[0].add_run(),
            "Every cell against the hardware ceiling it could reach at best:", Pt(13), INK)
    bars = [  # label, GB/s, ceiling GB/s, color, note
        ("write, uncompressed, 1 thread", 3.43, 3.7, GREEN, "0.93 of the buffered-write ceiling"),
        ("read, records only, hot cache", 7.28, 19.1, TEAL, "0.38 of page-cache bandwidth"),
        ("read, records only, cold", 1.54, 3.0, TEAL, "0.51 of cold-disk bandwidth"),
        ("read + full parse, hot cache", 1.19, 19.1, RED, "0.06 — the largest gap in the library"),
        ("write, LZ4, 1 / 4 threads", 0.61, 3.7, ORANGE, "1.96 GB/s at 4 threads — compression scales"),
    ]
    bx, bw, y0, row_h = 0.6, 5.2, 1.85, 0.92
    for i, (label, gbs, ceil, color, note) in enumerate(bars):
        yy = y0 + i * row_h
        box, tf = txbox(s, bx, yy - 0.3, 7.6, 0.28)
        set_run(tf.paragraphs[0].add_run(), label, Pt(12.5), INK)
        track = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(bx), Inches(yy), Inches(bw), Inches(0.26))
        track.fill.solid(); track.fill.fore_color.rgb = LIGHT
        track.line.fill.background(); kill_shadow(track)
        w = max(0.06, bw * gbs / ceil)
        bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(bx), Inches(yy), Inches(w), Inches(0.26))
        bar.fill.solid(); bar.fill.fore_color.rgb = color
        bar.line.fill.background(); kill_shadow(bar)
        box, tf = txbox(s, bx + bw + 0.12, yy - 0.03, 2.0, 0.28)
        set_run(tf.paragraphs[0].add_run(), f"{gbs:.2f} GB/s", Pt(11.5), INK, font=CODE)
        box, tf = txbox(s, bx, yy + 0.27, 7.6, 0.26)
        set_run(tf.paragraphs[0].add_run(), note, Pt(10.5), MUTED, italic=True)
    box, tf = txbox(s, 8.9, 1.2, 3.9, 0.35)
    set_run(tf.paragraphs[0].add_run(), "Ceilings, measured here", Pt(13.5), INK, bold=True)
    ceil_rows = [
        ["hot page cache", "19.1 GB/s"],
        ["cold buffered read", "3.0 GB/s"],
        ["buffered write + fdatasync", "3.7 GB/s"],
        ["memcpy", "12.7 GB/s"],
    ]
    add_table(s, [["probe", "PHASE 2"]] + ceil_rows, 8.9, 1.6, 3.9, SLATE, LIGHT, INK,
              col_widths=[0.62, 0.38], size=Pt(11), row_h=Inches(0.3))
    box, tf = txbox(s, 8.9, 3.5, 3.9, 0.35)
    set_run(tf.paragraphs[0].add_run(), "Where the parse time goes", Pt(13.5), INK, bold=True)
    box, tf = txbox(s, 8.9, 3.88, 3.9, 2.4)
    for i, line in enumerate([
            "allocator family        ~27%",
            "memcpy                   9.8%",
            "memset (zero-fill)       7.6%",
            "shared_ptr churn         ~3%",
            "per-bank header alloc    1.0%",
    ]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        set_run(p.add_run(), line, Pt(11), INK, font=CODE)
    p = tf.add_paragraph(); p.space_after = Pt(0)
    set_run(p.add_run(), "Small-object allocation and repeated byte movement — the parse path builds a "
                         "tree, and the tree costs more than the bytes.", Pt(11.5), MUTED)
    box, tf = txbox(s, 0.6, 6.45, 12.2, 0.5)
    set_run(tf.paragraphs[0].add_run(),
            "8 frozen workloads with content digests, 5 benchmark programs, a cell runner with a "
            "cache-residency protocol — and an experiment decides keep or kill in about 3 minutes.",
            Pt(12.5), INK, bold=True)
    add_notes(s, "The two numbers that set PHASE 3's agenda: uncompressed writing is already at 93% of what "
                 "the disk accepts, so there is nothing to win there, and full parsing runs at 6% of the "
                 "cache bandwidth the raw record path proves is available. The profile says the gap is not "
                 "byte handling. Ceilings are re-measured at every phase start because they drift as the "
                 "filesystem fills — the O_DIRECT read probe moved by a third between two measurements on "
                 "the same day, which is exactly why fractions are quoted against contemporaneous probes.")


def s21_phase3(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 3 — two experiments accepted, three rejected", TEAL, txt=INK)
    rows = [
        ["", "the change", "verdict", "measured"],
        ["v1", "parse path copies each payload once instead of three times",
         "ACCEPTED", "+13.8% / +11.8% full parse (band 6%)"],
        ["v2", "trim per-node constant cost — interned type names, fewer refcounts",
         "REJECTED", "flat; ceiling of constant-trimming recorded"],
        ["v3", "borrow event bytes from the record buffer instead of copying",
         "REJECTED", "+2—5%, below band; patch kept for upstream"],
        ["v4", "ask the kernel to read the next record ahead (fadvise)",
         "REJECTED", "cold reads HALVED — negative result recorded"],
        ["v5", "decompress record N+1 while record N is consumed",
         "ACCEPTED", "+81% cold / +39% hot LZ4 parse; +47% raw hot"],
    ]
    add_table(s, rows, 0.6, 1.3, 12.15, PURPLE, PURPLE_FILL, INK,
              col_widths=[0.05, 0.42, 0.13, 0.40], size=Pt(11.5),
              row_h=Inches(0.42), left_cols=[1, 3])
    box, tf = txbox(s, 0.6, 4.05, 6.0, 0.35)
    set_run(tf.paragraphs[0].add_run(), "What a rejection buys", Pt(14), INK, bold=True)
    box, tf = txbox(s, 0.6, 4.42, 6.0, 2.1)
    for i, line in enumerate([
            "v2: the remaining parse cost is structural — roughly four heap allocations per node — "
            "so shaving constants is finished.",
            "v3: event-level copy elimination is worth 3—5 points; the diff is kept because it also "
            "closes a TODO the library left itself.",
            "v4: the kernel's own readahead beats a forced hint on this storage stack — a negative "
            "result worth as much as an acceptance.",
    ]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        set_run(p.add_run(), "• " + line, Pt(12), INK)
    box, tf = txbox(s, 7.0, 4.05, 5.8, 0.35)
    set_run(tf.paragraphs[0].add_run(), "What the loop learned about measuring", Pt(14), INK, bold=True)
    box, tf = txbox(s, 7.0, 4.42, 5.8, 2.1)
    for i, line in enumerate([
            "v1's first confirmation ran the whole 70-cell matrix against baseline rows up to an "
            "hour older, and showed 14 beyond-band regressions — 13 in paths the change cannot "
            "execute — plus a +110% win that a control taken minutes apart contradicted.",
            "Cause: comparison against baseline rows measured hours earlier in the same session.",
            "Rule now: every verdict compares against a control run back to back with it, on the "
            "same cells, at the reverted commit. Historical numbers are for the story, never a verdict.",
    ]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        set_run(p.add_run(), "• " + line, Pt(12), INK, bold=(i == 2))
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.2),
                               Inches(12.15), Inches(0.6))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = LIVE_FILL
    strip.line.color.rgb = LIVE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "Both accepted changes keep the full gate green over 289 ledger entries and add no race "
            "signature to an empty thread-sanitizer baseline",
            Pt(13), INK, bold=True)
    add_notes(s, "Both accepted "
                 "experiments keep the full correctness gate green (289 ledger entries) and produce zero "
                 "thread-sanitizer race signatures against an empty baseline. v5's cost is recorded with "
                 "its win: one fast-consumer cell loses about 9%, inside its noise band, because the "
                 "pipeline handoff is not free when the consumer is faster than the decompressor. Whether "
                 "decode-ahead should be on by default is a question for the maintainers, not for the loop. "
                 "The v3 entry also carries a recorded protocol lapse — the hypothesis was written in the "
                 "session before implementation but appended to the ledger afterwards; it is in the ledger "
                 "as a process finding.")


def s22_phase3_result(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 3 delivered — and the wall that set up PHASE 4", TEAL, txt=INK)
    box, tf = txbox(s, 0.6, 1.22, 6.5, 0.32)
    set_run(tf.paragraphs[0].add_run(), "Start of the loop to its end, MB/s:", Pt(13), INK, bold=True)
    rows = [
        ["read path", "before", "after", "delta"],
        ["parse, SRO + LZ4, cold", "705", "1 275", "+81%"],
        ["parse, SRO, cold", "728", "1 386", "+90%"],
        ["parse, SRO + LZ4, hot", "970", "1 461", "+51%"],
        ["parse, SRO, hot", "1 187", "1 404", "+18%"],
        ["records only, SRO, hot", "7 277", "13 398", "+84%"],
        ["read + rewrite, SRO, hot", "483", "672", "+39%"],
    ]
    add_table(s, rows, 0.6, 1.6, 6.5, GREEN, GREEN_FILL, INK,
              col_widths=[0.44, 0.18, 0.18, 0.20], size=Pt(11.5), row_h=Inches(0.33))
    box, tf = txbox(s, 0.6, 4.15, 6.5, 0.9)
    set_run(tf.paragraphs[0].add_run(),
            "Cumulative across a 12-hour session and drift-annotated. The verdict numbers are the "
            "paired ones: v1 +13.8% parse, v5 +39% hot and +81% cold on compressed parse.",
            Pt(11.5), MUTED)

    box, tf = txbox(s, 0.6, 4.95, 6.5, 0.32)
    set_run(tf.paragraphs[0].add_run(), "What the parse path spends its time on now", Pt(13.5), INK, bold=True)
    box, tf = txbox(s, 0.6, 5.35, 6.5, 0.9)
    for i, line in enumerate([
            "LZ4 decompress   17%   \u2014 off the critical path",
            "allocator family ~16%",
            "memcpy            ~7%",
    ]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        set_run(p.add_run(), line, Pt(11), INK, font=CODE)

    box, tf = txbox(s, 7.4, 1.22, 5.4, 0.32)
    set_run(tf.paragraphs[0].add_run(), "The wall the frozen API holds up", Pt(13.5), INK, bold=True)
    box, tf = txbox(s, 7.4, 1.62, 5.4, 2.6)
    for i, line in enumerate([
            "Every event leaves the reader as an owned heap copy — the kernel-to-user read "
            "plus one allocation per event.",
            "Delivery is single-stream; records are independent units, but one thread walks them.",
            "The DOM re-walks raw bytes with its own copies; per-node tree construction is the "
            "measured parse ceiling (v2, v3).",
            "Cold uncompressed reading sits at ~52% of the disk — two experiments bounced off it.",
    ]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        set_run(p.add_run(), "• " + line, Pt(11.5), INK)
    box, tf = txbox(s, 7.4, 3.95, 5.4, 1.7)
    for i, line in enumerate([
            ("The benchmark that forced the question:", True),
            ("a custom 20-thread mmap loop on this machine reads the same file at 3—4 GB/s. "
             "The gap is the API's obligations. PHASE 4 was written to lift them "
             "as a proof of concept — prefer additions, document any change.", False),
    ]):
        text, bold = line
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        set_run(p.add_run(), text, Pt(11.5), INK, bold=bold)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.25),
                               Inches(12.2), Inches(0.6))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = ORANGE_FILL
    strip.line.color.rgb = ORANGE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "PHASE 4's contract: four throughput targets as fractions of same-day hardware ceilings, "
            "and the content digests stay untouchable",
            Pt(13), INK, bold=True)
    add_notes(s, "The waterfall is labelled cumulative on purpose: differencing the first baseline "
                 "against the final matrix mixes the two accepted changes with 12 hours of "
                 "machine-state drift, which is exactly the comparison the loop's own rules forbid "
                 "for a verdict. The paired per-experiment numbers are the science; the waterfall is "
                 "the story. The custom-loop comparison is the prior project in /work/space (the "
                 "44x result of slide 2, extended to mmap zero-copy at 3.0 GB/s cold and 4.2 hot) — "
                 "same machine, same file, no API to honor. That comparison became the question "
                 "'why is the library not there', and the answer — owned copies, single-stream "
                 "delivery, the DOM's re-walk — is this slide's right column and PHASE 4's work "
                 "list. The PHASE 4 prompt (evio-lib-phase4.md) allows API breaks through a "
                 "documented rider with a migration note, but every gain landed as an addition.")



def s23_phase4_plan(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 4 — four throughput targets, three tiers", TEAL, txt=INK)
    box, tf = txbox(s, 0.6, 1.25, 6.1, 0.32)
    set_run(tf.paragraphs[0].add_run(), "Targets, judged against same-day ceilings", Pt(13.5), INK, bold=True)
    rows = [
        ["", "cell (15.5 GB SRO file)", "bar"],
        ["T1", "cold sequential read, uncompressed", "85% of the cold-disk ceiling"],
        ["T2", "cold sequential read, LZ4", "80% of the same ceiling"],
        ["T3", "hot in-memory view streaming", "half the memcpy rate"],
        ["T4", "structured access, N workers", "2.5x the single-thread tip"],
    ]
    add_table(s, rows, 0.6, 1.62, 6.1, TEAL, TEAL_FILL, INK,
              col_widths=[0.08, 0.55, 0.37], size=Pt(11), row_h=Inches(0.36), left_cols=[1, 2])
    box, tf = txbox(s, 0.6, 3.75, 6.1, 2.3)
    for i, line in enumerate([
            "Additions first: new methods with tests in an append-only ledger.",
            "An API break needs a written rider — old contract, affected tests, migration note — before the change.",
            "Content digests, canon comparisons and writer output bytes cannot be amended, whatever the speedup.",
            "A target proven unreachable is an acceptable outcome if the wall is measured and named.",
    ]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        set_run(p.add_run(), "\u2022 " + line, Pt(11.5), INK)
    box, tf = txbox(s, 7.1, 1.25, 5.7, 0.32)
    set_run(tf.paragraphs[0].add_run(), "The design: separate what the library conflates", Pt(13.5), INK, bold=True)
    tiers = [
        ("envelope", "records, decompression, event boundaries —\nlends views into its own buffers", TEAL, TEAL_FILL),
        ("structural index", "tag / num / type / offsets over those views —\nno payload copies, no decode", PURPLE, PURPLE_FILL),
        ("object trees", "built on demand from the index —\nthe convenience layer", ORANGE, ORANGE_FILL),
    ]
    yy = 1.72
    for head, body, line, fill in tiers:
        dia_box(s, 7.1, yy, 5.7, 1.02, head, fill, line, INK, body,
                main_size=Pt(13), sub_size=Pt(10.5))
        if yy < 3.7:
            dia_arrow(s, 9.95, yy + 1.02, 9.95, yy + 1.22, SLATE)
        yy += 1.24
    box, tf = txbox(s, 7.1, 5.5, 5.7, 0.75)
    set_run(tf.paragraphs[0].add_run(),
            "Across all three: records are independent units — a worker pipeline prepares them "
            "ahead of the consumer.", Pt(11.5), MUTED)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.3),
                               Inches(12.2), Inches(0.6))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = TEAL_FILL
    strip.line.color.rgb = TEAL; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "The proof of concept ran as five experiments — every one screened against a "
            "same-session control and the full 294-entry gate",
            Pt(13), INK, bold=True)
    add_notes(s, "The prompt is /work/evio-lib-phase4.md; the architecture write-up with the "
                 "borrowed-view validity contract is reports/phase4_architecture.md in "
                 "space-evio-lib-23. The one-sentence contract: a view is valid until the next "
                 "call on the same reader that advances, re-reads or replaces a record. The "
                 "measurement rules are the user's eight-point directive (D26): same-session "
                 "paired controls, noise bands before verdicts, contamination checks on untouched "
                 "cells, pooled medians, startup never silently subtracted, contemporaneous "
                 "ceiling denominators, ten-minute iteration budget, premise-rejected patches "
                 "kept with revival conditions.")


def s24_phase4_run(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 4 experiments — what each change bought", TEAL, txt=INK)
    rows = [
        ["", "the change", "what the screen found"],
        ["p4v1", "map the file; read uncompressed records as views; batch page-in with one kernel call",
         "MADV_SEQUENTIAL halves cold faulting on this stack; the batched fault reads at the stream rate"],
        ["p4v2", "3 workers prepare records ahead through a swap ring; cold files read O_DIRECT, warm files from the mapping",
         "the page cache caps cold reads at ~40% of the device; O_DIRECT reads past it — cold 1.5 to 4.3 GB/s"],
        ["p4v2.1", "knob: keep cold reads on the cache-shared backend",
         "O_DIRECT skips the page cache, so 4 readers of one cold file drop to 2.4 GB/s against 5.3 shared (Q17)"],
        ["p4v3", "stop copying the parent's node list into every scanned child",
         "the copy was O(N\u00b2) and dead weight — one full-file structural pass fell from 161 s to 9.0 s"],
        ["p4v4", "one heap allocation per node instead of two", "+7% on the scan cells"],
        ["p4v5", "LZ4 acceleration knob, default bytes unchanged",
         "on SRO payloads a=4 buys +31% for +13% size; past that, uncompressed writing wins"],
    ]
    add_table(s, rows, 0.55, 1.3, 12.25, PURPLE, PURPLE_FILL, INK,
              col_widths=[0.065, 0.40, 0.535], size=Pt(10.5),
              row_h=Inches(0.52), left_cols=[1, 2])
    box, tf = txbox(s, 0.55, 5.35, 12.25, 0.55)
    set_run(tf.paragraphs[0].add_run(), "F31, found by crashing on it: ", Pt(12), RED, bold=True)
    set_run(tf.paragraphs[0].add_run(),
            "RecordInput's copy constructor dereferences a null header — any copy of one crashed the "
            "process. The pipeline's slot ring was the first caller ever to copy one. Fixed, regression "
            "test added, and the thread-sanitizer gate now races the pipeline on every run.",
            Pt(12), INK)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(6.3),
                               Inches(12.25), Inches(0.6))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = LIVE_FILL
    strip.line.color.rgb = LIVE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "Every gain is an addition — new methods, internal machinery, environment knobs. "
            "The API-change rider was never needed.",
            Pt(13), INK, bold=True)
    add_notes(s, "The ledger (notes/PHASE4_EXPERIMENTS.md) carries each hypothesis recorded before its "
                 "implementation, one openly retracted observation (a smoke test compared a cold run "
                 "against a warm one), and the p4v1 lesson that a screen's verdict cells must span "
                 "consumer speed classes — p4v1's cold-parse serialization was invisible to its own "
                 "screen and caught by p4v2's. The additions: getEventPtr/getNextEventPtr borrowed "
                 "views on Reader and RecordInput, readRecordMapped, the LZ4 acceleration setter, "
                 "and knobs EVIO_MMAP, EVIO_PIPELINE_WORKERS, EVIO_PIPELINE_DIRECT, "
                 "EVIO_DECODE_AHEAD, EVIO_LZ4_ACCELERATION. Full register: "
                 "reports/phase4_api_changes.md.")


def s25_phase4_results(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "PHASE 4 results — the 15.5 GB file at device speed", TEAL, txt=INK)
    add_picture_fit(s, "/work/space-evio-lib-23/plots/phase4_targets.png",
                    0.85, 1.25, 11.6, 5.05, MUTED, caption=False, missing=missing)
    strip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.45),
                               Inches(12.2), Inches(0.6))
    strip.adjustments[0] = 0.35
    strip.fill.solid(); strip.fill.fore_color.rgb = LIVE_FILL
    strip.line.color.rgb = LIVE; strip.line.width = Pt(1.0); kill_shadow(strip)
    tf = strip.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    set_run(pp.add_run(),
            "All four targets met; re-run on the idle machine with spreads of 0.2\u20142% — "
            "and the unchanged owned-copy API rides the same machinery to 2.8x",
            Pt(13), INK, bold=True)
    add_notes(s, "Each pair is the same binary measured back to back; the gray point runs with the "
                 "new machinery disabled (EVIO_MMAP=0, EVIO_PIPELINE_WORKERS=0), which is the "
                 "PHASE 3 stream path. The scan row's gray point is the PHASE 3 code from its own "
                 "paired screen, since the quadratic fix has no disable knob. The dashed ceilings "
                 "are the same night's probes: the kernel's own cold buffered read (3.07 GB/s) and "
                 "memcpy (12.4 GB/s). Cold reading lands ABOVE the kernel's single-stream probes "
                 "because three O_DIRECT workers overlap reads with consumption — the parallel "
                 "O_DIRECT probe on the same file measures 3.6\u20143.8 GB/s. View streaming at "
                 "12.9 GB/s exceeds the same-night memcpy probe: the consumer reads pages the "
                 "workers already faulted in. Numbers: perf/history.csv labels p4night-x / "
                 "p4night-ctl; figure source scripts/report_figures.py.")


def s26_guardrails(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Guardrails for the autonomous runs", TEAL, txt=INK)
    cards = [
        ("FIX / PARK / STOP", "anything unexpected becomes a written\nquestion with options + recommendation;\nfrozen subjects stay frozen until answered", TEAL, TEAL_FILL),
        ("Frozen rulers", "gates, references, workloads, benches:\nchanging one to make a result pass\nis a question, never a decision", PURPLE, PURPLE_FILL),
        ("Questions are deliverables", "a run that stops with a clear question\nbeats a run that guesses;\nanswers gate the next run", PURPLE, PURPLE_FILL),
        ("Everything on the record", "append-only ledgers, one commit per\nhypothesis, numbers only from history.csv,\nrejected ideas documented with why", TEAL, TEAL_FILL),
    ]
    xs = [(0.7, 1.6), (6.9, 1.6), (0.7, 3.85), (6.9, 3.85)]
    for (x, y), (head, body, line, fill) in zip(xs, cards):
        dia_box(s, x, y, 5.75, 1.95, head, fill, line, INK, body,
                main_size=Pt(15), sub_size=Pt(12.5))
    box, tf = txbox(s, 0.7, 6.1, 12.0, 0.8)
    set_run(tf.paragraphs[0].add_run(),
            "This protocol produced the 44× result — and its most valuable failure: an experiment "
            "rejected on a wrong premise came back as the biggest win.", Pt(13.5), INK)
    add_notes(s, "The v3 mmap story: rejected because 'I/O cost' was actually process startup; "
                 "the methodology fix (component relabeling) and the later v8 resurrection at "
                 "+75% are both in the prior ledger. That is the behavior the protocol is "
                 "designed to force: record, revert, re-justify.")


def s27_status(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Status — six phases run, 27 fixes and 7 speedups for review", TEAL, txt=INK)
    box, tf = txbox(s, 0.7, 1.35, 6.0, 0.4)
    set_run(tf.paragraphs[0].add_run(), "Done", Pt(15), LIVE, bold=True)
    done = [
        "PHASE 0, 1, the fix campaign, PHASE 2, 3 and 4 — all complete",
        "31 findings; 27 fixed, 0 open — each with a test and its own commit",
        "gate: 294 ledger entries; sanitizer baseline empty and racing the new pipeline",
        "instrument frozen: ceilings, 8 workloads, 7 benchmark programs",
        "PHASE 3: compressed parse +51% hot, +81% cold under the frozen API",
        "PHASE 4: cold reads 2.8x to 4.3 GB/s, views at the memcpy rate, "
        "scan+select 19x — zero breaking API changes",
        "results re-confirmed on the idle machine, spreads 0.2—2%",
    ]
    box, tf = txbox(s, 0.7, 1.95, 6.0, 4.3)
    for i, t in enumerate(done):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(12)
        set_run(p.add_run(), "• " + t, Pt(13), INK)
    box, tf = txbox(s, 7.1, 1.35, 5.6, 0.4)
    set_run(tf.paragraphs[0].add_run(), "Next — the maintainers' decisions", Pt(15), PLAN, bold=True)
    nxt = [
        "Q17: cold-read default — device speed for one reader, or page-cache "
        "sharing for many (the knob exists either way)",
        "Q18: PR packaging — fixes and pure wins default-on; the pipeline "
        "machinery default-off behind its knobs, evidence attached",
        "answer Q11—Q16; file the issue drafts",
        "review the two-track commit list in phase4_report.md",
        "PHASE 1.5 — the net in CI — still unbuilt",
    ]
    box, tf = txbox(s, 7.1, 1.95, 5.6, 4.3)
    for i, t in enumerate(nxt):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(12)
        set_run(p.add_run(), "• " + t, Pt(13), INK)
    box, tf = txbox(s, 0.7, 6.05, 12.0, 0.35)
    set_run(tf.paragraphs[0].add_run(), "Where every number lives:  ", Pt(12), INK, bold=True)
    set_run(tf.paragraphs[0].add_run(),
            "space/ — the prior custom loop   space-evio-lib/ — PHASE 0—1, frozen   "
            "space-evio-lib-23/ — campaign, PHASE 2—4", Pt(12), MUTED, font=CODE)
    box, tf = txbox(s, 0.7, 6.55, 12.0, 0.6)
    set_run(tf.paragraphs[0].add_run(),
            "The runs are autonomous; between them a human reviews the reports and "
            "answers the questions each run wrote.", Pt(14.5), INK, bold=True)
    add_notes(s, "All prompt files at the repo root. Each phase ends with a report and parked "
                 "questions; answering them is the human checkpoint between autonomous runs. The "
                 "seven accepted speedups: PHASE 3's v1 and v5, PHASE 4's p4v1 through p4v5. The "
                 "27 fixes sit on evio branch ai/phase1-tests (F1 era) and ai/phase4-maxcap (F31); "
                 "the two-track upstreaming table with commit hashes is in "
                 "space-evio-lib-23/reports/phase4_report.md. Q17 in one sentence: O_DIRECT gives a "
                 "single cold reader 4.3 GB/s but skips the page cache, so four parses of the same "
                 "cold file aggregate 2.4 GB/s against 5.3 on the cache-shared backend — which "
                 "default ships is a workload judgment the maintainers own.")


def s28_backup(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Backup — measured numbers", TEAL, txt=INK, size=Pt(24))
    rows = [
        ["Prior loop (15.5 GB file, filtered chain)", "Wall", "MB/s"],
        ["baseline — eager parse, serial writer, 1 thread", "163 s", "95"],
        ["lazy parse", "45 s", "343"],
        ["writer compression (zstd-1)", "37 s", "417"],
        ["pipeline overlap (4 threads)", "27 s", "580"],
        ["parallel writer", "9.4 s", "1,658"],
        ["parallel parse", "8.9 s", "1,752"],
        ["parallel deferred decode", "6.4 s", "2,412"],
        ["mmap zero-copy (20 threads, hot / cold)", "3.7 / 5.2 s", "4,206 / 2,983"],
    ]
    add_table(s, rows, 0.7, 1.35, 7.6, PURPLE, PURPLE_FILL, INK,
              col_widths=[0.62, 0.19, 0.19], size=Pt(12), row_h=Inches(0.32))
    rows2 = [
        ["Hardware ceilings (/data, NVMe, PHASE 2—4)", "GB/s"],
        ["O_DIRECT sequential read (4 MiB blocks)", "3.0—4.5"],
        ["O_DIRECT sequential write (4 MiB)", "3.5—3.7"],
        ["buffered write through fdatasync (4 MiB)", "3.1—3.7"],
        ["cold buffered read (kernel readahead path)", "1.5—3.1"],
        ["hot page-cache read (4 MiB blocks)", "16.2—19.1"],
        ["memcpy (1 GiB x 8)", "11.2—12.7"],
    ]
    add_table(s, rows2, 8.6, 1.35, 4.1, ORANGE, ORANGE_FILL, INK,
              col_widths=[0.75, 0.25], size=Pt(12), row_h=Inches(0.32))
    box, tf = txbox(s, 8.6, 4.05, 4.1, 3.0)
    facts = [
        ("SRO data:", True),
        ("4 files × 15.5 GB, little-endian", False),
        ("~2 MB blocks, 10–11 events each", False),
        ("events 163–196 KB (measured)", False),
        ("file 00000: 7,892 complete blocks", False),
        ("", False),
        ("evio C++ 6.2.0: 99 source files;", False),
        ("read path copies an event ≥4×", False),
        ("(survey, to confirm by profile)", False),
    ]
    for i, (t, bold) in enumerate(facts):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        set_run(p.add_run(), t, Pt(12), INK, bold=bold)
    add_notes(s, "Sources: space/reports/phase2_reports/phase2_report.md (waterfall, ceilings), "
                 "space-evio-lib/notes/sro-format-and-converter.md (probes), "
                 "space-evio-lib/notes/library-survey.md (library facts), "
                 "space-evio-lib-23/perf/ceilings.md (PHASE 2—4 probes). The ceiling ranges span "
                 "measurement epochs on a shared machine: the low ends of the cold-read and "
                 "hot-cache rows are an evening of outside host load, documented as drift in the "
                 "ledger — every verdict pairs both sides in the same session, so drift moves "
                 "numbers, never conclusions. The read-path copy count in the survey note was "
                 "confirmed by profile in PHASE 2 and removed by PHASE 3 v1 and the PHASE 4 views.")


SLIDES = [s01_title, s02_jana, s03_problem, s04_data, s05_today, s06_plan, s07_phase0, s08_tree_method,
          s09_tree_use, s10_findings, s11_replan, s12_phase1, s13_phase2, s14_phase3,
          s15_reality, s16_tally, s17_severe, s18_detail_a, s19_detail_b, s20_phase2, s21_phase3,
          s22_phase3_result, s23_phase4_plan, s24_phase4_run, s25_phase4_results,
          s26_guardrails, s27_status, s28_backup]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    prs = new_deck()
    for build in SLIDES:
        build(prs)
    prs.save(OUT)
    print(f"wrote {OUT} ({len(SLIDES)} slides)")
    if missing:
        print("missing plots:", *missing, sep="\n  ")
    if not args.no_pdf:
        convert_to_pdf(OUT, OUT[:-5] + ".pdf")


if __name__ == "__main__":
    main()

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
            "4 stripes × uncompressed + LZ4\n103 GB, manifested, validated", main_size=Pt(12.5))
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
        ("cold-disk read ceiling", 3.0, SLATE, "kernel buffered-read path (dd)"),
        ("page-cache read ceiling", 15.5, SLATE, "hot (dd, no O_DIRECT)"),
    ]
    bx, bw, y0, row_h = 0.7, 6.0, 1.85, 1.05
    peak = 15.5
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
        ("can meet — the small-event cost, and the evio6 record path, are", 0),
        ("measured in PHASE 2. Measurement: bench_scan.cpp +", 0),
        ("MEASUREMENTS.md in the deck directory.", 0),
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
    add_notes(s, "The 1.6 GB/s point is a real measurement from tonight (bench_scan, evio "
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
                                      ("107", "cross-check cells OK,\nzero disagreements")]):
        stat_callout(s, 0.7 + i * 2.15, 1.4, 2.05, big, label, GREEN, MUTED,
                     big_size=Pt(36), label_size=Pt(11))
    box, tf = txbox(s, 7.35, 1.45, 5.4, 2.2)
    items = [
        ("3 canon tools (C++, Java, C) byte-identical on the trap set", 0),
        ("12 cross-check failures — each mapped to a finding or a documented hole", 0),
        ("converter + 103 GB pure-evio6 corpus, validated per stripe", 0),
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
    add_title(s, "14 findings — bugs found before changing a line", TEAL, txt=INK)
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
            ("4", "low", MUTED), ("0", "library fixes", GREEN)]):
        stat_callout(s, 0.7 + i * 2.0, 5.0, 1.9, big, label, col, MUTED,
                     big_size=Pt(34), label_size=Pt(11.5))
    box, tf = txbox(s, 8.9, 5.05, 3.9, 1.5)
    for i, line in enumerate([
            "PHASE 0 rule: report, never fix.",
            "So PHASE 1 changed: each finding",
            "becomes a failing test first, then a",
            "fix that flips that test and nothing",
            "else in the ledger."]):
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
        ("PHASE 0", "Golden file set", "96 leaves, 44 cases\n107 cross-check cells\n14 findings",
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


def s15_guardrails(prs):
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


def s16_status(prs):
    s = new_slide(prs)
    add_slide_number(prs, s, MUTED)
    add_title(s, "Status — PHASE 0 done, PHASE 1 replanned and next", TEAL, txt=INK)
    box, tf = txbox(s, 0.7, 1.8, 6.0, 0.4)
    set_run(tf.paragraphs[0].add_run(), "Done (this week)", Pt(15), LIVE, bold=True)
    done = [
        "phase prompts written + AI red-team reviewed (6 files)",
        "PHASE 0 complete — every done criterion met, one autonomous run",
        "feature tree frozen; 3 canon tools agree byte-for-byte",
        "44 golden cases; capability matrix filled, 0 disagreements",
        "converter finished; 103 GB pure-evio6 corpus validated",
        "14 library findings recorded with reproducers",
        "plan revised: PHASE 1 fixes them, PHASE 1.5 puts the net in CI",
    ]
    box, tf = txbox(s, 0.7, 2.35, 6.0, 3.6)
    for i, t in enumerate(done):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        set_run(p.add_run(), "• " + t, Pt(13), INK)
    box, tf = txbox(s, 7.1, 1.8, 5.6, 0.4)
    set_run(tf.paragraphs[0].add_run(), "Next", Pt(15), PLAN, bold=True)
    nxt = [
        "review the 14 findings with the maintainers",
        "run PHASE 1 — test framework + fixes (F11, F2, F10 first)",
        "agree which fixes the maintainers want upstream",
        "run PHASE 1.5 — the net in GitHub Actions",
        "run PHASE 2 — benchmarks, baselines, freeze",
        "run PHASE 3 — the autoresearch loop",
    ]
    box, tf = txbox(s, 7.1, 2.35, 5.6, 3.6)
    for i, t in enumerate(nxt):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        set_run(p.add_run(), f"{i}.  " + t if False else "• " + t, Pt(13), INK)
    box, tf = txbox(s, 0.7, 5.4, 12.0, 0.6)
    set_run(tf.paragraphs[0].add_run(),
            "The runs are autonomous; between them a human reviews the reports and "
            "answers the questions each run wrote.", Pt(14.5), INK, bold=True)
    add_notes(s, "All prompt files at the repo root; survey artifacts in "
                 "space-evio-lib/notes/. Each phase ends with a report and (usually) parked "
                 "questions; answering them is the human checkpoint between autonomous runs. The "
                 "prompts were revised after PHASE 0: questions are now written for anything the "
                 "user should decide, with blocking ones marked, because PHASE 0 ended with "
                 "open questions its protocol gave it no place to write.")


def s17_backup(prs):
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
        ["Hardware ceilings (/data, NVMe, dd)", "GB/s"],
        ["O_DIRECT sequential read (4 MiB blocks)", "4.4"],
        ["O_DIRECT sequential write (4 MiB)", "3.7"],
        ["cold buffered read (kernel readahead path)", "3.0"],
        ["hot page-cache read (dd, no O_DIRECT)", "15.5"],
    ]
    add_table(s, rows2, 8.6, 1.35, 4.1, ORANGE, ORANGE_FILL, INK,
              col_widths=[0.75, 0.25], size=Pt(12), row_h=Inches(0.32))
    box, tf = txbox(s, 8.6, 3.6, 4.1, 3.0)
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
                 "space-evio-lib/notes/library-survey.md (library facts).")


SLIDES = [s01_title, s02_jana, s03_problem, s04_data, s05_today, s06_plan, s07_phase0, s08_tree_method, s09_tree_use, s10_findings, s11_replan, s12_phase1, s13_phase2, s14_phase3, s15_guardrails, s16_status, s17_backup]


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

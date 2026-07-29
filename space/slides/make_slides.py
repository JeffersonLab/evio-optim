"""Generate the evio-optim progress deck: slides/evio_optim_progress.pptx.

The deck is regenerated from scratch on every run - update the DATA section
(tables, milestones, diagrams) as the project progresses and rerun:

    cd /work/space && uv run python slides/make_slides.py

Slide types: title/text, tables, embedded plots (plots/perf/*.png), and chain
schema diagrams (serial vs parallel stages; stacked boxes = runs on N threads).
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

# ----------------------------------------------------------------- palette --
INK = RGBColor(0x22, 0x26, 0x33)       # main text
MUTED = RGBColor(0x60, 0x66, 0x76)
TEAL = RGBColor(0x18, 0xB8, 0xA6)      # data / blocks (user's sketch palette)
TEAL_FILL = RGBColor(0xD9, 0xF6, 0xF2)
PURPLE = RGBColor(0x7C, 0x4D, 0xD8)    # components
PURPLE_FILL = RGBColor(0xEF, 0xE8, 0xFB)
BLUE = RGBColor(0x2E, 0x6B, 0xE6)      # labels / arrows
ORANGE = RGBColor(0xEE, 0x85, 0x4A)    # serial-bottleneck highlight
ORANGE_FILL = RGBColor(0xFD, 0xEC, 0xDF)
GREEN = RGBColor(0x2F, 0x9E, 0x62)     # parallel stages
GREEN_FILL = RGBColor(0xDF, 0xF3, 0xE8)
RED = RGBColor(0xD6, 0x45, 0x45)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK = prs.slide_layouts[6]


# ----------------------------------------------------------------- helpers --
def add_slide():
    return prs.slides.add_slide(BLANK)


def textbox(slide, x, y, w, h, lines, size=16, color=INK, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Calibri"):
    """lines: str, or list of (text, overrides-dict) / str."""
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    if isinstance(lines, str):
        lines = [lines]
    for i, line in enumerate(lines):
        text, opts = (line, {}) if isinstance(line, str) else line
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = opts.get("align", align)
        p.space_after = Pt(opts.get("space_after", 4))
        run = p.add_run()
        run.text = text
        f = run.font
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.color.rgb = opts.get("color", color)
        f.name = font
    return box


def slide_title(slide, title, subtitle=None):
    textbox(slide, Inches(0.55), Inches(0.28), Inches(12.2), Inches(0.8),
            title, size=30, bold=True)
    if subtitle:
        textbox(slide, Inches(0.55), Inches(0.95), Inches(12.2), Inches(0.5),
                subtitle, size=15, color=MUTED)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(0.9),
                                 Inches(2.2), Pt(3))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()


def rounded_box(slide, x, y, w, h, fill, line, text=None, size=13,
                text_color=INK, bold=True, shadow=False):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    shp.adjustments[0] = 0.12
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line
    shp.line.width = Pt(2)
    shp.shadow.inherit = False
    if text is not None:
        tf = shp.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Pt(4)
        tf.margin_top = tf.margin_bottom = Pt(2)
        for i, line_text in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            run = p.add_run()
            run.text = line_text
            run.font.size = Pt(size if i == 0 else size - 2)
            run.font.bold = bold if i == 0 else False
            run.font.color.rgb = text_color if i == 0 else MUTED
    return shp


def parallel_box(slide, x, y, w, h, text, badge="x N threads", size=13):
    """Stacked offset rectangles = a stage that runs on many threads."""
    off = Inches(0.09)
    for k in (2, 1):
        ghost = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                       x + off * k, y - off * k, w, h)
        ghost.adjustments[0] = 0.12
        ghost.fill.solid()
        ghost.fill.fore_color.rgb = RGBColor(0xCB, 0xE9, 0xD8)
        ghost.line.color.rgb = GREEN
        ghost.line.width = Pt(1.25)
        ghost.shadow.inherit = False
    box = rounded_box(slide, x, y, w, h, GREEN_FILL, GREEN, text, size=size)
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                 x + w - Inches(1.15), y + h - Inches(0.34),
                                 Inches(1.25), Inches(0.32))
    tag.adjustments[0] = 0.5
    tag.fill.solid()
    tag.fill.fore_color.rgb = GREEN
    tag.line.fill.background()
    tag.shadow.inherit = False
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Pt(2)
    tf.margin_top = tf.margin_bottom = Pt(0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = badge
    run.font.size = Pt(10)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    return box


def arrow(slide, x1, y1, x2, y2, color=BLUE, width=2.5, dash=None):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    ln = conn.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    if dash:
        d = ln.makeelement(qn("a:prstDash"), {"val": dash})
        ln.insert(0, d)
    return conn


def add_table(slide, x, y, w, rows, col_widths=None, size=13, header_fill=PURPLE,
              row_h=Inches(0.36)):
    n_rows, n_cols = len(rows), len(rows[0])
    shape = slide.shapes.add_table(n_rows, n_cols, x, y, w, row_h * n_rows)
    table = shape.table
    if col_widths:
        for c, cw in enumerate(col_widths):
            table.columns[c].width = cw
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Pt(6)
            cell.margin_right = Pt(6)
            cell.margin_top = cell.margin_bottom = Pt(1)
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = header_fill
            elif r % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0xF3, 0xF1, 0xF9)
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(val)
            f = run.font
            f.size = Pt(size)
            f.bold = (r == 0)
            f.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if r == 0 else INK
    return table


def stage_label(slide, x, y, w, text, color=MUTED):
    textbox(slide, x, y, w, Inches(0.35), text, size=11, color=color,
            align=PP_ALIGN.CENTER)


# ======================================================================= DATA
WATERFALL = [
    ["step", "one change", "full-file wall", "MB/s", "verdict"],
    ["baseline", "eager parse, serial writer, 1 thread", "163 s", "95", "phase start"],
    ["v1 lazy-parse", "decode only ECAL up front, defer rest per selected frame", "45 s", "343", "ACCEPTED (3.6x)"],
    ["v2 compression", "zstd-1 instead of ROOT default", "37 s", "417", "ACCEPTED"],
    ["v3 mmap reader", "premise false: 'I/O cost' was process startup", "-", "-", "REJECTED"],
    ["v4 threads", "nthreads=4, no code change (pipeline overlap)", "27 s", "580", "ACCEPTED"],
    ["v5 parallel writer", "RNTupleParallelWriter, per-thread fill contexts", "9.4 s", "1658", "ACCEPTED (2.9x)"],
    ["v6 parallel parse", "lazy parse moved to Preprocess (parallel arrow)", "8.9 s", "1752", "ACCEPTED"],
    ["v7 parallel decode", "deferred decode in the consuming processor", "6.4 s", "2412", "ACCEPTED"],
    ["v8 mmap revisited", "zero-copy mapped input, 20 threads", "3.7 / 5.2 s", "4206 hot / 2983 cold", "ACCEPTED"],
]

PER_FRAME = [
    ["component (per scanned frame)", "before (1 thread)", "after (v8, CPU)", "after (wall, 20T)"],
    ["file read", "0.009 ms (fread copy)", "0.001 ms (mmap walk)", "~0"],
    ["parse + finder feed", "1.73 ms (decodes everything)", "0.053 ms (ECAL only, parallel)", "hidden"],
    ["finder + unfold (serial)", "(inside parse)", "0.030 ms", "0.030 ms"],
    ["decode + RNTuple write", "0.36 ms (8.3 ms x 4.3% written)", "0.55 ms (12.4 ms x 4.3%, parallel)", "hidden"],
    ["TOTAL", "2.1 ms", "0.64 ms CPU", "0.043 ms hot / 0.060 cold"],
]


# ================================================================== SLIDE 1
s = add_slide()
textbox(s, Inches(0.9), Inches(2.0), Inches(11.5), Inches(1.2),
        "evio-optim - Phase II", size=44, bold=True)
textbox(s, Inches(0.9), Inches(3.1), Inches(11.5), Inches(1.0),
        "Optimizing the filtered SRO readout chain to disk speed",
        size=24, color=PURPLE, bold=True)
textbox(s, Inches(0.9), Inches(4.3), Inches(11.5), Inches(2.2), [
    "Chain: evio6 file reader  >  frame-set parser  >  coincidence finder (keeps ~4.3%)  >  RNTuple writer",
    "Method: autoresearch loop - one hypothesis, one subsystem, one change; every step gated on bit-identical output",
    ("Result: 95 MB/s  >  3.0 GB/s cold cache / 4.2 GB/s hot  (31x / 44x)  on the full 15.5 GB file",
     {"bold": True, "size": 18}),
], size=16, color=MUTED)

# ================================================================== SLIDE 2
s = add_slide()
slide_title(s, "The task and the finish line",
            "fixed workload - sro_000791.evio.00000 (15.5 GB, 86 792 frames, 7 892 blocks)")
textbox(s, Inches(0.55), Inches(1.55), Inches(6.4), Inches(5.3), [
    ("Rules of the loop", {"bold": True, "size": 18, "color": PURPLE}),
    "One hypothesis at a time, expected gain written down before running.",
    "Change one thing; measure 500-block quick runs hot-cache, confirm on the full file.",
    "Correctness gate on every experiment: same selected frame set, same per-frame hit counts, order-insensitive hash over all hit values. Fail = revert, no exceptions.",
    "Finder physics locked (32 ns bin, >=6 clean ECAL hits, hot-channel list). Bypass write-all mode excluded.",
    ("Done criterion", {"bold": True, "size": 18, "color": PURPLE, "space_after": 2}),
    "Chain throughput reaches a good fraction of the machine's I/O throughput.",
], size=14)
textbox(s, Inches(7.3), Inches(1.55), Inches(5.5), Inches(1.0),
        [("Measured I/O ceilings (dd, 8 GB)", {"bold": True, "size": 18, "color": PURPLE})])
add_table(s, Inches(7.3), Inches(2.15), Inches(5.4), [
    ["path", "speed"],
    ["O_DIRECT sequential read", "4.4 GB/s"],
    ["O_DIRECT sequential write", "3.7 GB/s"],
    ["cold buffered read (kernel readahead)", "3.0 GB/s"],
    ["hot page-cache read", "15.5 GB/s"],
], col_widths=[Inches(3.6), Inches(1.8)], size=13)
textbox(s, Inches(7.3), Inches(4.3), Inches(5.4), Inches(2.2), [
    "Samsung 990 EVO 2 TB (PCIe 4.0 x4).",
    "Parallel streams add nothing - 4.3-4.4 GB/s is the device's real ceiling.",
    "So 'done' means: process a file about as fast as the disk can deliver it.",
], size=13, color=MUTED)

# ================================================================== SLIDE 3
s = add_slide()
slide_title(s, "Starting schema (Phase I) - everything on one thread",
            "the naive-on-purpose baseline: 95.4 MB/s, 163 s per file")
y0 = Inches(2.6)
bh = Inches(1.5)
rounded_box(s, Inches(0.55), y0, Inches(2.1), bh, TEAL_FILL, TEAL,
            "evio file\nblocks of 11 frames\n~2 MB each")
rounded_box(s, Inches(3.35), y0, Inches(2.2), bh, ORANGE_FILL, ORANGE,
            "Reader + Parser\nfread copy,\ndecodes EVERY hit\nof EVERY frame")
rounded_box(s, Inches(6.25), y0, Inches(2.2), bh, ORANGE_FILL, ORANGE,
            "Unfolder + finder\nkeeps 4.3% of frames,\nemits JANA events")
rounded_box(s, Inches(9.15), y0, Inches(2.2), bh, ORANGE_FILL, ORANGE,
            "RNTupleWriter\none Fill() per hit,\nsingle thread")
rounded_box(s, Inches(12.0), y0 + Inches(0.15), Inches(1.05), Inches(1.2),
            TEAL_FILL, BLUE, "ROOT\nfile")
mid = y0 + bh / 2
arrow(s, Inches(2.65), mid, Inches(3.35), mid)
arrow(s, Inches(5.55), mid, Inches(6.25), mid)
arrow(s, Inches(8.45), mid, Inches(9.15), mid)
arrow(s, Inches(11.35), mid, Inches(12.0), mid)
stage_label(s, Inches(3.35), y0 + bh + Inches(0.1), Inches(2.2), "serial", ORANGE)
stage_label(s, Inches(6.25), y0 + bh + Inches(0.1), Inches(2.2), "serial", ORANGE)
stage_label(s, Inches(9.15), y0 + bh + Inches(0.1), Inches(2.2), "serial", ORANGE)
textbox(s, Inches(0.55), Inches(5.0), Inches(12.2), Inches(1.8), [
    ("Where the time went (per scanned frame, 2.1 ms total):", {"bold": True, "size": 15}),
    "parse 1.73 ms (82%) - unpacks 27.7k DCRB + 9k FADC hits per frame, then the finder throws 95.7% of frames away",
    "writer 0.36 ms (17%)  -  file read 0.01 ms (<1%)",
], size=14, color=MUTED)

# ================================================================== SLIDE 4
s = add_slide()
slide_title(s, "The experiment ledger - one row, one hypothesis",
            "every row gated on identical output; rejected rows are documented, not deleted")
add_table(s, Inches(0.55), Inches(1.5), Inches(12.3), WATERFALL,
          col_widths=[Inches(1.7), Inches(5.4), Inches(1.5), Inches(2.0), Inches(1.7)],
          size=12, row_h=Inches(0.52))
textbox(s, Inches(0.55), Inches(6.9), Inches(12.2), Inches(0.5),
        "v3's mmap code was rejected on a falsified premise (startup masquerading as I/O) - and returned as v8, "
        "the biggest reader win, once v5-v7 made the source the true wall.", size=13, color=MUTED)

# ================================================================== SLIDE 5
s = add_slide()
slide_title(s, "Throughput progression", "full 15.5 GB file after each accepted experiment")
s.shapes.add_picture("/work/space/plots/perf/phase2_progression.png",
                     Inches(0.7), Inches(1.5), width=Inches(12.0))

# ================================================================== SLIDE 6
s = add_slide()
slide_title(s, "Final schema (v8) - serial walk, parallel everything else",
            "stacked boxes = stage runs concurrently on worker threads; 3.7 s hot / 5.2 s cold per file")
y0 = Inches(2.7)
bh = Inches(1.5)
rounded_box(s, Inches(0.45), y0, Inches(1.85), bh, TEAL_FILL, TEAL,
            "evio file\nmmap'd read-only\n(zero copy)")
rounded_box(s, Inches(2.85), y0, Inches(1.75), bh, PURPLE_FILL, PURPLE,
            "Source\nheader walk only\n0.1 s / file")
parallel_box(s, Inches(5.15), y0, Inches(2.0), bh,
             "Lazy parse\nECAL banks only,\nin Preprocess", badge="x 20 threads")
rounded_box(s, Inches(7.7), y0, Inches(1.8), bh, ORANGE_FILL, ORANGE,
            "Unfolder\nfinder + emit\n(last serial piece)")
parallel_box(s, Inches(10.05), y0, Inches(2.0), bh,
             "Decode + write\ndeferred banks,\nper-thread RNTuple\nfill contexts", badge="x 20 threads")
rounded_box(s, Inches(12.35), y0 + Inches(0.15), Inches(0.85), Inches(1.2),
            TEAL_FILL, BLUE, "ROOT\nfile")
mid = y0 + bh / 2
arrow(s, Inches(2.3), mid, Inches(2.85), mid)
arrow(s, Inches(4.6), mid, Inches(5.15), mid)
arrow(s, Inches(7.15), mid, Inches(7.7), mid)
arrow(s, Inches(9.5), mid, Inches(10.05), mid)
arrow(s, Inches(12.05), mid, Inches(12.35), mid)
stage_label(s, Inches(2.85), y0 + bh + Inches(0.12), Inches(1.75), "serial (trivial)", MUTED)
stage_label(s, Inches(7.7), y0 + bh + Inches(0.12), Inches(1.8), "serial - 0.03 ms/frame", ORANGE)
# annotations above
textbox(s, Inches(0.45), Inches(1.55), Inches(5.5), Inches(0.9), [
    ("blocks borrow the mapping (shared_ptr pins it);", {"size": 12, "color": MUTED}),
    ("no copy, no allocation, no zero-fill", {"size": 12, "color": MUTED}),
], size=12)
textbox(s, Inches(8.6), Inches(1.55), Inches(4.4), Inches(0.9), [
    ("selected 4.3% decoded only here - 95.7% of frames", {"size": 12, "color": MUTED}),
    ("never get their DCRB bitmasks unpacked at all", {"size": 12, "color": MUTED}),
], size=12)
textbox(s, Inches(0.45), Inches(5.2), Inches(12.4), Inches(1.6), [
    ("Cluster commits from all threads serialize on one file mutex; compression runs outside the lock.",
     {"size": 13, "color": MUTED}),
    ("Cold cache the chain equals a cold dd of the same file (3.0 GB/s) - it saturates the kernel's read path. "
     "Hot it reaches 96% of the raw device speed.", {"size": 14, "bold": True}),
], size=13)

# ================================================================== SLIDE 7
s = add_slide()
slide_title(s, "Per-frame cost, before vs after")
add_table(s, Inches(0.55), Inches(1.6), Inches(12.3), PER_FRAME,
          col_widths=[Inches(3.3), Inches(3.0), Inches(3.2), Inches(2.8)],
          size=12, row_h=Inches(0.55))
textbox(s, Inches(0.55), Inches(5.4), Inches(12.2), Inches(1.6), [
    "A frame is 65.5 us of detector time. Before: 29x slower than real time.",
    ("Now: 1.5x FASTER than real time hot, ~real time cold, off one consumer SSD.", {"bold": True}),
    "Next wall if ever needed: the 0.030 ms/frame serial finder arrow (~6 GB/s equivalent).",
], size=15)

# ================================================================== SLIDE 8
s = add_slide()
slide_title(s, "What we learned / what's open")
textbox(s, Inches(0.55), Inches(1.55), Inches(6.2), Inches(5.5), [
    ("Lessons", {"bold": True, "size": 18, "color": PURPLE}),
    "Process startup (0.65 s of JANA+ROOT dlopen) masquerades as 'file I/O' in short differential runs - always calibrate with an nevents=1 run.",
    "A rejected experiment can be right later: v3's code was fine, its premise was not. Keeping the patch made v8 a 10-minute experiment.",
    "JANA's per-arrow table (printed in every log) is a free profiler - it found every wall from v6 onward.",
    "Laziness beat micro-optimization: not decoding rejected frames was worth more than any tuning of the decoder.",
], size=14)
textbox(s, Inches(7.1), Inches(1.55), Inches(5.7), Inches(5.5), [
    ("Open items", {"bold": True, "size": 18, "color": PURPLE}),
    "rocids 29/84 (91% of FADC hits) still unidentified - stored with detector = -1.",
    "Cold-cache gap to O_DIRECT (3.0 vs 4.4 GB/s) is kernel readahead; closing it needs an O_DIRECT double-buffered reader. Only worth it above 3 GB/s per stream.",
    "Vector-column output schema (phase2_QUESTIONS.md Q1) - likely moot now that the writer scales across threads.",
    ("Reproduce any number:", {"bold": True, "size": 14, "space_after": 2}),
    ("bash scripts/run_perf.sh <label> \"notes\" <params> -- <file>", {"size": 12, "color": MUTED}),
], size=14)

# ---------------------------------------------------------------------------
OUT = "/work/space/slides/evio_optim_progress.pptx"
prs.save(OUT)
print(f"saved {OUT} ({len(prs.slides.__iter__.__self__._sldIdLst)} slides)")

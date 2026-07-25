"""Probe the bank structure of sro_000791 aggregated frame sets.

Prints (a) the full bank tree of one frame set, (b) aggregate statistics over the
first N blocks: ROC ids seen, stream-bank tags, payload-bank tags/nums, timestamp
deltas between frames, and sample FADC-style hit-word decodes.

EVIO container types: 0xe/0x10 = bank (2-word header), 0xd/0x20 = segment
(1-word header), 0xc = tagsegment. Type field describes the CONTENTS of the container.
"""
import struct, sys, collections

FILE = "/data/sro_boyarinov_data_2026/sro_000791.evio.00000"
N_BLOCKS = int(sys.argv[1]) if len(sys.argv) > 1 else 20

BANK_TYPES = (0x10, 0xE)
SEG_TYPES = (0x20, 0xD)


def walk(words, start, end, content_type, depth, out, stats):
    """Walk children of a container occupying words[start:end]; contents are content_type."""
    pos = start
    while pos < end:
        if content_type in BANK_TYPES:
            length = words[pos]  # exclusive
            hdr = words[pos + 1]
            tag, ctype, num = (hdr >> 16) & 0xFFFF, (hdr >> 8) & 0x3F, hdr & 0xFF
            body_start, body_end = pos + 2, pos + 1 + length
            pos = pos + 1 + length
        elif content_type in SEG_TYPES:
            hdr = words[pos]
            tag, ctype, length = (hdr >> 24) & 0xFF, (hdr >> 16) & 0x3F, hdr & 0xFFFF
            num = None
            body_start, body_end = pos + 1, pos + 1 + length
            pos = pos + 1 + length
        else:
            return  # leaf data, nothing to walk
        n_words = body_end - body_start
        key = (depth, tag, ctype, num)
        stats["containers"][key] += 1
        stats["container_words"][key] += n_words
        if out is not None:
            preview = " ".join(f"{w:08x}" for w in words[body_start:min(body_start + 4, body_end)])
            out.append(f"{'  '*depth}tag=0x{tag:04x} type=0x{ctype:02x} num={num} words={n_words}  [{preview}]")
        if ctype in BANK_TYPES or ctype in SEG_TYPES:
            walk(words, body_start, body_end, ctype, depth + 1, out, stats)
        else:
            stats["leaves"][(depth, tag, ctype, num)] += n_words
            # keep a few sample data words from deep leaves (candidate hit words)
            if depth >= 3 and n_words > 0 and len(stats["leaf_samples"][(tag, ctype, num)]) < 4:
                stats["leaf_samples"][(tag, ctype, num)].extend(words[body_start:body_start + 2])


stats = {
    "containers": collections.Counter(),
    "container_words": collections.Counter(),
    "leaves": collections.Counter(),
    "leaf_samples": collections.defaultdict(list),
}
frame_ts = []  # (frame_number, ts48)
set_sizes = []
printed_tree = None

with open(FILE, "rb") as f:
    for block_i in range(N_BLOCKS):
        bh = f.read(32)
        if len(bh) < 32:
            break
        blen, bnum, hlen, evcnt, _, ver, _, magic = struct.unpack("<8I", bh)
        assert magic == 0xC0DA0100, f"bad magic at block {block_i}"
        body = struct.unpack(f"<{blen - 8}I", f.read((blen - 8) * 4))
        pos = 0
        for ev_i in range(evcnt):
            set_len = body[pos]  # exclusive
            words = body[pos : pos + set_len + 1]
            pos += set_len + 1
            set_sizes.append(set_len + 1)
            # words[0]=len, words[1]=0xff60 hdr; SIB bank then ROC banks follow
            frame_number, ts_l, ts_h = words[5], words[6], words[7]
            frame_ts.append((frame_number, (ts_h << 32) | ts_l))
            out = [] if (printed_tree is None and block_i == 0 and ev_i == 0) else None
            walk(words, 0, len(words), 0x10, 0, out, stats)
            if out is not None:
                printed_tree = out

print(f"=== bank tree of block0/set0 (frame {frame_ts[0][0]}) ===")
for line in printed_tree[:60]:
    print(line)
if len(printed_tree) > 60:
    print(f"... ({len(printed_tree) - 60} more containers)")

print(f"\n=== container census over {N_BLOCKS} blocks ({len(set_sizes)} sets) ===")
for (depth, tag, ctype, num), cnt in sorted(stats["containers"].items()):
    words_total = stats["container_words"][(depth, tag, ctype, num)]
    print(f"depth={depth} tag=0x{tag:04x} type=0x{ctype:02x} num={num}: count={cnt} avg_words={words_total/cnt:.1f}")

print("\n=== leaf data samples (tag, type, num) -> first words ===")
for (tag, ctype, num), samples in sorted(stats["leaf_samples"].items()):
    decoded = []
    for w in samples[:3]:
        q, ch, t = w & 0x1FFF, (w >> 13) & 0xF, (w >> 17) & 0x3FFF
        decoded.append(f"{w:08x}(q={q},ch={ch},t={t})")
    print(f"tag=0x{tag:04x} type=0x{ctype:02x} num={num}: {' '.join(decoded)}")

frames = [fn for fn, _ in frame_ts]
ts = [t for _, t in frame_ts]
dts = [b - a for a, b in zip(ts, ts[1:])]
dfr = [b - a for a, b in zip(frames, frames[1:])]
print(f"\n=== frames ===")
print(f"frame numbers: first={frames[0]} last={frames[-1]} deltas={collections.Counter(dfr).most_common(4)}")
print(f"ts deltas (ticks): {collections.Counter(dts).most_common(4)}")
print(f"set sizes (words): min={min(set_sizes)} max={max(set_sizes)} avg={sum(set_sizes)/len(set_sizes):.0f}")

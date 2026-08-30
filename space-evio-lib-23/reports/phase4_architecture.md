# PHASE4 architecture — three tiers, borrowed views, one validity contract

One-line summary: evio6 already contains an envelope tier, a
structural tier and a DOM tier; PHASE4 makes the boundaries real by
having the envelope lend views instead of selling copies, wiring the
structural tier to consume those views, and rebuilding the DOM as a
client of the structural index — all governed by the single validity
contract in the box below.

## The validity contract (written before any code — everything else
## serves this sentence)

> **A borrowed view (pointer + length) obtained from a Reader is valid
> from the call that returned it until the next call on that same
> Reader that advances, re-reads, or replaces a record — specifically
> `getNextEventPtr` / `getEventPtr` crossing into another record,
> `readRecord`, `setBuffer`, `open`, `close`, or destruction —
> whichever comes first. Views never survive the Reader that lent
> them, are never written through, and are invalidated all at once,
> per record, not per event.**

Consequences, spelled out:

- Within one record, any number of event views coexist; they die
  together when the reader moves to another record.
- A caller who needs bytes beyond that point copies them explicitly
  (the existing owned-copy API remains exactly that copy).
- mmap-backed uncompressed input COULD offer file-lifetime views, but
  the contract does not promise it: compressed records decompress
  into recycled buffers, and one contract for both flavors beats a
  stronger contract that flips per file. Code may rely only on
  record-scoped validity.
- The parallel pipeline (below) keeps the same sentence true by
  refusing to recycle a record's buffer until the consumer has
  advanced past that record.
- Thread rule: views are lent to the calling thread; handing a view
  to another thread while calling advance methods concurrently is a
  caller bug, same as today's iterator rules.

## Tier map — what exists, what changes

### Tier 1 — envelope (Reader, RecordInput, RecordHeader)

Owns: file/buffer IO, record framing, decompression, event
boundaries, the v5 decode-ahead worker. Today it exports owned copies
(`getEvent` allocates ~180 KB per event on the SRO data; the
kernel-to-user `read()` copy underneath runs at ~1.5 GB/s cold — the
same wall the evio-optim ledger hit and broke with mmap).

PHASE4 form (additive):

- `RecordInput::getEventPtr(index, &len)` and
  `Reader::getEventPtr / getNextEventPtr` — the preserved v3 patch
  (notes/patches/v3_read_borrow.patch), revived because view
  semantics are now the point, not a micro-optimization.
- mmap file input with `MADV_SEQUENTIAL` as the default *file* mode
  where paired measurement says it is not slower: uncompressed
  records then decode in place (pointer arithmetic into the mapping,
  zero copy to reach event bytes); compressed records decompress into
  the recycled record buffers exactly as now. `read()`-based input
  stays as fallback (env/setter knob) — v4 taught that this kernel's
  readahead is easy to lose; the mmap experiment must beat it in a
  paired cold run, not by argument.
- Decode-ahead enable knob (Q14 precondition): additive setter,
  default on.

### Tier 2 — structural index (EvioCompactReader, EvioNode)

Owns: the technical schema — tag/num/type, lengths, offsets. No
payload decode, no payload copies. Already ~100 GB/s spanned once hot
(F19 made it real for files). PHASE4 form: scan directly over tier-1
views — an `EvioNode`-producing walk that takes `(const uint8_t*,
len)` for the current record instead of requiring the caller to
materialize a ByteBuffer per event. This is where bench_scan_select
lives: structural scan of everything, decode of the selected few.
Likely API-change-rider territory: EvioNode's buffer-backed
assumptions (`getBuffer()`, absolute offsets) may need a view-backed
node variant or a documented narrowing.

### Tier 3 — DOM (EvioReader, EventParser, BaseStructure)

Owns: typed trees, on-demand payload decode, user convenience. Today
it re-walks raw bytes itself and copies each container's payload at
every tree level (v1 cut three copies to one; the remaining ceiling
is per-node construction, 52% inclusive). PHASE4 form: build the
tree FROM tier-2 offsets — one payload copy per touched leaf, none
per level, node allocation from an arena/pool behind the existing
shared_ptr types if the allocator still tops the profile. The
existing API keeps working; benchmarked cells may move only upward.

### Cross-cutting — record-parallel pipeline (p4v2)

Records are independent by format. N workers read+decompress+index
records ahead; a bounded in-order delivery window hands record R's
views to the consumer only when R is next; a record's buffer returns
to the pool when the consumer advances past R (the contract's
recycling rule). v5 is the 1-worker special case; the evio-optim
ledger shows this shape scaling to the disk ceiling at ~4-8 workers.
Gated by --tsan-mt against the EMPTY baseline. Worker-count knob;
default stays 1 worker (v5 behavior) unless paired numbers justify
more as default.

## Why this reaches the T targets (the causal chain)

- T1 (cold uncompressed ≥ 85% of disk): the cold wall is the
  kernel→user copy plus per-event allocation; mmap + views removes
  both from the loop. Prior: evio-optim v3/v8 measured this exact
  stack at the full disk rate.
- T2 (cold LZ4 ≥ 80% of disk): decompression is ~17% of instructions
  and parallelizes per record; the pipeline hides it behind IO the
  way v5 already hides one record's worth.
- T3 (hot views ≥ half memcpy): with no copies, the spanning walk is
  bounded by memory streaming; the existing compact reader already
  demonstrates the order of magnitude.
- T4 (structured access, N workers ≥ 2.5x single-thread): tree build
  is CPU-bound and per-record independent; the pipeline plus
  DOM-on-index attacks both the serialization and the per-node cost.

## Bench instruments added in Step 0 (frozen before any experiment)

- `bench_read_view` — tier-1 view streaming: sequential
  `getNextEventPtr`, chained XXH3 digest computed FROM the views
  (proves byte identity without owning a single event).
- `bench_scan_select` — the realistic analysis pattern: tier-2
  structural scan of every event; full DOM decode of a deterministic
  ~10% subset (every 10th event).

T1/T3 are judged on bench_read_view, T4's structured cells on
bench_scan_select + the existing bench_read_parse; existing benches
and their history stay untouched.

## API accounting

Every addition: additive tests + gate_additive.yaml + net_freeze in
the same commit. Every change: rider in the experiment ledger BEFORE
implementation (old contract, affected entries, new contract,
migration note) and a row in reports/phase4_api_changes.md. Data
content — canon digests, flavor digests, --accept, writer bytes — is
never amendable.

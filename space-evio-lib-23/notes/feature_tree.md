# EVIO feature tree — FROZEN 2026-08-29

Verified against doc/users_guide/evio_Users_Guide.pdf (UG, printed page
numbers) and doc/format_guide/evio_Formats.pdf (FG, slide numbers) per
phase0 item 1. Leaf numbering is inherited from feature-tree-draft.md
and NEVER shifts; later phases cite these numbers.

Verdict legend, in front of each leaf:
- `[C]` confirmed against the cited source;
- `[C*]` confirmed, with a note appended;
- no leaf was corrected or removed — the draft survived verification
  with notes only. Section J stays DRAFT (informational).

## Spec discrepancy resolutions (tolerant readings, per phase spec)

1. **Record word 9** — UG p. 78 "padded length of the entire
   uncompressed record" vs FG 13 "uncompressed index + user header +
   events in bytes, does not include pad2". Resolution: readers accept
   both; writers emit the FG definition. (Recorded in DECISIONS.md D10.)
2. **File index array granularity** — pairs (UG p. 73 prose; FG 15/16
   "same format as file trailer index") vs lengths-only (UG p. 74 item
   5). Resolution: readers accept either by validating against record
   count × 8 vs × 4 bytes; writers emit (length, count) pairs matching
   the trailer index. (D11.)
3. **0x43455248 gloss** — UG p. 74 calls it ascii "HIPO"; the hex
   spells "CERH" (FG 17 agrees on the value). The value is what
   matters; the gloss is wrong prose.
4. **Trailer last-record bit** (found during verification, not in the
   draft) — UG p. 82 prose says "bit #10 of the bit info word ...
   indicating that this is the last record", but the record bit table
   (UG p. 80, FG 14), the worked example word 0x30000206, and the
   libraries all use bit 9 for last-record in RECORD headers; bit 10 is
   the FILE-header trailer-with-index flag. Resolution: bit 9.

## A. Version & endianness detection

- [C] 1. Magic 0xc0da0100 at word 8 (swapped 0x0001dac0) [all] — UG pp. 72, 75; FG 2/5/6/12/16.
- [C] 2. Version from low byte of word 6 after endian fix [sh] — UG pp. 73, 75.
- [C] 3. Both byte orders; 64-bit fields split per endianness [sh] — FG 1.
- [C] 4. Header species bits 28–31: record 0 / file 1 / extended file 2 / trailer 3 / HIPO 4–7 [v6] — FG 13 table; UG lists the file subset (1/2/5/6) and record subset (0/3/4/7) consistently.
- [C*] 5. File type ID 0x4556494F evio / 0x43455248 HIPO [v6] — discrepancy 3: the HIPO ID spells "CERH".

## B. v6 file header

- [C] 6. 14-word file header, all fields [v6] — UG pp. 74–76; FG 16/17.
- [C] 7. Header length fixed 14, "no means to change through the library" [v6] — UG p. 74.
- [C] 8. Record count word (word 4) [v6] — UG p. 74.
- [C] 9. File bit 8: dictionary present [v6] — UG p. 75; FG 14.
- [C] 10. File bit 9: first event present (goes into every split) [v6] — UG p. 75; FG 14.
- [C] 11. File bit 10: trailer-with-index present [v6] — UG p. 75; FG 14.
- [C] 12. File bits 20–21: pad1 [v6] — UG p. 75; FG 13.
- [C] 13. User register (64-bit) + user integers 1–2: 0 for evio, arbitrary for HIPO [v6] — UG p. 75.
- [C] 14. 64-bit trailer position; 0 = unavailable/absent [v6] — UG p. 75.
- [C] 15. Extended file header defined (types 2/6), never implemented; tolerate [v6] — UG p. 75.
- [C] 16. File-level index array absent in evio practice [v6] — UG p. 74 item 5.
- [C*] 17. File-level index array present (HIPO-style) [v6] — discrepancy 2 (pairs vs lengths-only), resolution: pairs.
- [C] 18. File user header + pad1 = embedded record holding dictionary/first event [v6] — UG pp. 73, 77.

## B'. v6 record structure

- [C] 19. 14-word record header, all fields [v6] — UG pp. 77–78; FG 12.
- [C] 20. Mandatory per-event index (1 word/event, byte lengths) [v6] — UG p. 77 ("not optional").
- [C] 21. Event count vs index consistency; count excludes dictionary [v6] — UG p. 78; FG 12.
- [C] 22. Optional record user header + pad1; buffer case holds dictionary/first-event record [v6] — UG pp. 77–78.
- [C] 23. Events region + pad2 = 0 for evio [v6] — UG p. 77.
- [C] 24. Pad2 ≠ 0 (HIPO, arbitrary byte sizes) [v6] — UG p. 77; FG 10.
- [C] 25. Record bit 8: dictionary in first record [v6] — UG p. 80; FG 14.
- [C*] 26. Record bit 9: last-record flag [v6] — discrepancy 4: UG trailer prose says bit 10; bit 9 is correct.
- [C] 27. Record bits 10–13: CODA event types incl. streaming 8, 9 [v6] — UG p. 80; FG 14.
- [C] 28. Record bit 14: first-event flag (first record only) [v6] — UG p. 80; FG 14.
- [C] 29. Pad1/2/3 bits 20–25 [v6] — UG p. 80; FG 13.
- [C] 30. Record number sequence checking (reader option) [v6] — UG pp. 40, 78.
- [C] 31. User registers 1–2 (64-bit) [v6] — UG p. 78; FG 12.
- [C] 32. Multiple records per file; varying lengths [v6] — UG p. 78 item 1.
- [C] 33. Record-within-record (dictionary/first event in user headers) [v6] — UG p. 77.

## C. Compression

- [C] 34. Type 0 none [v6] — UG p. 79.
- [C] 35. LZ4 fast (1) [v6] — UG p. 79.
- [C] 36. LZ4 best (2) [v6] — UG p. 79.
- [C] 37. gzip (3) [v6] — UG p. 79.
- [C] 38. Compressed region = index + user header + events (+pad3); header uncompressed [v6] — UG p. 78; FG 9/12.
- [C*] 39. Word 9 uncompressed length vs word 10 CT|compressed length [v6] — discrepancy 1, resolution: FG definition.
- [C] 40. Mixed compression across records [v6] — implied by per-record CT field (FG 12); no prose forbids it.
- [C] 41. Record length arithmetic when compressed (header + compressed payload incl. pad3) [v6] — FG 12 word 1.
- [C] 42. Multithreaded compression (WriterMT ring); output format-identical [v6] — UG p. 66.

## D. Trailer & file reading

- [C] 43. Trailer with index: header type 3, last-record bit, (record length, event count) pairs [v6] — UG pp. 80–82; FG 11.
- [C] 44. Trailer without index (zeros after magic; example word 6 = 0x30000206) [v6] — UG p. 82.
- [C] 45. File may end in a plain record instead of a trailer [v6] — UG p. 81 ("can, but does not have to be").
- [C] 46. Three-tier record discovery: file index → trailer position → sequential scan [v6] — UG p. 82.
- [C] 47. Random access via indexes; sequential fallback [sh] — UG pp. 7, 40.

## E. Append, splitting, streaming

- [C] 48. Append mode to file/buffer [sh] — UG pp. 7 §1.3.10, 36.
- [C] 49. Splitting at byte threshold split > 0 [sh] — UG pp. 6, 38.
- [C] 50. `$(ENV)` substitution, blank if unset [sh] — UG p. 38.
- [C] 51. `%s` → runType [sh] — UG p. 38.
- [C] 52. Up to 3 `%d`/`%x` specifiers, auto zero-padding; extra specifiers untouched [sh] — UG pp. 38–40.
- [C] 53. 8-case substitution algorithm (split × specifier count) [sh] — UG pp. 39–40.
- [C] 54. splitNumber + splitIncrement stepping; streamId/streamCount [sh] — UG pp. 38–40.
- [C] 55. Split number recorded in file header word 2 [v6] — UG p. 74; FG 16.
- [C] 56. Dictionary + first event replicated into every split [sh] — UG pp. 47, 73 (v4 bit 14), 75 (file bit 9), 80.
- [C] 57. v4 bit 15 streaming-data flag [v4] — UG p. 73; FG 7.
- [C*] 58. Buffer/network output = same container format [sh] — UG p. 6 §1.3.2; FG 18. Note: UG p. 47 claims first-event support "for either file or buffer"; the Java buffer writer has no such path (item 3 hole).

## F. Dictionary content (XML)

- [C] 59. dictEntry name/tag/num [sh] — UG p. 92.
- [C] 60. Hierarchical bank/leaf → dotted-name flattening; leaf childless [sh] — UG pp. 93–95.
- [C*] 61. `type` attribute, 16 case-insensitive values [sh] — UG p. 91 (list contains the typo "unint32" for uint32).
- [C] 62. Tag ranges (num forbidden); num ranges (require %n) [sh] — UG p. 92.
- [C] 63. %t/%n substitution; range multiplication [sh] — UG pp. 91–92.
- [C] 64. Duplicates ignored; unique mappings enforced [sh] — UG pp. 92–93.
- [C] 65. `<description format=...>` sub-element [sh] — UG p. 94.
- [C] 66. Matching priority exact → tag-only → tag-range; segments/tagsegments num=0 [sh] — UG pp. 91, 94.
- [C] 67. Dictionary embeddable in larger XML; first one wins [sh] — UG p. 95.
- [C] 68. Legacy v2/3 xmldumpDictEntry dotted format [legacy] — UG pp. 89–90.

## G. Event data structures

- [C] 69. BANK 2-word header: length(exclusive) + tag16/pad2/type6/num8 [sh] — UG p. 83; FG 2.
- [C] 70. SEGMENT 1-word header tag8/pad2/type6/len16 [sh] — UG p. 83; FG 2.
- [C] 71. TAGSEGMENT 1-word header tag12/type4/len16, no pad [sh] — UG p. 83; FG 2.
- [C] 72. First structure of event/buffer must be a BANK [sh] — UG p. 84.
- [C] 73. Container-or-leaf rule; arbitrary nesting [sh] — UG pp. 5, 83.
- [C] 74. Primitive leaf types 0x0–0xb; 0x0 never swapped [sh] — UG p. 84; FG 3.
- [C] 75. Containers 0xc/0xd/0xe + aliases 0x10/0x20 [sh] — UG p. 84; FG 3.
- [C] 76. Type 0x40 removed; pad bits occupy it [v4+] — UG p. 85.
- [C] 77. Padding 0/2 (16-bit), 0–3 (8-bit) in bank/segment pad field [sh] — UG p. 85; FG 2.
- [C] 78. No pad in tagsegments [sh] — FG 2 NOTE; UG p. 85 "not recommended".
- [C] 79. Odd-count short/char banks round-trip (pad disambiguates) [sh] — UG p. 85.
- [C] 80. v4+ string arrays: null-separated, ≥ one `\4`, self-padded [sh] — UG pp. 84–85.
- [C] 81. Legacy single null-terminated string (v1–3) [legacy] — UG p. 84.
- [C] 82. Byte-swap driven by type codes; wrong code ⇒ swap fails [sh] — UG p. 83.

## H. Composite data

- [C] 83. TAGSEGMENT(format) + BANK(data) glued [sh] — UG p. 85; FG 4.
- [C] 84. Arrays of composite items in one 0xf bank [sh] — UG p. 85.
- [C] 85. Format chars i,F,a,S,s,C,c,D,L,l,I,A,N,n,m + parens [sh] — UG p. 86.
- [C] 86. Fixed multiplier 2–15; N/n/m from data (0x21–0x24 internal types) [sh] — UG pp. 84, 87; FG 3.
- [C] 87. Repeat rule: last parenthesis, else whole format, until data exhausted [sh] — UG p. 87.
- [C] 88. Strings inside composite via stringsToFormat packaging [sh] — UG p. 88.
- [C] 89. Composite swap driven by parsed format [sh] — UG pp. 86–87.

## I. EVIO4 container

- [C*] 90. 8-word block header incl. Reserved1 = CODA id for ROC Raw [v4] — UG pp. 72–73; FG 6 (block number starts at 1; v1–3 started at 0 per FG 5).
- [C] 91. Integral events per block; variable sizes; nominal limits; oversized single event exceeds them [v4] — UG p. 6 §1.3.1.
- [C] 92. v4 bit 8 dictionary-in-first-block, excluded from event count [v4] — UG pp. 72–73; FG 7.
- [C] 93. v4 bit 9 last-block flag [v4] — UG p. 73; FG 7.
- [C] 94. v4 bits 10–13 event type; bit 14 first event [v4] — UG p. 73; FG 7.
- [C] 95. v1–3 blocks: fixed 8192-word size, spanning events, Start/End words [legacy] — UG pp. 71–72; FG 5.
- [C] 96. EventWriterV4 writes v4 from the v6 library; no compression in v4 [v4] — UG pp. 36–37.

## J. CODA payload conventions (leaves 97–105)

Carried as DRAFT, unverified — informational for this project: payload
semantics, not container format. No golden case or gate consumes them.
See feature-tree-draft.md for the leaf text.

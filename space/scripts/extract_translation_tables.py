"""Extract detector translation arrays verbatim from dac's sroLib into one .inc file.

Regenerate with:  python3 space/scripts/extract_translation_tables.py
Output: /work/jana4ml4fpga/src/libraries/evio_sro_parser/sro_translation_tables.inc
"""
import re

SOURCES = {
    "/work/dac/dac.s/sroLib.c": ["payload2slot", "ecal_rocid2sector", "pcal_rocid2sector",
                                  "dcrb_rocid2sector", "dcrb_rocid2region", "dcrb_slot2sl"],
    "/work/dac/dac.s/sroLib.h": ["adcioecal_full", "adclayerecal_full", "adcstripecal_full",
                                  "adclayerpcal_full", "adcstrippcal_full"],
}
OUT = "/work/jana4ml4fpga/src/libraries/evio_sro_parser/sro_translation_tables.inc"

chunks = []
for path, names in SOURCES.items():
    text = open(path).read()
    for name in names:
        m = re.search(rf"static int {name}\[[^=]*=\s*\{{.*?\n\}};", text, re.S)
        if not m:
            raise SystemExit(f"array {name} not found in {path}")
        chunks.append(f"/* from {path} */\n" + m.group(0))

with open(OUT, "w") as f:
    f.write("// CLAS12 SRO cabling tables, extracted VERBATIM from dac (sroLib.c / sroLib.h)\n"
            "// by space/scripts/extract_translation_tables.py. Do not edit by hand -\n"
            "// regenerate instead. Values encode the specific CLAS12 test-stand cabling;\n"
            "// they are wrong for any other setup (see space/notes/DECISIONS.md #7).\n\n")
    f.write("\n\n".join(chunks) + "\n")
print(f"wrote {OUT}: {len(chunks)} arrays")

/*
 * Canonical-digest tool (C library reader) — SHARED profile only.
 * Emits the SHARED canonical form defined in
 * space-evio-lib/notes/CANON_FORMAT.md: per-event SHA-256 of the event
 * bytes exactly as evRead delivers them (type-aware swapped to local
 * order) with pad bytes zeroed. The C API exposes no structure tree, so
 * pad positions come from a minimal header walk here — the walk exists
 * solely for pad masking; event bytes still come from the library.
 *
 * Build:
 *   gcc -O2 -I/work/evio/src/libsrc -I/work/evio/src/utils/cpp \
 *       evio_canon_c.c -levio -o evio_canon_c
 *
 * Usage: evio_canon_c [--max-events N] <file>
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "evio.h"
#include "canon_sha256.h"

/* Structure kinds for the pad-masking walk; headers differ per kind. */
enum NodeKind { NODE_BANK, NODE_SEGMENT, NODE_TAGSEGMENT };

static int isContainerType(unsigned type) {
    return type == 0xe || type == 0x10 || type == 0xd || type == 0x20 || type == 0xc;
}

static enum NodeKind childKind(unsigned containerType) {
    if (containerType == 0xe || containerType == 0x10) return NODE_BANK;
    if (containerType == 0xc) return NODE_TAGSEGMENT;
    return NODE_SEGMENT;
}

/*
 * Walk one structure at words[0], zero its leaves' pad bytes, return its
 * total size in words (0 on malformed structure — masking then stops
 * without touching further bytes; the digest still covers the delivered
 * event so a disagreement will surface).
 */
static unsigned maskPads(uint32_t *words, unsigned avail, enum NodeKind kind) {
    unsigned totalWords, dataWords, headerWords, pad = 0, type;

    if (avail < 1) return 0;

    if (kind == NODE_BANK) {
        if (avail < 2) return 0;
        totalWords = words[0] + 1;
        headerWords = 2;
        type = (words[1] >> 8) & 0x3f;
        pad  = (words[1] >> 14) & 0x3;
    }
    else if (kind == NODE_SEGMENT) {
        totalWords = (words[0] & 0xffff) + 1;
        headerWords = 1;
        type = (words[0] >> 16) & 0x3f;
        pad  = (words[0] >> 22) & 0x3;
    }
    else {
        totalWords = (words[0] & 0xffff) + 1;
        headerWords = 1;
        type = (words[0] >> 16) & 0xf;
    }
    if (totalWords < headerWords || totalWords > avail) return 0;
    dataWords = totalWords - headerWords;

    if (isContainerType(type)) {
        uint32_t *child = words + headerWords;
        unsigned left = dataWords;
        while (left > 0) {
            unsigned used = maskPads(child, left, childKind(type));
            if (used == 0 || used > left) return 0;
            child += used;
            left -= used;
        }
    }
    else if (pad > 0 && dataWords > 0) {
        unsigned char *dataEnd = (unsigned char *)(words + headerWords + dataWords);
        unsigned i;
        for (i = 1; i <= pad && i <= 3; i++) dataEnd[-(int)i] = 0;
    }
    return totalWords;
}

int main(int argc, char **argv) {
    long maxEvents = -1;
    char *path = NULL;
    int i;

    for (i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--max-events") == 0 && i + 1 < argc) maxEvents = atol(argv[++i]);
        else if (argv[i][0] == '-') {
            fprintf(stderr, "Usage: evio_canon_c [--max-events N] <file>\n");
            return 2;
        }
        else path = argv[i];
    }
    if (path == NULL) {
        fprintf(stderr, "Usage: evio_canon_c [--max-events N] <file>\n");
        return 2;
    }

    int handle;
    int status = evOpen(path, "r", &handle);
    if (status != S_SUCCESS) {
        fprintf(stderr, "evio_canon_c error: evOpen status 0x%x on %s\n", status, path);
        return 1;
    }

    /* Event lines accumulate in memory (they also feed the profile digest). */
    size_t linesCap = 1 << 20, linesLen = 0;
    char *lines = malloc(linesCap);
    lines[0] = 0;
    long count = 0;

    while (maxEvents < 0 || count < maxEvents) {
        uint32_t *event = NULL;
        uint32_t eventWords = 0;
        status = evReadAlloc(handle, &event, &eventWords);
        if (status == EOF) break;
        if (status != S_SUCCESS) {
            fprintf(stderr, "evio_canon_c error: evReadAlloc status 0x%x at event %ld\n", status, count);
            evClose(handle);
            return 1;
        }

        uint32_t totalWords = event[0] + 1;
        maskPads(event, totalWords, NODE_BANK);

        uint8_t digest[32];
        char hexDigest[65];
        canon_sha256_ctx ctx;
        canon_sha256_init(&ctx);
        canon_sha256_update(&ctx, event, (size_t)totalWords * 4);
        canon_sha256_final(&ctx, digest);
        canon_sha256_hex(digest, hexDigest);
        free(event);

        char line[96];
        int n = snprintf(line, sizeof(line), "event %ld evbytes=%s\n", count, hexDigest);
        if (linesLen + n + 1 > linesCap) {
            linesCap *= 2;
            lines = realloc(lines, linesCap);
        }
        memcpy(lines + linesLen, line, n + 1);
        linesLen += n;
        count++;
    }
    evClose(handle);

    printf("canon 1\nprofile SHARED\n");
    char countLine[48];
    int countLen = snprintf(countLine, sizeof(countLine), "eventcount %ld\n", count);
    fputs(countLine, stdout);
    fputs(lines, stdout);

    canon_sha256_ctx ctx;
    uint8_t digest[32];
    char hexDigest[65];
    canon_sha256_init(&ctx);
    canon_sha256_update(&ctx, countLine, countLen);
    canon_sha256_update(&ctx, lines, linesLen);
    canon_sha256_final(&ctx, digest);
    canon_sha256_hex(digest, hexDigest);
    printf("digest SHARED sha256=%s\n", hexDigest);

    free(lines);
    return 0;
}

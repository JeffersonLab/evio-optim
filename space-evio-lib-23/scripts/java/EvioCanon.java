import org.jlab.coda.jevio.*;

import java.io.FileInputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.List;

/**
 * Canonical-digest tool (Java library reader).
 * Emits the canonical text form defined in
 * space-evio-lib/notes/CANON_FORMAT.md; must match evio_canon_cpp and
 * (for the SHARED profile) evio_canon_c byte-for-byte on the same file.
 *
 * Usage: java EvioCanon [--profile content|full|shared] [--dump] [--buffer]
 *                       [--max-events N] <file>
 */
public class EvioCanon {

    static MessageDigest newSha() {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (Exception e) { throw new RuntimeException(e); }
    }

    static String hex(byte[] digest) {
        StringBuilder sb = new StringBuilder(64);
        for (byte b : digest) sb.append(String.format("%02x", b));
        return sb.toString();
    }

    static String sha256(byte[] data) {
        return hex(newSha().digest(data));
    }

    static String sha256(String text) {
        return sha256(text.getBytes(StandardCharsets.UTF_8));
    }

    // ---- little-endian serialization of decoded values ----

    static void putLE16(java.io.ByteArrayOutputStream out, short v) {
        out.write(v & 0xff); out.write((v >> 8) & 0xff);
    }

    static void putLE32(java.io.ByteArrayOutputStream out, int v) {
        for (int i = 0; i < 4; i++) out.write((v >> (8 * i)) & 0xff);
    }

    static void putLE64(java.io.ByteArrayOutputStream out, long v) {
        for (int i = 0; i < 8; i++) out.write((int)((v >> (8 * i)) & 0xff));
    }

    /** One composite object: format bytes, 0x00, then every decoded item as
     *  its little-endian bit pattern in parse order (CANON_FORMAT.md). */
    static void serializeComposite(CompositeData cd, java.io.ByteArrayOutputStream out) throws Exception {
        byte[] fmt = cd.getFormat().getBytes(StandardCharsets.UTF_8);
        out.write(fmt); out.write(0);

        List<Object> items = cd.getItems();
        List<DataType> types = cd.getTypes();
        for (int i = 0; i < items.size(); i++) {
            Object item = items.get(i);
            switch (types.get(i)) {
                case UINT32: case INT32: case HOLLERIT: case NVALUE:
                    putLE32(out, (Integer) item); break;
                case FLOAT32:
                    putLE32(out, Float.floatToRawIntBits((Float) item)); break;
                case DOUBLE64:
                    putLE64(out, Double.doubleToRawLongBits((Double) item)); break;
                case LONG64: case ULONG64:
                    putLE64(out, (Long) item); break;
                case SHORT16: case USHORT16: case nVALUE:
                    putLE16(out, (Short) item); break;
                case CHAR8: case UCHAR8: case mVALUE:
                    out.write((Byte) item); break;
                case CHARSTAR8:
                    for (String s : (String[]) item) {
                        out.write(s.getBytes(StandardCharsets.UTF_8)); out.write(0);
                    }
                    break;
                default:
                    throw new EvioException("unexpected composite item type " + types.get(i));
            }
        }
    }

    /** Leaf payload per CANON_FORMAT.md: normalized LE bit patterns, pad
     *  excluded; unknown32 raw as stored. */
    static byte[] leafPayload(BaseStructure node) throws Exception {
        java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
        DataType type = node.getHeader().getDataType();
        switch (type) {
            case UINT32: case INT32:
                for (int v : node.getIntData()) putLE32(out, v); break;
            case FLOAT32:
                for (float v : node.getFloatData()) putLE32(out, Float.floatToRawIntBits(v)); break;
            case DOUBLE64:
                for (double v : node.getDoubleData()) putLE64(out, Double.doubleToRawLongBits(v)); break;
            case LONG64: case ULONG64:
                for (long v : node.getLongData()) putLE64(out, v); break;
            case SHORT16: case USHORT16:
                for (short v : node.getShortData()) putLE16(out, v); break;
            case CHAR8: case UCHAR8:
                out.write(node.getByteData()); break;
            case CHARSTAR8:
                for (String s : node.getStringData()) {
                    out.write(s.getBytes(StandardCharsets.UTF_8)); out.write(0);
                }
                break;
            case UNKNOWN32:
                out.write(node.getRawBytes()); break;
            case COMPOSITE:
                for (CompositeData cd : node.getCompositeData()) serializeComposite(cd, out);
                break;
            default:
                throw new EvioException("unexpected leaf data type " + type);
        }
        return out.toByteArray();
    }

    static boolean isBank(BaseStructure node) {
        StructureType st = node.getStructureType();
        return st == StructureType.BANK;
    }

    static void walkNode(BaseStructure node, int depth, StringBuilder lines) throws Exception {
        BaseStructureHeader header = node.getHeader();
        DataType type = header.getDataType();
        boolean container = type.isStructure();
        int pad = container ? 0 : header.getPadding();
        int lenBytes = header.getDataLength() * 4 - pad;

        StringBuilder line = new StringBuilder();
        line.append("node ").append(depth)
            .append(" tag=0x").append(Integer.toHexString(header.getTag()));
        if (isBank(node)) line.append(" num=").append(header.getNumber());
        else              line.append(" num=-");
        line.append(" type=0x").append(String.format("%02x", type.getValue()))
            .append(" len=").append(lenBytes).append(" pad=").append(pad);

        if (container) {
            lines.append(line).append('\n');
            for (BaseStructure child : node.getChildrenList()) walkNode(child, depth + 1, lines);
        }
        else {
            lines.append(line).append(" payload=").append(sha256(leafPayload(node))).append('\n');
        }
    }

    static String eventNodeLines(BaseStructure event) throws Exception {
        StringBuilder lines = new StringBuilder();
        walkNode(event, 0, lines);
        return lines.toString();
    }

    /** SHARED: event bytes re-serialized to local order, pad bytes zeroed. */
    static int maskPads(BaseStructure node, byte[] bytes, int offset) {
        BaseStructureHeader header = node.getHeader();
        DataType type = header.getDataType();
        offset += isBank(node) ? 8 : 4;
        int dataBytes = header.getDataLength() * 4;
        if (type.isStructure()) {
            for (BaseStructure child : node.getChildrenList()) offset = maskPads(child, bytes, offset);
        }
        else {
            int pad = header.getPadding();
            for (int i = 0; i < pad; i++) bytes[offset + dataBytes - 1 - i] = 0;
            offset += dataBytes;
        }
        return offset;
    }

    static String sharedEventDigest(EvioEvent event) {
        int totalBytes = event.getTotalBytes();
        ByteBuffer buf = ByteBuffer.allocate(totalBytes);
        buf.order(ByteOrder.nativeOrder());
        event.write(buf);
        byte[] bytes = buf.array();
        maskPads(event, bytes, 0);
        return sha256(bytes);
    }

    /**
     * Count physical records (v6, trailer excluded) or blocks (v4) by
     * walking container headers directly — the library record-count APIs
     * disagree with each other and with the file (findings F3/F4).
     * An incomplete trailing block is not counted.
     */
    static long countContainerRecords(String path, boolean bufferMode) throws Exception {
        try (java.io.RandomAccessFile raf = new java.io.RandomAccessFile(path, "r")) {
            long fileSize = raf.length();
            byte[] hdr = new byte[32];
            if (fileSize < 32) return 0;
            raf.seek(0);
            raf.readFully(hdr);
            ByteBuffer head = ByteBuffer.wrap(hdr);
            head.order(ByteOrder.BIG_ENDIAN);
            int magic = head.getInt(28);
            ByteOrder order;
            if (magic == 0xc0da0100) order = ByteOrder.BIG_ENDIAN;
            else if (magic == 0x0001dac0) order = ByteOrder.LITTLE_ENDIAN;
            else throw new EvioException("no container magic at word 7 of " + path);
            head.order(order);

            int version = head.getInt(20) & 0xff;
            long count = 0;
            long offset = 0;
            byte[] rec = new byte[32];
            ByteBuffer rb = ByteBuffer.wrap(rec);
            rb.order(order);

            if (version == 4 && !bufferMode) {
                while (offset + 32 <= fileSize) {
                    raf.seek(offset);
                    raf.readFully(rec);
                    long blockBytes = (rb.getInt(0) & 0xffffffffL) * 4;
                    if (blockBytes < 32 || offset + blockBytes > fileSize) break;
                    count++;
                    offset += blockBytes;
                }
                return count;
            }

            if (!bufferMode) {
                long hdrWords = head.getInt(8) & 0xffffffffL;
                long indexBytes = head.getInt(16) & 0xffffffffL;
                long userBytes = head.getInt(24) & 0xffffffffL;
                offset = hdrWords * 4 + indexBytes + ((userBytes + 3) & ~3L);
            }
            while (offset + 32 <= fileSize) {
                raf.seek(offset);
                raf.readFully(rec);
                long recBytes = (rb.getInt(0) & 0xffffffffL) * 4;
                if (recBytes < 32 || offset + recBytes > fileSize) break;
                int headerType = (rb.getInt(20) >>> 28) & 0xf;
                boolean isTrailer = (headerType == 3 || headerType == 7);
                if (!isTrailer) count++;
                offset += recBytes;
            }
            return count;
        }
    }

    static String normalizeDictionary(String xml) {
        int end = xml.length();
        while (end > 0) {
            char c = xml.charAt(end - 1);
            if (c == '\0' || c == '\4' || c == ' ' || c == '\t' || c == '\n' || c == '\r') end--;
            else break;
        }
        return xml.substring(0, end);
    }

    public static void main(String[] args) throws Exception {
        String profile = "content";
        boolean dump = false, bufferMode = false;
        long maxEvents = -1;
        String path = null;

        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--profile":    profile = args[++i]; break;
                case "--dump":       dump = true; break;
                case "--buffer":     bufferMode = true; break;
                case "--max-events": maxEvents = Long.parseLong(args[++i]); break;
                default:
                    if (args[i].startsWith("-")) { usage(); System.exit(2); }
                    path = args[i];
            }
        }
        if (path == null || !(profile.equals("content") || profile.equals("full") || profile.equals("shared"))) {
            usage();
            System.exit(2);
        }

        try {
            EvioReader reader;
            if (bufferMode) {
                byte[] data;
                try (FileInputStream in = new FileInputStream(path)) { data = in.readAllBytes(); }
                reader = new EvioReader(ByteBuffer.wrap(data));
            }
            else {
                reader = new EvioReader(path);
            }

            String profileName = profile.toUpperCase();

            StringBuilder printedLines = new StringBuilder();
            StringBuilder digestLines = new StringBuilder();
            long count = 0;
            EvioEvent event;
            while ((maxEvents < 0 || count < maxEvents) && (event = reader.parseNextEvent()) != null) {
                String el;
                if (profile.equals("shared")) {
                    el = "event " + count + " evbytes=" + sharedEventDigest(event) + "\n";
                    printedLines.append(el);
                }
                else {
                    String nodes = eventNodeLines(event);
                    el = "event " + count + " sha256=" + sha256(nodes) + "\n";
                    printedLines.append(el);
                    if (dump) printedLines.append(nodes);
                }
                digestLines.append(el);
                count++;
            }

            StringBuilder digestInput = new StringBuilder();
            StringBuilder out = new StringBuilder();
            out.append("canon 1\nprofile ").append(profileName).append('\n');

            if (profile.equals("full")) {
                String endian = reader.getByteOrder() == ByteOrder.LITTLE_ENDIAN ? "le" : "be";
                String cl = "container version=" + reader.getEvioVersion()
                          + " endian=" + endian + " records=" + countContainerRecords(path, bufferMode) + "\n";
                out.append(cl);
                digestInput.append(cl);
            }

            if (!profile.equals("shared")) {
                String dictLine = "dictionary none\n";
                String xml = reader.getDictionaryXML();
                if (xml != null && !xml.isEmpty())
                    dictLine = "dictionary sha256=" + sha256(normalizeDictionary(xml)) + "\n";
                String feLine = "firstevent none\n";
                if (reader.hasFirstEvent())
                    feLine = "firstevent sha256=" + sha256(eventNodeLines(reader.getFirstEvent())) + "\n";
                out.append(dictLine).append(feLine);
                digestInput.append(dictLine).append(feLine);
            }

            String countLine = "eventcount " + count + "\n";
            out.append(countLine);
            digestInput.append(countLine).append(digestLines);

            out.append(printedLines);
            out.append("digest ").append(profileName).append(" sha256=")
               .append(sha256(digestInput.toString())).append('\n');
            System.out.print(out);
        }
        catch (Exception e) {
            System.err.println("EvioCanon error: " + e);
            System.exit(1);
        }
    }

    static void usage() {
        System.err.println("Usage: java EvioCanon [--profile content|full|shared] [--dump] [--buffer] [--max-events N] <file>");
    }
}

import org.jlab.coda.jevio.*;
import org.jlab.coda.hipo.CompressionType;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * Generates the CANON_FORMAT validation set: small deterministic evio files
 * covering the digest traps (unsigned extremes, NaN/±0.0/denormal floats,
 * odd-length short/char pads, string array, composite, unknown32) in both
 * byte orders, plus dictionary+firstEvent, a v4 file, and a buffer dump.
 *
 * Deterministic by construction: fixed content, no timestamps, no randomness.
 *
 * Usage: java ValidationGen <output-dir>
 */
public class ValidationGen {

    // The trap events are identical in every container variant so CONTENT
    // digests must match across byte orders and across v4/v6 containers.
    static EvioEvent[] buildEvents() throws EvioException {
        java.util.List<EvioEvent> events = new java.util.ArrayList<>();

        { // uint32 extremes — Java has no unsigned: bit patterns via int
            EventBuilder b = new EventBuilder(0x101, DataType.UINT32, 1);
            b.getEvent().appendIntData(new int[]{0, 1, 0x7fffffff, 0x80000000, 0xffffffff});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // int32 extremes
            EventBuilder b = new EventBuilder(0x102, DataType.INT32, 2);
            b.getEvent().appendIntData(new int[]{Integer.MIN_VALUE, -1, 0, 1, Integer.MAX_VALUE});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // float traps: ±0.0, quiet/signaling-pattern NaNs, ±Inf, denormal
            EventBuilder b = new EventBuilder(0x103, DataType.FLOAT32, 3);
            b.getEvent().appendFloatData(new float[]{
                0.0f, -0.0f,
                Float.intBitsToFloat(0x7fc00000),   // canonical quiet NaN
                Float.intBitsToFloat(0x7fc00001),   // NaN with payload bits
                Float.POSITIVE_INFINITY, Float.NEGATIVE_INFINITY,
                Float.MIN_VALUE,                    // denormal 0x00000001
                1.0f});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // double traps
            EventBuilder b = new EventBuilder(0x104, DataType.DOUBLE64, 4);
            b.getEvent().appendDoubleData(new double[]{
                0.0, -0.0,
                Double.longBitsToDouble(0x7ff8000000000000L),
                Double.longBitsToDouble(0x7ff8000000000001L),
                Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY,
                Double.MIN_VALUE, 1.0});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // long/ulong extremes — same bit patterns, two type codes
            EventBuilder b = new EventBuilder(0x105, DataType.LONG64, 5);
            b.getEvent().appendLongData(new long[]{Long.MIN_VALUE, -1L, 0L, 1L, Long.MAX_VALUE});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // ulong extremes: 0xffffffffffffffff as -1 bit pattern
            EventBuilder b = new EventBuilder(0x106, DataType.ULONG64, 6);
            b.getEvent().appendLongData(new long[]{0L, 1L, -1L, 0x8000000000000000L});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // shorts, odd count: 3 values -> pad 2 (discriminates 3-vs-4)
            EventBuilder b = new EventBuilder(0x107, DataType.SHORT16, 7);
            b.getEvent().appendShortData(new short[]{Short.MIN_VALUE, -1, 3});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // shorts, even count: pad 0
            EventBuilder b = new EventBuilder(0x108, DataType.USHORT16, 8);
            b.getEvent().appendShortData(new short[]{0, 1, -1, 0x7fff});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        // char banks with tails of 1..3 pad bytes plus the aligned case
        for (int len = 5; len <= 8; len++) {
            EventBuilder b = new EventBuilder(0x109, DataType.CHAR8, len);
            byte[] data = new byte[len];
            for (int i = 0; i < len; i++) data[i] = (byte) (0x80 + i * 17);
            b.getEvent().appendByteData(data);
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // uchar extremes
            EventBuilder b = new EventBuilder(0x10a, DataType.UCHAR8, 10);
            b.getEvent().appendByteData(new byte[]{0, 1, (byte) 0x7f, (byte) 0x80, (byte) 0xff});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // string array under the \4 termination rule
            EventBuilder b = new EventBuilder(0x10b, DataType.CHARSTAR8, 11);
            b.getEvent().appendStringData(new String[]{"hello", "world", "pad-test-x"});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // unknown32: raw bytes as stored, never swapped
            EventBuilder b = new EventBuilder(0x10c, DataType.UNKNOWN32, 12);
            byte[] raw = new byte[32];
            for (int i = 0; i < 32; i++) raw[i] = (byte) i;
            b.getEvent().setRawBytes(raw);
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // composite items covering N/n/m multipliers.
          // Finding F1: single-element parenthesized formats like n(S) crash
          // the Java write path — groups here always carry two elements.
            CompositeData.Data d1 = new CompositeData.Data();
            d1.addN(2);
            d1.addInt(-5); d1.addFloat(1.5f);
            d1.addInt(0x7fffffff); d1.addFloat(-0.0f);
            CompositeData cd1 = new CompositeData("N(I,F)", 0x21, d1, 0x22, 1, ByteOrder.BIG_ENDIAN);

            CompositeData.Data d2 = new CompositeData.Data();
            d2.addn((short) 3);
            d2.addShort((short) -1); d2.addInt(10);
            d2.addShort((short) 0);  d2.addInt(11);
            d2.addShort((short) 7);  d2.addInt(12);
            CompositeData cd2 = new CompositeData("n(S,I)", 0x23, d2, 0x24, 2, ByteOrder.BIG_ENDIAN);

            CompositeData.Data d3 = new CompositeData.Data();
            d3.addm((byte) 2);
            d3.addChar((byte) 0x41); d3.addDouble(-0.0);
            d3.addChar((byte) 0xff); d3.addDouble(Double.longBitsToDouble(0x7ff8000000000001L));
            CompositeData cd3 = new CompositeData("m(C,D)", 0x25, d3, 0x26, 3, ByteOrder.BIG_ENDIAN);

            EventBuilder b = new EventBuilder(0x10d, DataType.COMPOSITE, 13);
            b.getEvent().appendCompositeData(new CompositeData[]{cd1, cd2, cd3});
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // deep nesting: bank -> bank -> segment -> tagsegment leaf chain
            EventBuilder b = new EventBuilder(0x10e, DataType.BANK, 14);
            EvioBank inner = new EvioBank(0x21, DataType.SEGMENT, 21);
            EvioSegment seg = new EvioSegment(0x31, DataType.TAGSEGMENT);
            EvioTagSegment tseg = new EvioTagSegment(0x41, DataType.INT32);
            tseg.appendIntData(new int[]{42, -42});
            b.addChild(b.getEvent(), inner);
            b.addChild(inner, seg);
            b.addChild(seg, tseg);
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        { // mixed container: bank of segments holding each leaf kind
            EventBuilder b = new EventBuilder(0x10f, DataType.SEGMENT, 15);
            EvioSegment s1 = new EvioSegment(0x51, DataType.USHORT16);
            s1.appendShortData(new short[]{(short) 0xffff});   // odd count in a segment
            EvioSegment s2 = new EvioSegment(0x52, DataType.FLOAT32);
            s2.appendFloatData(new float[]{Float.intBitsToFloat(0xff800001)}); // negative NaN pattern
            b.addChild(b.getEvent(), s1);
            b.addChild(b.getEvent(), s2);
            b.setAllHeaderLengths();
            events.add(b.getEvent());
        }
        return events.toArray(new EvioEvent[0]);
    }

    static void writeFile(String path, ByteOrder order, String dictionary,
                          EvioEvent firstEvent, EvioEvent[] events) throws Exception {
        File f = new File(path);
        EventWriter w = new EventWriter(
            f.getName(), f.getParent(), "",
            1, 0,
            1024 * 1024, 1000,
            order, dictionary,
            true, false,
            firstEvent, 1, 0, 1, 1,
            CompressionType.RECORD_UNCOMPRESSED, 0, 0, 2 * 1024 * 1024);
        for (EvioEvent ev : events) w.writeEvent(ev);
        w.close();
        System.out.println("wrote " + path);
    }

    static void writeV4File(String path, ByteOrder order, EvioEvent[] events) throws Exception {
        File f = new File(path);
        f.delete();   // EventWriterV4's plain constructor refuses overwriting
        EventWriterV4 w = new EventWriterV4(f.getName(), f.getParent(), "", 1, 0, order, null);
        for (EvioEvent ev : events) w.writeEvent(ev);
        w.close();
        System.out.println("wrote " + path);
    }

    static void writeBufferDump(String path, ByteOrder order, EvioEvent[] events) throws Exception {
        ByteBuffer buf = ByteBuffer.allocate(4 * 1024 * 1024);
        buf.order(order);
        EventWriter w = new EventWriter(buf);
        for (EvioEvent ev : events) w.writeEvent(ev);
        w.close();
        ByteBuffer result = w.getByteBuffer();
        byte[] out = new byte[result.remaining()];
        result.get(out);
        try (FileOutputStream fos = new FileOutputStream(path)) { fos.write(out); }
        System.out.println("wrote " + path + " (" + out.length + " bytes)");
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("Usage: java ValidationGen <output-dir>");
            System.exit(1);
        }
        String dir = args[0];
        new File(dir).mkdirs();
        EvioEvent[] events = buildEvents();

        String dict =
            "<xmlDict>\n" +
            "  <bank name=\"traps\" tag=\"0x101-0x10f\"/>\n" +
            "</xmlDict>";
        EventBuilder feb = new EventBuilder(0x201, DataType.INT32, 99);
        feb.getEvent().appendIntData(new int[]{7, 8, 9});
        feb.setAllHeaderLengths();

        writeFile(dir + "/val_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, events);
        writeFile(dir + "/val_be.evio", ByteOrder.BIG_ENDIAN, null, null, events);

        // Composite-free variants: finding F5 — the C library segfaults
        // swapping composite banks in place, so the C canon tool proves its
        // byte-swap handling on these instead.
        EvioEvent[] noComposite = java.util.Arrays.stream(events)
            .filter(ev -> ev.getHeader().getTag() != 0x10d)
            .toArray(EvioEvent[]::new);
        writeFile(dir + "/val_be_nocomp.evio", ByteOrder.BIG_ENDIAN, null, null, noComposite);
        writeV4File(dir + "/val_v4_be_nocomp.evio", ByteOrder.BIG_ENDIAN, noComposite);
        writeFile(dir + "/val_dict_first_le.evio", ByteOrder.LITTLE_ENDIAN, dict, feb.getEvent(), events);
        writeV4File(dir + "/val_v4_le.evio", ByteOrder.LITTLE_ENDIAN, events);
        writeV4File(dir + "/val_v4_be.evio", ByteOrder.BIG_ENDIAN, events);
        writeBufferDump(dir + "/val_buffer_le.dump", ByteOrder.LITTLE_ENDIAN, events);
        System.out.println("events per file: " + events.length);
    }
}

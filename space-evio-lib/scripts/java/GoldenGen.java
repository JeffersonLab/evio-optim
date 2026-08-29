import org.jlab.coda.jevio.*;
import org.jlab.coda.hipo.CompressionType;
import org.jlab.coda.hipo.Writer;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * Java golden-set generator (the reference writers). Its twin,
 * src/utils/cpp/golden_gen.cpp, produces the same logical content per
 * case through the C++ writers, so PHASE1 gets write-path crosses for
 * free. Deterministic: fixed content, no timestamps, no randomness.
 *
 * Case coverage is described in space-evio-lib/golden_manifest/ and the
 * phase0 report. Finding F1 constrains composite formats (parenthesized
 * groups carry two or more elements).
 *
 * Usage: java GoldenGen <output-dir>
 */
public class GoldenGen {

    static String dir;

    // ---- the standard 18-event trap set (same logical content as the
    // ---- canon validation set, independently rebuilt here) ----

    static EvioEvent[] set18() throws EvioException {
        java.util.List<EvioEvent> events = new java.util.ArrayList<>();
        {
            EventBuilder b = new EventBuilder(0x101, DataType.UINT32, 1);
            b.getEvent().appendIntData(new int[]{0, 1, 0x7fffffff, 0x80000000, 0xffffffff});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x102, DataType.INT32, 2);
            b.getEvent().appendIntData(new int[]{Integer.MIN_VALUE, -1, 0, 1, Integer.MAX_VALUE});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x103, DataType.FLOAT32, 3);
            b.getEvent().appendFloatData(new float[]{
                0.0f, -0.0f,
                Float.intBitsToFloat(0x7fc00000), Float.intBitsToFloat(0x7fc00001),
                Float.POSITIVE_INFINITY, Float.NEGATIVE_INFINITY,
                Float.MIN_VALUE, 1.0f});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x104, DataType.DOUBLE64, 4);
            b.getEvent().appendDoubleData(new double[]{
                0.0, -0.0,
                Double.longBitsToDouble(0x7ff8000000000000L),
                Double.longBitsToDouble(0x7ff8000000000001L),
                Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY,
                Double.MIN_VALUE, 1.0});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x105, DataType.LONG64, 5);
            b.getEvent().appendLongData(new long[]{Long.MIN_VALUE, -1L, 0L, 1L, Long.MAX_VALUE});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x106, DataType.ULONG64, 6);
            b.getEvent().appendLongData(new long[]{0L, 1L, -1L, 0x8000000000000000L});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x107, DataType.SHORT16, 7);
            b.getEvent().appendShortData(new short[]{Short.MIN_VALUE, -1, 3});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x108, DataType.USHORT16, 8);
            b.getEvent().appendShortData(new short[]{0, 1, -1, 0x7fff});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        for (int len = 5; len <= 8; len++) {
            EventBuilder b = new EventBuilder(0x109, DataType.CHAR8, len);
            byte[] data = new byte[len];
            for (int i = 0; i < len; i++) data[i] = (byte) (0x80 + i * 17);
            b.getEvent().appendByteData(data);
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x10a, DataType.UCHAR8, 10);
            b.getEvent().appendByteData(new byte[]{0, 1, (byte) 0x7f, (byte) 0x80, (byte) 0xff});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x10b, DataType.CHARSTAR8, 11);
            b.getEvent().appendStringData(new String[]{"hello", "world", "pad-test-x"});
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x10c, DataType.UNKNOWN32, 12);
            byte[] raw = new byte[32];
            for (int i = 0; i < 32; i++) raw[i] = (byte) i;
            b.getEvent().setRawBytes(raw);
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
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
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x10e, DataType.BANK, 14);
            EvioBank inner = new EvioBank(0x21, DataType.SEGMENT, 21);
            EvioSegment seg = new EvioSegment(0x31, DataType.TAGSEGMENT);
            EvioTagSegment tseg = new EvioTagSegment(0x41, DataType.INT32);
            tseg.appendIntData(new int[]{42, -42});
            b.addChild(b.getEvent(), inner);
            b.addChild(inner, seg);
            b.addChild(seg, tseg);
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        {
            EventBuilder b = new EventBuilder(0x10f, DataType.SEGMENT, 15);
            EvioSegment s1 = new EvioSegment(0x51, DataType.USHORT16);
            s1.appendShortData(new short[]{(short) 0xffff});
            EvioSegment s2 = new EvioSegment(0x52, DataType.FLOAT32);
            s2.appendFloatData(new float[]{Float.intBitsToFloat(0xff800001)});
            b.addChild(b.getEvent(), s1);
            b.addChild(b.getEvent(), s2);
            b.setAllHeaderLengths(); events.add(b.getEvent());
        }
        return events.toArray(new EvioEvent[0]);
    }

    static EvioEvent deepNestEvent(int depth) throws EvioException {
        EventBuilder b = new EventBuilder(0x300, DataType.BANK, 30);
        BaseStructure parent = b.getEvent();
        for (int d = 0; d < depth - 1; d++) {
            EvioBank bank = new EvioBank(0x301 + d, DataType.BANK, 31 + d);
            b.addChild(parent, bank);
            parent = bank;
        }
        EvioBank leaf = new EvioBank(0x3ff, DataType.INT32, 99);
        leaf.appendIntData(new int[]{depth, -depth});
        b.addChild(parent, leaf);
        b.setAllHeaderLengths();
        return b.getEvent();
    }

    static EvioEvent intEvent(int tag, int num, int[] data) throws EvioException {
        EventBuilder b = new EventBuilder(tag, DataType.INT32, num);
        b.getEvent().appendIntData(data);
        b.setAllHeaderLengths();
        return b.getEvent();
    }

    static EvioEvent hugeEvent(int nInts) throws EvioException {
        int[] data = new int[nInts];
        for (int i = 0; i < nInts; i++) data[i] = (int) (i * 2654435761L);
        EventBuilder b = new EventBuilder(0x400, DataType.INT32, 40);
        b.getEvent().appendIntData(data);
        b.setAllHeaderLengths();
        return b.getEvent();
    }

    static final String DICT =
        "<xmlDict>\n" +
        "  <bank name=\"traps\" tag=\"0x101-0x10f\"/>\n" +
        "</xmlDict>";

    static EvioEvent firstEvent() throws EvioException {
        return intEvent(0x201, 99, new int[]{7, 8, 9});
    }

    // ---- writers ----

    static void writeV6(String name, ByteOrder order, String dict, EvioEvent first,
                        CompressionType compression, int recordBytes, int recordEvents,
                        long split, EvioEvent[] events) throws Exception {
        File f = new File(dir + "/" + name);
        f.delete();
        EventWriter w = new EventWriter(
            f.getName(), f.getParent(), "",
            1, split,
            recordBytes, recordEvents,
            order, dict,
            true, false,
            first, 1, 0, 1, 1,
            compression, compression == CompressionType.RECORD_UNCOMPRESSED ? 0 : 1, 0,
            Math.max(2 * recordBytes + 1024 * 1024, 4 * 1024 * 1024));
        for (EvioEvent ev : events) w.writeEvent(ev);
        w.close();
    }

    static void appendV6(String name, ByteOrder order, EvioEvent[] events) throws Exception {
        File f = new File(dir + "/" + name);
        EventWriter w = new EventWriter(
            f.getName(), f.getParent(), "",
            1, 0,
            1024 * 1024, 1000,
            order, null,
            false, true,
            null, 1, 0, 1, 1,
            CompressionType.RECORD_UNCOMPRESSED, 0, 0, 4 * 1024 * 1024);
        for (EvioEvent ev : events) w.writeEvent(ev);
        w.close();
    }

    static void writeV4(String name, ByteOrder order, EvioEvent[] events) throws Exception {
        writeV4(name, order, null, events);
    }

    static void writeV4(String name, ByteOrder order, String dict, EvioEvent[] events) throws Exception {
        File f = new File(dir + "/" + name);
        f.delete();   // EventWriterV4's plain constructor refuses overwriting
        EventWriterV4 w = new EventWriterV4(f.getName(), f.getParent(), "", 1, 0, order, dict);
        for (EvioEvent ev : events) w.writeEvent(ev);
        w.close();
    }

    static void writeEvwBuffer(String name, ByteOrder order, String dict, EvioEvent first,
                               EvioEvent[] events) throws Exception {
        ByteBuffer buf = ByteBuffer.allocate(64 * 1024 * 1024);
        buf.order(order);
        // The Java buffer-target EventWriter accepts a dictionary through its
        // constructor but has no firstEvent path (setFirstEvent throws
        // "cannot write first event to buffer") — capability hole for item 3.
        if (first != null) throw new IllegalArgumentException("Java buffer writer cannot carry a firstEvent");
        EventWriter w = (dict == null)
            ? new EventWriter(buf)
            : new EventWriter(buf, 4 * 1024 * 1024, 1000, dict, 1, CompressionType.RECORD_UNCOMPRESSED);
        for (EvioEvent ev : events) w.writeEvent(ev);
        w.close();
        ByteBuffer result = w.getByteBuffer();
        byte[] out = new byte[result.remaining()];
        result.get(out);
        try (FileOutputStream fos = new FileOutputStream(dir + "/" + name)) { fos.write(out); }
    }

    static void writeWriterFile(String name, ByteOrder order, boolean trailerIndex,
                                EvioEvent[] events) throws Exception {
        writeWriterFile(name, order, trailerIndex, org.jlab.coda.hipo.HeaderType.EVIO_FILE, events);
    }

    static void writeWriterFile(String name, ByteOrder order, boolean trailerIndex,
                                org.jlab.coda.hipo.HeaderType hType, EvioEvent[] events) throws Exception {
        File f = new File(dir + "/" + name);
        f.delete();
        Writer w = new Writer(hType, order,
                              1000, 4 * 1024 * 1024, null, null, 0,
                              CompressionType.RECORD_UNCOMPRESSED, trailerIndex);
        w.open(f.getPath());
        for (EvioEvent ev : events) {
            ByteBuffer bb = ByteBuffer.allocate(ev.getTotalBytes());
            bb.order(order);
            ev.write(bb);
            bb.flip();
            w.addEvent(bb);
        }
        w.close();
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("Usage: java GoldenGen <output-dir>");
            System.exit(1);
        }
        dir = args[0];
        new File(dir).mkdirs();

        EvioEvent[] s18 = set18();
        CompressionType NONE = CompressionType.RECORD_UNCOMPRESSED;
        int MB = 1024 * 1024;

        writeV6("basic_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, NONE, MB, 1000, 0, s18);
        writeV6("basic_be.evio", ByteOrder.BIG_ENDIAN, null, null, NONE, MB, 1000, 0, s18);
        writeV6("lz4_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, CompressionType.RECORD_COMPRESSION_LZ4, MB, 1000, 0, s18);
        writeV6("lz4best_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, CompressionType.RECORD_COMPRESSION_LZ4_BEST, MB, 1000, 0, s18);
        writeV6("gzip_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, CompressionType.RECORD_COMPRESSION_GZIP, MB, 1000, 0, s18);
        writeV6("dict_le.evio", ByteOrder.LITTLE_ENDIAN, DICT, null, NONE, MB, 1000, 0, s18);
        writeV6("first_le.evio", ByteOrder.LITTLE_ENDIAN, null, firstEvent(), NONE, MB, 1000, 0, s18);
        writeV6("dictfirst_le.evio", ByteOrder.LITTLE_ENDIAN, DICT, firstEvent(), NONE, MB, 1000, 0, s18);
        writeV6("manyrec_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, NONE, MB, 2, 0, s18);
        // Finding F9: file EventWriter.close() NPEs with zero events written —
        // the zero-event case goes through the hipo Writer instead.
        writeWriterFile("zeroev_le.evio", ByteOrder.LITTLE_ENDIAN, false, new EvioEvent[0]);
        writeV6("deepnest_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, NONE, MB, 1000, 0,
                new EvioEvent[]{deepNestEvent(12)});
        writeV6("hugeev_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, NONE, MB, 1000, 0,
                new EvioEvent[]{hugeEvent(10_000_000)});

        // append: base file then reopen in append mode with one more event
        writeV6("append_le.evio", ByteOrder.LITTLE_ENDIAN, null, null, NONE, MB, 1000, 0, s18);
        appendV6("append_le.evio", ByteOrder.LITTLE_ENDIAN, new EvioEvent[]{deepNestEvent(3)});

        // splitting: 60 int events, tiny records, split threshold well below total
        EvioEvent[] many = new EvioEvent[200];
        for (int i = 0; i < 200; i++) many[i] = intEvent(0x500, i & 0xff, new int[]{i, i * i, -i});
        for (File old : new File(dir).listFiles((d, n) -> n.startsWith("split_le_"))) old.delete();
        writeV6("split_le_%d.evio", ByteOrder.LITTLE_ENDIAN, null, null, NONE, 4096, 10, 2048, many);

        writeV4("v4_le.evio", ByteOrder.LITTLE_ENDIAN, s18);
        writeV4("v4_be.evio", ByteOrder.BIG_ENDIAN, s18);
        writeV4("v4dict_le.evio", ByteOrder.LITTLE_ENDIAN, DICT, s18);

        writeEvwBuffer("buffer_evw_le.dump", ByteOrder.LITTLE_ENDIAN, null, null, s18);
        writeEvwBuffer("buffer_evw_dict_le.dump", ByteOrder.LITTLE_ENDIAN, DICT, null, s18);

        writeWriterFile("writer_traileridx_le.evio", ByteOrder.LITTLE_ENDIAN, true, s18);
        writeWriterFile("writer_noidx_le.evio", ByteOrder.LITTLE_ENDIAN, false, s18);
        writeWriterFile("hipo_le.evio", ByteOrder.LITTLE_ENDIAN, true, org.jlab.coda.hipo.HeaderType.HIPO_FILE, s18);

        System.out.println("golden java generation done in " + dir);
    }
}

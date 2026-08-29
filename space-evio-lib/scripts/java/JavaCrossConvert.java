import org.jlab.coda.jevio.*;
import org.jlab.coda.hipo.Writer;
import org.jlab.coda.hipo.HeaderType;
import org.jlab.coda.hipo.CompressionType;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * Minimal faithful evio4→evio6 container converter through the Java
 * library, used for phase0 validation 4. Exists because Evio6Converter
 * drops the last event and strips bank headers (finding F14).
 * Reads events sequentially with the stock EvioReader (no
 * getEventCount pre-scan), writes complete event bytes into v6 records
 * with the hipo Writer, propagating the source byte order.
 *
 * Usage: java JavaCrossConvert <input> <output>
 */
public class JavaCrossConvert {
    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            System.err.println("Usage: java JavaCrossConvert <input> <output>");
            System.exit(2);
        }
        EvioReader reader = new EvioReader(new File(args[0]), false, true);
        ByteOrder order = reader.getByteOrder();
        Writer writer = new Writer(HeaderType.EVIO_FILE, order, 10000, 8 * 1024 * 1024,
                                   null, null, 0, CompressionType.RECORD_UNCOMPRESSED, false);
        writer.open(args[1]);
        long count = 0;
        EvioEvent event;
        // parseNextEvent, not nextEvent: an unparsed container writes only
        // its header (no children are attached before parsing).
        while ((event = reader.parseNextEvent()) != null) {
            ByteBuffer bb = ByteBuffer.allocate(event.getTotalBytes());
            bb.order(order);
            event.write(bb);
            bb.flip();
            writer.addEvent(bb);
            count++;
        }
        writer.close();
        reader.close();
        System.out.println("converted events: " + count);
    }
}

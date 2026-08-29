// Step 0 access proof: read the first ~100 events of an SRO file with the
// stock EvioReader and print count + first-event tag. Never calls
// getEventCount() — on the sequential v4 path it pre-scans the whole file.
#include <iostream>
#include "EvioReader.h"

int main(int argc, char** argv) {
    const char* path = argc > 1 ? argv[1] : "/data/sro_boyarinov_data_2026/sro_000791.evio.00000";
    evio::EvioReader reader(path);
    std::cout << "evio version: " << reader.getEvioVersion()
              << ", byte order: " << reader.getByteOrder().getName() << std::endl;
    int count = 0;
    uint16_t firstTag = 0;
    while (count < 100) {
        auto event = reader.parseNextEvent();
        if (!event) break;
        if (count == 0) firstTag = event->getHeader()->getTag();
        count++;
    }
    std::cout << "events read: " << count << ", first event tag: 0x"
              << std::hex << firstTag << std::dec << std::endl;
    return count > 0 ? 0 : 1;
}

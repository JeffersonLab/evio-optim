// Quick measurement for the plan deck: stock EvioReader sequential
// parseNextEvent over the SRO file. Reports events, bytes and MB/s.
// Usage: bench_scan <file> <max_events>
#include <chrono>
#include <cstdint>
#include <iostream>
#include "eviocc.h"

using namespace evio;

int main(int argc, char* argv[]) {
    if (argc < 3) { std::cerr << "usage: bench_scan <file> <max_events>\n"; return 1; }
    std::string path = argv[1];
    long maxEvents = atol(argv[2]);

    auto t0 = std::chrono::steady_clock::now();
    EvioReader reader(path);
    long events = 0;
    uint64_t bytes = 0;
    uint64_t tagSum = 0;   // consume something so the parse cannot be elided
    std::shared_ptr<EvioEvent> event;
    while (events < maxEvents && (event = reader.parseNextEvent())) {
        ++events;
        bytes += event->getTotalBytes();
        tagSum += event->getHeader()->getTag();
    }
    auto t1 = std::chrono::steady_clock::now();
    double secs = std::chrono::duration<double>(t1 - t0).count();
    std::cout << "events=" << events << " bytes=" << bytes
              << " tagSum=" << tagSum
              << " wall_s=" << secs
              << " MB/s=" << (bytes / 1e6) / secs << std::endl;
    return 0;
}

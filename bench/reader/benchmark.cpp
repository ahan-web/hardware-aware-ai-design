#include "reader.hpp"
#include "tiles.hpp"

#include <algorithm>
#include <chrono>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string_view>
#include <utility>

using namespace reader;

struct Input {
    std::string_view name;
    Rows rows;
    Bytes reference;
    int passes;
    int repeats;
};

static Input synthetic(std::string_view name, std::size_t width, std::size_t height,
                       std::size_t stride, int passes, int repeats) {
    Bytes reference(width * height);
    Bytes storage(stride * height, 0xee);
    for (std::size_t i = 0; i < reference.size(); ++i) {
        reference[i] = static_cast<std::uint8_t>(i * 37 + i / 251);
        storage[i / width * stride + i % width] = reference[i];
    }
    return {name, Rows(std::make_shared<const Bytes>(std::move(storage)), width, height, stride),
            std::move(reference), passes, repeats};
}

static void verify(const Input& input) {
    const auto& [name, rows, reference, passes, repeats] = input;
    if (passes <= 0 || repeats < 8 || repeats % 8 != 0)
        throw std::invalid_argument("invalid passes or warm-up length");
    if (rows.size() > std::numeric_limits<std::uint64_t>::max() / 255 / passes / repeats)
        throw std::overflow_error("batch sum could overflow");
    Bytes packed(rows.size());
    rows.pack(packed);
    if (packed != reference)
        throw std::runtime_error("packed byte mismatch");
    for (std::size_t i = 0, y = 0; i < reference.size(); ++y) {
        const auto line = rows.row(y);
        if (!std::ranges::equal(line, View(reference).subspan(i, line.size())))
            throw std::runtime_error("direct byte mismatch");
        i += line.size();
    }
    const auto expected = std::accumulate(reference.begin(), reference.end(), std::uint64_t{0});
    if (sum_packed(packed) != expected || rows.sum_direct() != expected)
        throw std::runtime_error("sum mismatch");
}

static std::uint64_t batch(const Input& input, bool direct, Bytes& scratch, int count) {
    std::uint64_t total = 0;
    for (int i = 0; i < count; ++i) {
        if (!direct)
            input.rows.pack(scratch);
        for (int pass = 0; pass < input.passes; ++pass)
            total += direct ? input.rows.sum_direct() : sum_packed(scratch);
    }
    return total;
}

static void measure_pair(const Input& input, Bytes& scratch, int pair) {
    using namespace std::chrono;
    const auto expected = sum_packed(input.reference) * input.passes;
    const auto warm = input.repeats / 8;
    std::int64_t ns[2]{};
    for (int order = 0; order < 2; ++order) {
        const bool direct = (pair + order) % 2 == 0;
        if (batch(input, direct, scratch, warm) != expected * warm)
            throw std::runtime_error("warm-up mismatch");
        const auto start = steady_clock::now();
        const auto total = batch(input, direct, scratch, input.repeats);
        const auto stop = steady_clock::now();
        ns[direct] = duration_cast<nanoseconds>(stop - start).count();
        if (total != expected * input.repeats || ns[direct] <= 0)
            throw std::runtime_error("invalid batch");
    }
    std::cout << input.name << ',' << pair << ',' << (pair % 2 ? "AB" : "BA")
              << ',' << input.repeats << ',' << expected * input.repeats
              << ',' << ns[0] << ',' << ns[1] << '\n';
}

int main(int argc, char** argv) {
    const std::string_view mode = argc > 1 ? argv[1] : "";
    if (argc > 2 || (argc == 2 && mode != "--check" && mode != "--control"))
        return 2;
    // Stack tile-a and tile-b vertically, retaining the original padding.
    const Input inputs[] = {
        {"tiles", Rows(std::make_shared<const Bytes>(tiles_direct), 3, 6, 5),
         tiles_packed, 1, 2'000'000},
        synthetic("wide", 1001, 1024, 1024, 1, 128),
        synthetic("narrow", 17, 4096, 64, 1, 1024),
        synthetic("reuse", 17, 4096, 64, 8, 128),
    };
    for (const auto& input : inputs)
        verify(input);
    const auto& narrow = inputs[2];
    const Input reuse{"reuse", narrow.rows, narrow.reference, 8, narrow.repeats};
    verify(reuse);
    if (mode == "--check")
        return 0;
    std::cout << "input,pair,order,repeats,checksum,pack_ns,direct_ns\n";
    if (mode == "--control") {
        // Same source, scratch and repetitions. Cross scan order with AB/BA.
        Bytes scratch(narrow.rows.size());
        for (int pair = 1; pair <= 12; ++pair) {
            const bool single_first = (pair - 1) % 4 < 2;
            measure_pair(single_first ? narrow : reuse, scratch, pair);
            measure_pair(single_first ? reuse : narrow, scratch, pair);
        }
    } else {
        for (const auto& input : inputs) {
            Bytes scratch(input.rows.size());
            for (int pair = 1; pair <= 12; ++pair)
                measure_pair(input, scratch, pair);
        }
    }
}

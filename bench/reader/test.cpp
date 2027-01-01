#include "reader.hpp"

#include <algorithm>
#include <utility>
#include <iostream>
#include <limits>
#include <stdexcept>

using namespace reader;

static void check(bool valid) {
    if (!valid)
        throw std::runtime_error("reader check failed");
}

template<class Error, class F>
static void rejects(F f) {
    try {
        f();
    } catch (const Error&) {
        return;
    }
    throw std::runtime_error("invalid input accepted");
}

static void lifetime() {
    Bytes packed(4);
    std::weak_ptr<const Bytes> loan;
    {
        auto data = std::make_shared<const Bytes>(Bytes{0, 255, 99, 7, 8});
        loan = data;
        Rows rows(data, 2, 2, 3);
        data.reset();
        check(!loan.expired());
        const View last = rows.row(1);
        rows.pack(packed);
        check(last.front() == 7 && rows.sum_direct() == 270);
    }
    check(loan.expired());
    check(packed == Bytes{0, 255, 7, 8} && sum_packed(packed) == 270);
}

static void boundaries() {
    auto data = std::make_shared<Bytes>(Bytes{0, 1, 2, 99, 3, 4});
    const auto max = std::numeric_limits<std::size_t>::max();
    rejects<std::invalid_argument>([] { Rows(nullptr, 1, 1, 1); });
    rejects<std::invalid_argument>([&] { Rows(data, 0, 2, 2); });
    rejects<std::invalid_argument>([&] { Rows(data, 2, 0, 2); });
    rejects<std::invalid_argument>([&] { Rows(data, 2, 2, 1); });
    rejects<std::out_of_range>([&] { Rows(data, 2, 2, 3, 2); });
    rejects<std::out_of_range>([&] { Rows(data, 2, 2, max); });
    rejects<std::out_of_range>([&] { Rows(data, 2, max, 2); });
    rejects<std::out_of_range>([&] { Rows(data, max, 1, max); });
    rejects<std::out_of_range>([&] { Rows(data, 1, 1, 1, max); });
    check(Rows(data, 1, 1, max, 5).sum_direct() == 4);
    Rows rows(data, 2, 2, 3, 1);
    rejects<std::out_of_range>([&] { (void)rows.row(2); });
    rejects<std::out_of_range>([&] { (void)rows.row(max); });
    rejects<std::invalid_argument>([&] { Rows(data, 3, 2, 3).pack(*data); });
    for (auto length : {3, 5}) {
        Bytes out(length, 77);
        rejects<std::invalid_argument>([&] { rows.pack(out); });
        check(out == Bytes(length, 77));
    }
    // A wrong but in-bounds pitch still needs a reference.
    Rows wrong(data, 2, 2, 2, 1);
    check(std::ranges::equal(wrong.row(0), rows.row(0)));
    check(!std::ranges::equal(wrong.row(1), rows.row(1)));
}

static void tails() {
    for (std::size_t width : {1, 3, 15, 16, 17, 31, 32, 33, 255}) {
        for (std::size_t padding : {0, 1, 7}) {
            for (std::size_t offset = 0; offset < 16; ++offset) {
                const auto stride = width + padding;
                Bytes reference(width * 3);
                for (std::size_t i = 0; i < reference.size(); ++i)
                    reference[i] = static_cast<std::uint8_t>(i * 37);
                for (auto fill : {0, 255}) {
                    Bytes raw(offset + 2 * stride + width, fill);
                    for (std::size_t i = 0; i < reference.size(); ++i)
                        raw[offset + i / width * stride + i % width] = reference[i];
                    Rows rows(std::make_shared<const Bytes>(std::move(raw)),
                              width, 3, stride, offset);
                    Bytes packed(rows.size());
                    rows.pack(packed);
                    check(packed == reference);
                    for (std::size_t y = 0; y < 3; ++y)
                        check(std::ranges::equal(rows.row(y), View(reference).subspan(y * width, width)));
                    check(rows.sum_direct() == sum_packed(reference));
                }
            }
        }
    }
}

int main() {
    lifetime();
    boundaries();
    tails();
    const auto large = std::make_shared<const Bytes>(17'000'000, 255);
    check(Rows(large, large->size(), 1, large->size()).sum_direct() == 4'335'000'000ULL);
    check(sum_packed(*large) == 4'335'000'000ULL);
    std::cout << "Reader checks passed.\n";
}

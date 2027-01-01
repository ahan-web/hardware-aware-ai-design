#include "reader.hpp"

#include <algorithm>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <utility>

namespace reader {

Rows::Rows(std::shared_ptr<const Bytes> owner, std::size_t width, std::size_t height,
           std::size_t stride, std::size_t offset)
    : owner_(std::move(owner)), width_(width), height_(height),
      stride_(stride), offset_(offset) {
    if (!owner_ || !width || !height || stride < width)
        throw std::invalid_argument("invalid storage or shape");

    // Prove the last byte fits before multiplying. Final padding is optional.
    const auto n = owner_->size();
    if (offset > n || width > n - offset || height - 1 > (n - offset - width) / stride)
        throw std::out_of_range("row outside storage");
}

View Rows::row(std::size_t y) const & {
    if (y >= height_)
        throw std::out_of_range("invalid row");
    return View(*owner_).subspan(offset_ + y * stride_, width_);
}

void Rows::pack(Bytes& destination) const {
    if (&destination == owner_.get() || destination.size() != size())
        throw std::invalid_argument("need separate, exact-size destination");
    for (std::size_t y = 0; y < height_; ++y)
        std::ranges::copy(row(y), destination.data() + y * width_);
}

static void check_sum_size(std::size_t size) {
    if (size > std::numeric_limits<std::uint64_t>::max() / 255)
        throw std::overflow_error("byte sum could overflow");
}

std::uint64_t sum_packed(View bytes) {
    check_sum_size(bytes.size());
    return std::accumulate(bytes.begin(), bytes.end(), std::uint64_t{0});
}

std::uint64_t Rows::sum_direct() const {
    check_sum_size(size());
    std::uint64_t sum = 0;
    for (std::size_t y = 0; y < height_; ++y) {
        const auto bytes = row(y);
        sum = std::accumulate(bytes.begin(), bytes.end(), sum);
    }
    return sum;
}

} // namespace reader

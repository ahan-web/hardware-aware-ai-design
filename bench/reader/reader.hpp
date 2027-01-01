#pragma once

#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>
#include <vector>

namespace reader {

using Bytes = std::vector<std::uint8_t>;
using View = std::span<const std::uint8_t>;

class Rows {
public:
    // The producer must stop writing before handoff, including through aliases.
    Rows(std::shared_ptr<const Bytes> owner, std::size_t width, std::size_t height,
         std::size_t stride, std::size_t offset = 0);

    // A borrowed row expires with the last owner of this storage.
    View row(std::size_t y) const &;
    View row(std::size_t) const && = delete;
    std::size_t size() const { return width_ * height_; }
    void pack(Bytes& destination) const;
    std::uint64_t sum_direct() const;

private:
    const std::shared_ptr<const Bytes> owner_;
    std::size_t width_, height_, stride_, offset_;
};

std::uint64_t sum_packed(View bytes);

} // namespace reader

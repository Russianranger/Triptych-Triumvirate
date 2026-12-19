#pragma once

#include "fixed_memory_hash_set.h"
#include "item_data.h"
#include "memory_mapped_file.h"
#include <charconv>
#include <chrono>
#include <filesystem>
#include <limits>
#include <stdexcept>
#include <string_view>

// The on-disk layout is three uint32 fields, a sparse ID-to-offset table,
// then one ItemData per database row. Keep all arithmetic wide until checked.
namespace EQ::ItemCache {
	using Index = FixedMemoryHashSet<ItemData>;

	inline uint64 Number(const char *value) {
		if (!value || !*value) throw std::runtime_error("Missing item count or ID");
		const std::string_view input(value);
		uint64 number = 0;
		const auto end = input.data() + input.size();
		const auto parsed = std::from_chars(input.data(), end, number);
		if (parsed.ec != std::errc{} || parsed.ptr != end) {
			throw std::runtime_error("Invalid item count or ID: " + std::string(input));
		}
		return number;
	}

	inline uint32 Payload(uint64 rows, uint64 highest) {
		constexpr uint64 limit = (std::numeric_limits<uint32>::max)() - MemoryMappedFile::HeaderSize();
		const auto reject = [&]() {
			throw std::runtime_error("Invalid item cache dimensions: rows=" + std::to_string(rows) +
				", highest ID=" + std::to_string(highest) + ", payload limit=" + std::to_string(limit));
		};
		if (!rows || highest >= UINT32_MAX || rows > highest + 1) reject();
		const uint64 bytes = (highest + 4) * sizeof(uint32) + rows * sizeof(ItemData);
		if (bytes > limit) {
			throw std::runtime_error("Item cache requires " + std::to_string(bytes) + " bytes for " +
				std::to_string(rows) + " rows, highest ID " + std::to_string(highest) +
				". Sparse IDs or the item layout exceed the file format");
		}
		return static_cast<uint32>(bytes);
	}

	// Validate before constructing an index, whose normal reader trusts the
	// embedded offset count. SQL loads rows in ascending order.
	inline void Validate(MemoryMappedFile &file) {
		if (file.Size() != file.PayloadCapacity() || file.Size() < 3 * sizeof(uint32)) {
			throw std::runtime_error("Wrong item file length");
		}
		const auto *header = static_cast<const uint32 *>(file.Get());
		const auto slots = header[0], capacity = header[1], loaded = header[2];
		if (!slots || loaded != capacity || Payload(loaded, slots - 1) != file.Size()) {
			throw std::runtime_error("Stale or incomplete item cache");
		}
		Index index(static_cast<uint8 *>(file.Get()), file.Size());
		uint32 found = 0;
		for (uint32 id = 0; id < slots; ++id) {
			const auto offset = header[3 + id];
			if (offset == UINT32_MAX) continue;
			if (offset != found || offset >= loaded || index.at(id).ID != id) {
				throw std::runtime_error("Bad item cache offset for ID " + std::to_string(id));
			}
			++found;
		}
		if (found != loaded || !index.exists(slots - 1)) {
			throw std::runtime_error("Item index disagrees with database dimensions");
		}
	}

	// The caller holds the items IPC lock. A failed writer never truncates
	// the active file. Close both candidate views before renaming on Windows.
	template<typename Populate>
	void Publish(const std::filesystem::path &active, uint64 rows, uint64 highest, Populate populate) {
		const auto size = Payload(rows, highest);
		auto candidate = active;
		candidate += ".building-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count());
		auto dir = active.parent_path();
		if (dir.empty()) dir = ".";
		const auto available = std::filesystem::space(dir).available;
		if (available < uint64(size) + MemoryMappedFile::HeaderSize()) {
			throw std::runtime_error("Insufficient space to stage " + std::to_string(size) + " bytes of item data");
		}
		try {
			{
				MemoryMappedFile out(candidate.string(), size);
				out.ZeroFile();
				populate(static_cast<uint8 *>(out.Get()), size, uint32(rows), uint32(highest));
				out.Flush();
			}
			{
				MemoryMappedFile check(candidate.string());
				Validate(check);
				const auto *h = static_cast<const uint32 *>(check.Get());
				if (h[1] != rows || h[0] != highest + 1) throw std::runtime_error("Item snapshot changed");
			}
			std::filesystem::rename(candidate, active);
		} catch (...) {
			std::error_code ignored;
			std::filesystem::remove(candidate, ignored);
			throw;
		}
	}
}

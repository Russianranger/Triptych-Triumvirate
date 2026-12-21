#pragma once
#include <algorithm>
#include <vector>
#include "cppunit/cpptest.h"
#include "../common/item_cache.h"

class ItemCacheTest : public Test::Suite {
public:
	ItemCacheTest() {
		TEST_ADD(ItemCacheTest::DimensionChecks);
		TEST_ADD(ItemCacheTest::GrowthAndRecovery);
		TEST_ADD(ItemCacheTest::SparseGrowth);
	}

private:
	using Index = EQ::ItemCache::Index;
	static bool Reject(uint64 count, uint64 highest) {
		try { EQ::ItemCache::Payload(count, highest); }
		catch (const std::exception &) { return true; }
		return false;
	}

	void DimensionChecks() {
		TEST_ASSERT(Reject(0, 0));
		TEST_ASSERT(Reject(12, 10));
		TEST_ASSERT(Reject(1, UINT32_MAX));
		TEST_ASSERT(Reject(UINT64_MAX, 12));
		TEST_ASSERT(Reject(1, 1100000000));
		TEST_ASSERT(EQ::ItemCache::Payload(3, 20) == Index::estimated_size(3, 20));
	}

	void SparseGrowth() {
		const std::string path = "sparse-growth.bin";
		std::vector<uint32> ids{5, 1000005, 2000005};
		auto rebuild = [&]() {
			EQ::ItemCache::Publish(path, ids.size(), ids.back(), [&](uint8 *data, uint32 size, uint32 rows, uint32 high) {
				Index index(data, size, rows, high);
				EQ::ItemData item{};
				for (auto id : ids) {
					item.ID = id;
					item.OriginalID = id;
					index.insert(id, item);
				}
			});
			EQ::MemoryMappedFile file(path);
			EQ::ItemCache::Validate(file);
			Index index(static_cast<uint8 *>(file.Get()), file.Size());
			TEST_ASSERT(index.size() == ids.size() && index.max_key() == ids.back());
			for (auto id : ids) {
				TEST_ASSERT(index.at(id).OriginalID == id);
			}
			TEST_ASSERT(!index.exists(4) && !index.exists(ids.back() + 1));
			TEST_ASSERT(index.exists(700) == (ids.size() == 20003));
		};

		rebuild();
		for (uint32 i = 1; i <= 10000; ++i) ids.push_back(2000005 + i);
		rebuild();
		for (uint32 i = 100; i < 10100; ++i) ids.push_back(i);
		std::sort(ids.begin(), ids.end());
		rebuild(); // fill gaps with the same high ID
		ids = {5, 1000005, 2000005};
		rebuild();
		TEST_ASSERT(std::filesystem::remove(path));
	}

	void GrowthAndRecovery() {
		const std::string name = "item-cache-test.bin";
		auto publish = [&](uint32 max, uint32 script, bool damage) {
			EQ::ItemCache::Publish(name, 2, max, [&](uint8 *data, uint32 size, uint32 rows, uint32 highest) {
				Index table(data, size, rows, highest);
				EQ::ItemData item{};
				item.ID = 5;
				item.ScriptFileID = script;
				table.insert(item.ID, item);
				item.ID = highest;
				table.insert(item.ID, item);
				if (damage) reinterpret_cast<uint32 *>(data)[3 + highest] = 0;
			});
		};
		auto check = [&](uint32 max, uint32 script) {
			EQ::MemoryMappedFile mapping(name);
			EQ::ItemCache::Validate(mapping);
			Index table(static_cast<uint8 *>(mapping.Get()), mapping.Size());
			TEST_ASSERT(table.at(5).ScriptFileID == script);
			TEST_ASSERT(table.at(max).ID == max && !table.exists(max + 1));
			TEST_ASSERT(!table.exists(4));
			TEST_ASSERT(std::filesystem::file_size(name) == EQ::MemoryMappedFile::HeaderSize() + Index::estimated_size(2, max));
		};
		publish(10, 8, false);
		check(10, 8);
		publish(10, 0, false);
		check(10, 0);
		publish(10100, 7, false);
		bool failed = false;
		try { publish(20, 1, true); } catch (const std::exception &) { failed = true; }
		TEST_ASSERT(failed);
		check(10100, 7);
		failed = false;
		try {
			EQ::ItemCache::Publish(name, 3, 100, [](uint8 *, uint32, uint32, uint32) {
				throw std::runtime_error("simulated interrupted read");
			});
		} catch (const std::exception &) { failed = true; }
		TEST_ASSERT(failed);
		check(10100, 7);
		publish(10, 8, false);
		check(10, 8);
		TEST_ASSERT(std::filesystem::remove(name));
	}
};

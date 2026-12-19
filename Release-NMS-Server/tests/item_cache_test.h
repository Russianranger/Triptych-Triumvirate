#pragma once
#include "cppunit/cpptest.h"
#include "../common/item_cache.h"

class ItemCacheTest : public Test::Suite {
public:
	ItemCacheTest() {
		TEST_ADD(ItemCacheTest::DimensionChecks);
		TEST_ADD(ItemCacheTest::GrowthAndRecovery);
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

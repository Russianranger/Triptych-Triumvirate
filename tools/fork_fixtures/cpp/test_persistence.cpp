// Run the server snapshot and cache functions against a deterministic store.
// See test_release_repairs.py for separate InnoDB rollback coverage.
#include <algorithm>
#include <cstdint>
#include <ctime>
#include <iostream>
#include <set>
#include <string>
#include <tuple>
#include <unordered_set>
#include <vector>

using uint32 = uint32_t;
namespace fmt { template<class... T> std::string format(std::string f, T...) { return f; } }
namespace Strings { std::string Join(const std::vector<uint32>&, const char*) { return {}; } }
namespace Chat { enum { Red }; }
namespace BotPersistence { constexpr bool SavePetSnapshots = false; }
#define LogError(...) ((void)0)
#define LogDataBuckets(...) ((void)0)
#define RuleB(...) true
struct Result {
	bool ok = true;
	bool Success() { return ok; }
	int RowCount() { return 6; }
};
struct Bot {
	uint32 id;
	Bot *GetBotOwner() { return this; }
	uint32 GetBotID() { return id; }
	void SetBotID(uint32 n) { id = n; }
	void Message(int, const char*, const char*, const char*) {}
	const char *GetCleanName() { return "test"; }
	bool SavePet() { return false; }
	bool Save();
};
struct Store {
	int reject = -1, staged = 0, committed = 0;
	bool write(int section) {
		staged &= ~(1 << section); // replacement delete
		if (section == reject) return false;
		staged |= 1 << section;
		return true;
	}
	bool SaveNewBot(Bot*, uint32 &id) { id = 71; return write(0); }
	bool SaveBot(Bot*) { return write(0); }
	bool SaveBuffs(Bot*) { return write(1); }
	bool SaveTimers(Bot*) { return write(2); }
	bool SaveStance(Bot*) { return write(3); }
	bool SaveBotSettings(Bot*) { return write(4); }
	bool SaveBotBlockedBuffs(Bot*) { return write(5); }
};
struct Database {
	Store botdb;
	bool active = false, failed = false;
	Result QueryDatabase(std::string) { return {}; }
	Result TransactionBeginStrict() { active = true; botdb.staged = botdb.committed; return {}; }
	Result TransactionCommitStrict() { active = false; botdb.committed = botdb.staged; return {}; }
	void TransactionRollbackStrict() { active = false; botdb.staged = botdb.committed; }
	bool TransactionStrictActive() { return active; }
	bool TransactionStrictFailed() { return failed; }
	void TransactionFailStrict() { if (active) failed = true; }
} database;

struct DataBucketKey {
	std::string key;
	uint32 character_id = 0, account_id = 0, bot_id = 0, npc_id = 0, zone_id = 0, instance_id = 0;
};
struct Bucket : DataBucketKey {
	uint32 id = 0, expires = 0;
	std::string key_, value;
};
namespace DataBucketsRepository {
	using DataBuckets = Bucket;
	Bucket saved;
	bool refuse = false;
	uint32 UpdateOne(Database&, Bucket b) {
		if (refuse || saved.value == b.value) return 0;
		saved = b;
		return 1;
	}
	Bucket FindOne(Database&, uint32) { return saved; }
	Bucket InsertOne(Database&, Bucket b) {
		if (refuse) return {};
		b.id = 78;
		return saved = b;
	}
}
namespace DataBucketLoadType { enum Type { Bot, Account, Client, Zone }; }
using Owner = std::tuple<DataBucketLoadType::Type, uint64_t, uint32_t>;
std::set<Owner> loaded;
std::vector<Bucket> g_data_bucket_cache, rows;
int reads = 0;
bool fail_query = false;
bool ReadBuckets(std::string, std::vector<Bucket>& output) {
	++reads;
	output = rows;
	return !fail_query;
}
struct DataBucket {
	static bool CanCache(const DataBucketKey &) { return true; }
	static bool CheckBucketMatch(const Bucket &, const DataBucketKey &);
	static void BulkLoadEntitiesToCache(DataBucketLoadType::Type, std::vector<uint32>);
	static void DeleteCachedBuckets(DataBucketLoadType::Type, uint32, uint32 = 0);
};

#include "persistence.inc"

void check(bool test, const char *message) {
	std::cout << (test ? "ok " : "FAIL ") << message << '\n';
	if (!test) std::exit(1);
}

int main() {
	auto &store = database.botdb;
	Bot bot{0};
	store.reject = 2;
	check(!bot.Save() && !bot.id && !database.active, "new bot id restored on timer failure");
	bot.id = 71;
	for (store.reject = 0; store.reject < 6; ++store.reject) {
		store.committed = 42;
		check(!bot.Save() && store.committed == 42 && !database.active, "section failure preserves prior bot snapshot");
	}
	store.reject = -1;
	check(bot.Save() && store.committed == 63, "retry commits all sections");

	DataBucketKey key{"ledger", 2};
	Bucket row{};
	row.key_ = key.key;
	row.character_id = 2;
	row.value = "artifact";
	auto &cache = g_data_bucket_cache;
	DataBucketsRepository::refuse = true;
	check(!Persist(key, row) && cache.empty(), "failed insert has no cache hit");
	DataBucketsRepository::refuse = false;
	check(Persist(key, row) && cache.size() == 1, "insert populates cache");
	row = cache.front();
	check(Persist(key, row) && cache.size() == 1, "unchanged row verified");
	DataBucketsRepository::refuse = true;
	row.value = "another";
	check(!Persist(key, row) && cache.empty(), "failed update invalidates old hit");
	DataBucketsRepository::refuse = false;
	database.active = true;
	check(Persist(key, row) && cache.empty(), "pending transaction invisible to cache");
	database.TransactionRollbackStrict();

	const auto client = DataBucketLoadType::Client;
	Bucket miss = row;
	miss.id = 0;
	cache.push_back(miss);
	rows = {row};
	DataBucket::BulkLoadEntitiesToCache(client, {2});
	check(reads == 1 && cache.size() == 1 && cache.front().id, "negative lookup does not imply complete preload");
	rows.clear();
	DataBucket::BulkLoadEntitiesToCache(client, {3, 3});
	DataBucket::BulkLoadEntitiesToCache(client, {2, 3});
	DataBucket::BulkLoadEntitiesToCache(client, {3, 2});
	check(reads == 2, "reversed owner order and empty preload require no repeat query");
	DataBucket::DeleteCachedBuckets(client, 2);
	fail_query = true;
	DataBucket::BulkLoadEntitiesToCache(client, {2});
	fail_query = false;
	DataBucket::BulkLoadEntitiesToCache(client, {2});
	check(reads == 4 && cache.empty(), "eviction and read failure permit a retry");
	DataBucket::BulkLoadEntitiesToCache(DataBucketLoadType::Bot, {2, 3});
	check(reads == 5, "bot and character scopes remain separate");
}

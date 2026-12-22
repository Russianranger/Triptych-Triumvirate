// F157: ReplaceZoneState and the repeats at the end of Zone::SaveZoneState, from
// zone/zone_save_state.cpp, with a stand-in database that keeps a transaction apart until it
// commits, can refuse statements and can end a transaction the way a collision does.
// run_fixtures.py copies both into zone_save.inc, with FakeClock and FakeSleep for the time.
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <format>
#include <string>
#include <vector>

typedef uint32_t uint32;
typedef int64_t int64;
namespace fmt { using std::format; }
namespace Strings { std::string Commify(int64 n) { return std::to_string(n); } }

long now_ms = 0;
struct FakeClock {
	typedef std::chrono::milliseconds duration;
	static std::chrono::milliseconds now() { return std::chrono::milliseconds(now_ms); }
};
void FakeSleep(std::chrono::milliseconds t) { now_ms += t.count(); }

struct Result {
	bool ok = true;
	uint32 error = 0;
	bool Success() const { return ok; }
	uint32 ErrorNumber() const { return error; }
	std::string ErrorMessage() const { return ok ? "" : std::format("#{}", error); }
};

struct Database {
	int stored = 7, work = 0;     // rows of the zone: committed, and in the open transaction
	bool open = false;
	bool next_row_locks = false, row_locks = false; // the level asked for, the level in use
	int  begins = 0, asked = 0;
	// what goes wrong
	int  collisions = 0;          // so many INSERTs end the transaction (error 1213)
	bool only_with_gap_locks = false; // the collisions need the default level
	bool statement_binlog = false;    // DELETE is refused at the other level (error 1665)
	int  bad_inserts = 0;             // refused, with the transaction still open
	int  bad_commits = 0;
	long insert_takes = 0;        // milliseconds
	bool lost = false;            // a zone without its old and its new rows was committed

	Result QueryDatabase(const std::string &sql)
	{
		if (sql == "SET TRANSACTION ISOLATION LEVEL READ COMMITTED") {
			++asked;
			next_row_locks = !open;
			return {!open, open ? 1568u : 0u};
		}
		if (sql == "DELETE FROM zone_state_spawns WHERE `zone_id` = 22 AND `instance_id` = 5" && open) {
			if (statement_binlog && row_locks) {
				return {false, 1665};
			}
			work = 0;
			return {};
		}
		return {false, 1064};
	}
	Result TransactionBegin()
	{
		++begins;
		if (open) {
			Commit(); // START TRANSACTION commits one that is still open
		}
		open = true;
		row_locks = next_row_locks;
		next_row_locks = false;
		work = stored;
		return {};
	}
	void Commit()
	{
		stored = work;
		lost = lost || !stored;
		open = false;
	}
	Result TransactionCommit()
	{
		if (!open || bad_commits-- > 0) {
			return {false, 2013};
		}
		Commit();
		return {};
	}
	void TransactionRollback() { open = false; }
	int Insert(int rows)
	{
		now_ms += insert_takes;
		if (!open) {
			return 0;
		}
		if (bad_inserts > 0) {
			--bad_inserts;
			return 0;
		}
		if (collisions > 0 && !(only_with_gap_locks && row_locks)) {
			--collisions;
			open = false; // the database has rolled it back
			return 0;
		}
		work += rows;
		return rows;
	}
} database;

struct ZoneStateSpawnsRepository {
	struct ZoneStateSpawns {};
	static std::string TableName() { return "zone_state_spawns"; }
	static int InsertMany(Database &db, const std::vector<ZoneStateSpawns> &s) { return db.Insert(s.size()); }
};
bool valid = true;
bool IsZoneStateValid(std::vector<ZoneStateSpawnsRepository::ZoneStateSpawns> &) { return valid; }

int errors = 0;
#define LogInfo(...) ((void) 0)
#define LogError(...) (++errors)

struct Zone {
	struct { int Int(int, int high) { return high; } } random;
	uint32 GetZoneID() { return 22; }
	uint32 GetInstanceID() { return 5; }
	void Save(std::vector<ZoneStateSpawnsRepository::ZoneStateSpawns> &spawns);
};

#include "zone_save.inc"

int fails = 0;
void check(const char *name, bool ok)
{
	printf("%s %s\n", ok ? "ok  " : "FAIL", name);
	fails += !ok;
}

void Save(Database db, int rows)
{
	database = db;
	errors = 0;
	std::vector<ZoneStateSpawnsRepository::ZoneStateSpawns> spawns(rows);
	Zone().Save(spawns);
}

int main()
{
	Save({}, 300);
	check("a zone replaces its state in one go", database.stored == 300 && database.begins == 1 && !errors && !database.open);

	Save({.collisions = 1000, .only_with_gap_locks = true}, 300);
	check("zones that stop together do not collide: the transaction locks rows only", database.stored == 300 && database.begins == 1);

	Save({.collisions = 3}, 300);
	check("a collision is repeated until it goes through", database.stored == 300 && database.begins == 4 && !errors);

	Save({.collisions = 3, .only_with_gap_locks = true, .statement_binlog = true}, 300);
	check("a database that refuses this level gets the default one, repeats included",
		database.stored == 300 && database.asked == 1 && database.begins == 5 && !errors);

	Save({.bad_inserts = 2}, 300);
	check("a refused insert is repeated, and the old state never goes missing", database.stored == 300 && database.begins == 3 && !database.lost && !errors);

	Save({.bad_commits = 1}, 300);
	check("a commit that fails is repeated", database.stored == 300 && database.begins == 2 && !errors && !database.lost);

	now_ms = 0;
	Save({.collisions = 1000}, 300);
	check("it gives up after ten attempts, with one error and the old state", database.stored == 7 && database.begins == 10 && errors == 1 && !database.open);
	check("within a second", now_ms < 1000);

	now_ms = 0;
	Save({.collisions = 1000, .insert_takes = 6000}, 300);
	check("a database that makes every attempt wait does not hold up the stop", database.begins == 2 && database.stored == 7 && errors == 1);

	valid = false;
	Save({}, 300);
	check("nothing worth saving clears the old state", database.stored == 0 && database.begins == 1 && !errors);
	valid = true;
	Save({}, 0);
	check("the same for an empty zone", database.stored == 0 && !errors);

	printf(fails ? "%d FAILED\n" : "all passed\n", fails);
	return fails != 0;
}

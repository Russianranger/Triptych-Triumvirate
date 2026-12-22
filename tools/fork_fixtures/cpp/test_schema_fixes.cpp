// F154: DatabaseUpdate::ApplyForkSchemaFixes from common/database/database_update.cpp
// with the real repair list (common/database/fork_schema_fixes.h) and a stand-in
// database. run_fixtures.py copies the function into schema_fixes.inc.
// tools/test_release_repairs.py runs the same statements on the release itself.
#include <cstdio>
#include <set>
#include <string>
#include <vector>
#include "fork_schema_fixes.h"

struct Result {
	bool ok = true;
	int rows = 0;
	bool Success() const { return ok; }
	int RowCount() const { return rows; }
	std::string ErrorMessage() const { return ok ? "" : "injected"; }
};

struct Database {
	std::set<std::string> pending, old_rows; // tables that need the repair, tables with rows in the old layout
	std::string broken;                      // a statement the server refuses
	std::string deaf;                        // a table its repair does not change
	std::vector<std::string> repaired;
	bool may_retry = false;

	Result QueryDatabase(const std::string &sql, bool retry = true)
	{
		if (sql == broken) {
			return {false, 0};
		}
		for (const auto &f : kForkSchemaFixes) {
			if (sql == f.pending) {
				return {true, (int) pending.count(f.table)};
			}
			if (sql == f.blocked) {
				return {true, (int) old_rows.count(f.table)};
			}
			if (sql == f.repair) {
				repaired.push_back(f.table);
				may_retry = may_retry || retry;
				if (f.table != deaf) {
					pending.erase(f.table);
				}
				return {};
			}
		}
		return {false, 0};
	}
};

int warnings = 0, errors = 0;
#define LogInfo(...) ((void) 0)
#define LogWarning(...) (++warnings)
#define LogError(...) (++errors)

struct DatabaseUpdate {
	Database *m_database;
	bool m_fail_on_dump_failure = true;
	size_t repaired_at_backup = 0;
	int backups = 0;
	void BackupOnce()
	{
		if (!backups++) {
			repaired_at_backup = m_database->repaired.size();
		}
	}
	bool ApplyForkSchemaFixes();
};

#include "schema_fixes.inc"

int fails = 0;
void check(const char *name, bool ok)
{
	printf("%s %s\n", ok ? "ok  " : "FAIL", name);
	fails += !ok;
}

Database release()
{
	Database db;
	for (const auto &f : kForkSchemaFixes) {
		db.pending.insert(f.table);
	}
	return db;
}

int main()
{
	const size_t all = kForkSchemaFixes.size();
	const auto &first = kForkSchemaFixes.front();
	for (const auto &f : kForkSchemaFixes) {
		check((f.table + ": one statement").c_str(), !f.repair.empty() && f.repair.find(';') == std::string::npos);
	}
	{
		Database db = release();
		DatabaseUpdate update{&db};
		check("the release gets every repair once", update.ApplyForkSchemaFixes() && db.repaired.size() == all && db.pending.empty());
		check("after one backup", update.backups > 0 && update.repaired_at_backup == 0);
		check("and a table change is never sent twice", !db.may_retry);
		db.repaired.clear();
		update.backups = 0;
		check("the next start changes nothing", update.ApplyForkSchemaFixes() && db.repaired.empty());
		check("and needs no backup", update.backups == 0);
	}
	{
		Database db = release();
		db.pending.erase("merchantlist_temp"); // the Android app made this one itself
		DatabaseUpdate update{&db};
		check("a table that is there already stays, the others are repaired",
			update.ApplyForkSchemaFixes() && db.pending.empty() && db.repaired.size() == all - 1);
	}
	{
		Database db = release();
		DatabaseUpdate update{&db, false};
		check("World's own start does not wait for a backup", update.ApplyForkSchemaFixes() && update.backups == 0 && db.repaired.size() == all);
	}
	{
		Database db = release();
		db.old_rows = {"spell_buckets"};
		DatabaseUpdate update{&db};
		warnings = 0;
		check("a table with rows in its old layout stays, the others are repaired",
			update.ApplyForkSchemaFixes() && db.pending == std::set<std::string>{"spell_buckets"} && db.repaired.size() == all - 1);
		check("with a warning", warnings == 1);
	}
	for (const auto &statement : {first.pending, first.repair}) {
		Database db = release();
		db.broken = statement;
		DatabaseUpdate update{&db};
		errors = 0;
		check(statement == first.repair ? "a refused table change stops the update" : "a check that cannot run stops the update",
			!update.ApplyForkSchemaFixes() && db.repaired.empty() && errors == 1);
	}
	{
		Database db = release();
		db.deaf = first.table;
		DatabaseUpdate update{&db};
		check("a change without effect stops the update", !update.ApplyForkSchemaFixes() && db.repaired.size() == 1);
	}
	printf(fails ? "%d FAILED\n" : "all passed\n", fails);
	return fails != 0;
}

// F156: DatabaseUpdate::CreateBotTables from common/database/database_update.cpp with the
// real tables (common/database/fork_bot_tables.inc) and a stand-in database that knows which
// tables exist. run_fixtures.py copies the function into bot_tables.inc and the server's list
// of bot tables into bot_table_list.inc.
#include <cstdio>
#include <format>
#include <map>
#include <set>
#include <string>
#include <vector>
#include "fork_bot_tables.inc"

namespace fmt { using std::format; }
namespace DatabaseSchema {
#include "bot_table_list.inc"
}

struct Row {
	const std::vector<std::string> *all;
	size_t i;
	const char *operator[](int) const { return (*all)[i].c_str(); }
	Row &operator++() { ++i; return *this; }
	bool operator!=(const Row &o) const { return i != o.i; }
};
struct Result {
	bool ok = true;
	std::vector<std::string> rows;
	bool Success() const { return ok; }
	int RowCount() const { return rows.size(); }
	Row begin() const { return {&rows, 0}; }
	Row end() const { return {&rows, rows.size()}; }
	std::string ErrorMessage() const { return ok ? "" : "injected"; }
};

struct Database {
	std::map<std::string, int> tables; // name, rows
	int version = 0;
	std::string refuse;                // a statement that starts like this fails
	bool foreign_keys = true;
	int writes = 0, dropped = 0;
	bool may_retry = false, marked_late = false;

	static std::string Name(const std::string &sql)
	{
		const size_t a = sql.find('`') + 1;
		return sql.substr(a, sql.find('`', a) - a);
	}

	Result QueryDatabase(const std::string &sql, bool retry = true)
	{
		auto starts = [&](const char *with) { return sql.rfind(with, 0) == 0; };
		if (!refuse.empty() && starts(refuse.c_str())) {
			return {false};
		}
		if (starts("SHOW TABLES LIKE 'bot%'")) {
			Result r;
			for (auto &[name, rows] : tables) {
				r.rows.push_back(name);
			}
			return r;
		}
		if (starts("SELECT 1 FROM `bot_data`")) {
			return {true, std::vector<std::string>(tables.at("bot_data") ? 1 : 0, "1")};
		}
		if (starts("SET FOREIGN_KEY_CHECKS = ")) {
			foreign_keys = sql.back() == '1';
			return {};
		}
		++writes;
		may_retry = may_retry || retry;
		if (starts("UPDATE `db_version` SET `bots_version` = ")) {
			version = std::stoi(sql.substr(sql.rfind(' ')));
			return {};
		}
		marked_late = marked_late || version != 1;
		if (starts("DROP TABLE IF EXISTS `bot_")) {
			dropped += tables.erase(Name(sql));
			return {};
		}
		if (starts("CREATE TABLE `bot_")) {
			// a table cannot be made twice, nor refer to a missing one while the checks are on
			if (tables.count(Name(sql)) || (foreign_keys && sql.find("REFERENCES") != std::string::npos)) {
				return {false};
			}
			tables[Name(sql)] = 0;
			return {};
		}
		if (starts("INSERT INTO `bot_") && tables.count(Name(sql))) {
			++tables[Name(sql)];
			return {};
		}
		return {false};
	}
};

int errors = 0;
#define LogInfo(...) ((void) 0)
#define LogError(...) (++errors)

struct DatabaseVersion { int bots_database_version; };
struct DatabaseUpdate {
	Database *m_database;
	DatabaseVersion GetDatabaseVersions() { return {m_database->version}; }
	bool CreateBotTables();
};

#include "bot_tables.inc"

int fails = 0;
void check(const char *name, bool ok)
{
	printf("%s %s\n", ok ? "ok  " : "FAIL", name);
	fails += !ok;
}

std::map<std::string, int> Complete()
{
	std::map<std::string, int> t;
	for (const auto &b : kForkBotTables) {
		t[b.name] = b.rows.size();
	}
	return t;
}

int main()
{
	const auto complete = Complete();
	{
		Database db;
		check("a world without bots gets every table with its rows", DatabaseUpdate{&db}.CreateBotTables() && db.tables == complete);
		check("marked as in progress before the first table", db.version == 1 && !db.marked_late);
		check("nothing dropped, no write sent twice, key checks on again", !db.dropped && !db.may_retry && db.foreign_keys);
	}
	for (int version : {9054, 9034, 0}) { // 0: tables from the script, as the Android app installs them
		Database db{complete, version};
		db.tables["bot_data"] = version ? 7 : 0;
		check("tables that are there are left to the migrations", DatabaseUpdate{&db}.CreateBotTables() && !db.writes && db.version == version);
	}
	{
		Database db{{{"bot_starting_items", 3}}, 9054}; // what `world bots:disable` leaves
		auto want = complete;
		want["bot_starting_items"] = 3;
		check("after bots:disable the tables come back, for every migration",
			DatabaseUpdate{&db}.CreateBotTables() && db.tables == want && db.version == 1 && !db.dropped);
	}
	{
		Database db{{{"bot_command_settings", 5}}};
		auto want = complete;
		want["bot_command_settings"] = 5;
		check("a table that is there is neither dropped nor refilled", DatabaseUpdate{&db}.CreateBotTables() && db.tables == want && !db.dropped);
	}
	{
		// stopped at every single statement: the next start begins again and ends complete
		bool all = true, stopped = true;
		for (const auto &t : kForkBotTables) {
			for (const std::string what : {"CREATE TABLE `", "INSERT INTO `"}) {
				if (what[0] == 'I' && t.rows.empty()) {
					continue;
				}
				Database db;
				db.refuse = what + t.name + "`";
				errors = 0;
				stopped = stopped && !DatabaseUpdate{&db}.CreateBotTables() && errors == 1 && db.version == 1 && db.foreign_keys;
				db.refuse.clear();
				all = all && DatabaseUpdate{&db}.CreateBotTables() && db.tables == complete;
			}
		}
		check("a refused statement stops the update with one error", stopped);
		check("and the next start completes the setup", all);
	}
	{
		Database db{complete, 1}; // the migrations were interrupted: they had added this one
		db.tables["bot_settings"] = 0;
		check("an interrupted setup starts over", DatabaseUpdate{&db}.CreateBotTables() && db.tables == complete && db.dropped == (int) complete.size() + 1);
	}
	{
		Database db{complete, 1};
		db.tables["bot_data"] = 1;
		check("but never with a bot in it", DatabaseUpdate{&db}.CreateBotTables() && !db.writes);
	}
	{
		Database db{complete, 9054};
		db.tables["bot_data"] = 1;
		db.refuse = "SHOW TABLES";
		errors = 0;
		check("a failed lookup is not a world without bots", !DatabaseUpdate{&db}.CreateBotTables() && !db.writes && errors == 1);
	}
	printf(fails ? "%d FAILED\n" : "all passed\n", fails);
	return fails != 0;
}

// F158: Bot::DeleteBot and Bot::DeletePet from zone/bot.cpp with the BotDatabase functions
// they call, against a small stand-in database that runs their DELETE statements, keeps a
// transaction apart and can refuse a statement. run_fixtures.py copies the functions into
// bot_delete.inc and every repository's real table name and key into bot_repositories.inc.
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <format>
#include <map>
#include <regex>
#include <string>
#include <vector>

typedef uint32_t uint32;
typedef uint8_t uint8;
namespace fmt { using std::format; }
namespace Chat { enum { White, Red }; }
bool soft = true;
#define RuleB(...) soft
std::string StringFormat(const char *f, ...)
{
	char text[512];
	va_list args;
	va_start(args, f);
	vsnprintf(text, sizeof(text), f, args);
	va_end(args);
	return text;
}

typedef std::map<std::string, std::string> Row;
typedef std::map<std::string, std::vector<Row>> Tables;
struct Result {
	bool ok = true;
	int rows = 0;
	bool Success() const { return ok; }
	int RowsAffected() const { return rows; }
};

struct Database {
	Tables tables, before;
	bool active = false, failed = false;
	int writes = 0, refuse_at = 0; // the number of the write to refuse, 0 for none
	bool refuse_commit = false;

	Result QueryDatabase(const std::string &sql)
	{
		static const std::regex query(
			"(DELETE FROM|UPDATE) `?(\\w+)`? (?:SET name = SUBSTRING\\(CONCAT\\(name, '-deleted-', UNIX_TIMESTAMP\\(\\)\\), 1, 64\\) )?"
			"WHERE `?(\\w+)`? (?:=|LIKE) '?([^']*)'?");
		std::smatch m;
		if (active && failed) {
			return {false};
		}
		if (!std::regex_match(sql, m, query) || !tables.count(m[2])) {
			printf("FAIL unexpected statement: %s\n", sql.c_str());
			return {false};
		}
		if (++writes == refuse_at) {
			failed = active;
			return {false};
		}
		Result r;
		auto &rows = tables[m[2]];
		for (size_t i = 0; i < rows.size();) {
			if (rows[i][m[3]] != m[4]) {
				++i;
				continue;
			}
			++r.rows;
			if (m[1] == "UPDATE") {
				rows[i++]["name"] += "-deleted-1";
			}
			else {
				rows.erase(rows.begin() + i);
			}
		}
		return r;
	}
	Result TransactionBeginStrict()
	{
		if (active) {
			return {false};
		}
		before = tables;
		active = true;
		failed = false;
		return {};
	}
	Result TransactionCommitStrict()
	{
		if (!active || failed || refuse_commit) {
			TransactionRollbackStrict();
			return {false};
		}
		active = false;
		return {};
	}
	void TransactionRollbackStrict()
	{
		if (active) {
			tables = before;
			active = false;
		}
	}
};

struct Repository {
	struct Entity { uint32 pets_index = 0, heal_rotation_index = 0; };
	static int Rows(Result r) { return r.Success() ? r.RowsAffected() : 0; }
};
#define REPOSITORY(type, table, key) \
struct type : Repository { \
	static std::string TableName() { return table; } \
	static std::string PrimaryKey() { return key; } \
	static int DeleteWhere(Database &db, const std::string &where) { return Rows(db.QueryDatabase("DELETE FROM " table " WHERE " + where)); } \
	static std::vector<Entity> GetWhere(Database &db, const std::string &where) \
	{ \
		std::vector<Entity> found; \
		for (auto &row : db.tables[table]) { \
			if (!(db.active && db.failed) && where == "`bot_id` = " + row["bot_id"] + " LIMIT 1") { \
				found.push_back({(uint32) atoi(row["pets_index"].c_str()), (uint32) atoi(row["heal_rotation_index"].c_str())}); \
			} \
		} \
		return found; \
	} \
	DELETE_ONE \
};
#define DELETE_ONE static int DeleteOne(Database &db, int id) { return Rows(db.QueryDatabase("DELETE FROM " + TableName() + " WHERE " + PrimaryKey() + " = " + std::to_string(id))); }
#include "bot_repositories.inc"
#undef DELETE_ONE
#define DELETE_ONE
REPOSITORY(BotDataTable, "bot_data", "bot_id")
struct BotDataRepository : BotDataTable {
#include "bot_soft_delete.inc"
};

struct BotDatabase {
	bool DeleteBot(const uint32 bot_id);
	bool DeleteItems(const uint32 bot_id);
	bool DeleteTimers(const uint32 bot_id);
	bool DeleteBuffs(const uint32 bot_id);
	bool DeleteStance(const uint32 bot_id);
	bool DeleteBotSettings(const uint32 bot_id);
	bool DeleteBotBlockedBuffs(const uint32 bot_id);
	bool DeleteInspectMessage(const uint32 bot_id);
	bool LoadPetIndex(const uint32 bot_id, uint32 &pet_index);
	bool DeletePetStats(const uint32 bot_id);
	bool DeletePetBuffs(const uint32 bot_id);
	bool DeletePetItems(const uint32 bot_id);
	bool LoadHealRotationIDByBotID(const uint32 bot_id, uint32 &hr_index);
	bool DeleteHealRotation(const uint32 creator_id);
};
struct ZoneDatabase : Database { BotDatabase botdb; } database;
ZoneDatabase &content_db = database;

struct Client { template <class... T> void Message(T...) {} };
struct Group {};
struct Raid {};
struct Bot {
	uint32 id;
	std::string name;
	Client owner;
	Group group;
	Raid raid;
	bool grouped = true, raided = true, left_early = false;
	Client *GetBotOwner() { return &owner; }
	uint32 GetBotID() { return id; }
	const char *GetCleanName() { return name.c_str(); }
	Group *GetGroup() { return grouped ? &group : nullptr; }
	Raid *GetRaid() { return raided ? &raid : nullptr; }
	static void RemoveBotFromGroup(Bot *b, Group *) { b->grouped = false; b->left_early = b->left_early || database.active; }
	static void RemoveBotFromRaid(Bot *b) { b->raided = false; b->left_early = b->left_early || database.active; }
	bool DeletePet();
	bool DeleteBot();
};

#include "bot_delete.inc"

int fails = 0;
void check(const std::string &name, bool ok)
{
	printf("%s %s\n", ok ? "ok  " : "FAIL", name.c_str());
	fails += !ok;
}

const std::vector<std::string> kPerBot = {"bot_inventories", "bot_timers", "bot_buffs", "bot_stances", "bot_settings",
	"bot_blocked_buffs", "bot_inspect_messages", "bot_spell_settings"};
const std::vector<std::string> kPerPet = {"bot_pets", "bot_pet_buffs", "bot_pet_inventories"};
const std::vector<std::string> kPerRotation = {"bot_heal_rotations", "bot_heal_rotation_members", "bot_heal_rotation_targets"};

// Three bots with rows everywhere. A row's own number is always the id, or the pet, of the next
// bot, so a statement that goes by the wrong number hits somebody else.
Tables World()
{
	Tables t;
	auto text = [](int n) { return std::to_string(n); };
	for (int bot = 1; bot <= 3; ++bot) {
		const int next = bot % 3 + 1;
		t["bot_data"].push_back({{"bot_id", text(bot)}, {"name", "Bot" + text(bot)}});
		for (auto &table : kPerBot) {
			t[table].push_back({{"bot_id", text(bot)}, {"inventories_index", text(next)}, {"buffs_index", text(next)}, {"character_id", text(next)}, {"id", text(next)}});
		}
		const std::string pet = text(bot + 40), next_pet = text(next + 40), rotation = text(bot + 60);
		t["bot_pets"].push_back({{"bot_id", text(bot)}, {"pets_index", pet}});
		t["bot_pet_buffs"].push_back({{"pets_index", pet}, {"pet_buffs_index", next_pet}});
		t["bot_pet_inventories"].push_back({{"pets_index", pet}, {"pet_inventories_index", next_pet}});
		for (auto &table : kPerRotation) {
			t[table].push_back({{"bot_id", text(bot)}, {"heal_rotation_index", rotation}, {"target_name", "Somebody"}});
		}
	}
	return t;
}

// what of one bot is stored, by table
std::map<std::string, int> Owned(const Tables &world, int bot)
{
	std::map<std::string, int> n;
	const std::map<std::string, std::string> mine = {{"bot_id", std::to_string(bot)}, {"pets_index", std::to_string(bot + 40)}, {"heal_rotation_index", std::to_string(bot + 60)}};
	for (auto &[table, rows] : world) {
		for (auto &row : rows) {
			for (auto &[column, value] : mine) {
				if (row.count(column) && row.at(column) == value) {
					++n[table];
					break;
				}
			}
		}
	}
	return n;
}

int main()
{
	for (bool mode : {true, false}) {
		soft = mode;
		const std::string how = soft ? "soft: " : "for good: ";
		bool done = true, others = true, right = true, group = true;
		int statements = 0;
		for (int target = 1; target <= 3; ++target) {
			(Database &) database = Database{.tables = World()};
			Bot bot{(uint32) target, "Bot" + std::to_string(target)};
			done = done && bot.DeleteBot();
			group = group && !bot.grouped && !bot.raided && !bot.left_early;
			statements = database.writes;
			for (int other = 1; other <= 3; ++other) {
				others = others && (other == target || Owned(database.tables, other) == Owned(World(), other));
			}
			auto left = Owned(database.tables, target);
			if (!soft) {
				right = right && left.empty();
				continue;
			}
			right = right && database.tables["bot_data"][target - 1]["name"] == bot.name + "-deleted-1";
			for (auto &table : kPerBot) {
				right = right && left[table] == 1;
			}
			for (auto &table : kPerPet) {
				right = right && !left[table];
			}
		}
		check(how + "a bot can be deleted", done);
		check(how + "no row of another bot is touched", others);
		check(how + (soft ? "it is renamed and keeps its things for a restore" : "nothing of it is left"), right);
		check(how + "it leaves group and raid once the deletion is certain", group);

		bool refused = true, whole = true, stays = true;
		for (int at = 1; at <= statements; ++at) {
			(Database &) database = Database{.tables = World(), .refuse_at = at};
			Bot bot{2, "Bot2"};
			refused = refused && !bot.DeleteBot();
			whole = whole && database.tables == World() && !database.active;
			stays = stays && bot.grouped && bot.raided;
		}
		check(how + "a refused statement is reported, whichever of the " + std::to_string(statements) + " it is", refused && statements > 5);
		check(how + "and then nothing at all is deleted", whole);
		check(how + "and the bot stays in its group", stays);

		(Database &) database = Database{.tables = World(), .refuse_commit = true};
		Bot bot{2, "Bot2"};
		check(how + "the same when the database refuses only the last step",
			!bot.DeleteBot() && database.writes == statements && database.tables == World() && bot.grouped && bot.raided);
	}
	{
		Tables world = World();
		for (auto &table : kPerPet) {
			world[table].clear();
		}
		(Database &) database = Database{.tables = world};
		Bot bot{1, "Bot1"};
		check("a bot without a stored pet, the usual case", bot.DeletePet() && bot.DeleteBot());
	}
	printf(fails ? "%d FAILED\n" : "all passed\n", fails);
	return fails != 0;
}

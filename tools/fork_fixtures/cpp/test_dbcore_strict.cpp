// Strict transactions on a connection that another DBcore owns. With a blank
// content_database, shared_memory and the zones share the main connection:
// content_db.SetMySQL(database). The item cache snapshot (shared_memory/items.cpp)
// runs a strict transaction on content_db, so that path must reach the server,
// while an owned connection that dropped must still never reopen mid-transaction.
//
// DBcore::QueryDatabase, the strict transaction functions and SetMySQL come from
// the server source (common/dbcore.cpp, common/dbcore.h); the client library is a
// fake server that records what it receives.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <string>
#include <strings.h>
#include <vector>

using uint32 = uint32_t;

struct MYSQL { int id; };
struct MYSQL_RES { int rows; };
constexpr unsigned CR_SERVER_GONE_ERROR = 2006, CR_SERVER_LOST = 2013;
constexpr int MYSQL_ERRMSG_SIZE = 512;

struct FakeServer {
	bool down = false;
	std::vector<std::string> seen;
} server;
MYSQL_RES one_row{1};

int mysql_real_query(MYSQL *, const char *query, unsigned long length)
{
	if (server.down) return 1;
	server.seen.emplace_back(query, length);
	return 0;
}
unsigned mysql_errno(MYSQL *) { return server.down ? CR_SERVER_LOST : 0; }
const char *mysql_error(MYSQL *) { return server.down ? "Lost connection to server during query" : ""; }
MYSQL_RES *mysql_store_result(MYSQL *) { return &one_row; }
uint64_t mysql_num_rows(MYSQL_RES *res) { return res ? res->rows : 0; }
uint64_t mysql_affected_rows(MYSQL *) { return 0; }
unsigned mysql_field_count(MYSQL *) { return 0; }
uint64_t mysql_insert_id(MYSQL *) { return 0; }

struct BenchTimer {
	void reset() {}
	double elapsed() { return 0; }
};
struct Mutex {};
struct LockMutex { explicit LockMutex(Mutex *) {} };
namespace Logs { enum { MySQLQuery }; }
struct LogSetting { int is_category_enabled = 0; };
struct EQEmuLogSys {
	LogSetting log_settings[1];
	static EQEmuLogSys *Instance() { static EQEmuLogSys logs; return &logs; }
};
#define LogInfo(...) ((void)0)
#define LogMySQLError(...) ((void)0)
#define LogMySQLQuery(...) ((void)0)

class MySQLRequestResult {
public:
	MySQLRequestResult() = default;
	MySQLRequestResult(MYSQL_RES *, uint32, uint32 rows, uint32, uint32, uint32 error = 0, char *buffer = nullptr)
		: m_success(error == 0), m_rows(rows)
	{
		if (buffer) {
			m_message = buffer;
			delete[] buffer;
		}
	}
	bool Success() const { return m_success; }
	uint32 RowCount() const { return m_rows; }
	uint32 RowsAffected() const { return 0; }
	std::string ErrorMessage() const { return m_message; }
private:
	bool m_success = false;
	uint32 m_rows = 0;
	std::string m_message;
};

enum eStatus { Closed, Connected, Error };

class DBcore {
public:
	MYSQL *mysql = nullptr;
	bool mysqlOwner = true;
	eStatus pStatus = Closed;
	Mutex *m_mutex = nullptr;
	bool m_strict_transaction_active = false;
	bool m_strict_transaction_failed = false;
	int reconnects = 0;

	// An owned connection reconnects; a borrowed one stores no host and cannot.
	bool Open()
	{
		if (pStatus == Connected) return true;
		if (!mysqlOwner) return false;
		++reconnects;
		pStatus = Connected;
		return true;
	}

#include "dbcore_setmysql.inc"

	MySQLRequestResult QueryDatabase(const char *query, uint32 querylen, bool retryOnFailureOnce = true);
	MySQLRequestResult QueryDatabase(const std::string &query) { return QueryDatabase(query.c_str(), query.size(), true); }
	MySQLRequestResult TransactionBeginStrict();
	MySQLRequestResult TransactionCommitStrict();
	void TransactionRollbackStrict();
	bool TransactionStrictFailed() const;
};

#include "dbcore_strict.inc"

int fails = 0;
void check(const char *name, bool ok)
{
	std::cout << (ok ? "ok   " : "FAIL ") << name << "\n";
	fails += ok ? 0 : 1;
}

int main()
{
	MYSQL handle{1};

	{
		DBcore database;
		database.mysql = &handle;
		database.pStatus = Connected;
		DBcore content_db;
		content_db.SetMySQL(database);
		server = {};
		check("a borrowed connection starts a strict transaction", content_db.TransactionBeginStrict().Success());
		auto items = content_db.QueryDatabase("SELECT COUNT(*), MAX(id) FROM items");
		check("the item count query in it reaches the server (shared_memory items snapshot)",
			items.Success() && server.seen.size() == 2 && server.seen[1] == "SELECT COUNT(*), MAX(id) FROM items");
		check("and returns its row", items.RowCount() == 1);
		check("the snapshot commits", content_db.TransactionCommitStrict().Success() && server.seen.back() == "COMMIT");
	}

	{
		DBcore database;
		database.mysql = &handle;
		database.pStatus = Connected;
		server = {};
		check("an owned connection starts a strict transaction", database.TransactionBeginStrict().Success());
		database.pStatus = Error; // the connection dropped
		auto write = database.QueryDatabase("UPDATE task_activities SET step = 1");
		check("a dropped owned connection is not reopened inside the transaction",
			!write.Success() && database.reconnects == 0 && server.seen.size() == 1);
		check("the transaction is marked failed", database.TransactionStrictFailed());
		database.TransactionRollbackStrict();
		check("its rollback does not reconnect either", database.reconnects == 0);
	}

	{
		DBcore database;
		database.mysql = &handle;
		database.pStatus = Connected;
		DBcore content_db;
		content_db.SetMySQL(database);
		server = {};
		content_db.TransactionBeginStrict();
		server.down = true;
		auto items = content_db.QueryDatabase("SELECT COUNT(*), MAX(id) FROM items");
		check("a server lost during a borrowed transaction fails the query",
			!items.Success() && content_db.TransactionStrictFailed() && !items.ErrorMessage().empty());
		server.down = false;
		auto next = content_db.QueryDatabase("SELECT 1");
		check("later statements of that transaction are not sent", !next.Success() && server.seen.size() == 1);
		content_db.TransactionRollbackStrict();
	}

	std::cout << (fails ? std::to_string(fails) + " FAILED" : std::string("all passed")) << "\n";
	return fails ? 1 : 0;
}

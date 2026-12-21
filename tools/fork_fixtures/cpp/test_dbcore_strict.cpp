// Strict transactions on a connection that another DBcore owns. With a blank
// content_database, shared_memory and the zones share the main connection:
// content_db.SetMySQL(database). The item cache snapshot (shared_memory/items.cpp)
// runs a strict transaction on content_db, so that path must reach the server,
// while an owned connection that dropped must still never reopen mid-transaction.
//
// The constructor, Open, QueryDatabase, the strict transaction functions and SetMySQL come from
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

struct MYSQL { bool library_allocated = false; };
struct MYSQL_RES { int rows; };
constexpr unsigned CR_SERVER_GONE_ERROR = 2006, CR_SERVER_LOST = 2013;
constexpr int MYSQL_ERRMSG_SIZE = 512;

struct FakeServer {
	unsigned error = 0;
	int closes = 0, inits = 0, connects = 0;
	MYSQL *last_closed = nullptr;
	std::vector<std::string> attempted;
	std::vector<std::string> seen;
} server;
MYSQL_RES one_row{1};

constexpr unsigned CLIENT_FOUND_ROWS = 2, CLIENT_COMPRESS = 32, CLIENT_SSL = 2048;
void mysql_close(MYSQL *handle) { ++server.closes; server.last_closed = handle; }
MYSQL *mysql_init(MYSQL *handle)
{
	++server.inits;
	// A library allocation would be released by mysql_close. Keep the
	// stand-in alive so that a regression reports a failed check safely.
	static MYSQL allocated{true};
	return handle ? handle : &allocated;
}
MYSQL *mysql_real_connect(MYSQL *handle, const char *, const char *, const char *, const char *,
                          unsigned, const char *, unsigned long)
{
	++server.connects;
	return handle;
}
bool untouched()
{
	return server.closes == 0 && server.inits == 0 && server.connects == 0;
}

int mysql_real_query(MYSQL *, const char *query, unsigned long length)
{
	server.attempted.emplace_back(query, length);
	if (server.error) return 1;
	server.seen.emplace_back(query, length);
	return 0;
}
unsigned mysql_errno(MYSQL *) { return server.error; }
const char *mysql_error(MYSQL *) { return server.error ? "Injected database error" : ""; }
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
	DBcore();
	~DBcore() { delete m_mutex; }
	MYSQL m_mysql_storage{};
	MYSQL *mysql = nullptr;
	bool mysqlOwner = true;
	eStatus pStatus = Closed;
	Mutex *m_mutex = nullptr;
	bool m_strict_transaction_active = false;
	bool m_strict_transaction_failed = false;
	const char *pHost = nullptr, *pUser = nullptr, *pPassword = nullptr, *pDatabase = nullptr;
	bool pCompress = false, pSSL = false;
	uint32 pPort = 0;
	eStatus GetStatus() { return pStatus; }
	void SetOriginHost(const std::string &) {}
	bool Open(uint32 *errnum = nullptr, char *errbuf = nullptr);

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
	{
		DBcore database;
		DBcore content_db;
		auto *original = database.mysql;
		auto *unused = content_db.mysql;
		check("owner keeps its handle storage across mysql_close",
			original == &database.m_mysql_storage && !original->library_allocated);
		server = {};
		content_db.SetMySQL(database);
		check("sharing releases only the borrower's unused private handle",
			server.closes == 1 && server.last_closed == unused && unused != original);
		server = {};
		content_db.SetMySQL(database);
		database.SetMySQL(database);
		check("rebinding does not close the shared handle or change ownership",
			untouched() && database.mysqlOwner && !content_db.mysqlOwner);
		database.pHost = "fixture";
		database.pStatus = Error;
		check("an owner reconnect between snapshots preserves the borrower's address",
			database.Open() && server.closes == 1 && server.last_closed == original &&
			server.inits == 1 && server.connects == 1 && database.mysql == original &&
			content_db.mysql == original && !original->library_allocated);
		check("borrower can take a snapshot after that owner reconnect",
			content_db.TransactionBeginStrict().Success() && content_db.QueryDatabase("SELECT 1").Success()
			&& content_db.TransactionCommitStrict().Success());
	}

	{
		DBcore database;
		database.pStatus = Connected;
		DBcore content_db;
		content_db.SetMySQL(database);
		server = {};
		check("a borrowed connection starts a strict transaction", content_db.TransactionBeginStrict().Success());
		auto items = content_db.QueryDatabase("SELECT COUNT(*), MAX(id) FROM items");
		check("the item count query in it reaches the server (shared_memory items snapshot)",
			items.Success() && server.seen.size() == 2 && server.seen[1] == "SELECT COUNT(*), MAX(id) FROM items");
		check("and returns its row", items.RowCount() == 1);
		check("the snapshot commits", content_db.TransactionCommitStrict().Success() && server.seen.back() == "COMMIT" && untouched());
	}

	{
		DBcore database;
		database.pStatus = Connected;
		server = {};
		check("an owned connection starts a strict transaction", database.TransactionBeginStrict().Success());
		database.pStatus = Error; // the connection dropped
		auto write = database.QueryDatabase("UPDATE task_activities SET step = 1");
		check("a dropped owned connection is not reopened inside the transaction",
			!write.Success() && untouched() && server.seen.size() == 1);
		check("the transaction is marked failed", database.TransactionStrictFailed());
		database.TransactionRollbackStrict();
		check("its rollback does not reconnect either", untouched());
	}

	// Use the real Open(). A missing host only prevents a connect, it does
	// not prove that the owner still has a valid handle after cleanup.
	for (const auto error : {CR_SERVER_LOST, CR_SERVER_GONE_ERROR}) {
		for (bool at_commit : {false, true}) {
			std::cout << "disconnect " << error << (at_commit ? " at commit" : " at count") << "\n";
			DBcore database;
			database.pStatus = Connected;
			DBcore content_db;
			content_db.SetMySQL(database);
			server = {};
			check("borrowed snapshot starts", content_db.TransactionBeginStrict().Success());
			server.error = error;
			if (at_commit) {
				check("commit reports the disconnect", !content_db.TransactionCommitStrict().Success());
			} else {
				auto items = content_db.QueryDatabase("SELECT COUNT(*), MAX(id) FROM items");
				check("failed item query reports its error",
					!items.Success() && content_db.TransactionStrictFailed() && !items.ErrorMessage().empty());
				server.error = 0;
				check("later statements stay suppressed", !content_db.QueryDatabase("SELECT 1").Success());
				content_db.TransactionRollbackStrict();
			}
			check("cleanup never closes, reinitializes or reconnects the owner's handle", untouched());
			check("no retry or rollback on the lost session",
				server.attempted.size() == 2 && server.seen.size() == 1);
			check("cleanup clears transaction state",
				!content_db.m_strict_transaction_active && !content_db.m_strict_transaction_failed);
			check("even a direct Open cannot reset a borrowed handle", !content_db.Open() && untouched());
			// An owner can restore the session between snapshots.
			server.error = 0;
			check("a new snapshot can use the restored session",
				content_db.TransactionBeginStrict().Success() && content_db.QueryDatabase("SELECT 1").Success()
				&& content_db.TransactionCommitStrict().Success() && untouched());
		}
	}

	{
		DBcore database;
		database.pStatus = Connected;
		DBcore content_db;
		content_db.SetMySQL(database);
		server = {};
		content_db.TransactionBeginStrict();
		server.error = 1064; // SQL error on a still-live session
		check("SQL error marks the transaction failed",
			!content_db.QueryDatabase("SELECT bad").Success() && content_db.TransactionStrictFailed());
		server.error = 0;
		check("failed transaction cannot commit", !content_db.TransactionCommitStrict().Success());
		check("live session gets exactly one rollback",
			server.seen == std::vector<std::string>{"START TRANSACTION", "ROLLBACK"} && untouched());
		check("a fresh snapshot succeeds after rollback",
			content_db.TransactionBeginStrict().Success() && content_db.TransactionCommitStrict().Success());
	}

	{
		DBcore database;
		database.pStatus = Connected;
		DBcore proxy;
		proxy.SetMySQL(database);
		server = {};
		server.error = CR_SERVER_GONE_ERROR;
		check("a borrower cannot reopen or retry ordinary queries on a lost connection",
			!proxy.QueryDatabase("SELECT 1").Success() && server.attempted.size() == 1 && untouched());
	}

	std::cout << (fails ? std::to_string(fails) + " FAILED" : std::string("all passed")) << "\n";
	return fails ? 1 : 0;
}

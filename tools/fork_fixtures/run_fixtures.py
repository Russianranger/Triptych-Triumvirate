#!/usr/bin/env python3
"""Behavior fixtures for this fork's game-logic fixes (see FORK_FIXES.md).

    python3 tools/fork_fixtures/run_fixtures.py            # run every fixture
    python3 tools/fork_fixtures/run_fixtures.py --lua PATH # pick the Lua interpreter

tools/check_fork_fixes.py --fixtures runs this too. The pattern checks there
only show that a fix's code is in place; these run the fixed code against small
mocks of the server API and check what it does.

  lua/   quest scripts run against lua/eqmock.lua (needs luajit, lua5.1, lua5.4
         or lua on PATH, or --lua / FORK_FIXTURES_LUA)
  perl/  quest scripts run with mocked quest::, plugin:: and client methods (perl)
  cpp/   server functions compiled on their own with stand-in types (g++ or
         clang++ with C++20): NPC::CheckHandin from zone/npc.cpp,
         CheckAugmentSocket from zone/client_packet.cpp, common/shroud/aa_preview.h,
         ItemInstance::Initialize/ScaleItem/GetItem from common/item_instance.cpp,
         DBcore strict transactions from common/dbcore.cpp and dbcore.h,
         DatabaseUpdate::ApplyForkSchemaFixes and CreateBotTables from
         common/database/, the saving part of zone/zone_save_state.cpp, and
         Bot::DeleteBot with the BotDatabase functions it calls
  sql/   fork SQL run against copies of the affected release rows (Python sqlite3)

Each fixture prints "ok"/"FAIL" lines and exits non-zero on a failure. A
fixture whose toolchain is missing is SKIPPED, never counted as passed. Exit
status is 1 if any fixture failed. Standard library only.
"""

import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
QUESTS = os.path.join(ROOT, "Release-NMS-Quests")
SERVER = os.path.join(ROOT, "Release-NMS-Server")


def run(cmd, env=None, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)
    return r.returncode, (r.stdout + r.stderr).rstrip()


def report(name, code, output):
    """Print one fixture's result; return True when it failed."""
    lines = output.splitlines()
    fails = [line for line in lines if line.startswith("FAIL")]
    if code == 0 and not fails:
        checks = sum(1 for line in lines if line.startswith("ok"))
        print(f"OK         {name} ({checks} checks)")
        return False
    print(f"FAILED     {name}")
    for line in (fails or lines[-15:]):
        print(f"             {line}")
    return True


def find_lua(choice):
    for cand in ([choice] if choice else []) + [os.environ.get("FORK_FIXTURES_LUA")] + \
            ["luajit", "lua5.1", "lua5.4", "lua"]:
        if cand and (os.path.isfile(cand) or shutil.which(cand)):
            return cand if os.path.isfile(cand) else shutil.which(cand)
    return None


def extract(path, start_pattern, end_pattern=None):
    """Text of a function (start_pattern up to its closing brace) or of the
    region from start_pattern up to end_pattern, with CRLF folded to LF."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        src = fh.read().replace("\r\n", "\n")
    m = re.search(start_pattern, src)
    if not m:
        return None
    if end_pattern:
        e = re.search(end_pattern, src[m.start():])
        return src[m.start():m.start() + e.start()] if e else None
    depth, i = 0, src.index("{", m.start())
    for j in range(i, len(src)):
        depth += {"{": 1, "}": -1}.get(src[j], 0)
        if depth == 0:
            return src[m.start():j + 1]
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lua", help="Lua interpreter to use (LuaJIT or Lua 5.1-5.4)")
    args = ap.parse_args()
    failed = False

    lua = find_lua(args.lua)
    lua_tests = sorted(glob.glob(os.path.join(HERE, "lua", "test_*.lua")))
    if not lua:
        print(f"SKIPPED    {len(lua_tests)} Lua fixture(s): no luajit, lua5.1, lua5.4 or lua (use --lua)")
    else:
        env = dict(os.environ, QUESTS=QUESTS, FIXTURES=os.path.join(HERE, "lua"))
        for t in lua_tests:
            failed |= report("lua/" + os.path.basename(t), *run([lua, t], env=env))

    perl = shutil.which("perl")
    perl_tests = sorted(glob.glob(os.path.join(HERE, "perl", "test_*.pl")))
    if not perl:
        print(f"SKIPPED    {len(perl_tests)} Perl fixture(s): perl is not on PATH")
    else:
        for t in perl_tests:
            failed |= report("perl/" + os.path.basename(t), *run([perl, t, QUESTS]))

    cxx = shutil.which("g++") or shutil.which("clang++")
    cpp_dir = os.path.join(HERE, "cpp")
    if not cxx:
        print("SKIPPED    12 C++ fixture(s): no g++ or clang++ on PATH")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            item_cpp = os.path.join(SERVER, "common", "item_instance.cpp")
            scaling = [extract(item_cpp, r"void EQ::ItemInstance::Initialize\("),
                       extract(item_cpp, r"void EQ::ItemInstance::ScaleItem\("),
                       extract(item_cpp, r"const EQ::ItemData\s*\*\s*EQ::ItemInstance::GetItem\(\)\s*const")]
            scaling = None if None in scaling else "\n\n".join(scaling)
            buckets = os.path.join(SERVER, "common", "data_bucket.cpp")
            persistence = [
                extract(os.path.join(SERVER, "zone", "bot.cpp"), r"bool Bot::Save\(\)"),
                extract(buckets, r"bool DataBucket::CheckBucketMatch\("),
                extract(buckets, r"void Invalidate\("),
                extract(buckets, r"bool Persist\("),
                extract(buckets, r"bool Preload\("),
                extract(buckets, r"void DataBucket::BulkLoadEntitiesToCache\("),
                extract(buckets, r"void DataBucket::DeleteCachedBuckets\("),
            ]
            dbcore = os.path.join(SERVER, "common", "dbcore.cpp")
            strict = [
                extract(dbcore, r"DBcore::DBcore\(\)"),
                extract(dbcore, r"MySQLRequestResult DBcore::QueryDatabase\(const char \*query, uint32 querylen, bool retryOnFailureOnce\)"),
                extract(dbcore, r"bool DBcore::Open\(uint32 \*errnum, char \*errbuf\)"),
                extract(dbcore, r"MySQLRequestResult DBcore::TransactionBeginStrict\(\)"),
                extract(dbcore, r"MySQLRequestResult DBcore::TransactionCommitStrict\(\)"),
                extract(dbcore, r"void DBcore::TransactionRollbackStrict\(\)"),
                extract(dbcore, r"bool DBcore::TransactionStrictFailed\(\) const"),
            ]
            # Bot::DeleteBot, everything it calls in the database, and the repositories' real tables and keys
            bot_cpp, bot_db = (os.path.join(SERVER, "zone", f) for f in ("bot.cpp", "bot_database.cpp"))
            bot_delete = [extract(bot_cpp, r"bool Bot::DeletePet\(\)"), extract(bot_cpp, r"bool Bot::DeleteBot\(\)")] + [
                extract(bot_db, r"bool BotDatabase::%s\(" % f) for f in (
                    "DeleteBot", "DeleteItems", "DeleteTimers", "DeleteBuffs", "DeleteStance", "DeleteBotSettings",
                    "DeleteBotBlockedBuffs", "DeleteInspectMessage", "LoadPetIndex", "DeletePetStats", "DeletePetBuffs",
                    "DeletePetItems", "LoadHealRotationIDByBotID", "DeleteHealRotation")]
            repositories = []
            for name in ("inventories", "timers", "buffs", "stances", "settings", "blocked_buffs", "inspect_messages",
                         "spell_settings", "pets", "pet_buffs", "pet_inventories", "heal_rotations",
                         "heal_rotation_members", "heal_rotation_targets"):
                with open(os.path.join(SERVER, "common", "repositories", "base", f"base_bot_{name}_repository.h"),
                          encoding="utf-8", errors="replace") as fh:
                    words = re.findall(r'static std::string (?:PrimaryKey|TableName)\(\)\s*\{\s*return std::string\("(\w+)"\);', fh.read())
                key, table = words if len(words) == 2 else (None, None)
                repositories.append(key and 'REPOSITORY(Bot%sRepository, "%s", "%s")' % (
                    "".join(w.capitalize() for w in name.split("_")), table, key))
            # one attempt, then the repeats at the end of Zone::SaveZoneState as a function of their own
            save_cpp = os.path.join(SERVER, "zone", "zone_save_state.cpp")
            zone_save = [extract(save_cpp, r"static std::string ReplaceZoneState\("),
                         extract(save_cpp, r"\t// F157: a save that did not go through", r"\nvoid Zone::ClearZoneState\(")]
            zone_save = None if None in zone_save else (
                zone_save[0] + "\n\nvoid Zone::Save(std::vector<ZoneStateSpawnsRepository::ZoneStateSpawns> &spawns)\n{\n" + zone_save[1]
            ).replace("std::chrono::steady_clock", "FakeClock").replace("std::this_thread::sleep_for", "FakeSleep")
            set_mysql = extract(os.path.join(SERVER, "common", "dbcore.h"), r"void SetMySQL\(const DBcore &o\)")
            pieces = {
                "persistence.inc": None if None in persistence else "\n\n".join(persistence),
                "dbcore_strict.inc": None if None in strict or set_mysql is None else "\n\n".join(strict),
                "dbcore_setmysql.inc": set_mysql,
                "checkhandin_body.inc": extract(os.path.join(SERVER, "zone", "npc.cpp"), r"bool NPC::CheckHandin\("),
                "augment_check.inc": extract(os.path.join(SERVER, "zone", "client_packet.cpp"),
                                             r"enum class AugmentSocketCheck", r"void Client::Handle_OP_AugmentItem"),
                "combine_item_id.inc": extract(os.path.join(SERVER, "zone", "tradeskills.cpp"), r"static uint32 GetCombineItemID\("),
                "schema_fixes.inc": extract(os.path.join(SERVER, "common", "database", "database_update.cpp"),
                                            r"bool DatabaseUpdate::ApplyForkSchemaFixes\("),
                "bot_tables.inc": extract(os.path.join(SERVER, "common", "database", "database_update.cpp"),
                                          r"bool DatabaseUpdate::CreateBotTables\("),
                "bot_table_list.inc": extract(os.path.join(SERVER, "common", "database_schema.h"),
                                              r"static std::vector<std::string> GetBotTables\(\)"),
                "zone_save.inc": zone_save,
                "bot_delete.inc": None if None in bot_delete + repositories else "\n\n".join(bot_delete),
                "bot_repositories.inc": None if None in repositories else "\n".join(repositories),
                "bot_soft_delete.inc": extract(os.path.join(SERVER, "common", "repositories", "base", "base_bot_data_repository.h"),
                                               r"static int DeleteOne\("),
                "train_discipline.inc": extract(os.path.join(SERVER, "zone", "effects.cpp"), r"bool Client::TrainDiscipline\("),
                "item_instance_scaling.inc": scaling,
                # a stand-in ItemData field for every field those three functions use
                "item_fields.inc": None if scaling is None else "".join(
                    "int32 %s = 0;\n" % f for f in sorted(set(re.findall(r"m_(?:item|scaledItem)->(\w+)", scaling)))),
            }
            for name, text in pieces.items():
                if text is not None:
                    with open(os.path.join(tmp, name), "w") as fh:
                        fh.write(text)
            for test, needs in (("test_handin.cpp", "checkhandin_body.inc"),
                                ("test_augment.cpp", "augment_check.inc"),
                                ("test_shroud.cpp", None),
                                ("test_persistence.cpp", "persistence.inc"),
                                ("test_dbcore_strict.cpp", "dbcore_strict.inc"),
                                ("test_charm_scale.cpp", "item_instance_scaling.inc"),
                                ("test_tomes.cpp", "train_discipline.inc"),
                                ("test_combine_ids.cpp", "combine_item_id.inc"),
                                ("test_schema_fixes.cpp", "schema_fixes.inc"),
                                ("test_bot_tables.cpp", "bot_tables.inc"),
                                ("test_zone_save.cpp", "zone_save.inc"),
                                ("test_bot_delete.cpp", "bot_delete.inc")):
                if needs and pieces[needs] is None:
                    failed |= report("cpp/" + test, 1, f"FAIL could not find the code for {needs} in the server source")
                    continue
                exe = os.path.join(tmp, test[:-4])
                code, out = run([cxx, "-std=c++20", "-w", "-I", tmp, "-I", cpp_dir,
                                 "-I", os.path.join(SERVER, "common", "shroud"),
                                 "-I", os.path.join(SERVER, "common", "database"),
                                 os.path.join(cpp_dir, test), "-o", exe])
                if code != 0:
                    lines = ["did not compile:"] + out.splitlines()[:20]
                    failed |= report("cpp/" + test, code, "\n".join("FAIL " + line for line in lines))
                    continue
                failed |= report("cpp/" + test, *run([exe]))

    for t in sorted(glob.glob(os.path.join(HERE, "sql", "test_*.py"))):
        failed |= report("sql/" + os.path.basename(t), *run([sys.executable, t, ROOT]))

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

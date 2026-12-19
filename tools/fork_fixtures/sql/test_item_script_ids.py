#!/usr/bin/env python3
"""F133: Release-NMS-Server/utils/sql/fork/2026_12_16_item_script_ids.sql
against items (id, Name, scriptfileid, charmfile) rows from the 2026-12-01
release database, loaded into SQLite, and the server's script-name rule
(zone/quest_parser_collection.cpp) applied to the result.

    python3 test_item_script_ids.py [repo root]
"""
import os
import re
import sqlite3
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
SQL = os.path.join(ROOT, "Release-NMS-Server", "utils", "sql", "fork", "2026_12_16_item_script_ids.sql")
ITEMS = os.path.join(ROOT, "Release-NMS-Quests", "global", "items")

# (id, name, scriptfileid, charmfile) as in release-2026-12-01
FIXED = [(37950, "Guardian Expediator Mark I", 6782, ""), (37951, "Guardian Expediator Mark II", 6782, ""),
         (37952, "Guardian Expediator Mark III", 6782, ""), (37953, "Guardian Expediator Mark IV", 6782, ""),
         (87185, "Ashen Incubator", 14939, ""), (87292, "Mark of Vergalid", 32767, ""),
         (88283, "Bloodwolf Spirit Pouch", 23544, "")]
# controls: the shard vergalid/player.lua handles, its twin, another script_32767
# item, a charm-file item, and an item that already loads by id
CONTROL = [(87222, "Arid Indicolite Shard", 14929, ""), (87223, "Brilliant Indicolite Shard", 14929, ""),
           (80658, "Glowing Orb of Temporal Stasis", 32767, ""), (100085, "Tinmyn's Oil Can", 0, "CHRMWealth3Squared"),
           (84231, "Bag of Seeds", 0, "")]
IDS = [i for i, _, _, _ in FIXED]

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def fresh(rows):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, Name TEXT, scriptfileid INTEGER, charmfile TEXT)")
    db.executemany("INSERT INTO items VALUES (?, ?, ?, ?)", rows)
    return db


def script_name(scriptfileid, charmfile, item_id):
    """The server's choice of item script name (quest_parser_collection.cpp)."""
    if scriptfileid:
        return "script_%d" % scriptfileid
    if charmfile:
        return charmfile.split("#")[-1]
    return str(item_id)


def has_script(name):
    return any(os.path.isfile(os.path.join(ITEMS, name + ext)) for ext in (".lua", ".pl"))


with open(SQL, encoding="utf-8") as fh:
    text = fh.read()
sys.path.insert(0, os.path.join(ROOT, "Release-NMS-Server", "utils", "scripts"))
from generate_fork_data_fixes import split_fix   # noqa: E402  the server's own split
update, select = split_fix(text)   # SQLite accepts the backticks

pairs = {}
for ids, sfid in re.findall(r"`id` IN \(([\d, ]+)\) AND `scriptfileid` = (\d+)", update):
    pairs.update({int(i): int(sfid) for i in ids.split(",")})
pairs.update({int(i): int(s) for i, s in re.findall(r"`id` = (\d+) AND `scriptfileid` = (\d+)", update)})
check("the UPDATE names each of the seven items with its release script id (second pass)",
      pairs == {i: s for i, _, s, _ in FIXED})
check("the header lists every item it changes", all(re.search(r"--\s+%d\s" % i, text) for i in IDS))
check("before: none of the seven finds a script under the name the server looks up",
      not any(has_script(script_name(s, c, i)) for i, _, s, c in FIXED))
db = fresh(FIXED + CONTROL)
db.execute(update)
rows = db.execute("SELECT id, scriptfileid, charmfile FROM items WHERE id IN (%s)" % ",".join(map(str, IDS))).fetchall()
check("after: all seven have scriptfileid 0", all(s == 0 for _, s, _ in rows) and len(rows) == 7)
check("after: each one's item-id script exists and is the one the server picks",
      all(script_name(s, c, i) == str(i) and has_script(str(i)) for i, s, c in rows))
check("the check query then returns no rows", db.execute(select).fetchall() == [])
check("items outside the list are left as they were",
      db.execute("SELECT id, scriptfileid FROM items WHERE id IN (87222, 87223, 80658, 100085, 84231) ORDER BY id").fetchall()
      == [(80658, 32767), (84231, 0), (87222, 14929), (87223, 14929), (100085, 0)])
before = db.execute("SELECT * FROM items ORDER BY id").fetchall()
db.execute(update)
check("running it again changes nothing", db.execute("SELECT * FROM items ORDER BY id").fetchall() == before)
db = fresh([(88283, "Bloodwolf Spirit Pouch", 23544, "CHRMSomething")])
db.execute(update)
check("an item that has been given a charm file since is skipped",
      db.execute("SELECT scriptfileid FROM items WHERE id = 88283").fetchone()[0] == 23544)
local = [(i, n, 50001 if i == 87292 else s, c) for i, n, s, c in FIXED]
db = fresh(local + CONTROL)
db.execute(update)
check("a script id set locally since (Mark of Vergalid on 50001) is kept",
      db.execute("SELECT scriptfileid FROM items WHERE id = 87292").fetchone()[0] == 50001)
check("while the other six are still corrected",
      db.execute("SELECT COUNT(*) FROM items WHERE scriptfileid = 0 AND id IN (%s)" % ",".join(map(str, IDS))).fetchone()[0] == 6)
check("and the check reports the kept mapping", [r[1:4] for r in db.execute(select).fetchall()] == [(87292, "Mark of Vergalid", 50001)])
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)

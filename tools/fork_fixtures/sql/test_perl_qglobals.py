#!/usr/bin/env python3
"""F123: Release-NMS-Server/utils/sql/fork/2026_12_16_perl_npc_qglobals.sql
against npc_types (id, name, qglobal) rows from the 2026-12-01 release
database, loaded into SQLite.

    python3 test_perl_qglobals.py [repo root]
"""
import os
import re
import sqlite3
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
SQL = os.path.join(ROOT, "Release-NMS-Server", "utils", "sql", "fork", "2026_12_16_perl_npc_qglobals.sql")

# NPCs whose Perl scripts read %qglobals while qglobal = 0 (release-2026-12-01)
OFF = [21043, 85153, 216048, 277082, 279039, 279256, 294615, 294637, 294638, 294639, 294640,
       392025, 392087, 393030, 393041, 394227, 401052, 408022, 408027, 408152, 408158, 409139,
       413060, 414089, 416062, 448171, 705005, 999213, 2000431, 1120001400, 1500200076,
       1500200077, 1500200078]
# controls: same-named twins that already have the flag, and an unrelated NPC with it off
CONTROL = [(22110, "Barstre_Songweaver", 1), (21070, "Bealya_Tanilsuia", 1), (34049, "#Verrell_Cogswin", 1),
           (1500200075, "Skinwalker", 0), (279000, "an_unrelated_npc", 0)]

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def fresh():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE npc_types (id INTEGER PRIMARY KEY, name TEXT, qglobal INTEGER)")
    for i in OFF:
        db.execute("INSERT INTO npc_types VALUES (?, ?, 0)", (i, "npc%d" % i))
    db.executemany("INSERT INTO npc_types VALUES (?, ?, ?)", CONTROL)
    return db


with open(SQL, encoding="utf-8") as fh:
    text = fh.read()
chunks = text.split(";")
update = next(c for c in chunks if "UPDATE `npc_types`" in c)   # SQLite accepts the backticks
select = next(c for c in chunks if "-- VERIFY (read-only):" in c)

check("the UPDATE lists exactly the NPCs that need the flag",
      sorted(int(x) for x in re.findall(r"\d+", update.split("IN (", 1)[1])) == sorted(OFF))
check("the header lists every NPC it changes", all(re.search(r"--\s+%d\s" % i, text) for i in OFF))
db = fresh()
db.execute(update)
check("every listed NPC gets qglobal = 1",
      db.execute("SELECT COUNT(*) FROM npc_types WHERE qglobal = 1 AND id IN (%s)" % ",".join(map(str, OFF))).fetchone()[0] == len(OFF))
check("the check query then returns no rows", db.execute(select).fetchall() == [])
check("NPCs outside the list are left as they were",
      db.execute("SELECT id, qglobal FROM npc_types WHERE id IN (1500200075, 279000, 22110) ORDER BY id").fetchall()
      == [(22110, 1), (279000, 0), (1500200075, 0)])
before = db.execute("SELECT * FROM npc_types ORDER BY id").fetchall()
db.execute(update)
check("running it again changes nothing", db.execute("SELECT * FROM npc_types ORDER BY id").fetchall() == before)
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)

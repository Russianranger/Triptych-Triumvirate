#!/usr/bin/env python3
"""Round 12 fork SQL (Release-NMS-Server/utils/sql/fork/) against the release
rows it changes, loaded into SQLite, with each file's VERIFY check:

  F122  2026_12_17_drakkin_heritage_tasks.sql  tasks 600260-600271
  F70   2026_12_17_illis_taberish_task.sql     task 620015 step 0
  F27   2026_12_17_soke_icecore_spawns.sql     spawn points for Soke and Icecore

    python3 test_round12_task_sql.py [repo root]
"""
import os
import sqlite3
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
FORK = os.path.join(ROOT, "Release-NMS-Server", "utils", "sql", "fork")
sys.path.insert(0, os.path.join(ROOT, "Release-NMS-Server", "utils", "scripts"))
from generate_fork_data_fixes import split_fix   # noqa: E402  the server's own split

fails = 0
SKINWALKERS = "|".join(str(i) for i in range(1500200040, 1500200072))


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def parts(name):
    with open(os.path.join(FORK, name), encoding="utf-8") as fh:
        return split_fix(fh.read())


def tasks(rows):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE task_activities (taskid INTEGER, activityid INTEGER, req_activity_id INTEGER, step INTEGER,
            activitytype INTEGER, goalcount INTEGER, npc_match_list TEXT, item_id_list TEXT, zones TEXT,
            PRIMARY KEY (taskid, activityid));
        CREATE TABLE DUAL (x INTEGER); INSERT INTO DUAL VALUES (1);
    """)
    db.executemany("INSERT INTO task_activities VALUES (?,?,?,?,?,?,?,?,?)", rows)
    return db


def snapshot(db, table):
    return db.execute("SELECT * FROM %s ORDER BY 1, 2" % table).fetchall()


def opens_first(rows):
    """common/tasks.h: a step with a valid prerequisite opens once that step is
    done, so a step that requires itself never opens. Which steps open first?"""
    out = []
    for task, act, req, step in rows:
        if req >= 0:
            continue   # waits on another step (or on itself, forever)
        first = min(s for t, a, r, s in rows if t == task and r < 0)
        if step == first:
            out.append((task, act))
    return out


# F122: Drakkin trophy tasks ---------------------------------------------------
RELEASE_DRAKKIN = []
for h, npc in enumerate((394075,394080,394201,394118,394261,394258)):
    for k, (mob, item, src) in enumerate((("Velosk","64103","425"),("Kellet","64104","421"))):
        task = 600260 + 2*h + k
        RELEASE_DRAKKIN.extend([(task, 0, 0, 1, 3, 1, mob, item, src), (task, 1, 0, 2, 1, 1, str(npc), item, "55")])
RELEASE_DRAKKIN.append((600259, 0, -1, 1, 3, 1, "x", "1", "425"))

def trophies(rows):
    db = tasks(rows)
    for name, default in (("goalmethod",1), ("zone_version",0), ("optional",0)):
        db.execute(f"ALTER TABLE task_activities ADD COLUMN {name} INTEGER DEFAULT {default}")
    return db

apply_sql, verify = parts("2026_12_17_drakkin_heritage_tasks.sql")
db = trophies(RELEASE_DRAKKIN)
check("F122 before: no trophy task can open its first step",
      not [t for t in opens_first(db.execute("SELECT taskid, activityid, req_activity_id, step FROM task_activities "
                                             "WHERE taskid BETWEEN 600260 AND 600271").fetchall())])
check("F122 before: the check lists all 24 release steps", len(db.execute(verify).fetchall()) == 24)
db.executescript(apply_sql)
rows = db.execute("SELECT taskid, activityid, req_activity_id, step FROM task_activities WHERE taskid BETWEEN 600260 AND 600271").fetchall()
check("F122 after: each task opens its loot step first", sorted(opens_first(rows)) == [(t, 0) for t in range(600260, 600272)])
check("F122 after: the hand-in still waits on the loot step",
      db.execute("SELECT COUNT(*) FROM task_activities WHERE activityid = 1 AND req_activity_id = 0 AND taskid BETWEEN 600260 AND 600271").fetchone()[0] == 12)
check("F122 after: Velosk's skull in Vergalid (404), Kellet's head in Valdeholm (401), hand-ins in Crescent Reach (394)",
      db.execute("SELECT taskid, activityid, zones FROM task_activities WHERE taskid BETWEEN 600260 AND 600271 ORDER BY 1, 2").fetchall()
      == [(t, a, "394" if a else ("401" if t%2 else "404")) for t in range(600260,600272) for a in (0,1)])
check("F122 after: the check lists nothing", db.execute(verify).fetchall() == [])
check("F122 after: the neighbouring task is unchanged",
      db.execute("SELECT * FROM task_activities WHERE taskid = 600259").fetchall() == [RELEASE_DRAKKIN[-1] + (1, 0, 0)])
again = snapshot(db, "task_activities")
db.executescript(apply_sql)
check("F122: running it again changes nothing", snapshot(db, "task_activities") == again)
local = trophies([(600260, 0, 0, 1, 3, 1, "Velosk", "64103", "999")] + RELEASE_DRAKKIN[1:])
local.executescript(apply_sql)
check("F122: a zone set locally is kept", local.execute(
    "SELECT zones FROM task_activities WHERE taskid = 600260 AND activityid = 0").fetchone()[0] == "999")

check("F122: conflicting loot leaves its delivery untouched", local.execute(
    "SELECT zones FROM task_activities WHERE taskid=600260 AND activityid=1").fetchone()[0] == "55")
local.execute("DELETE FROM task_activities WHERE taskid=600271 AND activityid=1")
check("F122: missing delivery reported", any(x[1:3] == (600271,1) for x in local.execute(verify)))

# The numeric Lua giver retains Utenka's trial alongside its replacements.
utenka = [(600272,0,0,1,2,10,"a_training_dummy","","55"), (600272,1,0,2,4,1,"394015","","55")]
apply_sql, verify = parts("2026_12_19_utenka_trial.sql")
db = trophies(utenka)
db.executescript(apply_sql)
check("Utenka: only the kill step opens in Crescent", db.execute(
    "SELECT req_activity_id,zones FROM task_activities ORDER BY activityid").fetchall() == [(-1,"394"),(0,"394")])
check("Utenka: pair verifies", not db.execute(verify).fetchall())
local = trophies(utenka)
local.execute("UPDATE task_activities SET goalcount=20 WHERE activityid=0")
local.executescript(apply_sql)
check("Utenka: local kill count preserves the entire pair",
      local.execute("SELECT COUNT(*) FROM task_activities WHERE zones='55'").fetchone()[0] == 2)
local.execute("DELETE FROM task_activities WHERE activityid=1")
check("Utenka: missing return step reported", any(r[2] == 1 for r in local.execute(verify)))

# F70: Terror of Illis Taberish --------------------------------------------------
RELEASE_ILLIS = [
    (620015, 0, -1, 1, 0, 4, "", SKINWALKERS, "25|85|84|94|397|422|399|443"),
    (620015, 1, -1, 2, 255, 1, "", "", "202"),
]
apply_sql, verify = parts("2026_12_17_illis_taberish_task.sql")
db = tasks(RELEASE_ILLIS)
check("F70 before: the check lists the step", len(db.execute(verify).fetchall()) == 1)
db.executescript(apply_sql)   # executescript: the zone list holds semicolons inside a literal
row = db.execute("SELECT activitytype, npc_match_list, item_id_list, zones FROM task_activities "
                 "WHERE taskid = 620015 AND activityid = 0").fetchone()
check("F70 after: a Kill step over the 32 skinwalkers, with no item filter",
      row[0] == 2 and row[1] == SKINWALKERS and row[2] == "")
check("F70 after: the eight zones in the loader's format", row[3].split(";") == "25 85 84 94 397 422 399 443".split())
check("F70 after: step 1 is unchanged and the check lists nothing",
      db.execute("SELECT * FROM task_activities WHERE activityid = 1").fetchall() == [RELEASE_ILLIS[1]]
      and db.execute(verify).fetchall() == [])
again = snapshot(db, "task_activities")
db.executescript(apply_sql)
check("F70: running it again changes nothing", snapshot(db, "task_activities") == again)

db.execute("DELETE FROM task_activities WHERE activityid=0")
check("F70 reports an absent kill step", len(db.execute(verify).fetchall()) == 1)

# F27: Soke of Storms and Icecore spawn points ------------------------------------
apply_sql, verify = parts("2026_12_17_soke_icecore_spawns.sql")


def spawns(spawn2=(), entries=None):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE spawnentry (spawngroupID INTEGER, npcID INTEGER, chance INTEGER);
        CREATE TABLE spawn2 (id INTEGER PRIMARY KEY AUTOINCREMENT, spawngroupID INTEGER, zone TEXT, version INTEGER,
            x REAL, y REAL, z REAL, heading REAL, respawntime INTEGER, variance INTEGER, pathgrid INTEGER);
        CREATE TABLE DUAL (x INTEGER); INSERT INTO DUAL VALUES (1);
    """)
    if entries is None:   # release-2026-12-01: custom migration 234's spawn entries, no spawn points
        entries = [(1520009212, 1120002509, 100), (1520009213, 1120002510, 100), (1520009201, 1120002501, 100)]
    db.executemany("INSERT INTO spawnentry VALUES (?,?,?)", entries)
    db.execute("INSERT INTO spawn2 (id, spawngroupID, zone, version, x, y, z, heading, respawntime, variance, pathgrid) "
               "VALUES (1520029011, 1520009201, 'potimea', 0, 290.6, 917.7, 9.2, 0, 600, 120, 0)")
    for row in spawn2:
        db.execute("INSERT INTO spawn2 (spawngroupID, zone, version, x, y, z, heading, respawntime, variance, pathgrid) "
                   "VALUES (?,?,?,?,?,?,?,?,?,?)", row)
    return db


db = spawns()
check("F27 before: the check lists both bosses", sorted(r[2] for r in db.execute(verify).fetchall()) == [1120002509, 1120002510])
db.executescript(apply_sql)
check("F27 after: Soke in Plane of Tactics and Icecore in Plane of Nightmare, where migration 234 put them",
      db.execute("SELECT spawngroupID, zone, version, x, y, z, respawntime, variance FROM spawn2 "
                 "WHERE spawngroupID IN (1520009212, 1520009213) ORDER BY 1").fetchall()
      == [(1520009212, "potactics", 0, 1000.0, 1335.0, -325.0, 300, 60),
          (1520009213, "ponightmare", 0, 4400.0, -5800.0, 0.0, 7200, 1800)])
check("F27 after: the check lists nothing", db.execute(verify).fetchall() == [])
check("F27 after: group 1520009201 keeps its one Plane of Time point",
      db.execute("SELECT id, zone FROM spawn2 WHERE spawngroupID = 1520009201").fetchall() == [(1520029011, "potimea")])
db.executescript(apply_sql)
check("F27: running it again adds no second point", db.execute(
    "SELECT COUNT(*) FROM spawn2 WHERE spawngroupID IN (1520009212, 1520009213)").fetchone()[0] == 2)
db = spawns(spawn2=[(1520009212, "potactics", 0, 10.0, 20.0, 30.0, 0, 300, 60, 0)])
db.executescript(apply_sql)
check("F27: a group that already has a point anywhere is left alone, the other is placed",
      db.execute("SELECT spawngroupID, x FROM spawn2 WHERE spawngroupID IN (1520009212, 1520009213) ORDER BY 1").fetchall()
      == [(1520009212, 10.0), (1520009213, 4400.0)])
db = spawns(entries=[(1520009212, 999, 100)])
db.executescript(apply_sql)
check("F27: a group that no longer holds Soke or Icecore gets no point",
      db.execute("SELECT COUNT(*) FROM spawn2 WHERE spawngroupID IN (1520009212, 1520009213)").fetchone()[0] == 0)

check("F27 reports both absent group members", len(db.execute(verify).fetchall()) == 2)
print("all passed" if not fails else "%d FAILED" % fails)
sys.exit(1 if fails else 0)

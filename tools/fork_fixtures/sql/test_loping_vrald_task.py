#!/usr/bin/env python3
"""F115 (second pass): Release-NMS-Server/utils/sql/fork/2026_12_17_loping_vrald_task.sql
against the 21 release rows of task 302000 (loaded into SQLite), then the zone
loader's rules (zone/task_manager.cpp: activities 20 and up are skipped, a gap
in the numbering unloads the task) applied to the result.

    python3 test_loping_vrald_task.py [repo root]
"""
import os
import sqlite3
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
SQL = os.path.join(ROOT, "Release-NMS-Server", "utils", "sql", "fork", "2026_12_17_loping_vrald_task.sql")
fails = 0

# release-2026-12-01 task 302000: (activitytype, target, npc_match_list, item_id_list, description)
RELEASE = [
    (5, "", "", "", "Find Wegar's remains under a bush west of the Fangbreaker camp"),
    (3, "", "", "36632", "Take Wegar's Journal from his remains"),
    (1, "Vrald", "443155", "36632", "Deliver 1 Wegar's Journal to Vrald"),
    (5, "", "", "", "Follow the road north to where Wegar was waylaid"),
    (2, "", "443621", "", "Destroy the Shadowloper that stalks the old road"),
    (3, "", "", "36634", "Loot 1 Garish Festival Charm"),
    (1, "Vrald", "443155", "36634", "Deliver 1 Garish Festival Charm to Vrald"),
    (2, "", "443029|443035", "", "Kill 5 Nightwalker sentries"),
    (2, "", "443037", "", "Slay 1 a plague-ridden Nightwalker"),
    (4, "", "443622", "", "Speak with the Oracle of the Oak"),
    (2, "", "443623", "", "Root out the blighted glog imp"),
    (5, "", "", "", "Reach the hollow beneath the oracle's oak"),
    (3, "", "", "36633", "Loot 1 Idlegrime Spore"),
    (1, "", "443622", "36633", "Deliver 1 Idlegrime Spore to the Oracle of the Oak"),
    (2, "", "443624", "", "Larwynn the Haunting prowls the festival grounds"),
    (3, "", "", "36635", "Loot 1 Wegar's Missing Pages"),
    (1, "Vrald", "443155", "36635", "Deliver 1 Wegar's Missing Pages to Vrald"),
    (2, "", "443625", "", "Put Wegar's Ghost to rest on the festival grounds"),
    (2, "Elladrial", "443626", "", "Destroy the phantom Elladrial"),
    (3, "", "", "36636", "Loot 1 Wegar's Last Words"),
    (1, "Vrald", "443155", "36636", "Deliver 1 Wegar's Last Words to Vrald"),
]


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def fresh(rows=None):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE task_activities (taskid INTEGER, activityid INTEGER, req_activity_id INTEGER, step INTEGER,
            activitytype INTEGER, target_name TEXT, goalmethod INTEGER, goalcount INTEGER, npc_match_list TEXT,
            item_id_list TEXT, description_override TEXT, dz_switch_id INT DEFAULT 0, min_x REAL DEFAULT 0, min_y REAL DEFAULT 0, min_z REAL DEFAULT 0,
        max_x REAL DEFAULT 0, max_y REAL DEFAULT 0, max_z REAL DEFAULT 0, zone_version INT DEFAULT -1,
        optional INT DEFAULT 0, list_group INT DEFAULT 0, item_list TEXT DEFAULT 'Wegar''s Last Words', zones TEXT DEFAULT '443', skill_list TEXT DEFAULT '-1', spell_list TEXT DEFAULT '0', PRIMARY KEY (taskid, activityid));
        CREATE TABLE DUAL (x INTEGER); INSERT INTO DUAL VALUES (1);
    """)
    if rows is None:
        rows = [(302000, a, -1, a + 1, t, tg, 0, 1, npc, it, d) for a, (t, tg, npc, it, d) in enumerate(RELEASE)]
        rows.append((302009, 0, -1, 1, 5, "", 1, 1, "", "", "Reach the ruins where the pact was sealed"))
    db.executemany("INSERT INTO task_activities (taskid, activityid, req_activity_id, step, activitytype, target_name, goalmethod, goalcount, npc_match_list, item_id_list, description_override) VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    return db


sys.path.insert(0, os.path.join(ROOT, "Release-NMS-Server", "utils", "scripts"))
from generate_fork_data_fixes import split_fix, statements   # noqa: E402  the server's own split
with open(SQL, encoding="utf-8") as fh:
    APPLY, VERIFY = split_fix(fh.read())


def run(db, sql=None):
    db.executescript(APPLY if sql is None else sql)


def snapshot(db):
    return db.execute("SELECT * FROM task_activities ORDER BY taskid, activityid").fetchall()


def load(db, task=302000):
    """zone/task_manager.cpp: skip activities >= 20, unload the task on a gap."""
    out = []
    for row in db.execute("SELECT activityid, step, activitytype, npc_match_list, item_id_list FROM task_activities "
                          "WHERE taskid = ? ORDER BY activityid", (task,)):
        if row[0] >= 20:
            continue
        if row[0] != len(out):
            return None
        out.append(row)
    return out


before = fresh()
check("release data: the loader keeps 20 steps and the last is the loot step",
      [r[2] for r in load(before)][-1] == 3 and len(load(before)) == 20)
check("release data: the check lists the dropped step and the loot step",
      sorted(r[2] for r in before.execute(VERIFY).fetchall()) == [19, 20])

db = fresh()
run(db)
steps = load(db)
check("after: twenty activities, numbered 0-19 with no gap", steps is not None and len(steps) == 20
      and db.execute("SELECT COUNT(*) FROM task_activities WHERE taskid = 302000").fetchone()[0] == 20)
check("after: the last step is the hand-in of Wegar's Last Words to Vrald",
      steps[-1] == (19, 20, 1, "443155", "36636"))
check("after: its text is the release hand-in's",
      db.execute("SELECT target_name, description_override FROM task_activities WHERE taskid = 302000 AND activityid = 19")
      .fetchone() == ("Vrald", "Deliver 1 Wegar's Last Words to Vrald"))
check("after: activities 0-18 are unchanged", snapshot(db)[:19] == snapshot(before)[:19])
check("after: the check lists nothing", db.execute(VERIFY).fetchall() == [])
check("after: other tasks are unchanged",
      db.execute("SELECT * FROM task_activities WHERE taskid <> 302000").fetchall()
      == before.execute("SELECT * FROM task_activities WHERE taskid <> 302000").fetchall())

again = snapshot(db)
run(db)
check("running it again changes nothing", snapshot(db) == again)

half = fresh()
run(half, statements(APPLY)[0] + ";")
check("between the statements the task still loads (activity 20 is skipped)", load(half) is not None
      and load(half)[-1][2:] == (1, "443155", "36636"))
run(half)
check("and a full run from there finishes the job", snapshot(half) == snapshot(db))

custom = fresh([(302000, a, -1, a + 1, 1, "", 0, 1, "443155", "36636", "custom") for a in range(20)])
custom_before = snapshot(custom)
run(custom)
check("a task 302000 already reshaped is left alone", snapshot(custom) == custom_before)

no_handin = fresh([r for r in [(302000, a, -1, a + 1, t, tg, 0, 1, npc, it, d)
                               for a, (t, tg, npc, it, d) in enumerate(RELEASE)] if r[1] != 20])
nh_before = snapshot(no_handin)
run(no_handin)
check("without the release hand-in row the loot step is left alone", snapshot(no_handin) == nh_before)

for field, act, value in [("description_override",19,"custom"), ("goalcount",20,3),
                          ("description_override",20,"custom"), ("zones",20,"999"), ("min_x",20,5)]:
    db = fresh()
    db.execute("UPDATE task_activities SET "+field+"=? WHERE taskid=302000 AND activityid=?", (value,act))
    original = snapshot(db)
    run(db)
    check("F115 protects customized " + field, snapshot(db)==original and bool(db.execute(VERIFY).fetchall()))
db = fresh()
run(db)
db.execute("DELETE FROM task_activities WHERE taskid=302000 AND activityid=19")
check("missing final activity is visible", bool(db.execute(VERIFY).fetchall()))
print("all passed" if fails == 0 else "%d FAILED" % fails)
sys.exit(1 if fails else 0)

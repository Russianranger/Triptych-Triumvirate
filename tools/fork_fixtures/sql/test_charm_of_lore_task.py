#!/usr/bin/env python3
"""F05 (second pass): Release-NMS-Server/utils/sql/fork/2026_12_17_charm_of_lore_task.sql
against the 37 release rows of task 3666 (loaded into SQLite), then the
server's loader limit (20 steps) and step selection (common/tasks.h) applied
to the result.

    python3 test_charm_of_lore_task.py [repo root]
"""
import os
import sqlite3
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
SQL = os.path.join(ROOT, "Release-NMS-Server", "utils", "sql", "fork", "2026_12_17_charm_of_lore_task.sql")
IDS = list(range(58715, 58751)) + [58767]
fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def fresh(rows=None):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE task_activities (taskid INTEGER, activityid INTEGER, req_activity_id INTEGER, step INTEGER,
            activitytype INTEGER, goalmethod INTEGER, goalcount INTEGER, item_id_list TEXT,
            description_override TEXT, npc_match_list TEXT, PRIMARY KEY (taskid, activityid));
        CREATE TABLE data_buckets (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT, value TEXT, expires INTEGER DEFAULT 0,
            account_id INTEGER DEFAULT 0, character_id INTEGER DEFAULT 0, npc_id INTEGER DEFAULT 0, bot_id INTEGER DEFAULT 0,
            zone_id INTEGER DEFAULT 0, instance_id INTEGER DEFAULT 0);
        CREATE TABLE DUAL (x INTEGER); INSERT INTO DUAL VALUES (1);
    """)
    if rows is None:   # release-2026-12-01: one Deliver step per artifact, steps 1-37
        rows = [(3666, a, -1, a + 1, 1, 0, 1, str(i), "Give Hemfar artifact %d" % i, "394227") for a, i in enumerate(IDS)]
        rows.append((5787, 0, -1, 0, 2, 0, 1, None, "another task", None))
    db.executemany("INSERT INTO task_activities VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    return db


sys.path.insert(0, os.path.join(ROOT, "Release-NMS-Server", "utils", "scripts"))
from generate_fork_data_fixes import split_fix   # noqa: E402  the server's own split
with open(SQL, encoding="utf-8") as fh:
    APPLY, VERIFY = split_fix(fh.read())


def run(db):
    db.executescript(APPLY)


def verify(db):
    return db.execute(VERIFY).fetchall()


def loaded(db):
    """What the server loads: the first 20 steps (MAXACTIVITIESPERTASK)."""
    return db.execute("SELECT activityid, req_activity_id, step, goalmethod, goalcount, item_id_list FROM task_activities "
                      "WHERE taskid = 3666 AND activityid < 20 ORDER BY activityid").fetchall()


def open_steps(rows, done=()):
    """common/tasks.h GetActiveElements for steps with no prerequisite."""
    todo = [r for r in rows if r[0] not in done]
    if not todo:
        return []
    current = min(r[2] for r in todo)
    sequence = all(r[2] == 0 for r in rows)
    if sequence:
        return [todo[0][0]]
    return [r[0] for r in todo if r[2] <= current]


db = fresh()
check("before: the check lists steps 1-36 (step 0 already opens first) and the missing flag",
      len(verify(db)) == 36 + 1 and verify(db)[-1][0].startswith("F05 flag"))
before = loaded(db)
check("before: the server loads 20 of 37 steps and opens one at a time",
      len(before) == 20 and open_steps(before) == [0] and db.execute(
          "SELECT COUNT(*) FROM task_activities WHERE taskid = 3666").fetchone()[0] == 37)
run(db)
after = loaded(db)
total = db.execute("SELECT COUNT(*) FROM task_activities WHERE taskid = 3666").fetchone()[0]
check("after: 20 steps, all of them loaded", total == 20 and len(after) == 20)
check("steps 0-18 keep one artifact each, in the release order", [r[5] for r in after[:19]] == [str(i) for i in IDS[:19]])
check("step 19 counts the last 18 artifacts and only a script can update it",
      after[19][3] == 2 and after[19][4] == 18 and after[19][5].split("|") == [str(i) for i in IDS[19:]])
check("every step is open at once, so artifacts can come in any order", open_steps(after) == list(range(20)))
check("the script's flag is set", db.execute(
    "SELECT value FROM data_buckets WHERE key = 'nms_fork:charm_of_lore_tasks' AND character_id = 0").fetchall() == [("grouped",)])
check("other tasks are untouched", db.execute("SELECT COUNT(*) FROM task_activities WHERE taskid = 5787").fetchone()[0] == 1)
check("the check then lists nothing", verify(db) == [])
snapshot = db.execute("SELECT * FROM task_activities ORDER BY taskid, activityid").fetchall()
run(db)
check("running it again changes nothing", db.execute("SELECT * FROM task_activities ORDER BY taskid, activityid").fetchall()
      == snapshot and db.execute("SELECT COUNT(*) FROM data_buckets").fetchone()[0] == 1)

# a task someone changed locally: step 19 no longer the release row
rows = [(3666, a, -1, a + 1, 1, 0, 1, str(i), "x", "394227") for a, i in enumerate(IDS)]
rows[19] = (3666, 19, -1, 20, 1, 0, 2, "58734", "x", "394227")
db = fresh(rows)
run(db)
check("a locally changed step 19: nothing is deleted and no flag is set",
      db.execute("SELECT COUNT(*) FROM task_activities WHERE taskid = 3666").fetchone()[0] == 37
      and db.execute("SELECT COUNT(*) FROM data_buckets").fetchone()[0] == 0)
check("and the check reports it, so the operator sees the task was left alone", len(verify(db)) > 0)
# a flag left over from an earlier run, then the release rows imported again
db = fresh()
db.execute("INSERT INTO data_buckets (key, value) VALUES ('nms_fork:charm_of_lore_tasks', 'grouped')")
run(db)
check("re-imported release rows with an old flag still end grouped, with one flag",
      db.execute("SELECT COUNT(*) FROM task_activities WHERE taskid = 3666").fetchone()[0] == 20
      and db.execute("SELECT COUNT(*) FROM data_buckets").fetchone()[0] == 1)
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)

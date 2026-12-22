"""F155. Run the embedded statements on task copies, and check that the copies are still unused."""
from pathlib import Path
import re
import sqlite3
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
utils = root / "Release-NMS-Server/utils"
sys.path.insert(0, str(utils / "scripts"))
from generate_fork_data_fixes import split_fix, statements

writes, check = split_fix((utils / "sql/fork/2026_12_22_unused_task_copies.sql").read_text())
COPIES = sorted({int(n) for n in re.findall(r"\b920\d{3}\b", re.sub(r"--[^\n]*", "", writes))})
# the only task sets that list a copy (release-2026-12-01)
SETS = {3, 6, 7, 11, 13, 14, 18, 19, 20}


fails = 0


def expect(name, ok):
    global fails
    fails += not ok
    print(("ok   " if ok else "FAIL ") + name)


db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT, enabled INTEGER);
CREATE TABLE reward_sources (source_type, source_id, reward_set_id);
CREATE TABLE reward_option_entries (reward_set_id, option_id, reward_id);
CREATE TABLE rewards (reward_id INTEGER PRIMARY KEY, reward_type);
CREATE TABLE character_tasks (charid, taskid);
""")


def task(task_id, *types, source_type=2):
    db.execute("INSERT INTO tasks VALUES (?,'t',1)", (task_id,))
    db.execute("INSERT INTO reward_sources VALUES (?,?,?)", (source_type, task_id, task_id))
    for t in types:
        reward = db.execute("INSERT INTO rewards (reward_type) VALUES (?)", (t,)).lastrowid
        db.execute("INSERT INTO reward_option_entries VALUES (?,1,?)", (task_id, reward))


def apply():
    before = db.total_changes
    for q in statements(writes):
        db.execute(q)
    return db.total_changes - before


def on():
    return {row[0] for row in db.execute("SELECT id FROM tasks WHERE enabled<>0")}


for copy in COPIES:
    task(copy, 0, 1, 4, 6)
task(303000, 0, 1)   # the task players get
task(920178, 0, 6)   # a group mission of the same import, which the server skips quietly
expect("the statements name 23 copies", len(COPIES) == 23)
expect("the check lists every copy before", len(db.execute(check).fetchall()) == 23)
expect("all copies go off and nothing else", apply() == 23 and on() == {303000, 920178})
expect("the check is empty and a repeat changes nothing", not db.execute(check).fetchall() and apply() == 0)

db.execute("UPDATE tasks SET enabled=1")
db.execute("INSERT INTO character_tasks VALUES (7,920181)")
expect("a copy somebody holds stays on", apply() == 22 and 920181 in on())
expect("and is reported with its holder", [r[1::2] for r in db.execute(check).fetchall()] == [(920181, 1)])
db.execute("DELETE FROM character_tasks")

db.execute("UPDATE tasks SET enabled=1")
db.execute("UPDATE rewards SET reward_type=1 WHERE reward_type=6")
expect("copies whose rewards the server can pay stay on", apply() == 0 and not db.execute(check).fetchall())

# When one of these fails, upstream has started to use the copies: replace the
# file by one that switches them on again (FORK_FIXES.md, F155).
quests = root / "Release-NMS-Quests"
offered, opened = set(), set()
for path in [*quests.rglob("*.lua"), *quests.rglob("*.pl"), *(root / "Release-NMS-Plugins").glob("*.pl")]:
    text = path.read_text(encoding="utf-8", errors="replace")
    code = re.sub(r"--[^\n]*" if path.suffix == ".lua" else r"(?m)(?:^|(?<=[\s;]))#[^\n]*", "", text)
    offered |= {int(n) for n in re.findall(r"\b920\d{3}\b", code)} & set(COPIES)
    opened |= {int(n) for n in re.findall(r"(?i)(?:task_?set_?selector\s*\(\s*|\btaskset\s*=\s*)(\d+)", code)}
expect("no script offers a copy " + str(sorted(offered) or ""), not offered)
expect("the search finds the task sets scripts open", 23 in opened)
expect("no script opens a task set with a copy " + str(sorted(opened & SETS) or ""), not opened & SETS)
types = re.search(r"enum class RewardType[^{]*\{(.*?)\}", (root / "Release-NMS-Server/common/reward_selection.h").read_text(), re.S)
expect("the server still has no reward type 6", types and max(map(int, re.findall(r"=\s*(\d+)", types[1]))) == 5)
sys.exit(1 if fails else 0)

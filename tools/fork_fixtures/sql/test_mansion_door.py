#!/usr/bin/env python3
"""F26: Release-NMS-Server/utils/sql/fork/2026_12_16_mechanotus_mansion_door_id.sql
against the mechanotus rows of the doors table in the 2026-12-01 release
database (id, doorid, version, name), loaded into SQLite.

    python3 test_mansion_door.py [repo root]
"""
import os
import sqlite3
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
SQL = os.path.join(ROOT, "Release-NMS-Server", "utils", "sql", "fork", "2026_12_16_mechanotus_mansion_door_id.sql")

# (id, doorid, version, name) for zone 'mechanotus', release-2026-12-01
ROWS = [
    (18213, 1, 0, 'OBJ_CATAPULT_NEW'), (18214, 2, 0, 'OBJ_CATAPULT_NEW'),
    (18215, 3, 0, 'OBJ_MMC_MAINDR'), (18216, 4, 0, 'OBJ_DOOR_DOUBLE'),
    (18217, 5, 0, 'OBJ_HANDLE_B'), (18218, 6, 0, 'OBJ_HANDLE_B'), (18219, 7, 0, 'OBJ_HANDLE_B'),
    (18220, 8, 0, 'OBJ_HANDLE_B'), (18221, 9, 0, 'OBJ_HANDLE_B'), (18222, 10, 0, 'OBJ_HANDLE_B'),
    (18223, 11, 0, 'OBJ_HANDLE_B'), (18224, 12, 0, 'OBJ_HANDLE_B'), (18225, 13, 0, 'OBJ_ELEVPADA'),
    (18226, 14, 0, 'OBJ_ELEVPADA'), (18227, 15, 0, 'OBJ_ELEVPADA'), (18228, 16, 0, 'OBJ_ELEVPADA'),
    (18229, 17, 0, 'OBJ_HANDLE_B'), (18230, 18, 0, 'OBJ_HANDLE_B'), (18231, 19, 0, 'OBJ_HANDLE_B'),
    (18232, 20, 0, 'OBJ_HANDLE_B'), (18233, 21, 0, 'OBJ_HANDLE_B'), (18234, 22, 0, 'OBJ_HANDLE_B'),
    (18235, 23, 0, 'OBJ_HANDLE_B'), (18236, 24, 0, 'OBJ_HANDLE_B'), (18237, 25, 0, 'OBJ_ELEVPADA'),
    (18238, 26, 0, 'OBJ_ELEVPADA'), (18239, 27, 0, 'OBJ_ELEVPADA'), (18240, 28, 0, 'OBJ_ELEVPADA'),
    (18241, 29, 0, 'OBJ_HANDLE_B'), (18242, 30, 0, 'OBJ_HANDLE_B'), (18243, 31, 0, 'OBJ_HANDLE_B'),
    (18244, 32, 0, 'OBJ_HANDLE_B'), (18245, 33, 0, 'OBJ_HANDLE_B'), (18246, 34, 0, 'OBJ_HANDLE_B'),
    (18247, 35, 0, 'OBJ_HANDLE_B'), (18248, 36, 0, 'OBJ_HANDLE_B'), (18249, 37, 0, 'OBJ_ELEVPADA'),
    (18250, 38, 0, 'OBJ_ELEVPADA'), (18251, 39, 0, 'OBJ_ELEVPADA'), (18252, 40, 0, 'OBJ_ELEVPADA'),
    (18253, 41, 0, 'OBJ_HANDLE_B'), (18254, 42, 0, 'OBJ_HANDLE_B'), (18255, 43, 0, 'OBJ_HANDLE_B'),
    (18256, 44, 0, 'OBJ_HANDLE_B'), (18257, 45, 0, 'OBJ_HANDLE_B'), (18258, 46, 0, 'OBJ_HANDLE_B'),
    (18259, 47, 0, 'OBJ_HANDLE_B'), (18260, 48, 0, 'OBJ_HANDLE_B'), (18261, 49, 0, 'OBJ_HANDLE_B'),
    (18262, 50, 0, 'OBJ_HANDLE_B'), (18263, 51, 0, 'OBJ_HANDLE_B'), (18264, 52, 0, 'OBJ_HANDLE_B'),
    (18265, 53, 0, 'OBJ_HANDLE_B'), (18266, 54, 0, 'OBJ_HANDLE_B'), (18267, 55, 0, 'OBJ_HANDLE_B'),
    (18268, 56, 0, 'OBJ_HANDLE_B'), (18269, 57, 0, 'OBJ_ELEVPADA'), (18270, 58, 0, 'OBJ_ELEVPADA'),
    (18271, 59, 0, 'OBJ_ELEVPADA'), (18272, 60, 0, 'OBJ_ELEVPADA'), (18273, 61, 0, 'OBJ_ELEVPADA'),
    (18274, 62, 0, 'OBJ_ELEVPADA'), (18275, 63, 0, 'OBJ_ELEVPADA'), (18276, 64, 0, 'OBJ_ELEVPADA'),
    (18277, 65, 0, 'OBJ_HANDLE_B'), (18278, 66, 0, 'OBJ_HANDLE_B'),
    (18279, 67, 0, 'OBJ_HANDLE_LEVERA'), (18280, 68, 0, 'OBJ_HANDLE_LEVERA'),
    (18281, 69, 0, 'OBJ_BARCKS_ELEV'), (18282, 70, 0, 'OBJ_BARCKS_ELEV'),
    (18283, 71, 0, 'OBJ_BARCKS_ELEV'), (18284, 72, 0, 'OBJ_HANDLE_LEVERA'),
    (18285, 73, 0, 'OBJ_HANDLE_LEVERA'), (18286, 74, 0, 'OBJ_BARCKS_DR'),
    (18287, 75, 0, 'OBJ_BARCKS_DR'), (18288, 77, 0, 'OBJ_STORAGE_DR'),
    (18289, 76, 0, 'OBJ_STORAGE_DR'), (18290, 78, 0, 'OBJ_HANDLE_B'),
    (18291, 79, 0, 'OBJ_HANDLE_B'), (18292, 80, 0, 'OBJ_ELEVPADA'), (18293, 81, 0, 'OBJ_ZEP_DR'),
    (18294, 82, 0, 'OBJ_STORAGE_DR'), (18295, 83, 0, 'OBJ_STORAGE_DR'),
    (18296, 84, 0, 'OBJ_STORAGE_DR'), (18297, 85, 0, 'OBJ_STORAGE_DR'),
    (18298, 86, 0, 'OBJ_STORAGE_DR'), (18299, 87, 0, 'OBJ_STORAGE_DR'),
    (18300, 88, 0, 'OBJ_STORAGE_DR'), (18301, 89, 0, 'OBJ_STORAGE_DR'),
    (18302, 91, 0, 'OBJ_STORAGE_DR'), (18303, 92, 0, 'OBJ_STORAGE_DR'),
    (18304, 93, 0, 'OBJ_STORAGE_DR'), (18305, 94, 0, 'OBJ_STORAGE_DR'),
    (18306, 95, 0, 'OBJ_STORAGE_DR'), (18307, 96, 0, 'OBJ_STORAGE_DR'),
    (18308, 97, 0, 'OBJ_STORAGE_DR'), (18309, 98, 0, 'OBJ_HANDLE_LEVERA'),
    (18310, 99, 0, 'OBJ_HANDLE_LEVERA'), (18311, 100, 0, 'OBJ_ZEP_INNRDR'),
    (18312, 101, 0, 'OBJ_ZEP_INNRDR'), (18313, 102, 0, 'OBJ_ZEP_INNRDR'),
    (18314, 103, 0, 'OBJ_ZEP_INNRDR'), (18315, 104, 0, 'OBJ_ZEP_INNRDR'),
    (18316, 105, 0, 'OBJ_ZEP_INNRDR'), (18317, 106, 0, 'OBJ_ZEP_INNRDR'),
    (18318, 107, 0, 'OBJ_ZEP_INNRDR'), (18319, 108, 0, 'OBJ_ZEP_INNRDR'),
    (18320, 109, 0, 'OBJ_ZEP_INNRDR'), (18321, 90, 0, 'OBJ_ELEVPADB'),
    (18322, 110, 0, 'OBJ_STORAGE_DR'), (18323, 111, 0, 'OBJ_STORAGE_DR'),
    (18324, 112, 0, 'OBJ_STORAGE_DR'), (18325, 113, 0, 'OBJ_STORAGE_DR'),
    (18326, 114, 0, 'OBJ_STORAGE_DR'), (18327, 115, 0, 'OBJ_STORAGE_DR'),
    (18328, 116, 0, 'OBJ_STORAGE_DR'), (18329, 117, 0, 'OBJ_STORAGE_DR'),
    (18330, 118, 0, 'OBJ_STORAGE_DR'), (18331, 119, 0, 'OBJ_SCRAPC'),
    (147307, 1, 100, 'OBJ_CATAPULT_NEW'), (147308, 2, 100, 'OBJ_CATAPULT_NEW'),
    (147309, 3, 100, 'OBJ_MMC_MAINDR'), (147310, 4, 100, 'OBJ_DOOR_DOUBLE'),
    (147311, 5, 100, 'OBJ_HANDLE_B'), (147312, 6, 100, 'OBJ_HANDLE_B'),
    (147313, 7, 100, 'OBJ_HANDLE_B'), (147314, 8, 100, 'OBJ_HANDLE_B'),
    (147315, 9, 100, 'OBJ_HANDLE_B'), (147316, 10, 100, 'OBJ_HANDLE_B'),
    (147317, 11, 100, 'OBJ_HANDLE_B'), (147318, 12, 100, 'OBJ_HANDLE_B'),
    (147319, 13, 100, 'OBJ_ELEVPADA'), (147320, 14, 100, 'OBJ_ELEVPADA'),
    (147321, 15, 100, 'OBJ_ELEVPADA'), (147322, 16, 100, 'OBJ_ELEVPADA'),
    (147323, 17, 100, 'OBJ_HANDLE_B'), (147324, 18, 100, 'OBJ_HANDLE_B'),
    (147325, 19, 100, 'OBJ_HANDLE_B'), (147326, 20, 100, 'OBJ_HANDLE_B'),
    (147327, 21, 100, 'OBJ_HANDLE_B'), (147328, 22, 100, 'OBJ_HANDLE_B'),
    (147329, 23, 100, 'OBJ_HANDLE_B'), (147330, 24, 100, 'OBJ_HANDLE_B'),
    (147331, 25, 100, 'OBJ_ELEVPADA'), (147332, 26, 100, 'OBJ_ELEVPADA'),
    (147333, 27, 100, 'OBJ_ELEVPADA'), (147334, 28, 100, 'OBJ_ELEVPADA'),
    (147335, 29, 100, 'OBJ_HANDLE_B'), (147336, 30, 100, 'OBJ_HANDLE_B'),
    (147337, 31, 100, 'OBJ_HANDLE_B'), (147338, 32, 100, 'OBJ_HANDLE_B'),
    (147339, 33, 100, 'OBJ_HANDLE_B'), (147340, 34, 100, 'OBJ_HANDLE_B'),
    (147341, 35, 100, 'OBJ_HANDLE_B'), (147342, 36, 100, 'OBJ_HANDLE_B'),
    (147343, 37, 100, 'OBJ_ELEVPADA'), (147344, 38, 100, 'OBJ_ELEVPADA'),
    (147345, 39, 100, 'OBJ_ELEVPADA'), (147346, 40, 100, 'OBJ_ELEVPADA'),
    (147347, 41, 100, 'OBJ_HANDLE_B'), (147348, 42, 100, 'OBJ_HANDLE_B'),
    (147349, 43, 100, 'OBJ_HANDLE_B'), (147350, 44, 100, 'OBJ_HANDLE_B'),
    (147351, 45, 100, 'OBJ_HANDLE_B'), (147352, 46, 100, 'OBJ_HANDLE_B'),
    (147353, 47, 100, 'OBJ_HANDLE_B'), (147354, 48, 100, 'OBJ_HANDLE_B'),
    (147355, 49, 100, 'OBJ_HANDLE_B'), (147356, 50, 100, 'OBJ_HANDLE_B'),
    (147357, 51, 100, 'OBJ_HANDLE_B'), (147358, 52, 100, 'OBJ_HANDLE_B'),
    (147359, 53, 100, 'OBJ_HANDLE_B'), (147360, 54, 100, 'OBJ_HANDLE_B'),
    (147361, 55, 100, 'OBJ_HANDLE_B'), (147362, 56, 100, 'OBJ_HANDLE_B'),
    (147363, 57, 100, 'OBJ_ELEVPADA'), (147364, 58, 100, 'OBJ_ELEVPADA'),
    (147365, 59, 100, 'OBJ_ELEVPADA'), (147366, 60, 100, 'OBJ_ELEVPADA'),
    (147367, 61, 100, 'OBJ_ELEVPADA'), (147368, 62, 100, 'OBJ_ELEVPADA'),
    (147369, 63, 100, 'OBJ_ELEVPADA'), (147370, 64, 100, 'OBJ_ELEVPADA'),
    (147371, 65, 100, 'OBJ_HANDLE_B'), (147372, 66, 100, 'OBJ_HANDLE_B'),
    (147373, 67, 100, 'OBJ_HANDLE_LEVERA'), (147374, 68, 100, 'OBJ_HANDLE_LEVERA'),
    (147375, 69, 100, 'OBJ_BARCKS_ELEV'), (147376, 70, 100, 'OBJ_BARCKS_ELEV'),
    (147377, 71, 100, 'OBJ_BARCKS_ELEV'), (147378, 72, 100, 'OBJ_HANDLE_LEVERA'),
    (147379, 73, 100, 'OBJ_HANDLE_LEVERA'), (147380, 74, 100, 'OBJ_BARCKS_DR'),
    (147381, 75, 100, 'OBJ_BARCKS_DR'), (147382, 77, 100, 'OBJ_STORAGE_DR'),
    (147383, 76, 100, 'OBJ_STORAGE_DR'), (147384, 78, 100, 'OBJ_HANDLE_B'),
    (147385, 79, 100, 'OBJ_HANDLE_B'), (147386, 80, 100, 'OBJ_ELEVPADA'),
    (147387, 81, 100, 'OBJ_ZEP_DR'), (147388, 82, 100, 'OBJ_STORAGE_DR'),
    (147389, 83, 100, 'OBJ_STORAGE_DR'), (147390, 84, 100, 'OBJ_STORAGE_DR'),
    (147391, 85, 100, 'OBJ_STORAGE_DR'), (147392, 86, 100, 'OBJ_STORAGE_DR'),
    (147393, 87, 100, 'OBJ_STORAGE_DR'), (147394, 88, 100, 'OBJ_STORAGE_DR'),
    (147395, 89, 100, 'OBJ_STORAGE_DR'), (147396, 91, 100, 'OBJ_STORAGE_DR'),
    (147397, 92, 100, 'OBJ_STORAGE_DR'), (147398, 93, 100, 'OBJ_STORAGE_DR'),
    (147399, 94, 100, 'OBJ_STORAGE_DR'), (147400, 95, 100, 'OBJ_STORAGE_DR'),
    (147401, 96, 100, 'OBJ_STORAGE_DR'), (147402, 97, 100, 'OBJ_STORAGE_DR'),
    (147403, 98, 100, 'OBJ_HANDLE_LEVERA'), (147404, 99, 100, 'OBJ_HANDLE_LEVERA'),
    (147405, 100, 100, 'OBJ_ZEP_INNRDR'), (147406, 101, 100, 'OBJ_ZEP_INNRDR'),
    (147407, 102, 100, 'OBJ_ZEP_INNRDR'), (147408, 103, 100, 'OBJ_ZEP_INNRDR'),
    (147409, 104, 100, 'OBJ_ZEP_INNRDR'), (147410, 105, 100, 'OBJ_ZEP_INNRDR'),
    (147411, 106, 100, 'OBJ_ZEP_INNRDR'), (147412, 107, 100, 'OBJ_ZEP_INNRDR'),
    (147413, 108, 100, 'OBJ_ZEP_INNRDR'), (147414, 109, 100, 'OBJ_ZEP_INNRDR'),
    (147415, 90, 100, 'OBJ_ELEVPADB'), (147416, 110, 100, 'OBJ_STORAGE_DR'),
    (147417, 111, 100, 'OBJ_STORAGE_DR'), (147418, 112, 100, 'OBJ_STORAGE_DR'),
    (147419, 113, 100, 'OBJ_STORAGE_DR'), (147420, 114, 100, 'OBJ_STORAGE_DR'),
    (147421, 115, 100, 'OBJ_STORAGE_DR'), (147422, 116, 100, 'OBJ_STORAGE_DR'),
    (147423, 117, 100, 'OBJ_STORAGE_DR'), (147424, 118, 100, 'OBJ_STORAGE_DR'),
    (147425, 119, 100, 'OBJ_SCRAPC'), (152422, 300, 0, 'OBJ_MANSION_DOOR'),
]

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def fresh(extra=()):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE doors (id INTEGER PRIMARY KEY, doorid INTEGER, zone TEXT, version INTEGER, name TEXT)")
    for row_id, doorid, version, name in list(ROWS) + list(extra):
        db.execute("INSERT INTO doors VALUES (?, ?, 'mechanotus', ?, ?)", (row_id, doorid, version, name))
    return db


sys.path.insert(0, os.path.join(ROOT, "Release-NMS-Server", "utils", "scripts"))
from generate_fork_data_fixes import split_fix   # noqa: E402  the server's own split

with open(SQL, encoding="utf-8") as fh:
    update, verify = split_fix(fh.read())   # SQLite accepts the backticks

db = fresh()
check("before: the check lists the unmoved door", len(db.execute(verify).fetchall()) == 1)
db.execute(update)
check("the mansion door (row 152422) moves from 300 to 120",
      db.execute("SELECT id, doorid, version, name FROM doors WHERE name = 'OBJ_MANSION_DOOR'").fetchall()
      == [(152422, 120, 0, "OBJ_MANSION_DOOR")])
check("the check then lists nothing", db.execute(verify).fetchall() == [])
check("its 8-bit id 120 is unique in versions 0 and 100",
      db.execute("SELECT COUNT(*) FROM doors WHERE version IN (0, 100) AND (doorid % 256) = 120").fetchone()[0] == 1)
check("before the move, 300 truncated to 44, which OBJ_HANDLE_B already uses",
      300 % 256 == 44 and fresh().execute("SELECT name FROM doors WHERE version = 0 AND doorid = 44").fetchone()[0] == "OBJ_HANDLE_B")
before = db.execute("SELECT * FROM doors ORDER BY id").fetchall()
db.execute(update)
check("running it again changes nothing", db.execute("SELECT * FROM doors ORDER BY id").fetchall() == before)
db = fresh([(999999, 120, 0, "LOCAL_EDIT")])
db.execute(update)
check("a local door already on 120 blocks the move",
      db.execute("SELECT doorid FROM doors WHERE id = 152422").fetchone()[0] == 300)
check("and the check reports the door it left", [r[1:3] for r in db.execute(verify).fetchall()] == [(152422, 300)])
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)

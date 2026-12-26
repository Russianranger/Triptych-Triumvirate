"""F159. Run the embedded statements on a small world, with liaisons, lists and spawns already there."""
from pathlib import Path
import re
import sqlite3
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
server = root / "Release-NMS-Server"
sys.path.insert(0, str(server / "utils/scripts"))
from generate_fork_data_fixes import split_fix, statements

writes, check = split_fix((server / "utils/sql/fork/2026_12_26_bazaar_merc_liaison.sql").read_text())
ID = 1700000100
LIAISON = 71


fails = 0


def expect(name, ok):
    global fails
    fails += not ok
    print(("ok   " if ok else "FAIL ") + name)


def world(human=(20, 20, 8, 8)):
    """The human liaison of the Plane of Knowledge, a banker in the Bazaar and the human list, as many as given of each grade."""
    db = sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE DUAL (x); INSERT INTO DUAL VALUES (1);
    CREATE TABLE npc_types (id INTEGER PRIMARY KEY, name TEXT NOT NULL, lastname TEXT, level, race, class, bodytype, hp, gender, texture, size,
        face, luclin_hairstyle, luclin_haircolor, luclin_eyecolor, luclin_eyecolor2, luclin_beardcolor, luclin_beard, findable, special_abilities TEXT);
    CREATE TABLE spawngroup (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
    CREATE TABLE spawnentry (spawngroupID, npcID, chance, PRIMARY KEY (spawngroupID, npcID));
    CREATE TABLE spawn2 (id INTEGER PRIMARY KEY, spawngroupID, zone TEXT, version, x, y, z, heading, respawntime, variance, pathgrid);
    CREATE TABLE merc_types (merc_type_id INTEGER PRIMARY KEY, proficiency_id);
    CREATE TABLE merc_templates (merc_template_id INTEGER PRIMARY KEY, merc_type_id);
    CREATE TABLE merc_merchant_templates (merc_merchant_template_id INTEGER PRIMARY KEY, name TEXT, qglobal TEXT);
    CREATE TABLE merc_merchant_template_entries (merc_merchant_template_entry_id INTEGER PRIMARY KEY, merc_merchant_template_id, merc_template_id);
    CREATE TABLE merc_merchant_entries (merc_merchant_entry_id INTEGER PRIMARY KEY, merc_merchant_template_id, merchant_id);
    INSERT INTO merc_types VALUES (11,1),(12,2),(13,3),(14,4);
    INSERT INTO merc_merchant_templates VALUES (1,'Default Human Mercenaries',''),(6,'Default Dark Elf Mercenaries','');
    INSERT INTO merc_merchant_entries VALUES (40,1,202096);
    """)
    mercs = [(100 * grade + n, 10 + grade) for grade in (4, 2, 3, 1) for n in range(human[grade - 1])]
    db.executemany("INSERT INTO merc_templates VALUES (?,?)", mercs + [(1000 + n, 11) for n in range(56)])
    db.executemany("INSERT INTO merc_merchant_template_entries (merc_merchant_template_id, merc_template_id) VALUES (?,?)",
                   [(1, merc) for merc, _ in mercs] + [(6, 1000 + n) for n in range(56)])
    stand(db, 202096, "Guardian_Vaehan", LIAISON, "poknowledge")
    stand(db, 12000145, "Banker_Lane", 40, "bazaar")
    return db


def stand(db, npc, name, cls, zone, version=0):
    db.execute("INSERT INTO npc_types (id, name, class) VALUES (?,?,?)", (npc, name, cls))
    db.execute("INSERT INTO spawngroup VALUES (?,?)", (npc, name))
    db.execute("INSERT INTO spawnentry VALUES (?,?,100)", (npc, npc))
    db.execute("INSERT INTO spawn2 (spawngroupID, zone, version) VALUES (?,?,?)", (npc, zone, version))


def apply(db):
    before = db.total_changes
    for q in statements(writes):
        db.execute(q)
    return db.total_changes - before


def left(db):
    return [row[1:] for row in db.execute(check).fetchall()]


def ours(db):
    """How many rows of ours each table has."""
    return tuple(db.execute("SELECT COUNT(*) FROM %s WHERE %s=?" % t, (ID,)).fetchone()[0] for t in (
        ("npc_types", "id"), ("merc_merchant_templates", "merc_merchant_template_id"), ("merc_merchant_entries", "merchant_id"),
        ("merc_merchant_template_entries", "merc_merchant_template_id"), ("spawngroup", "id"), ("spawnentry", "npcID"),
        ("spawn2", "spawngroupID")))


def offers(db, npc, grades=(1, 2, 3, 4)):
    """The mercenaries a liaison sells, in the order the server reads them."""
    return [merc for merc, grade in db.execute(
        "SELECT l.merc_template_id, g.proficiency_id FROM merc_merchant_entries m"
        " JOIN merc_merchant_template_entries l ON l.merc_merchant_template_id=m.merc_merchant_template_id"
        " JOIN merc_templates t ON t.merc_template_id=l.merc_template_id JOIN merc_types g ON g.merc_type_id=t.merc_type_id"
        " WHERE m.merchant_id=? ORDER BY l.merc_merchant_template_entry_id", (npc,)) if grade in grades]


db = world()
expect("the check asks for a liaison before", left(db) == [(0, 0, 0)])
expect("he, his list with 40 mercenaries and his spawn go in", apply(db) == 46 and ours(db) == (1, 1, 1, 40, 1, 1, 1))
expect("he is a liaison", db.execute("SELECT class FROM npc_types WHERE id=?", (ID,)).fetchall() == [(LIAISON,)])
expect("he sells every human Apprentice and Journeyman, in the same order", len(offers(db, ID)) == 40
       and offers(db, ID) == offers(db, 202096, (1, 2)))
expect("no Master and no Legendary", not offers(db, ID, (3, 4)))
expect("the human liaison still sells all four grades", len(offers(db, 202096)) == 56 and len(offers(db, 202096, (3, 4))) == 16)
expect("he stands in the Bazaar players enter", db.execute(
    "SELECT zone, version FROM spawn2 WHERE spawngroupID=?", (ID,)).fetchall() == [("bazaar", 0)])
expect("the check is empty and a repeat changes nothing", not left(db) and apply(db) == 0)

db.execute("DELETE FROM merc_merchant_template_entries WHERE merc_merchant_template_id=? AND merc_template_id=100", (ID,))
expect("a mercenary taken off his list stays off", not left(db) and apply(db) == 0 and len(offers(db, ID)) == 39)
db.execute("DELETE FROM merc_merchant_template_entries WHERE merc_merchant_template_id=?", (ID,))
expect("an emptied list is reported and filled again", left(db) == [(1, 0, 1)] and apply(db) == 40 and not left(db))
db.execute("DELETE FROM merc_merchant_entries WHERE merchant_id=?", (ID,))
expect("so is a missing link to it", left(db) == [(1, 0, 1)] and apply(db) == 1 and not left(db) and len(offers(db, ID)) == 40)

db.execute("UPDATE spawn2 SET x=-50, y=-761 WHERE spawngroupID=?", (ID,))
db.execute("UPDATE merc_merchant_entries SET merc_merchant_template_id=1 WHERE merchant_id=?", (ID,))
db.execute("UPDATE npc_types SET name='Captain_Local' WHERE id=?", (ID,))
expect("a new spot, list or name stays", not left(db) and apply(db) == 0 and len(offers(db, ID)) == 56)
db.execute("DELETE FROM merc_merchant_template_entries WHERE merc_merchant_template_id=?", (ID,))
db.execute("DELETE FROM merc_merchant_templates WHERE merc_merchant_template_id=?", (ID,))
expect("his old list can go then", not left(db) and apply(db) == 0)
db.execute("UPDATE spawnentry SET chance=0 WHERE npcID=?", (ID,))
expect("switching him off with chance 0 stays", not left(db) and apply(db) == 0)
db.execute("DELETE FROM spawn2 WHERE spawngroupID=?", (ID,))
expect("a deleted spawn point is reported and comes back", left(db) == [(1, 56, 0)] and apply(db) == 1 and not left(db))

db = world()
stand(db, 151300, "Upstream_Liaison", LIAISON, "bazaar")
db.execute("INSERT INTO merc_merchant_entries VALUES (60,1,151300)")
expect("nothing is added next to another liaison", not left(db) and apply(db) == 0)
db = world()
stand(db, 151300, "Old_Bazaar_Liaison", LIAISON, "bazaar", 1)
db.execute("INSERT INTO merc_merchant_entries VALUES (60,1,151300)")
expect("one in the old Bazaar of the Titanium client does not count", apply(db) == 46 and not left(db))

db = world()
db.execute("INSERT INTO npc_types (id, name, class) VALUES (?,'Somebody_Else',1)", (ID,))
expect("a local NPC with our id is left alone and reported", apply(db) == 0 and left(db) == [(0, 0, 0)])
db = world()
db.execute("INSERT INTO merc_merchant_templates VALUES (?,'Local list','')", (ID,))
expect("a local list with our id is left alone and reported",
       apply(db) == 4 and ours(db) == (1, 1, 0, 0, 1, 1, 1) and left(db) == [(1, 0, 1)])
db = world()
db.execute("INSERT INTO spawngroup VALUES (5,'bazaar_merc_liaison')")
expect("a taken spawn group name stops the spawn, not the update", apply(db) == 43 and left(db) == [(1, 40, 0)])
db = world((0, 0, 0, 0))
expect("without the human list nothing is added", apply(db) == 0 and left(db) == [(0, 0, 0)])
db = world((0, 0, 8, 8))
expect("nor with only Master and Legendary on it", apply(db) == 0 and left(db) == [(0, 0, 0)])

# The shop window shows nothing at all above MAX_MERC, and the check has to know the same limit.
limit = int(re.search(r"MAX_MERC\s*=\s*(\d+)", (server / "common/eq_packet_structs.h").read_text())[1])
db = world((limit - 1, 1, 8, 8))
expect("a full list of %d still works" % limit, apply(db) == limit + 6 and not left(db))
db.execute("INSERT INTO merc_merchant_template_entries (merc_merchant_template_id, merc_template_id) VALUES (?, 1000)", (ID,))
expect("one more is reported", left(db) == [(1, limit + 1, 1)])
expect("the server still calls class %d a liaison" % LIAISON,
       re.search(r"MercenaryLiaison\s*=\s*%d\b" % LIAISON, (server / "common/classes.h").read_text()) is not None)
sys.exit(1 if fails else 0)

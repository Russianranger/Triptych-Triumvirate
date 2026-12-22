"""F153. Swarm pets on the release's NPCs, on a partial copy and on local edits."""
from pathlib import Path
import re
import sqlite3
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
utils = root / "Release-NMS-Server/utils"
sys.path.insert(0, str(utils / "scripts"))
from generate_fork_data_fixes import split_fix, statements

text = (utils / "sql/fork/2026_12_22_swarm_pet_definitions.sql").read_text()
writes, check = split_fix(text)
rows = re.findall(r"(?:SELECT|UNION ALL SELECT) '([^']+)'(?: AS type)?, ?(-?\d+)(?: AS petpower)?, ?(\d+)(?: AS npcID)?, ?"
                  r"\d(?: AS temp)?, ?\d(?: AS petnaming)?, ?'([^']+)'", text)

SCHEMA = """
CREATE TABLE npc_types (id INTEGER PRIMARY KEY, name TEXT COLLATE NOCASE, level, race, class, bodytype, hp, gender,
    texture, helmtexture, size, runspeed, mindmg, maxdmg, npc_spells_id, prim_melee_type, d_melee_texture1, special_abilities);
CREATE TABLE pets (id INTEGER PRIMARY KEY, type TEXT COLLATE NOCASE, petpower INTEGER, npcID INTEGER, temp, petcontrol,
    petnaming, monsterflag, equipmentset, UNIQUE(type,petpower));
CREATE TABLE npc_spells (id INTEGER PRIMARY KEY, name, parent_list, attack_proc, proc_chance, range_proc, rproc_chance,
    defensive_proc, dproc_chance);
CREATE TABLE npc_spells_entries (id INTEGER PRIMARY KEY, npc_spells_id, spellid, type, minlevel, maxlevel, manacost,
    recast_delay, priority, UNIQUE(npc_spells_id,spellid));
CREATE TABLE spells_new (id INTEGER PRIMARY KEY, name);
INSERT INTO spells_new VALUES (16424,'10'),(16730,'11'),(16731,'12'),(16732,'13'),(27483,'14'),(27484,'15'),(27485,'16');
"""
TEMPLATE = "INSERT INTO npc_types VALUES (?,?,85,464,1,27,45000,2,0,0,3,1.25,?,?,0,28,0,'2,1^6,1^8,1^9,1^10,1^17,1^21,1')"


def release():
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    damage = {"a_stonesong_phantom": (48, 95), "a_rampaging_servant": (140, 280), "a_rancorous_servant": (208, 415)}
    for npc, name in sorted({(int(i), n) for _, _, i, n in rows}):
        db.execute(TEMPLATE, (npc, name, *damage.get(name, (275, 550))))
    db.executescript("""
    UPDATE npc_types SET race=89 WHERE id=533; UPDATE npc_types SET race=660 WHERE id=538;
    INSERT INTO npc_types (id,name,level,hp,mindmg,maxdmg) VALUES (831,'SwarmPetSwarmofDecay2',40,2000,63,83),
        (832,'SwarmPetSwarmofDecay3',40,2000,63,83),(833,'SwarmPetSwarmofDecay4',40,2000,63,83);
    INSERT INTO npc_types (id,name,race) VALUES (73047,'a_dire_wolf',42),(730258,'an_arcane_ward',464);
    INSERT INTO pets VALUES (1,'mageSwarm2',-1,829,1,0,0,0,-1);
    """)
    return db


def apply(db):
    before = db.total_changes
    for q in statements(writes):
        db.execute(q)
    return db.total_changes - before


def one(db, sql, *args):
    return db.execute(sql, args).fetchone()


def expect(ok, what):
    if not ok:
        raise AssertionError(what)
    print("ok", what)


db = release()
expect(len(rows) == 228 and len({r[0].lower() for r in rows}) == 228, "228 different pets in the file")
expect(len(db.execute(check).fetchall()) == 4, "the release reports all four parts")
db.execute("BEGIN")
apply(db)
expect(db.execute(check).fetchall() == [], "nothing left after the repair")
expect(apply(db) == 0, "the second run changes nothing")
expect(one(db, "SELECT npcID,temp,petnaming FROM pets WHERE type='mageswarm3'") == (1520001756, 1, 0), "Host of the Elements rank 7")
expect(one(db, "SELECT npcID,petpower,petnaming FROM pets WHERE type='Familiar9'") == (533, 0, 1), "Improved Familiar rank 7")
expect(one(db, "SELECT race,size,npc_spells_id FROM npc_types WHERE id=1520001676") == (42, 6, 1490), "a dire wolf is a wolf")
expect(one(db, "SELECT race,runspeed,bodytype,level FROM npc_types WHERE id=1520001725") == (127, 0, 31, 85), "a ward stands still")
expect(one(db, "SELECT COUNT(*) FROM npc_types WHERE name='a_holy_ward' AND special_abilities LIKE '14,1^16,1%24,1^25,1%'") == (6,), "a healing ward draws no aggro")
expect(one(db, "SELECT race,texture,gender,maxdmg FROM npc_types WHERE id=1520001535") == (464, 0, 2, 550), "Pests of the Piper keep upstream's look")
bolts = db.execute("SELECT e.spellid FROM npc_types n JOIN npc_spells_entries e ON e.npc_spells_id=n.npc_spells_id "
                   "WHERE n.name='a_servant_of_ro' ORDER BY n.id").fetchall()
expect([b[0] for b in bolts] == [16424, 16730, 16731, 16732, 27483, 27484, 27485], "Servant of Ro 12 to 18 hurl their own bolt")
expect(one(db, "SELECT COUNT(*) FROM npc_types WHERE id BETWEEN 1520001631 AND 1520001635 AND npc_spells_id=1250") == (5,), "ranks 7 to 11 keep bolt 4")
expect(db.execute("SELECT id,maxdmg FROM npc_types WHERE name='a_stonesong_phantom' ORDER BY id").fetchall() ==
       [(1520001746, 190), (1520001747, 190)], "Song of Stone 4 hits as hard as 3")
expect(one(db, "SELECT level,hp,maxdmg FROM npc_types WHERE id=833") == (60, 10000, 208), "Swarm of Decay 6 is no weaker than 3")
expect(one(db, "SELECT race,size FROM npc_types WHERE id=73047") == (42, None) and
       one(db, "SELECT race,runspeed FROM npc_types WHERE id=730258") == (464, None), "same names elsewhere are not touched")
expect(one(db, "SELECT npcID FROM pets WHERE id=1") == (829,), "existing pets stay")
db.rollback()
expect(one(db, "SELECT COUNT(*) FROM pets") == (1,) and one(db, "SELECT COUNT(*) FROM npc_types WHERE race=42") == (1,), "rollback")

db = release()
db.executescript("""
INSERT INTO pets VALUES (2,'MAGESWARM3',0,829,1,0,0,0,-1),(3,'mageSwarm4',15,829,1,0,0,0,-1);
UPDATE npc_types SET race=75, texture=1, maxdmg=999 WHERE id=1520001758;
UPDATE npc_types SET name='repurposed' WHERE id=1520001757;
DELETE FROM npc_types WHERE id=1520001759;
UPDATE npc_types SET maxdmg=500 WHERE id=1520001616;
INSERT INTO npc_spells (id,name) VALUES (1700000010,'local list');
""")
apply(db)
expect(db.execute("SELECT id,petpower,npcID FROM pets WHERE type='mageSwarm3'").fetchall() == [(2, 0, 829)], "a local pet at power 0 is kept")
expect(db.execute("SELECT petpower FROM pets WHERE type='mageSwarm4'").fetchall() == [(15,)], "a repurposed NPC is not used as a pet")
expect(one(db, "SELECT texture,maxdmg FROM npc_types WHERE id=1520001758") == (1, 999), "a changed look is kept")
expect(one(db, "SELECT COUNT(*) FROM pets WHERE type='mageSwarm6'") == (0,), "no pet without its NPC")
expect(one(db, "SELECT maxdmg FROM npc_types WHERE id=1520001616") == (500,), "changed damage is kept")
expect(one(db, "SELECT COUNT(*) FROM npc_spells_entries WHERE npc_spells_id=1700000010") == (0,), "a list somebody else owns is not filled")
expect(apply(db) == 0 and [r[0] for r in db.execute(check)] == ["F153 swarm pets and familiars", "F153 Servant of Ro bolts"],
       "the rest is reported once per start")

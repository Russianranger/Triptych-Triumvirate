"""F138. Run the embedded statements on empty, partial and customized content."""
from pathlib import Path
import sqlite3
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
utils = root / "Release-NMS-Server/utils"
sys.path.insert(0, str(utils / "scripts"))
from generate_fork_data_fixes import split_fix, statements

writes, check = split_fix((utils / "sql/fork/2026_12_21_pet_definitions.sql").read_text())
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE npc_types (id INTEGER PRIMARY KEY, name TEXT COLLATE NOCASE);
CREATE TABLE pets (
    id INTEGER PRIMARY KEY, type TEXT COLLATE NOCASE, petpower INTEGER, npcID INTEGER,
    temp INTEGER, petcontrol INTEGER, petnaming INTEGER, monsterflag INTEGER,
    equipmentset INTEGER, UNIQUE(type,petpower));
CREATE TABLE pets_beastlord_data (
    player_race INTEGER PRIMARY KEY, pet_race INTEGER, texture, helm_texture,
    gender, size_modifier, face);
CREATE TABLE character_pet_info (char_id, spell_id, name);
INSERT INTO character_pet_info VALUES (1,338,'Bones');
INSERT INTO npc_types VALUES (502,'Animation3'),(614,'skel_pet_1_'),(904,'skel_pet_44_p10'),
    (515,'BLpet09'),(523,'BLpet45'),(684,'SwarmPetDG3'),(954,'SwarmPetDG4'),
    (1520001493,'BLpet100'),(1520001748,'a_bestial_spirit'),(1520001444,'repurposed');
""")


def apply():
    before = db.total_changes
    for q in statements(writes):
        db.execute(q)
    return db.total_changes - before


def pet(key, power=0):
    return db.execute("""SELECT npcID,petnaming FROM pets WHERE type=? AND petpower<=?
                         ORDER BY petpower DESC LIMIT 1""", (key, power)).fetchone()


def expect(ok):
    if not ok:
        raise AssertionError("pet definition fixture failed")
    print("ok")


expect(len(db.execute(check).fetchall()) == 3)
db.execute("BEGIN")
expect(apply() > 16)
expect(pet("Animation3") == (502, 3))
expect(pet("skel_pet_1_", 24) == (614, 3))
expect(pet("skel_pet_1_", 25) == (904, 3))
expect(pet("BLpet09") == (515, 2) and pet("BLpet09", 25) == (523, 2))
expect(pet("blpet100") == (1520001493, 2) and pet("bstSwarm1") == (1520001748, 2))
expect(pet("LyricalDG1")[0] == 684 and pet("SwarmPetDG4")[0] == 954)
expect(pet("skel_pet_72_") is None and pet("Animation4") is None)
expect(db.execute("SELECT pet_race FROM pets_beastlord_data WHERE player_race=8").fetchone() == (83,))
# Sparse NPC fixtures leave both base and focus checks pending.
expect(len(db.execute(check).fetchall()) == 2)
expect(apply() == 0)
db.rollback()
expect(pet("Animation3") is None)
db.executescript("""
INSERT INTO pets (id,type,petpower,npcID,petnaming) VALUES
    (77,'animation3',0,684,1),(78,'skel_pet_1_',-1,502,1),(79,'Local',0,684,0);
INSERT INTO pets_beastlord_data (player_race,pet_race) VALUES (8,999);
""")
apply()
expect(db.execute("SELECT id,npcID FROM pets WHERE type='Animation3'").fetchall() == [(77, 684)])
expect(pet("skel_pet_1_") == (502, 1) and pet("skel_pet_1_", 25) == (904, 3))
expect(pet("Local") == (684, 0))
expect(db.execute("SELECT pet_race FROM pets_beastlord_data WHERE player_race=8").fetchone() == (999,))
expect(db.execute("SELECT * FROM character_pet_info").fetchall() == [(1, 338, "Bones")])
db.execute("DELETE FROM pets WHERE type='BLpet09' AND petpower=25")
expect(apply() == 1 and apply() == 0)
print("F138 pet lookup, focus, race, rollback and customized data passed")

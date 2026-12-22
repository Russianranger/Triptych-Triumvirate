"""F141 to F147, F150, F151. The level 80 to 85 content files on rows laid out like the release's:
the formulas, a second run, later upstream content that does the same, and local changes."""
from pathlib import Path
import random
import sqlite3
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
utils = root / "Release-NMS-Server/utils"
sys.path.insert(0, str(utils / "scripts"))
from generate_fork_data_fixes import split_fix, statements

fails = 0


def ok(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += not cond


def load(name):
    writes, check = split_fix((utils / "sql/fork" / ("2026_12_22_" + name + ".sql")).read_text(encoding="ascii"))
    return statements(writes), check


def fresh():
    db = sqlite3.connect(":memory:")
    db.create_function("CONCAT", -1, lambda *a: "".join(str(x) for x in a))
    db.executescript("""
CREATE TABLE items (id INTEGER PRIMARY KEY, Name TEXT, classes INTEGER DEFAULT 65535, slots INTEGER DEFAULT 0);
CREATE TABLE npc_types (id INTEGER PRIMARY KEY, name TEXT, loottable_id INTEGER DEFAULT 0);
CREATE TABLE tradeskill_recipe (id INTEGER PRIMARY KEY, name TEXT, tradeskill INTEGER DEFAULT 0, skillneeded INTEGER DEFAULT 0,
  trivial INTEGER DEFAULT 0, nofail INTEGER DEFAULT 0, replace_container INTEGER DEFAULT 0, notes TEXT, must_learn INTEGER DEFAULT 0,
  learned_by_item_id INTEGER DEFAULT 0, quest INTEGER DEFAULT 0, enabled INTEGER DEFAULT 1, min_expansion INTEGER DEFAULT -1);
CREATE TABLE tradeskill_recipe_entries (id INTEGER PRIMARY KEY AUTOINCREMENT, recipe_id INTEGER, item_id INTEGER, successcount INTEGER DEFAULT 0,
  failcount INTEGER DEFAULT 0, componentcount INTEGER DEFAULT 1, salvagecount INTEGER DEFAULT 0, iscontainer INTEGER DEFAULT 0);
CREATE INDEX er ON tradeskill_recipe_entries (recipe_id);
CREATE INDEX ei ON tradeskill_recipe_entries (item_id);
CREATE TABLE loottable (id INTEGER PRIMARY KEY, name TEXT, mincash INTEGER DEFAULT 0, maxcash INTEGER DEFAULT 0);
CREATE TABLE loottable_entries (loottable_id INTEGER, lootdrop_id INTEGER, multiplier INTEGER, droplimit INTEGER, mindrop INTEGER,
  probability REAL, PRIMARY KEY (loottable_id, lootdrop_id));
CREATE TABLE lootdrop (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE lootdrop_entries (lootdrop_id INTEGER, item_id INTEGER, item_charges INTEGER, equip_item INTEGER, chance REAL, multiplier INTEGER,
  npc_min_level INTEGER DEFAULT 0, npc_max_level INTEGER DEFAULT 0, PRIMARY KEY (lootdrop_id, item_id));
CREATE TABLE global_loot (id INTEGER PRIMARY KEY, description TEXT, loottable_id INTEGER, enabled INTEGER, min_level INTEGER, max_level INTEGER,
  zone TEXT, bodytype TEXT);
CREATE TABLE merchantlist (merchantid INTEGER, slot INTEGER, item INTEGER, faction_required INTEGER, classes_required INTEGER, probability INTEGER,
  PRIMARY KEY (merchantid, slot), UNIQUE (merchantid, item));
""")
    return db


def apply(db, fix):
    before = db.total_changes
    for q in fix[0]:
        db.execute(q)
    return db.total_changes - before


def left(db, fix):
    return db.execute(fix[1]).fetchall()


def combine(db, recipe):
    rows = db.execute("SELECT item_id, successcount, failcount, componentcount, iscontainer FROM tradeskill_recipe_entries WHERE recipe_id=?",
                      (recipe,)).fetchall()
    return ({i: c for i, s, f, c, b in rows if c}, {i: s for i, s, f, c, b in rows if s}, {i for i, s, f, c, b in rows if b})


SLOTS = [1536, 4096, 524288, 4, 128, 262144, 131072]  # wrist, hands, feet, head, arms, legs, chest


def armor(db, first, sets, extra_first):
    """Sets of 16 classes by 7 slots, and four more wrists a set."""
    for n in range(sets):
        for o in range(112):
            db.execute("INSERT INTO items VALUES (?,?,?,?)", (first + 112 * n + o, "set %d piece %d" % (n, o), 1 << o // 7, SLOTS[o % 7]))
        for k, c in enumerate((4, 9, 10, 14)):
            db.execute("INSERT INTO items VALUES (?,?,?,1536)", (extra_first + 4 * n + k, "set %d wrist %d" % (n, k), 1 << c))


# ----- F141 Underfoot armor
fix = load("underfoot_armor_recipes")
db = fresh()
for base in (109080, 109580, 110080, 110580, 111080, 111380, 111680):
    armor(db, base, 1, base + 112)
db.executemany("INSERT INTO items (id, Name) VALUES (?,?)", [(i, "template %d" % i) for i in range(49846, 49895)])
ok("Underfoot: every piece and template is reported before", len(left(db, fix)) == 861)
apply(db, fix)
ok("Underfoot: 889 recipes, all complete", db.execute("SELECT COUNT(*) FROM tradeskill_recipe").fetchone()[0] == 889 and not left(db, fix))
R = 1710000000
ok("Warrior wrist: Stellite Carpal clay, plate bracer template, Martialism agent, kiln",
   combine(db, R + 109080) == ({47574: 1, 49891: 1, 47622: 1}, {109080: 1}, {22}))
ok("Enchanter chest: Rhodium Thoracic clay and the robe, not the tunic",
   combine(db, R + 111680 + 13 * 7 + 6) == ({47620: 1, 49850: 1, 47625: 1}, {111777: 1}, {22}))
ok("Berserker head: Iridium Cephalic clay, chain coif template, Intensity agent",
   combine(db, R + 111380 + 15 * 7 + 3) == ({47614: 1, 49871: 1, 47623: 1}, {111488: 1}, {22}))
ok("the robe template takes six silk and gives the needle back", combine(db, R + 49850) == (
    {34501: 1, 48892: 6, 34548: 1, 34495: 1, 34914: 1}, {49850: 1, 34914: 1}, {16}))
ok("the plate gauntlet template takes one ore at a forge", combine(db, R + 49892) == (
    {34543: 1, 48162: 1, 34546: 1, 34480: 1, 10489: 1}, {49892: 1, 10489: 1}, {17}))
ok("pieces cannot fail, templates can", db.execute("SELECT nofail, trivial FROM tradeskill_recipe WHERE id IN (?,?) ORDER BY id",
                                                    (R + 49850, R + 109080)).fetchall() == [(0, 515), (1, 0)])
ok("the wrist swap works both ways", combine(db, 1711000000 + 109192) == ({109108: 1}, {109192: 1}, {47630})
   and combine(db, 1711000000 + 109108) == ({109192: 1}, {109108: 1}, {47630}))
ok("a second run changes nothing", apply(db, fix) == 0)
db.execute("UPDATE tradeskill_recipe SET enabled=0 WHERE id=?", (R + 109081,))
ok("a recipe switched off locally stays off", not left(db, fix) and apply(db, fix) == 0
   and db.execute("SELECT enabled FROM tradeskill_recipe WHERE id=?", (R + 109081,)).fetchone() == (0,))
# upstream later ships the Warrior wrist: first without a container (as in its import), then properly
db.execute("INSERT INTO tradeskill_recipe (id, name) VALUES (50, 'upstream')")
db.executemany("INSERT INTO tradeskill_recipe_entries (recipe_id, item_id, successcount, componentcount, iscontainer) VALUES (50,?,?,?,?)",
               [(109080, 1, 0, 0), (47574, 0, 1, 0), (49891, 0, 1, 0), (47622, 0, 1, 0)])
ok("an upstream copy without a container does not replace ours", not left(db, fix))
db.execute("INSERT INTO tradeskill_recipe_entries (recipe_id, item_id, componentcount, iscontainer) VALUES (50,22,0,1)")
ok("a working upstream copy is reported", [r[2] for r in left(db, fix)] == ["duplicate of an upstream recipe"])
apply(db, fix)
ok("then ours goes, with its rows, and does not come back", not left(db, fix) and combine(db, R + 109080) == ({}, {}, set())
   and db.execute("SELECT COUNT(*) FROM tradeskill_recipe").fetchone()[0] == 889 and combine(db, 50)[2] == {22})

# ----- F142 Seeds armor
fix = load("seeds_armor_recipes")
db = fresh()
armor(db, 103328, 9, 104342)
armor(db, 104428, 9, 105442)
db.executemany("INSERT INTO items (id, Name) VALUES (?,?)", [(i, "essence %d" % i) for i in range(103001, 103041)])
apply(db, fix)
ok("Seeds: 5,184 recipes, all complete", db.execute("SELECT COUNT(*) FROM tradeskill_recipe").fetchone()[0] == 5184 and not left(db, fix))
ok("group Warrior wrist: cocoon, silenced tinea, Fractured Seminal Luminessence", combine(db, R + 103328) == ({103049: 1, 103001: 1}, {103328: 1}, {103062}))
ok("raid Berserker chest, second set: Phased Primeval Incandessence", combine(db, R + 104540 + 111) == ({103055: 1, 103032: 1}, {104651: 1}, {103077}))
ok("Balanced has two ways, each with its own essence",
   combine(db, R + 103664) == ({103328: 1, 103013: 1}, {103664: 1}, {103056}) and combine(db, R + 1000000 + 103664) == ({103440: 1, 103009: 1}, {103664: 1}, {103056}))
ok("raid pieces take Coeval, and both versions Eternal last",
   103033 in combine(db, R + 104652)[0] and 103017 in combine(db, R + 104988)[0] and 103017 in combine(db, R + 103888)[0])
ok("a vortex gives back the lower piece and the essence", combine(db, R + 3000000 + 103664) == ({103664: 1}, {103328: 1, 103013: 1}, {103057})
   and combine(db, R + 4000000 + 103664) == ({103664: 1}, {103440: 1, 103009: 1}, {103058}))
ok("a Chronobine takes an essence down one theme, a cell swaps its kind", combine(db, R + 5000000 + 103025) == ({103033: 1, 103000: 1}, {103025: 1}, {103057})
   and combine(db, R + 103005) == ({103001: 1}, {103005: 1}, {42961}))
ok("the later sets' extra wrists upgrade too, the first tier's come from the swap",
   combine(db, R + 104350) == ({104342: 1, 103009: 1}, {104350: 1}, {103056}) and combine(db, R + 2000000 + 104342) == ({103356: 1}, {104342: 1}, {103078}))
ok("every container is used up", db.execute("SELECT MIN(replace_container), MIN(nofail) FROM tradeskill_recipe").fetchone() == (1, 1))
ok("a second run changes nothing", apply(db, fix) == 0)
# a recipe added by hand afterwards gets the next automatic number
mine = db.execute("INSERT INTO tradeskill_recipe (name) VALUES ('made here')").lastrowid
db.executemany("INSERT INTO tradeskill_recipe_entries (recipe_id, item_id, successcount, componentcount, iscontainer) VALUES (?,?,?,?,?)",
               [(mine, 103328, 1, 0, 0), (mine, 103049, 0, 1, 0), (mine, 103001, 0, 1, 0), (mine, 103062, 0, 0, 1)])
apply(db, fix)
ok("a local recipe with the next automatic number counts as local: it stays and ours goes", mine == 1715103033
   and combine(db, mine) == ({103049: 1, 103001: 1}, {103328: 1}, {103062}) and combine(db, R + 103328) == ({}, {}, set()) and not left(db, fix))

# ----- F143 essences and clay
fix = load("armor_part_drops")
db = fresh()
db.executemany("INSERT INTO items (id, Name) VALUES (?,?)", [(i, "part %d" % i) for i in list(range(103001, 103041)) + list(range(47573, 47622))])
db.executemany("INSERT INTO npc_types VALUES (?,?,?)", [(1120002073, "an_ancient_bonegrinder", 11), (1120002091, "Teacher's_Pet", 12),
                                                         (1120002074, "someone_else", 13), (1120002110, "Borskar", 14),
                                                         (1120002075, "Blackblade_Lorkis", 15), (1120002078, "Fluttershade", 15)])
db.execute("INSERT INTO lootdrop VALUES (900, 'upstream')")
db.execute("INSERT INTO lootdrop_entries VALUES (900, 103012, 1, 0, 10, 1, 0, 0)")
db.execute("INSERT INTO loottable_entries VALUES (14, 900, 1, 1, 1, 50)")
apply(db, fix)
drops = dict(db.execute("SELECT loottable_id, lootdrop_id FROM loottable_entries WHERE loottable_id IN (11,12,13) ORDER BY 1").fetchall())
ok("the named monsters get the essence of their theme and prefix", drops == {11: 1710000013, 12: 1710000012})
ok("two that share a loot table share one essence", db.execute("SELECT lootdrop_id FROM loottable_entries WHERE loottable_id=15").fetchall() == [(1710000011,)])
ok("one with an upstream essence keeps only that", db.execute("SELECT lootdrop_id FROM loottable_entries WHERE loottable_id=14").fetchall() == [(900,)])
ok("an essence list holds both kinds of its prefix", [r[0] for r in db.execute(
    "SELECT item_id FROM lootdrop_entries WHERE lootdrop_id=1710000013 ORDER BY 1")] == [103003, 103007])
ok("clay by zone: Damascite in Volska's Husk and the Convorteum", db.execute(
    "SELECT zone, min_level FROM global_loot WHERE id=1710000104").fetchone() == ("489|491", 82)
   and [r[0] for r in db.execute("SELECT item_id FROM lootdrop_entries WHERE lootdrop_id=1710000104 ORDER BY 1")] == list(range(47594, 47601)))
ok("nothing left, and a second run changes nothing", not left(db, fix) and apply(db, fix) == 0)
db.execute("UPDATE loottable_entries SET probability=10 WHERE loottable_id=11")
db.execute("INSERT INTO loottable_entries VALUES (12, 900, 1, 1, 1, 50)")
ok("an essence upstream adds later is reported", len(left(db, fix)) == 1)
apply(db, fix)
ok("then ours goes, and a local rate stays", db.execute("SELECT lootdrop_id FROM loottable_entries WHERE loottable_id=12").fetchall() == [(900,)]
   and db.execute("SELECT probability FROM loottable_entries WHERE loottable_id=11").fetchone() == (10,))

# ----- F144 to F146 raid chests
uf, sod, cry = load("underfoot_raid_chests"), load("seeds_raid_chests"), load("crystallos_raid_chests")
db = fresh()
db.executemany("INSERT INTO items (id, Name) VALUES (?,?)", [(i, "item %d" % i) for r in (
    (46977, 46979), (47573, 47622), (49656, 49657), (37445, 37446), (102500, 102700), (103001, 103041), (106500, 106870), (107001, 107066), (111000, 111885))
    for i in range(*r)])
UF = [480250, 488250, 483150, 486260, 482460, 485260, 485261, 487160, 481260, 490160, 490161, 490162, 491270, 491271, 491272, 491273, 491274, 491275, 491276]
for k, n in enumerate(UF):
    db.execute("INSERT INTO npc_types VALUES (?,?,?)", (n, "Treasure_%d" % n, 1520008310 + k))
    db.execute("INSERT INTO loottable_entries VALUES (?,?,1,0,2,100)", (1520008310 + k, 1520008330 + 2 * k))
    db.execute("INSERT INTO lootdrop_entries VALUES (?,81758,1,0,30,1,0,0)", (1520008330 + 2 * k,))
    db.execute("INSERT INTO loottable_entries VALUES (?,?,9,0,0,100)", (1520008310 + k, 1520008331 + 2 * k))
db.execute("INSERT INTO lootdrop_entries VALUES (1520008334, 4242, 1, 0, 30, 1, 0, 0)")  # the third chest's list was edited locally
for k in range(10):
    for hard in (0, 1):
        db.execute("INSERT INTO npc_types VALUES (?,?,?)", (478740 + 60 * hard + k, "Treasure_s%d" % k, 1520011000 + 200 * hard + k))
        db.execute("INSERT INTO loottable_entries VALUES (?,?,1,0,0,100)", (1520011000 + 200 * hard + k, 1520011100 + 200 * hard + k))
    db.execute("INSERT INTO npc_types VALUES (?,?,?)", (446260 + k, "Treasure_c%d" % k, 1520007901 + k if k else 77))
apply(db, load("armor_part_drops"))
for f in (uf, sod, cry):
    apply(db, f)


def chest(npc):
    return {d: (m, p) for d, m, p in db.execute("SELECT t.lootdrop_id, t.multiplier, t.probability FROM npc_types n JOIN loottable_entries t "
                                                "ON t.loottable_id=n.loottable_id WHERE n.id=?", (npc,))}


ok("Fippy's chest keeps its coins, loses the stand-ins and gains items, clay, shards and the ball", chest(480250) == {
    1520008331: (9, 100), 1710001001: (1, 100), 1710001002: (1, 100), 1710001003: (1, 100), 1710001004: (1, 100),
    1710001005: (2, 100), 1710001901: (2, 100), 1710001904: (1, 50), 1710001905: (2, 50)})
ok("the Gatekeeper gives one item and two clays, the First Creation can give a Heart weapon",
   1710001122 not in chest(491270) and chest(491270)[1710001903] == (1, 100) and chest(491276)[1710001906] == (1, 10))
ok("a stand-in list someone edited stays", 1520008334 in chest(483150))
ok("254 Underfoot raid items, each in one pool", db.execute(
    "SELECT COUNT(*), COUNT(DISTINCT item_id) FROM lootdrop_entries WHERE lootdrop_id BETWEEN 1710001000 AND 1710001899 AND item_id >= 111000").fetchone() == (254, 254))
ok("Rottrued: three items, no essence; hard mode adds an item and an essence", chest(478740) == {
    1520011100: (1, 100), 1710003001: (1, 100), 1710003002: (1, 100), 1710003003: (1, 100)}
   and set(chest(478800)) - set(chest(478740)) == {1520011300, 1710003901, 1710000045})
ok("the Mindblight gives four items and two Coeval essences, three in hard mode", len([d for d in chest(478747) if d // 1000 == 1710003]) == 4
   and chest(478747)[1710000055] == (2, 100) and chest(478807)[1710000055] == (3, 100))
ok("Crystallos: own tables, three items from Kerafyrm, a chest pointed elsewhere is left", set(chest(446269)) == {
    1710002091, 1710002092, 1710002093, 1710002901} and db.execute("SELECT loottable_id FROM npc_types WHERE id=446260").fetchone() == (77,))
ok("no drop list is empty", db.execute("SELECT COUNT(*) FROM lootdrop d WHERE NOT EXISTS (SELECT 1 FROM lootdrop_entries e WHERE e.lootdrop_id=d.id)").fetchone() == (0,))
ok("nothing left, and a second run changes nothing", not any(left(db, f) for f in (uf, sod, cry)) and not any(apply(db, f) for f in (uf, sod, cry)))
full = chest(480250)
db.execute("DELETE FROM loottable_entries WHERE loottable_id=1520008310 AND lootdrop_id BETWEEN 1710001001 AND 1710001004")
apply(db, uf)
ok("raid items taken off a chest by hand come back beside the clay that stayed", chest(480250) == full and not left(db, uf))
# World does not start when a statement fails, so rows missing in any combination must not make one fail
rnd, db.isolation_level, stopped = random.Random(85), None, []
for trial in range(150):
    db.execute("BEGIN")
    for table, column in (("lootdrop", "id"), ("lootdrop_entries", "lootdrop_id"), ("loottable", "id"), ("loottable_entries", "lootdrop_id")):
        share = rnd.choice((0, 0, .1, .5, 1))
        for row, n in db.execute("SELECT rowid, %s FROM %s WHERE %s BETWEEN 1710000000 AND 1710003901" % (column, table, column)).fetchall():
            if rnd.random() < share:
                db.execute("DELETE FROM %s WHERE rowid=?" % table, (row,))
    try:
        for f in (uf, sod, cry, uf, sod, cry):
            apply(db, f)
    except sqlite3.Error as e:
        stopped.append(str(e))
    db.execute("ROLLBACK")
ok("rows missing at random never make a statement fail" + "".join(" [%s]" % s for s in sorted(set(stopped))[:3]), not stopped)
db.execute("INSERT INTO lootdrop_entries VALUES (901, 111000, 1, 0, 30, 1, 0, 0)")
db.execute("INSERT INTO loottable_entries VALUES (1520008310, 901, 1, 1, 1, 100)")
ok("a chest upstream fills later is reported", len(left(db, uf)) > 0)
apply(db, uf)
ok("then it is upstream's alone", set(chest(480250)) == {1520008331, 901} and not left(db, uf))

# ----- F147 and F151 merchants and drops
sp, ing = load("missing_spell_vendors"), load("crafting_ingredients")
db = fresh()
db.executemany("INSERT INTO items (id, Name) VALUES (?,?)", [(i, "item %d" % i) for r in (
    (17794, 17796), (33299, 33300), (33439, 33440), (35069, 35083), (45183, 45184), (49974, 49981), (78414, 78427), (92232, 92260), (93493, 93498),
    (97860, 97887), (118573, 118574), (119400, 119800)) for i in range(*r)])
db.execute("INSERT INTO merchantlist VALUES (202220, 74, 119506, -100, 65535, 100)")
db.execute("INSERT INTO merchantlist VALUES (202427, 250, 1, -100, 65535, 100)")
apply(db, sp)
apply(db, ing)
ok("63 spells sold, one a merchant already had is not doubled", db.execute(
    "SELECT COUNT(DISTINCT item) FROM merchantlist WHERE slot >= 250 AND merchantid < 202400").fetchone() == (62,)
   and db.execute("SELECT slot FROM merchantlist WHERE item=119506").fetchall() == [(74,)])
ok("a taken slot is skipped and reported, the other 48 patterns are sold", len(left(db, ing)) == 1
   and db.execute("SELECT COUNT(*) FROM merchantlist WHERE merchantid=202427 AND item>1").fetchone() == (48,))
ok("a paper drops from 4 levels below its spells to 10 above", db.execute(
    "SELECT npc_min_level, npc_max_level FROM lootdrop_entries WHERE item_id=97882").fetchone() == (66, 80))
ok("hides come from animals only", db.execute("SELECT bodytype FROM global_loot ORDER BY id").fetchall() == [(None,), ("21",)])
ok("a second run changes nothing", apply(db, sp) + apply(db, ing) == 0)

# ----- F150 containers
fix = load("recipe_containers")
db = fresh()
R = [(928000, "Bread", 60, 14), (928001, "Berry Ice Cream", 60, 14), (939000, "Elegant Tunic", 61, 14), (934500, "Elegant Claviger Armband", 63, 14),
     (934501, "Chain Bazu Boot Seal", 63, 10), (936300, "Chronal Seal of Breezes", 75, 10), (928002, "Late Bread", 60, 19), (928948, "Dead copy", 60, 14)]
listed = db.execute(fix[1].split("UNION ALL\nSELECT r.id, r.name, 'blocks a working recipe'")[0].split("  JOIN tradeskill_recipe AS r")[0]
                    .replace("SELECT r.id, r.name, 'no container' AS problem", "SELECT s.low, s.high")).fetchall()


def in_list(i):
    return any(a <= i <= b for a, b in listed)


pick = []
for i, name, skill, era in R:
    if name != "Dead copy":  # take the nearest id the file covers
        while not in_list(i) or any(i == p[0] for p in pick):
            i += 1
    pick.append((i, name, skill, era))
db.executemany("INSERT INTO tradeskill_recipe (id, name, tradeskill, min_expansion) VALUES (?,?,?,?)", pick)
own = pick[2][0]
db.execute("INSERT INTO tradeskill_recipe (id, name, tradeskill, min_expansion) VALUES (?,?,60,14)", (pick[0][0] + 50000, "outside the import"))
apply(db, fix)
boxes = {n: combine(db, i)[2] for i, n, s, e in pick}
ok("containers follow the trade and the name", boxes == {
    "Bread": {14, 15}, "Berry Ice Cream": {14, 15, 54}, "Elegant Tunic": {16}, "Elegant Claviger Armband": {17, 40}, "Chain Bazu Boot Seal": {10, 17},
    "Chronal Seal of Breezes": {33233, 37540, 37553, 37570}, "Late Bread": set(), "Dead copy": set()})
ok("a container row is never an ingredient", db.execute("SELECT COUNT(*) FROM tradeskill_recipe_entries WHERE componentcount<>0 OR iscontainer<>1").fetchone() == (0,))
ok("the copy that blocks a working recipe is switched off", db.execute("SELECT enabled FROM tradeskill_recipe WHERE id=928948").fetchone() == (0,))
ok("nothing left, and a second run changes nothing", not left(db, fix) and apply(db, fix) == 0)
db.execute("DELETE FROM tradeskill_recipe_entries WHERE recipe_id=?", (own,))
db.execute("INSERT INTO tradeskill_recipe_entries (recipe_id, item_id, componentcount, iscontainer) VALUES (?,17966,0,1)", (own,))
ok("a recipe upstream wires itself is left alone", not left(db, fix) and apply(db, fix) == 0 and combine(db, own)[2] == {17966})

print("%d FAILED" % fails if fails else "all passed")
sys.exit(1 if fails else 0)

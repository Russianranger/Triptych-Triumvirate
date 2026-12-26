#!/usr/bin/env python3
"""Run the fork files against an isolated December 2026 release snapshot.

Pass the trusted, uncompressed release-peq.sql and a MariaDB 11.8+ server
binary. Starts only bootstrap processes, never connects to an existing server.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SERVER = Path(__file__).resolve().parents[1] / "Release-NMS-Server"
sys.path.insert(0, str(SERVER / "utils/scripts"))
from generate_fork_data_fixes import split_fix, statements

TABLES = {"items", "npc_types", "tasks", "task_activities", "data_buckets",
          "doors", "spawn2", "spawnentry", "spawngroup", "zone", "db_version",
          "merc_merchant_templates", "merc_merchant_template_entries", "merc_merchant_entries", "merc_templates", "merc_types",
          "pets", "pets_beastlord_data", "spells_new",
          "tradeskill_recipe", "tradeskill_recipe_entries", "loottable",
          "loottable_entries", "lootdrop", "lootdrop_entries", "global_loot",
          "merchantlist", "npc_spells", "npc_spells_entries", "aa_ability", "aa_ranks",
          "spell_buckets", "character_tasks", "rewards", "reward_sources", "reward_option_entries"}


def extract(source, out):
    """Bootstrap has a smaller statement buffer than the normal import client."""
    out.write(b"CREATE DATABASE seed;\nUSE seed;\nSET NAMES utf8mb4;\n"
              b"SET SQL_MODE='NO_AUTO_VALUE_ON_ZERO';\nSET FOREIGN_KEY_CHECKS=0;\n")
    active = False
    prefix = None
    for line in source:
        if line.startswith((b"CREATE TABLE `", b"INSERT INTO `")):
            active = line.split(b"`")[1].decode() in TABLES
        if not active:
            continue
        last = line.rstrip().endswith(b";")
        if line.startswith(b"INSERT INTO"):
            prefix, batch, size = line, [], 0
        elif prefix:
            batch.append(line)
            size += len(line)
            if size >= 32000 or last:
                out.write(prefix + b"".join(batch).rstrip().rstrip(b",;") + b";\n")
                batch, size = [], 0
        else:
            out.write(line)
        if last:
            active, prefix = False, None
    out.seek(0)


def schema_fixes():
    """{table: {pending, blocked, repair}} from the list World runs before the fork files (F154)."""
    text = re.sub(r"(?m)^\s*//.*$", "", (SERVER / "common/database/fork_schema_fixes.h").read_text())
    fixes = {}
    for entry in text.split("ForkSchemaFix{")[1:]:
        fields = {name: (raw or plain).strip() for name, raw, plain in
                  re.findall(r'\.(\w+) = (?:R"SQL\((.*?)\)SQL"|"(.*?)"),', entry, re.S)}
        if set(fields) != {"table", "pending", "blocked", "repair"} or fields["table"] in fixes:
            raise RuntimeError("unreadable entry in fork_schema_fixes.h: " + entry[:80])
        fixes[fields.pop("table")] = fields
    return fixes


def clean(sql):
    return re.sub(r"(?m)^\s*--.*$", "", sql).strip().rstrip(";")


def exercise(args, tmp):
    cmd = [args.mariadbd, "--no-defaults", "--bootstrap", "--skip-networking",
           "--datadir=" + str(tmp), "--innodb-buffer-pool-size=128M",
           "--innodb-flush-log-at-trx-commit=2", "--max-allowed-packet=128M"]
    if args.basedir:
        cmd.append("--basedir=" + str(args.basedir.resolve()))

    def boot(stream, expect_error=None):
        opts = {"input": stream.encode()} if isinstance(stream, str) else {"stdin": stream}
        run = subprocess.run(cmd, cwd=tmp, capture_output=True, **opts)
        error = run.stderr.decode(errors="replace")
        if expect_error:
            if run.returncode and expect_error in error:
                return
            raise RuntimeError("Expected injected database failure\n" + error[-800:])
        if run.returncode:
            raise RuntimeError(error[-900:])

    def session(queries):
        with tempfile.TemporaryDirectory(dir=tmp) as directory:
            files, sql = [], ["USE seed"]
            for q in queries:
                if q.startswith("SELECT"):
                    path = Path(directory) / str(len(files))
                    files.append(path)
                    sql.append("SELECT * INTO OUTFILE '{}' FROM ({}) result".format(
                        str(path).replace("'", "''"), q))
                else:
                    sql.append(q)
            boot(";\n".join(sql) + ";\n")
            return [p.read_text(errors="replace").rstrip("\n") for p in files]

    with args.dump.open("rb") as source, tempfile.TemporaryFile() as stream:
        extract(source, stream)
        boot(stream)

    files = {}
    for path in sorted((SERVER / "utils/sql/fork").glob("*.sql")):
        writes, verify = split_fix(path.read_text())
        files[path.name] = ([clean(q) for q in statements(writes)], clean(verify))

    def repair():
        yield "SET @changed=0"
        for writes, verify in files.values():
            for write in writes:
                yield write
                yield "SET @changed=@changed+ROW_COUNT()"
            yield verify
        yield "SELECT @changed AS changed"

    def require(value, expected, name):
        if value != expected:
            raise RuntimeError(f"{name} expected {expected!r}, found {str(value)[:400]}")

    # F154, before the fork files as in World. The release has the version numbers of these
    # changes but not the changes, and stays usable for the old layout until one row is in it.
    schema = schema_fixes()
    pending = [fix["pending"] for fix in schema.values()]
    walk = "SELECT COUNT(*) AS n,SUM(walkspeed) AS total FROM npc_types"
    before = session([*pending, schema["spell_buckets"]["blocked"], walk])
    require(before[:-1], ["1"] * len(schema) + [""], "release without the table changes")
    held = session(["INSERT INTO spell_buckets (spellid,`key`,value) VALUES (1,'k','v')", schema["spell_buckets"]["blocked"],
                    "DELETE FROM spell_buckets"])
    require(held, ["1"], "spell bucket rows in the old layout")
    after = session([*(fix["repair"] for fix in schema.values()), *pending, walk,
                     "INSERT INTO merchantlist_temp VALUES (1,2,3,4,5,6)", "SELECT itemid,charges FROM merchantlist_temp",
                     "DELETE FROM merchantlist_temp",
                     "INSERT INTO spell_buckets (spell_id,bucket_name,bucket_value,bucket_comparison) VALUES (1,'k','v',2)",
                     "SELECT bucket_name,bucket_value,bucket_comparison FROM spell_buckets", "DELETE FROM spell_buckets"])
    require(after, [""] * len(schema) + [before[-1], "5\t6", "k\tv\t2"], "table changes")
    print("added " + ", ".join(schema) + " table changes, every walk speed kept", flush=True)

    pet_writes, pet_check = files["2026_12_21_pet_definitions.sql"]
    sizes = ("SELECT (SELECT COUNT(*) FROM pets) AS definitions, "
             "(SELECT COUNT(*) FROM pets_beastlord_data) AS races")

    def summon(spell_id, power=0):
        # ZoneDatabase::GetPoweredPetEntry, including the spell key and NPC load.
        return ("SELECT s.teleport_zone,p.npcID,p.petnaming FROM spells_new s "
                "JOIN pets p ON p.type=s.teleport_zone JOIN npc_types n ON n.id=p.npcID "
                f"WHERE s.id={spell_id} AND p.petpower<={power} ORDER BY p.petpower DESC LIMIT 1")

    levels = ",".join(f"s.classes{i}" for i in range(1, 17))
    missing = ("SELECT s.id,s.teleport_zone FROM spells_new s "
               "LEFT JOIN pets p ON p.type=s.teleport_zone AND p.petpower<=0 "
               "LEFT JOIN npc_types n ON n.id=p.npcID "
               "WHERE s.effectid1 IN (33,71,106) AND s.teleport_zone<>'' "
               f"AND LEAST({levels}) BETWEEN 1 AND 100 AND n.id IS NULL")
    before = session([sizes, summon(295), summon(338), summon(2612)])
    require(before, ["0\t0", "", "", ""], "December snapshot reproduces missing pets")
    fixed = session([
        "START TRANSACTION", *pet_writes, pet_check, sizes, missing,
        summon(295), summon(338), summon(338, 24), summon(338, 25),
        summon(2612), summon(2612, 25), summon(36385), summon(16168),
        "SELECT pet_race,size_modifier FROM pets_beastlord_data WHERE player_race=8",
        "ROLLBACK", sizes,
    ])
    require(fixed, ["", "710\t16", "", "Animation3\t502\t3", "skel_pet_1_\t614\t3",
                    "skel_pet_1_\t614\t3", "skel_pet_1_\t904\t3", "BLpet09\t515\t2",
                    "BLpet09\t523\t2", "BLpet100\t1520001493\t2", "bstSwarm1\t1520001748\t2",
                    "83\t0.6", "0\t0"], "summon lookup, focus, warders and rollback")
    print("reproduced missing pets, verified player summons, focus levels and warders", flush=True)

    dimensions = ("SELECT taskid,COUNT(*) AS n,SUM(goalcount) AS total,MAX(activityid) AS last_id "
                  "FROM task_activities WHERE taskid IN (3666,302000) GROUP BY taskid ORDER BY taskid")
    original = session([dimensions])
    for charset in ("latin1", "utf8mb4 COLLATE utf8mb4_general_ci", "utf8mb4 COLLATE utf8mb4_uca1400_ai_ci"):
        results = session(["SET NAMES " + charset, "START TRANSACTION", *repair(), dimensions,
                           *repair(), "ROLLBACK", dimensions])
        n = len(files)
        require(results[:n], [""] * n, "first verification")
        require(results[n+1].splitlines()[0], "3666\t20\t37\t19", "Hemfar")
        require(results[n+1].splitlines()[1].split("\t")[1::2], ["20", "19"], "Vrald")
        require(results[n+2:-1], [""] * n + ["0"], "repeat verification and writes")
        require(results[-1:], original, "rollback")
        print(f"{charset} changed {results[n]} rows, repeat changed 0, restore passed", flush=True)

    # F141 to F151 on the real items: complete recipes, no dangling item, no empty drop list.
    fork = "BETWEEN 1710000000 AND 1719999999"
    content = session([
        "START TRANSACTION", *repair(),
        f"SELECT COUNT(*) AS n FROM tradeskill_recipe WHERE id {fork}",
        "SELECT COUNT(*) AS n FROM (SELECT r.id FROM tradeskill_recipe r LEFT JOIN tradeskill_recipe_entries e ON e.recipe_id=r.id "
        f"WHERE r.id {fork} GROUP BY r.id HAVING SUM(e.componentcount)<1 OR SUM(e.successcount)<1 OR SUM(e.iscontainer)<>1 "
        "OR COUNT(e.id)=0) broken",
        "SELECT COUNT(DISTINCT recipe_id) AS n FROM tradeskill_recipe_entries WHERE id BETWEEN 1790000000 AND 1799999999",
        "SELECT COUNT(*) AS n FROM tradeskill_recipe_entries e LEFT JOIN items i ON i.id=e.item_id "
        f"WHERE (e.recipe_id {fork} OR e.id BETWEEN 1790000000 AND 1799999999) AND e.item_id>=1000 AND i.id IS NULL",
        f"SELECT COUNT(*) AS n FROM lootdrop d WHERE d.id {fork} AND NOT EXISTS "
        "(SELECT 1 FROM lootdrop_entries e JOIN items i ON i.id=e.item_id WHERE e.lootdrop_id=d.id)",
        f"SELECT COUNT(*) AS n FROM loottable_entries t LEFT JOIN lootdrop d ON d.id=t.lootdrop_id WHERE t.lootdrop_id {fork} AND d.id IS NULL",
        "SELECT COUNT(*) AS n FROM merchantlist m LEFT JOIN items i ON i.id=m.item WHERE m.slot>=250 AND m.merchantid BETWEEN 202156 AND 202430 AND i.id IS NULL",
        "ROLLBACK",
    ])
    require(content[-7:], ["6073", "0", "8163", "0", "0", "0", "0"], "level 80 to 85 content")
    print("6,073 armor recipes and 8,163 rewired ones complete, drop lists and merchants resolve", flush=True)

    # F153: every pet a player can call up to level 85, by spell or by AA, has a definition and its NPC.
    slots = " OR ".join(f"s.effectid{i} IN (33,71,106,108,152)" for i in range(1, 13))
    no_pet = ("s.teleport_zone<>'' AND NOT EXISTS (SELECT 1 FROM pets p JOIN npc_types n ON n.id=p.npcID "
              f"WHERE p.type=s.teleport_zone AND p.petpower<=0) AND ({slots})")
    by_spell = (f"SELECT COUNT(*) AS n FROM spells_new s WHERE LEAST({levels}) BETWEEN 1 AND 85 AND {no_pet}")
    by_aa = ("SELECT COUNT(*) AS n FROM aa_ranks r JOIN spells_new s ON s.id=r.spell "
             f"WHERE r.expansion<=16 AND r.level_req<=85 AND {no_pet}")
    looks = ("SELECT COUNT(*) AS n FROM npc_types WHERE id BETWEEN 1520001402 AND 1520001762 AND race=464 AND "
             "(name LIKE '%ward' OR name IN ('a_dire_wolf','a_guardian_bear','a_celestial_hammer','a_servant_of_ro'))")
    swarm = files["2026_12_22_swarm_pet_definitions.sql"]
    pets = session(["START TRANSACTION", *pet_writes, by_spell, by_aa, looks, *swarm[0], swarm[1],
                    by_spell, by_aa, looks, *swarm[0], swarm[1], "ROLLBACK"])
    if int(pets[0]) == 0 or int(pets[1]) == 0:
        raise RuntimeError("wrong fixture, F138 alone already defines every pet")
    require(pets[3:], ["", "0", "0", "0", ""], "swarm pets, wards and familiars")
    print(f"{pets[0]} pet spells and {pets[1]} pet AA ranks without a pet after F138, none after F153", flush=True)

    # F159: the liaison in the Bazaar has the Apprentice and Journeyman ones of the human list, within MAX_MERC.
    liaison = files["2026_12_26_bazaar_merc_liaison.sql"]
    shop = ("SELECT COALESCE(SUM(g.proficiency_id<=2),0) AS lower, COALESCE(SUM(g.proficiency_id>2),0) AS upper, "
            "MD5(GROUP_CONCAT(IF(g.proficiency_id<=2,l.merc_template_id,NULL) ORDER BY l.merc_merchant_template_entry_id)) AS mercs "
            "FROM merc_merchant_entries m JOIN merc_merchant_template_entries l ON l.merc_merchant_template_id=m.merc_merchant_template_id "
            "JOIN merc_templates t ON t.merc_template_id=l.merc_template_id JOIN merc_types g ON g.merc_type_id=t.merc_type_id "
            "WHERE m.merchant_id={}")
    mercs = [shown.split("\t") for shown in session(
        ["START TRANSACTION", shop.format(202096), *liaison[0], liaison[1], shop.format(1700000100), "ROLLBACK", shop.format(1700000100)])]
    require([mercs[1], mercs[2][1:], mercs[3][:2]], [[""], ["0", mercs[0][2]], ["0", "0"]], "Bazaar liaison")
    if not 1 <= int(mercs[2][0]) <= 100 or int(mercs[0][1]) < 1:
        raise RuntimeError("the human list has changed: " + str(mercs[0]))
    print(f"the Bazaar liaison offers {mercs[2][0]} human mercenaries, without the {mercs[0][1]} Master and Legendary ones", flush=True)

    changed = session([
        "START TRANSACTION",
        "UPDATE task_activities SET description_override='local' WHERE taskid IN (3666,302000) AND activityid=19",
        "UPDATE task_activities SET goalcount=3 WHERE taskid=302000 AND activityid=20",
        "UPDATE items SET scriptfileid=12345 WHERE id=88283",
        "DELETE FROM task_activities WHERE taskid=620015 AND activityid=0",
        "DELETE FROM spawnentry WHERE spawngroupID=1520009212",
        "DELETE FROM spawn2 WHERE spawngroupID=1520009212",
        *repair(),
        "SELECT COUNT(*) AS preserved FROM task_activities WHERE taskid IN (3666,302000) AND description_override='local'",
        "SELECT goalcount FROM task_activities WHERE taskid=302000 AND activityid=20",
        "SELECT scriptfileid FROM items WHERE id=88283",
        "ROLLBACK",
    ])
    require(changed[-3:], ["2", "3", "12345"], "customized rows")
    for label in ("F05", "F115", "F133", "F70", "F27"):
        if label not in "\n".join(changed):
            raise RuntimeError(f"missing conflict report for {label}")
    print("custom rows preserved and missing rows reported")

    first = next(writes[0] for name, (writes, _) in files.items() if "loping_vrald" in name)
    tail = "SELECT * FROM task_activities WHERE taskid=302000 AND activityid>=19 ORDER BY activityid"
    before = session([tail])
    if session(["START TRANSACTION", first, tail, "ROLLBACK"]) == before:
        raise RuntimeError("wrong fixture, first Vrald write made no change")
    boot("USE seed;\nSTART TRANSACTION;\n" + first +
         ";\nINSERT INTO task_activities SELECT * FROM task_activities WHERE taskid=302000 AND activityid=0;\n",
         "Duplicate entry")
    require(session([tail]), before, "interrupted two-write repair")
    print("injected second-write failure rolled back the first write")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path)
    parser.add_argument("--mariadbd", default=shutil.which("mariadbd"))
    parser.add_argument("--basedir", type=Path)
    args = parser.parse_args()
    if not args.mariadbd:
        parser.error("supply --mariadbd or add mariadbd to PATH")
    args.mariadbd = os.path.abspath(args.mariadbd)
    with tempfile.TemporaryDirectory() as tmp:
        exercise(args, Path(tmp))

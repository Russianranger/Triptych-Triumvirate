# Fork fixes on top of upstream

These are bug fixes this fork carries on top of
`saltamontes5k/Triptych-Triumvirate` (integrated through `bdf5c716`). Almost all of
them fix upstream code, so an upstream merge can either bring the bug back or fix it
a second, different way. Keep this file and `tools/check_fork_fixes.py` in step.

See [December reliability changes](RELIABILITY.md) for the additional server,
content and startup changes, test results and deployment requirements.

## After every upstream merge

```
python3 tools/check_fork_fixes.py --since <commit before the merge>
```

- **OK**: nothing to do.
- **REGRESSED**: the merge brought the bug back (often a conflict resolved in
  upstream's favour, or a file upstream re-added). Reapply the fix from the table.
- **CHANGED**: the bug is gone but our edit is not there, so upstream most likely
  fixed it its own way. Keep upstream's version and delete our row here and in the
  checker, so the fork does not carry a duplicate fix.
- **REVIEW** / **FILE GONE**: upstream moved or removed something around the fix;
  read the note and decide.

`--since` lists the fixed files the merge touched, which is where conflicts and
duplicates show up. `--syntax` parses the fixed files, every file a fix commit
changed and, with `--since`, every Lua/Perl file the merge changed, using
`luac5.1`/`luac`/`luajit` and `perl` when installed. Files it could not check (no
parser on PATH, or a Perl module such as DBI not installed) are listed as
**SKIPPED**, not passed. `--fixtures` runs the behavior fixtures below. A full
post-merge run:

```
python3 tools/check_fork_fixes.py --since <commit before the merge> --syntax --fixtures
```

The pattern checks only show that a fix's code is still there (the first F26 check
passed with an impossible door id), so run the fixtures, and test in a zone the
fixes marked as gameplay changes. When a fix here is accepted upstream, drop it
from both files (and its fixture).

## Database changes

The fork's database fixes are guarded SQL files in
`Release-NMS-Server/utils/sql/fork/`. World applies all of them (F137), in name
order, after the core, custom and bot migrations on every database update check: at
boot when `auto_database_updates` is on (the default), and with
`world database:updates`. A new database, an existing profile and a re-imported
`release-peq.sql` all get them, and so does content refreshed without a version
change. They take no version number, so they cannot collide with an upstream
migration (a fork entry in the core or custom range would), and because they run
after the custom migrations, an upstream migration that later fixes the same rows
first leaves them nothing to do. Before round 12 these were one-off files to run by
hand, which a normal update never did.

The SQL recognizes specific source states. Its final verification query lists
unresolved rows, including missing prerequisites and local conflicts. Keep text
comparisons compatible with the release tables' `latin1` collation under UTF-8
connections. The checker rejects connection-dependent text casts in F05.

World checks each file first. It skips a verified file, checks the table
engines before a pending repair, and applies and verifies its writes inside a
strict transaction. A failed statement, failed commit or failed verification
after a coupled change stops the updater, and World does not start. So every INSERT
in these files checks the key it writes, whatever rows are already there. Review any
remaining warnings about customized or missing rows. To see the same without changing
anything:

```
mariadb -u <user> -p <database> < Release-NMS-Server/utils/sql/fork_verify.sql
```

World runs the copy compiled from `common/database/fork_data_fixes.inc`, which
`utils/scripts/generate_fork_data_fixes.py` writes from the files (with
`fork_verify.sql`). After adding or changing a file, run the generator and rebuild;
the checker reports a stale copy. Like the custom migrations, the fixes use the
server database connection (a separate content database is not supported).

Before the data fixes, World makes up three table changes (F154, the list in
`common/database/fork_schema_fixes.h`). The December 1 release carries their version
numbers without the changes, so no migration would ever add them. Each one has a
check, is a single statement and runs only while the check asks for it. A repair the
database refuses changes nothing and stops the updater, for example when the database
user may not create or alter tables: run `world database:updates` once with an account
that may. Rows in the old layout of `spell_buckets` are left alone with a warning.
Convert them with the statement in that file.

With `Bots:Enabled` on, World first creates the bot tables if there are none (F156),
from `common/database/fork_bot_tables.inc`. The generator writes that file as well, from
`utils/sql/bot_tables_bootstrap.sql`: run it after a merge that changes the script. It
stops at a statement it does not know, and it leaves the script's `DROP TABLE` lines out.

| File | Fix | What it does |
|------|-----|--------------|
| `2026_12_16_item_script_ids.sql` | F133 | Sets `items.scriptfileid = 0` on the seven items whose `script_<id>` file does not exist (the file lists them), so their item-id scripts load. Only while each item still has its release script id (6782, 14939, 32767 or 23544) and no charm file, so a mapping set locally is kept and reported. |
| `2026_12_16_mechanotus_mansion_door_id.sql` | F26 | Moves the Majestic Mansion door in Mechanotus from `doorid` 300 (truncated to 44, `OBJ_HANDLE_B`) to the unused id 120. Does nothing if the door already moved, or if a local edit already uses 120 (reported). |
| `2026_12_16_perl_npc_qglobals.sql` | F123 | Sets `npc_types.qglobal = 1` on the 33 NPCs whose Perl scripts read `%qglobals` (the file lists them with their scripts). Only switches the flag on. |
| `2026_12_17_charm_of_lore_task.sql` | F05 | Fits the Charm of Lore task (3666, 37 steps) in the loader's 20: steps 0-18 one artifact each, all open at once; step 19 the last 18 artifacts, which Hemfar's script credits; steps 20-36 removed. Sets the global bucket `nms_fork:charm_of_lore_tasks = grouped` that the script reads. |
| `2026_12_17_drakkin_heritage_tasks.sql` | F122 | Opens the first step of the Breath trophy tasks 600260-600271 (it required itself) and gives their zones as zone numbers: 404 Vergalid Mines, 401 Valdeholm, 394 Crescent Reach. |
| `2026_12_17_illis_taberish_task.sql` | F70 | Makes step 0 of Terror of Illis Taberish (620015) a Kill step over the 32 skinwalkers, with its eight zones in the loader's format. |
| `2026_12_17_loping_vrald_task.sql` | F115 | Fits Vrald's Lost Brother (302000, 21 steps) in 20: the loot step for Wegar's Last Words becomes the hand-in to Vrald, and the unloaded 21st step goes. |
| `2026_12_17_soke_icecore_spawns.sql` | F27 | Adds the spawn points custom migration 234 gave Soke of Storms (Plane of Tactics) and Icecore (Plane of Nightmare), for a group that has none. |
| `2026_12_19_utenka_trial.sql` | Utenka | Repairs task 600272 in Crescent Reach for the active numeric Lua giver. |
| `2026_12_21_pet_definitions.sql` | F138 | Adds the missing pet definitions and Beastlord warder appearances. |
| `2026_12_22_armor_part_drops.sql` | F143 | Adds the armor essences to 96 named monsters and one clay material to each Underfoot zone. Skips a monster that already drops an essence. |
| `2026_12_22_crafting_ingredients.sql` | F151 | Sells 52 ingredients at two Plane of Knowledge historians and adds 30 to global loot. |
| `2026_12_22_crystallos_raid_chests.sql` | F146 | Gives the ten Crystallos chests their own loot tables, while they still point at the release's wrong ones. |
| `2026_12_22_missing_spell_vendors.sql` | F147 | Sells 63 spells and tomes at the Plane of Knowledge class merchants. |
| `2026_12_22_recipe_containers.sql` | F150 | Adds container rows to 8,163 imported recipes that have none, and switches off 55 unusable copies. |
| `2026_12_22_seeds_armor_recipes.sql` | F142 | Adds 5,184 Seeds armor recipes. |
| `2026_12_22_seeds_raid_chests.sql` | F145 | Adds official loot to the 20 Seeds raid chests. |
| `2026_12_22_swarm_pet_definitions.sql` | F153 | Adds 225 swarm pets upstream made for the higher AA ranks and the level 75 to 100 spells, and three familiars. Gives upstream's stand-in creatures the look and job of their line. |
| `2026_12_22_underfoot_armor_recipes.sql` | F141 | Adds 889 Underfoot armor and template recipes. |
| `2026_12_22_underfoot_raid_chests.sql` | F144 | Adds official loot to the 19 Underfoot raid chests and unlinks the release's stand-ins. |
| `2026_12_22_unused_task_copies.sql` | F155 | Switches off 23 task copies nobody offers and whose rewards the server rejects. |
| `2026_12_26_bazaar_merc_liaison.sql` | F159 | Puts a mercenary liaison in the Bazaar, with the Apprentice and Journeyman mercenaries of the human ones in the Plane of Knowledge. Adds nothing while another liaison stands there. |

F141 to F151 are described together under "Level 80 to 85 content".

Back up a stopped profile before installing a matched build and scripts.
`start-servers.bat` now waits for `world.exe database:updates` and the cache
generator before launching services. A standalone Linux host should run both
commands in that order before launching World and Zone. The TRASC Triptych
profile already runs that sequence. See [RELIABILITY.md](RELIABILITY.md).


## Deploying

Some fixes delete scripts: F05 `crescent/394227.pl`, F12 `dreadlands/player.pl`
and the fifteen `acrylia/` files of F99 (which include F30's). Copying the
repository's quest folders on top of an existing server folder leaves those files
in place, and a leftover ID script still wins over the named one. Deploy with a
sync that removes files (`robocopy /MIR`, `rsync --delete`) or delete the retired
files by hand.

F122 and F124 rename scripts the server never loaded (for example
`icefall/Gorbak.pl` is now `icefall/#Gorbak.pl` and `halas/Lebounde_ab_Dolmen.lua`
is `halas/1120002000.lua`). A copy leaves the old names behind; they still never
load, so they are harmless, but the same sync removes them.

F26's second pass renames `global/items/8838.lua` to `script_8838.lua` (the
Clockwork Key has `scriptfileid` 8838). A copy that leaves `8838.lua` behind is not
harmless: the server would run the old key script when someone right-clicks the
Rough Darkwood Compound Bow, item 8838. Remove it with the same sync.

The reliability changes include native quest bindings, task management,
bot persistence, shared memory and database updates. Rebuild and stage the
matching binaries with the quests, plugins and Lua modules. Script-only
deployment leaves features unavailable.

## Behavior fixtures

`tools/fork_fixtures/` holds small behavior tests for the fixes that change game
logic. They run the fork's own files against mocks:

| Folder | Covers | Needs |
|--------|--------|-------|
| `lua/` | Lost Lumpling, Spy Reports and Frostfell, F05 (the Charm of Lore's scale), F13, F23, F26 (with the key and lock), F27/F100 (with the Bold's challenger), F36, F39, F48, F57, F67, F98, F99, F111, F114-F117 (F115 with Vrald's hand-ins), F120, F121, F125, F132-F136 (`eqmock.lua` stands in for the quest API) | `luajit`, `lua5.1`, `lua5.4` or `lua` (or `--lua PATH`, or `FORK_FIXTURES_LUA`) |
| `perl/` | F05, F15 (Morvain), F70/F124 (the Nights of the Dead tasks), F73, F112 (with F77/F82), F113, F122 (all six ancestors), Arias and Haliax, F125 (Tenish, Kimem Saydel, the guild summons, the Elder Priest of Discord), F135 (new Toxxulia's player script), F139 (the Void loremasters), F148/F149 (the rune and gem trades) | `perl` |
| `cpp/` | Bot snapshot and data bucket failure handling, strict transactions on a shared connection (`DBcore`), F19 (`CheckAugmentSocket`), F38/F79/F70 (`NPC::CheckHandin`), F44 (`aa_preview.h`), F131 (`ItemInstance` scaling), F140 (`Client::TrainDiscipline`), F152 (`GetCombineItemID`), F154 (`DatabaseUpdate::ApplyForkSchemaFixes`), F156 (`DatabaseUpdate::CreateBotTables`), F157 (the saving part of `Zone::SaveZoneState`), F158 (`Bot::DeleteBot`), compiled on their own from the server source | `g++` or `clang++` (C++20) |
| `sql/` | Every fork SQL file on the release rows it changes, with its check query: F05, F26, F27, F70, F115, F122, F123, F133, Utenka, F138, and F141 to F147, F150, F151 and F153 with upstream adding the same content later, F155 with a search for scripts that offer its tasks, and F159 next to other liaisons and lists. The files are split the way the server splits them (F137) | Python's `sqlite3` |

```
python3 tools/fork_fixtures/run_fixtures.py
```

A fixture whose toolchain is missing is SKIPPED. Inspect the summary for skips before declaring a pass.

## Fixes

| ID | Where | Problem | Fix |
|----|-------|---------|-----|
| F01 | 9 SoD raid controllers (`bertoxtemple/478730`, `discord/478734-6`, `discordtower/478737`, `korascian/478739`, `oceangreenhills/478738`, `oldkithicor/478731`, `rathechamber/478733`) | Two comment lines added with v464 hard mode had no `--`, so the scripts failed to load: no chest loot event, lockout or achievement credit. | Added `--`. |
| F02 | `lua_modules/rof2_tss_vergalid_access.lua` | `return true` followed by more code is a Lua syntax error; `sunderock/player.lua` and `403095.lua` load this module, so Sunderock Springs' player script and Kazzar failed too. | `do return true end` (the six-member check below stays disabled, as intended). |
| F03 | `lua_modules/translocators.lua` (new) | `butcher/#Translocator_Fithop`, `_Gethia`, `_Stumpeh` require a module that was never shipped, so they were silent (and their `.pl` twins never run). | Added the module: hail text, travel on "travel to X", Timorous Deep gated on RoK like the Perl version. |
| F04 | `katta/Archarcanist_Kirstmycl.pl` | `quest::taskcomplete` does not exist: the keys were consumed, then the script died. | `quest::completetask`. The release database spawns Kirstmycl only in Katta Castrum (F73's script), so this Katta Castellum copy does not run there; it would also need 9-12 keys in one four-slot trade. Left otherwise as upstream wrote it. |
| F05 | `crescent/394227.pl` (deleted), `crescent/#Librarian_Hemfar.pl` | Same NPC as `#Librarian_Hemfar.pl`; files named by ID win, and this one called plugins that do not exist, so Hemfar never answered and the Charm of Lore was stuck. **Revised after review (Astra):** `#Librarian_Hemfar.pl` kept its state in quest globals, which the server never exports to this NPC (`npc_types.qglobal` is 0 for 394227 and 416062), so enrolment and the artifact count reset on every trade. | Deleted the ID script. Hemfar keeps enrolment (`charm_of_lore`) and the artifacts scribed (`charm_of_lore_artifacts`, a list of item ids) in character buckets: 'aid' gives one charm (or replaces a lost one), artifacts are refused before enrolment, each distinct artifact counts once, milestones every 5 and title 4102 at 37. An old `charm_of_lore` / `charm_of_lore_count` global is honoured as a floor where a server exports it. **Second pass (round 12, Astra's review):** 'aid' summoned the charm with `quest::summonitem`, whose upgrade roll can give an Enchanted or Legendary charm, and only the base id counted as held, so a character could collect one of each tier. Task 3666 has 37 steps but the server loads 20, so it finished at the 20th artifact, and an artifact brought out of order could not be credited. The charm had no scale script, so after F131 it was at full power from the start. Hemfar now summons with `summonfixeditem`, counts all three tiers (53505, 1053505, 2053505) as the charm, and credits the reshaped task (fork SQL: 20 steps, all open) from his 37-artifact ledger whenever a character asks for aid or hands him artifacts, so earlier and legacy progress carries over. `global/items/CHRMSerpentSeeker.lua` scales the charm with the distinct artifacts scribed, out of 37 (an old `charm_of_lore_count` is a floor), apart from F131's fallback. The header no longer names 52354. **Third pass (MultiEQ boot test):** the SQL's first UPDATE compared `item_id_list` (`latin1`) with `CAST(58715 + activityid AS CHAR)`, which takes the connection's character set; under `world database:updates` on MariaDB 11 that is `utf8mb4`, MariaDB refused the comparison (error 1267, "Illegal mix of collations") and the whole file stopped (world's boot pass then applied it). The release item ids of steps 0-18 are now string literals, which take the column's character set. |
| F06 | `plugins/NMS_sod_utils.pl` | SoD Rank III "reclaim" called `GetNextAvailableSpellBookSlot` (the C++ name). | `GetFreeSpellBookSlot` (the Perl name). |
| F07 | 19 `frostcrypt/6002xx.pl`, `ashengate/600206.pl` | `$npc->SetSpecialAttacks(...)` and `$m->SetNextHPEvent(...)` do not exist in Perl; handlers died right after their shouts. | `NPCSpecialAttacks("F"/"R"/"RF", 0, 0)` (reset 0 keeps DB abilities); dropped the redundant `SetNextHPEvent` (Haevnar's own timer handles 70%) and the "silence" call (no such ability). |
| F08 | 27 GoD arena scripts (21 `riwwi`, 5 `tacvi/encounters`, `ikkinz/Altar_Overseer.lua`) | `IsClient() and a or b or c` lets pets, bots and mercs through, then calls player-only functions on them (undefined behaviour, can crash the zone; Riwwi also wiped the boss's hate). | `IsClient() and (a or b or c)`. |
| F09 | `riwwi/#Pixtt_Master_Hviqu.lua` | Second `event_spawn` replaced the first, so the 40% enrage was never set. | Merged them. |
| F10 | `potimeb/223229.lua`, `223230.lua` | Rallos Zek add fix called `GetMobByNpcTypeId` (binding is `...ID`), so the add still never joined. | Fixed case. |
| F11 | `guildhall/player.pl` (does not run) | `player.lua` still takes priority (upstream's comment says it was removed). If it ever runs, its portal to Iceclad used z -664, it treated `GuildID()==0` as "no guild" (it is 0xFFFFFFFF), and its `IncrementAA` grants would stack on `plugin::GrantClassesAA`, which already runs on every zone-in. | `player.lua` kept live. Fixed z (-17), used `IsInAGuild()`, made the AA grant return early, and noted all of this in the header. |
| F12 | `dreadlands/player.pl` -> `player_v2.pl` | `player.lua` hid this per-member FSoV gate for the Fabled Gorenaire instance (the Sage only checks the requester). | Renamed: `player_v2.pl` is checked before `player.lua`, for version 2 only. |
| F13 | 7 `Magus_*.lua` (abysmal, butcher, ecommons, everfrost, natimbi, nro, sro), `lua_modules/nms_progression.lua` | The live Lua magi skipped the GoD check their `.pl` twins had; players were sent, then bounced to the Bazaar by the global zone-in check. **Revised after review (Astra):** the Lua reader also rejected a mixed-case objective such as `Saryrn=1` that Perl accepts. | Added `prog.gate_travel(e.other, "GoD")` before Nedaria/Natimbi. `nms_progression` gained `gate_travel`, reads seasonal progress the way `plugin::GetProgressFlag` does (this also fixes the other Lua gates for seasonal characters), and lowercases objective names as it reads them, as `plugin::is_stage_complete` does (matters for imported or older saves). |
| F14 | Lua API names | Calls the server does not bind. | `eq.ChooseRandom` (Brohan), `SummonItem` (Garadain), `eq.get_qglobals` (Jurmak), `eq.set_timer` (Keldovan; its spawn handler is disabled anyway), `WipeHateList` (Soke of Storms; Aprosis, Commodus, Solusek in Solteris), `ModifyNPCStat("atk", ...)` (Astire, Two Gods), `eq.zone_emote` (Tallon Zek, Grandmaster), `eq.delete_global` (gfaydark, Norrath spires), `eq.depop_with_timer` (Stonebrunt spirit), `GetRaceName` (Guard Mandin), `GetBeard` (Mirror Reflection), `GetMobID(...).valid` (Jaggedpine war), `event_exit` (Acrylia statue), OMM speed record (bad call removed; killer resolved to a player first), and a Lua stand-in for `eq.shared_task_member_count` (Steppes). |
| F15 | Perl API names; `bazaar/Morvain_the_Diminisher.pl` | Calls the server does not export. **Revised after review (Astra):** Morvain handed the whole trade in, so a second item or a stack went with the first; he also lost augments and ignored lore conflicts in augment sockets. | `quest::moveto` (17 Kithicor Halloween NPCs), `quest::exp` (Overthere x2, Tratlan Jowyr), `plugin::return_items` (Crix Tzo-mok), `quest::ze` (oot/player), `Message` (Yendar Starpyre), `quest::say` (Ellen Daleson), Meldrath's GM event script (`$entitylist`, `quest:emote`, `GetMobByNpcTypeId`, NPC 16174 for 56174), and `GMMove` in the unused `plugin::FaceBestHeading`. Morvain takes exactly one item (not a stack, not augmented), checks lore the way `Client::CheckLoreConflict` does (lore group, worn/carried/banked items and their augment sockets; not the shared bank), hands in only that item (`quest::handin({ $item_id => 1 })`) and gives the base item back with `SummonFixedItem`, keeping attunement. **Second pass (round 12):** `quest::getitemname` never returns an empty string (a missing item comes back as "INVALID ITEM ID IN GETITEMNAME"), so the missing-base check never fired and Morvain would take an item such as 2176017, whose base 176017 does not exist, and give nothing back. He now needs a positive base id whose `id` stat is that id. |
| F16 | `lua_modules/arcade.lua`, 5 `arcade_games/*.lua` | Syntax errors and a `GetClassID` call (unused today; the live arcade is Perl). | Fixed so they load if ever wired up. |
| F17 | `zone/attack.cpp` | 1H Paladin/SK "Speed of the Knight" negation in `Client::CheckDoubleAttack` compared a rank count with rank ids and read `[i][2]` out of bounds, so it never applied. **Revised after review (Astra):** Speed of the Knight is effect 266 (ExtraAttackChance, all 16 ranks in the release database), which only feeds the two-hander extra attack in `DoAttackRounds`; subtracting it from the double-attack chance took away bonus a knight never had. | The negation block is removed (a comment explains why). The first version of this fix made the subtraction work; that is withdrawn. |
| F18 | `zone/effects.cpp` | `IsDetrimentalSpell &&` (function name, always true) capped beneficial point-blank AEs too. | `is_detrimental_spell` (as stock EQEmu). Only matters if `Spells:PointBlankAOEMaxTargets` is set. |
| F19 | `zone/client_packet.cpp` | Augment check compared a bool with -1, so the server never rejected a wrong-type augment. **Revised after review (Astra):** the first fix treated an occupied socket the same for Insert and Swap (an Insert into a filled socket pulled the old augment out without the distiller a Swap is checked for), let a universal augment into a slot with no socket, and shifted by an unchecked socket type. | `CheckAugmentSocket`, checked before the old augment is removed: a real socket (type 1-32), a matching or universal augment, a visible socket unless `Items:AugmentItemAllowInvisibleAugments`, an empty socket for Insert and a filled one for Swap. Valid swaps work; the two occupancy errors get their own messages. |
| F20 | `zone/bot_commands/pickpocket.cpp` | Skill and chance were `bool`, so bots never stole platinum or gold. | `uint16`/`int`, as `NPC::PickPocket`. **Reviewed (Astra):** with numeric values the item selector, `steal_skill >= steal_chance`, opens only against targets of level 19 or higher (for a skill of 19 or more), where the old bool code always opened it. That selector is the player's own, line for line, so bots and players now share one balance; only comments changed in the revision. Separating the item choice from a success roll would change player balance too and is left for a decision (see below). |
| F21 | `build_server.bat`, `rebuild_server.bat`, `Release-NMS-Client/build_eqgame_dll.bat` | Hardcoded the VS 2026 (`18`) path; the README says VS 2022. | Try VS 2026, then VS 2022, then PATH. **Revised after review (Astra):** finding CMake or MSBuild in a VS 2026 install does not make the build work there: the server generator is still `Visual Studio 17 2022` and the client DLL asks for the v143 toolset. The scripts now say that VS 2022 (or its Build Tools, C++ workload, or VS 2026's MSVC v143 component for the DLL) is required, and `build_server.bat` prints it when configuring fails. Tested only with the README's VS 2022 toolchain; not tested on a clean Windows image. |
| F22 | `global/global_player.pl` (Easter egg crack, spell 36882) | `DeleteItemInInventory($slot_id, 0, 1, 1)`: Perl takes at most 3 args, so the call died after the reward and the egg could be cracked forever. | `($slot_id, 0, 1)`. |
| F23 | 28 Lua scripts: `crescent/394015,394092,394111,394161,player`, `moors/395080,395117,395122,395128,395211,395213,395215,395232,395240,395245,395276,player`, `stonehive/396123,396229`, `bazaar/script_init`, `mistythicket/1500100003,5`, `overthere/1500100006-9`, `poknowledge/1500100001,2` | Called Perl's `quest::` API as `quest.*`; there is no `quest` table in Lua, so each call stopped the script (Crescent Reach zone-in welcome and tutorial rewards, Moors/Stonehive task givers, KotM controller signals). **Revised after review (Astra):** the Crescent Reach throne door read `e.door_id` and the whisper read `e.zone_id`, neither of which the player events set, and the echo check treated an always-true wrapper as "already up". | Client methods on `e.other` (NPC scripts) / `e.self` (player scripts), `eq.*` otherwise; `AssignTask(id, e.self:GetID())` and `eq.signal(npc, 0)` match Perl. Crescent's throne uses `e.door:GetDoorID()` and `IsMobSpawnedByNpcTypeID(394930)`; the whisper compares the start zone with `eq.get_zone_id()`. |
| F24 | `global/script_init.lua` | `delvea`, `delveb`, `stillmoona`, `stillmoonb`, `thenest`, `thundercrest` `script_init.lua` use the `instance_version` table, which nothing loaded, so they errored at boot and never loaded their encounters. | `require("constants/instance_versions")`. |
| F25 | `ponightmare/#Thelin_Poxbourne.lua` | Started "Ready Trigger" but handles "Reset Trigger", so the 2-hour reset never began; after 19 entries the hedge trial stayed closed until a zone restart. | Starts "Reset Trigger". |
| F26 | `mechanotus/player.lua`, `global/items/100085.lua`, `88283.lua`, `9920004.lua`, `utils/sql/fork/2026_12_16_mechanotus_mansion_door_id.sql` | Used `e.other`, which player and item events never set (Majestic Mansion door errored on every click). **Revised after review (Astra):** the mansion door row has `doorid` 300, which the server keeps in 8 bits as 44, the id of `OBJ_HANDLE_B` in the same zone, so the click resolved to the handle and never reached the script. | `e.self` (player) / `e.owner` (item). The door moves to id 120, unused in mechanotus versions 0 and 100, and the script expects 120, by fork SQL that world applies (see "Database changes"). **Second pass (round 12):** the Clockwork Key (36445) has `scriptfileid` 8838, so the server loads `script_8838` for it: `global/items/8838.lua` was the script of item 8838 (Rough Darkwood Compound Bow), so the key did nothing and the bow slid the teeth. The file is now `script_8838.lua` and acts only for 36445. The first door click, before any slide, named tooth 0 and stopped the script with a Lua error; it now explains how to set the key. Where 36445 comes from is still open (see "Waiting on a decision"); the visitor route through Gimblefixx (36444) is unchanged. |
| F27 | `potactics/Soke_of_Storms.lua`, `powar/Edmuund.lua` | No HP event was armed and `event_hp` read `e.other`/`e.hp`, which EVENT_HP does not set: the challenge could not be completed. **Revised after review (Astra):** challengers lived in a script table (lost on reload, so players paid twice), the message was taken from anyone, Soke never reset, and Edmuund still asked for Edmuund's Message, which Soke keeps. | Arms `eq.set_next_hp_event(10)`. Challenge state is per character: `soke_challenge` (paid; the message is taken once), `soke_earned` (every paid challenger on the hate list when he yields at 10%), `soke_done` (missive given; a lost missive is replaced while the errand is open). He yields, then resets after 60 s. Edmuund accepts Soke's Missive alone once `soke_done` is set, moves to stage 5 and calls Edmuund the Bold; 'test' at stage 5 calls him again after a wipe. With F100. **Second pass (round 12, with F100):** groups 1520009212 and 1520009213 hold Soke (1120002509) and Icecore (1120002510) in the release database but have no spawn points, so neither appeared; fork SQL adds the points custom migration 234 gave them, only for a group with none (1520009201, now used in the Plane of Time, is not touched). Edmuund the Bold credited whoever topped his damage, so a helper (or a bot's group) could take the test, and a second caller could take over a Bold already up. He now belongs to the challenger who called him (`challenger` entity variable), his death credits that character if still in the zone, another caller is told to wait, and 'test' still calls him again after a wipe or a restart. |
| F28 | 13 generated TBS task givers (`barren/#Trophy_Hunter_Locke`, `Brynden_Snow`, `Merchant_Wain`; `buriedsea/#Logan_Grimm`, `#Sid_Hacke`, `Bilgewater_Bill`, `Captain_Pete`, `Darius_Blythe`, `Johnny_the_Black_Crow`, `Murderous_Mal`, `Pirate_Symthe`, `Rickan`, `Scurv-acious_Bella_Straw`) | Matched only the scraped player line ("Legendary?") but a saylink says the link word ("legendary"); one-letter lines ("I") matched anything. No task was reachable by clicking. | Each hop lists its link words (element 2), matched first; lines under 4 characters are not matched as typed text. |
| F29 | `ponightmare/player.lua`, `potranquility/Miak_the_Searedsoul.lua` | Paladin epic (`paladin_epic`, `paladen_...`) and Mage epic (`mape_epic_global`) variable typos. | Names fixed. |
| F30 | `acrylia/#Ward_of_Life.lua` | Timers in Perl seconds used as ms: ~280 grimlings in 2.1 s. | `60 * 1000`, `2100 * 1000` (as Ward of Death). Acrylia part retired by F99. |
| F31 | `global/global_npc.pl` `EVENT_DAMAGE_GIVEN` | Pet aggro branches were the reverse of the comment: pets with taunt off gained +100 hate per hit. | Taunting pets get the bonus; others put the owner on the hate list. Gameplay change. |
| F32 | `beholder/#Pottery_Trial_Controller.lua` | `dress_golem` used `e.self` with no `e`, so stage transitions errored. | Casts through `eq.get_owner()`. |
| F33 | `global/St_Nicholas.pl` | `quest::ze` with one argument died before the stop/depop lines; he never left. | `quest::ze(0, ...)`. |
| F34 | Lua argument counts: `acrylia/Khati_Sha_the_Twisted`, `burningwood/Entalon`, `burningwood/player`, `chambersf/encounters/mpg_corruption`, `lua_modules/sof_bloodmoon_raid`, `mechanotus/436133`, `mechanotus/460521`, `shipworkshop/439707`, `439709`, `solteris/encounters/commodus` | luabind rejects them at run time (`eq.signal` without a value, `MovePC`/`MoveTo` short, 8-arg `unique_spawn`, short `Damage`, `Heal(n)`). | Full argument lists; `Heal(n)` became a percentage `HealDamage`; Commodus's siphon uses `SetHP` so an aspect cannot kill itself. Acrylia part retired by F99. |
| F35 | `commonlands/Mojax_Hikspin.pl`, `qinimi/#Trigger_Qinimi_1.pl`, `plugins/group_utility.pl` | `spawn2`/`MovePC` without a heading; `MoveGroupInstance` called `MovePC` with an instance id. | Headings added; `MovePCInstance`. |
| F36 | Undefined Lua variables: `qeynos2/Astaed_Wemor`, `qinimi/#Councilman_Sislono_Nislan`, `misty/encounters/Misty`, `nadox/#Innoruuk`, `akanon/clockwork_scrubber`, `qeynos2/Flynn_Merrington`, `qeytoqrg/Mira_Sayer`, `bazaar/Gliblixl_Rocktok`, `westwastes/disciple_of_moon_trap`, `pojustice/201437`, `potimeb/zone_emoter`, `acrylia/encounters/khati_sha` | `ChooseRandom`, `MoveGroup`, `deputyold_*`, `killer`, `miner628`, `tax.`, `timer`, `e_other`, `instance_id`, `started` were never defined. | `eq.ChooseRandom`, a local `MoveGroup`, `deputy_old_*`, `e.other`, an entity variable, `qglobals.`, `e.timer`, `eq.get_zone_instance_id()`, `kr_event_started`. **Revised after review (Astra):** the new Qinimi `MoveGroup` read slots 0 to `GroupCount()-1`, which misses members above a gap left by someone who left; it reads all six slots. |
| F37 | `everfrost/Rombus.lua`, `akanon/Narron_Jenork.lua` | A missing `end` in `event_say` (and an extra one later) nested the trade handler inside it. | `end`s moved. |
| F38 | `poknowledge/Borik_Darkanvil.lua`, `qeytoqrg/Baobob_Miller.lua`, `Chanda_Miller.lua`, `zone/npc.cpp` | `{platinum == 3000}` / `{gold == 21}` in `check_turn_in` silently dropped the cost. **Revised after review (Astra):** with the price enforced, a wrong payment exposed an engine bug: `NPC::CheckHandin` restored the hand-in bucket only when the items were missing, so a failed money check kept the decremented stack and a returned stack came back short. | `platinum = 3000`, `gold = N`. Gameplay change. `CheckHandin` restores the bucket when either the items or the money fail. |
| F39 | `povalor/Grenic_Drere.lua` | Solo hand-ins got nothing; nothing set `pop.alt.hohonora`, which the PoValor door checks. **Revised after review (Astra):** the group loop read slots 0 to `GroupCount()-1` and added the payer only when it found nobody, so a payer in a later slot could get nothing while the leader was credited. | The ring and flag go to the payer and every other client in all six group slots, once each by character id (bots and mercenaries skipped). Gameplay change. |
| F40 | `crescent/player.lua` `event_cast` | Read `e.spell_id`; player cast events pass `e.spell`. | `e.spell:ID()`. |
| F41 | `global/CompanionOfNecessity*.lua` (4), `drachnidhive/#Drithnak_the_Exiled.lua`, `txevu/encounters/acm.lua`, `dranik/earthshaker_trap.lua`, `potactics/encounters/rztw_event.lua` | Timers started and handled under different names ("blur"/"first_cast", "agro"/"aggro", "ae"/"aoe", "hatchling"/"hatchlings", druid/ranger depop); the pit adds' depop handler was registered for signals only. | Names aligned; timer registrations added. |
| F42 | `iceclad/#Translocator_Kurione.pl` | Saylink "teleport you near there" vs handler `/teleport near there/`. | `/teleport (you )?near there/i`. |
| F43 | `zone/lua_general.cpp` | `world_wide_add_ldon_win` registered as `"world_wide_add_ldon_loss"`. | Registered under its own name (as stock EQEmu). |
| F44 | `common/shroud/aa_preview.h` | Possible null dereference of `display` (static analyzer). **Revised after review (Astra):** the guard could never run (an ability with no ranks is already rejected by `PreviewRange`) and its comment described skipping, which never happened. | Malformed entries reject the whole preview, as the other checks do; the guard throws and the header documents what is rejected. Both callers catch it and send no preview. |
| F45 | 21 Perl scripts (17 `bothunder`, 2 `skyshrine`, `iceclad/#Translocator_Kurione`, `cshome/player`) | Top-level `quest::GetInstanceID()` / `quest::GetZoneID()` with no arguments died at every load. | Lines replaced by comments; `$instanceid`/`$zoneid` are exported per event. |
| F46 | `stonebrunt/Ghost_of_Ridossan.lua`, `Ridossan_the_Unliving.lua` | `function event_spawn()` used `e` without declaring it, so both spawn handlers errored (Ridossan never ran to Okarote). | `event_spawn(e)`; the ghost no longer names `e.other`, which spawn events lack. |
| F47 | `pojustice/Punisher_Veshtaq.lua` | The Trial of Torture boss signalled 201438, the Trial of Flame tribunal, on death, so the torture trial never completed. | Signals 201436, the torture tribunal. |
| F48 | `powar/High_Tactician_Drelg.lua`, `Tallon_Zek.lua`, `Vallon_Zek.lua`, `arcstone/369070.lua` | `event_hp` handlers with no `eq.set_next_hp_event`, so the HP phases (Drelg's waves, Tallon's 50%, Vallon's 5% steps, the Arcstone split) never fired. **Revised after review (Astra):** Drelg's waves used `unique_spawn`, which reuses a living NPC of the same type, so a big drop asked for seven guards and got two; nothing reset the fight after a wipe. | Armed in `event_spawn` and re-armed after each phase. Gameplay change: these fights now have their phases. Drelg's waves use `eq.spawn2` (1, 1, 2, 3 guards; seven at most), the 45-second guards timer keeps one honor and one blood guard as a cap, and a wipe removes the guards, heals him and re-arms the waves. |
| F49 | `stillmoonb/script_init.lua` | `encounters/reflections_of_silver.lua` (version 2, spawns Rikkukin for tasks 5504/5505) was never loaded. | Loaded for `stillmoon_ascent_reflections_of_silver`. The encounter skips the spawn if Rikkukin is already up. |
| F50 | `acrylia/154129.lua`, `eastwastes/116548.pl`, `eastwastes/Commander_Bahreck.lua` | Signals with no handler: WDTrpMn's signal 5 to depop the trial grimlings; Corbin Blackwell's signal 1 telling the Ring 7 Kromrif soldiers to attack him (`Kromrif_Soldier.lua` has it, but the ID script `116548.pl` takes precedence). Bahreck targeted 116119, ProjectEQ's prisoner id. | `event_signal` depops on 5; `EVENT_SIGNAL` attacks the escort Corbin (116009) when he is within 500 units, so the Ring 8 soldiers stay out of it; Bahreck attacks 116009. Acrylia part retired by F99. |
| F51 | `plugins/ascendant_april_fools.pl`, `guildlobby/zone_controller.pl`, `cshome/Llara_the_Mysterious.pl` | `"$target_name's"` is the variable `$target_name::s` in Perl, so the name vanished from 9 lines. | `"${target_name}'s"`. |
| F52 | `corathus/#Duke_Rumith.pl`, `an_unstable_spark.pl`; saylinks in 5 `firiona` NPCs, `cobaltscar/Cedrick`, `soltemple/Ostorm`, `overthere/Slicia_J-Singe`, `tox/38016` | Bareword `false` is the string "false", which is true: Damage was avoidable, saylinks were silent. | `0`. |
| F53 | `global/The_Warden.pl` | `EVENT_SPAWN` looped over clients but used `$client`, `$class` and `$userid`, which spawn events do not set, so it died at the first nearby player. | The loop's `$c` throughout. |
| F54 | `cshome/Mal'zeth.pl`, `cshome/Mal'zeth_V'Tide.pl` | Called a bare `ApplyWorldWideBuff()` that now lives in the TriuneOfFate plugin, so every world-buff purchase died. | `plugin::SpendTriuneOfFate($client, 5)` then `plugin::ApplyWorldWideBuff`, as in the Bazaar copy; the all-buffs branch no longer passes `1` (a one-second duration to the plugin). |
| F55 | `crescent/#Initiate_Dakkan.pl`, `iceclad/Avatar_of_Below.pl` | A bare `ding()` killed Dakkan's reward script; the Avatar's 15-minute despawn was written as `EVENT_SIGNAL` testing `$timer`. | `quest::ding()`; `EVENT_TIMER`. |
| F56 | `hateplaneb/script_init.lua` | `encounters/inny.lua` is never loaded, so Event_Control_Inny sits idle. | **Withdrawn after review (Astra):** the encounter's NPC ids do not match this database (186201 is Right_Hand_of_Hate, 186158 The_Hateful_Golem, and so on), and `spawn2` already places #Innoruuk, so loading it would start the encounter on unrelated NPCs. The file is back to upstream; the checker flags it for review if the load appears. |
| F57 | `frozenshadow/player.lua` | `PortChars` cast every group member to Client; a mercenary or bot in the group got client-only `MovePCInstance`, which can crash the zone. | Checks `IsClient()` first, as ProjectEQ does. **Revised after review (Astra):** reads all six group slots, not 0 to `GroupCount()-1`. |
| F58 | `droga/v0/a_goblin_traitor.lua` | Never set `RegalBandBathezid`, which the Frontier Mountains and Warsliks goblins check, so the Regal Band of Bathezid quest stalled. | Sets it after the signet hand-in (ProjectEQ #1402). |
| F59 | `oggok/Ambassador_K-Ryn.lua` | `SummonItem("18843")`: the Lua binding takes only numbers, so the call failed after the Sealed Letter was taken. | `SummonItem(18843)`, as ProjectEQ now has it. |
| F60 | `inktuta/#curse_trigger.lua` | Compared `e.signal` with the string `"2"`, so the reset after a wipe never ran. | `e.signal == 2`. Gameplay change: the curse event resets after a wipe. |
| F61 | `oggok/Lork.pl`, `kaladima/Hogunk_Ventille.pl`, `oceanoftears/Doran_Vargnus.pl`, `oot/Doran_Vargnus.pl` | `quest::ChooseRandom(...)` on its own line picks a reward and throws it away. | `quest::summonitem(quest::ChooseRandom(...))`. |
| F62 | `oggok/Kizrak_the_Tyrant.pl` | Offers `[ascended]` but matched `/how ascended?/`. | `/ascended/i`, as ProjectEQ now has it. |
| F63 | `global/spells/11575.pl`, `11658.pl`, `3089.pl` | `SignalClient($client, N)`: `Client::SignalClient` takes one argument, so the Halloween spell scripts died before the quest step advanced. | `SignalClient(N)` (ProjectEQ fixed 11575 the same way). |
| F64 | 9 Halloween ratter NPCs in `global/` | `qglobals{...}` without `$` calls a sub that does not exist, so each NPC died before relocating. | `$qglobals{...}`. |
| F65 | `sharvahl/Registrar_Bindarah.pl`, `rathemtn/Master_Scribe_Uklo.pl` | `=>` typed for a comparison: anyone could ask Bindarah for the Acrylia Slate; Uklo's faction check did nothing. | Bindarah `>= 6`; Uklo `<= 9`, which keeps the author's stated choice not to block anyone. |
| F66 | `lakeofillomen/Astral_Projection.pl`, `mistmoore/Black_Dire.pl`, `neriakb/Morgalanth_Tal-Raeloen.pl`, `feerrott/#druid_epic_trap.pl`, `poknowledge/Yeril_Imsin.pl` | String checks written with `==`, which treats any word as 0, so they always passed. | `eq` or a regex. **Revised after review (Astra):** class gates use `$client->HasClassID()` so every class a multiclass character owns counts (Monk 7, Shaman 10, Wizard/Magician/Enchanter 12-14), and Astral Projection checks level and class before taking the item. Gameplay change: the class/race gates apply again. |
| F67 | `gunthak/a_deadly_skeletal_sailor.lua`, `a_savage_skeletal_sailor.lua`, `a_vicious_skeleton.lua` | Cast the killer to Client unchecked, and tested `GetGlobal(...)`, which returns the true string "Undefined" when unset, so spirits spawned for anyone. | Pet kills credit the owner, non-players are skipped, and the flag must be `"1"`. Gameplay change: spirits only appear for players on the Millius quests. **Revised after review (Astra):** the group scan reads all six slots. |
| F68 | `crystallos/446205.lua` | `SetTargetable(1)`: the binding accepts only a boolean, so the call failed. | `SetTargetable(true)`. |
| F69 | `lua_modules/npc_ext.lua` | `RandomRoam` compared `IsEngaged()` (a boolean) with 1 and called `math.random(high, low)`. | `not self:IsEngaged()` and low-to-high bounds, as in ProjectEQ. |
| F70 | `tox/Emil_Parsini.pl`, `poknowledge/Dieffer_Wolfhugger.pl`, `kithicor/A_Silly_Puppet.pl`, `kithicor/Cathil.pl`, `poknowledge/Illis_Taberish.pl`, `lavastorm/27097.lua`, `27098.lua`, `v1/Chieftain_Relae_Aderi.lua`, `v1/Commander_Zaerr_Ty-Dar.lua` | Hand-ins tested `$itemcount` or cleared `e.trade` slots but never took the items through the hand-in check, so the server (`Items:AlwaysReturnHandins`) handed them back after the reward and the reward could be repeated. | `plugin::check_handin` / `item_lib.check_turn_in` take exactly what was accepted. **Revised after review (Astra):** Illis no longer prechecks `$itemcount{3001011} >= 4`; `%itemcount` counts trade slots, and with `Custom:UseNMSItemMutations` the shard stacks to 100, so four shards in one stack read as 1. The task gate stays first and the native check counts charges. **Second pass (round 12, with F124):** Illis's kill step (620015, step 0) had activity type 0 with the 32 skinwalker ids in `item_id_list` and pipe-separated zones, so no kill counted (fork SQL makes it a Kill step), and Illis took shards before the kills were done (now only once step 1 is open). Out With the Old (620017): the waves used `quest::signal`, whose second argument is a delay, so the controller only ever got signal 0; the controller credited whoever stood nearby, never reset after a win and left the Commander up on a timeout, and Cathil finished the last step on a hail. Now `quest::signalwith`; the puppet records the participants (the giver and group members on the task) when the defense starts and only they are credited; the controller resets after a win and clears the Commander on a timeout; a hail no longer finishes the step and Cathil takes the Void Artifact only while it is open. Under Your Skin (620016): Elder Longshadow checked step 1 while step 2 was the open one; the look-alikes no longer spawn a second Elder beside the database's own (1500200079). |
| F71 | `valdeholm/Wraithguard_Heimgul.pl` | Marks came back (repeatable +50 faction); "paid" stored under `$userid` with expiry `'0'` ("expire now"). | Takes three marks; flag keyed by `$charid`, no expiry. |
| F72 | `steppes/#Portal_of_War.pl` | Fragments came back, so one set restarted the raid at will and added mobs while it ran. | Takes one of each fragment; refuses (and returns them) while the portal is active. |
| F73 | `kattacastrum/Archarcanist_Kirstmycl.pl` | Keys came back, and one key handed in nine times completed the nine-key step. **Revised after review (Astra):** the first fix kept its counts in quest globals, which the server never exports to this NPC, so every trade started from zero; it also took keys the task had not credited and advanced the portals before the task's last step. | Only keys the task credited in this trade (`GetTaskDeliveredCount()`) are taken; the rest come back. The progress line comes from the task. The final activity is completed only when it is active, and the server-wide stage (`kattacastrum_portal_stage` data bucket, falling back to the old `portal_task` global) moves only when that task's last step is done, checked on hail too. The wand is given only to a character without one. **Second pass (round 12):** in the release task every key step has `req_activity_id` 0 and the return step needs only the last key, so delivering that key alone opened the return step, and the script then moved the server-wide stage. The stage now moves only when every key of the set has been delivered, both kill goals are met and the return step is open; keys are accepted in any order, and the dialogue says how many keys and kills remain. A world whose stage already moved early is not reset. The keys themselves have no source in the release database (see "Waiting on a decision"). |
| F74 | `poknowledge/Edmund_Strangeways.pl` | Items came back; lockout, grave count and Hunt progress were global buckets shared by every player. | Takes the flesh and shovel; the three counters are character buckets. |
| F75 | `corathus/#Velog.pl`, `corathus/a_reprogrammed_armored_clockwork.pl`, `acrylia/encounters/khati_sha.lua`, `northkarana/#a_plains_dragon.lua`, `swampofnohope/#a_swamp_dragon.lua` | Timer names misspelled between set, stop and handler (runaway damage, endless spark spawns, minions never reset, mid-fight depop check). | Names corrected. |
| F76 | `lua_modules/achievement_quest_blightfire_welcome.lua`, `_spirits.lua`, `_champion.lua`, `achievement_quest_mesa_wand.lua` | Spell handlers cast `e.target` to NPC unchecked; on a player the mining handler reads NPC-only spawn data, which can crash the zone. | Cast only when `e.target:IsNPC()`, else an empty `NPC()`. |
| F77 | `corathus/player.pl` | Izzik Springwidget's three dailies checked flags nothing set. | Set for 20 hours on completion, like the zone's other dailies. |
| F78 | `hateplaneb/player.lua` | qglobal duration `"1H"` reads as zero, so the zone-in scene replayed every time. | `"H1"`. |
| F79 | `bazaar/Keeper_of_Knowledge.pl`, `soltemple/Syllina.pl`, `neriaka/Smaka.pl`, `neriakb/Zanotix_Ixtaz.pl`, `neriakc/Mizr_N-Mar.pl`, `sharvahl/Weapons_Master_Rahoul.pl`, `sro/` and `southro/#Bratoq_Jiplup.pl`, `thurgadina/Petcas_Coldbeard.pl`, `thurgadina/Ungdin.pl`, `timorous/The_Great_Oowomp.pl`, `warslikswood/Lurking_Hopeful.pl`, `kaladimb/Nultal_Malfoot.pl`, `kaladimb/Mater.pl`, `gfaydark/Tylfon.pl`, `misty/` and `mistythicket/#a_tired_farmer.pl`, `overthere/Kurron_Ni.pl`, `shadowhaven/Bestive_Farworth.pl` | Coin was compared outside the hand-in check. The server returns coin a script does not take, so coin-only rewards were free (the coin came back), and items-plus-coin checks always failed (an item check fails while coin is left in the trade). | The coin is named in the hand-in check, exact amount. Mater, Smaka, Syllina, Lurking Hopeful, both farmers and Bestive use ProjectEQ's own fixed lines; their manual `givecash` refunds were removed. |
| F80 | `oceanoftears/` and `oot/Assistant_Jeyular.pl` | `check_handin(\%itemcount, 14759 => 1 && $phylactory == 1)`: a mismatched stage made the required count 0, so any item ran every step (all rewards, final stage). | Stage tested before the hand-in. |
| F81 | `poknowledge/Dieffer_Wolfhugger.pl`, `unrest/Candy_Man.pl`, `poknowledge/#Roosevelt.pl` | Summoned 24688 for Peace Be With You (124688) and 11901 for the Wand of Metacrystalline Teleportation (111901). | Six-digit ids, as in each file's item list and ProjectEQ. |
| F82 | `corathus/player.pl` | Captain and Izzik completions called `$danika->Say`, undefined there; the script died before adding Starshatter points. | `$captain->Say` / `$izzik->Say`. |
| F83 | `qeynos/Tralyn_Marsinger.lua` | `{item1 = (18150 or 18151)}` is just 18150 in Lua, so letters 18151 and 18154 were refused. | One check per letter (ProjectEQ's fix). |
| F84 | `feerrott/#Emissary_Shinsere.pl` | `$mob->CastToNPC()` on an unset variable; the script died and Thugat never got hate. | Casts `$mob1` if the spawn worked and adds the player to its hate list. |
| F85 | `sseru/#Lord_Inquisitor_Seru.pl` | Timer handler used unset `$mob` (died every time); its if/else would also have swapped him out mid-fight. | One check on `$npc` for timers 1 and 2: engaged, check again in 10 minutes; not engaged, swap in 159691 and depop. |
| F86 | `pojustice/201438.lua` | Flame tribunal's fail timer signalled 201434 (ProjectEQ's Flame id; the Lashing tribunal here), so a timed-out trial never cleaned up or reopened. | Signals itself (201438). |
| F87 | `potimeb/phase_two_controller.lua` | Three spawns commented Watercrafted Hunter (223148) used 223141 (assassin). | 223148, as in ProjectEQ. |
| F88 | `wakening/Phenocryst.pl` | `$veliumfcous` typo; the "find what" line never showed. | `$veliumfocus`. |
| F89 | `growthplane/Ail_the_Elder.lua` | Assist list had `1270451`. | `127051`. |
| F90 | `twilight/Bolli_Hillfoot.pl` | `"$nameyou"` read an undefined variable. | `"$name you"`. |
| F91 | `lua_modules/nms_fabled_toolkit.lua`, `soldungb/The_Fabled_Lord_Nagafen.lua` | `SetEntityVariable(name, number)` fails (entity variables take strings), so group HP scaling and the saved hit range never happened, the first pull skipped the fight clock, and the soft enrage errored every minute after 15. The member count also called `GetExpedition()` on a plain Mob. | `tostring(...)`, `eq.get_expedition()`, unset counters read as 0; the toolkit skips a ramp it has no base for. |
| F92 | `brellsrest/490100.lua`, `480260`, `481200`, `482400`, `485210`, `486200`, `487100`, `lua_modules/uf_progression.lua` | Brell Serilis checked the emblem twice; the first check took it, so the Trial of Creation could never be requested. Refused raid requests (level, gate, expedition held, cycling) kept the key. | One emblem check picks the trial; `request_raid(..., refund_item)` hands the key back on every refusal. |
| F93 | `greatdivide/#Garadain_Glacierbane.lua`, `Corbin_Blackwell.lua`, `Kargin_the_Archer.lua`, `Churn_the_Axeman.lua`, `Dobbin_Crossaxe.lua` | `check_turn_in(e.self, e.trade, ...)`, an old argument order, errored, so Narandi's head never gave the Earring of the Frozen Skull. | `check_turn_in(e.trade, ...)`. |
| F94 | `abysmal/#De-van_Szostek.lua` | `not GetBucket("tome_awarded")` is always false (`""` is true in Lua); the tome was never given. | `== ""`. |
| F95 | `delveb/encounters/a_goblins_escort.lua` | `GetEntityVariable("active")` read as a boolean; an unset variable is `""`, so the escort never started and every foreman refused. | Compared with `""`. |
| F96 | `northkarana/Watchman_Dexlin.lua` | `not GetBucket(...)` always false, so no tin box; `SetBucket(name, 1, 100000)` would fail (string parameters). | `== ""`; string arguments. |
| F97 | `mechanotus/436730.lua` | `not GetEntityVariable("provoked")` always false; the Lumpling clue never provoked the gardener. | `== ""`. |
| F98 | `powar/Krepp_the_Augurer.lua`, `powar/Refiner_Dyrginal.lua` | `check_turn_in` reads only `item1`-`item4`, so "five" tin ore took four. **Revised after review (Astra):** Krepp's gem branch took three gems before checking `dyrg_symbol`, and the dialogue sent players to say 'challenge' before handing Dyrginal the Mark. | `eq.handin({[TIN] = 5})`. Krepp takes the gems only from a player Dyrginal sent who is not yet tagged; Dyrginal takes the Mark (which is tradeable) only from a player Krepp marked; the dialogue asks for the Mark first. |
| F99 | `acrylia/` (15 scripts removed), `acrylia/encounters/khati_sha.lua` | ProjectEQ's Khati Sha scripts and the fork's encounter both ran: two starts, minions depopped by `Defiled_Minion.lua`, and each Spell Jammer death restarted the encounter (six more jammers, fresh fail timer). **Revised after review (Astra):** the jammer check counted the new jammer itself, so duplicates stacked, and failure clean-up left the jammers (154147) and the second add type (154458). | Live duplicates removed (upstream's copies stay in `.disabled/acrylia_legacy/`); the encounter answers WDTrpMn signal 5 with its own failure clean-up. `#EvInvis.lua` stays but is no longer spawned. The jammer check skips itself; failure and the next setup clear jammers, both add types and sacrifices (setup also leftover guards), and the Ward of Life's success clears both add types. |
| F100 | `powar/` (Captain Dulkot, Edmuund, Fletcher Forlen, General Ugor Gronno, High Strategist Galben, Inquisitor Frellum, Strategist Gromluk), `qeynos2/Seta_Bakindo.pl` | Items checked before the stage/flag/standing test were kept when the test failed; Seta's three separate checks took heads before a missing one failed. | Conditions before the hand-in (21 places); one Seta check. Edmuund's last exchange is finished with F27. |
| F101 | `permafrost/` and `soldungb/player.pl`, `nadox/a_Luggald_High_Priest.lua`, `potimea/Xebuxoruk_Sundial.lua` | Target change died on a cleared target; `stop_timer(e.timer)` on death (nil); `not eq.get_data(...)` always false. | Target checked first; `stop_timer("ceremony")`; `== ""`. |
| F102 | `grimling/General_Staginar.pl`, `rathemtn/Bibsy_Gakdoo.pl`, `qeynos2/Moodoro_Finharn.lua` | Dialogue gated on `$signal` inside EVENT_SAY; Bibsy's story inside EVENT_ITEM; `e.wp` tested in a signal handler. | Gates removed; story moved to EVENT_SAY; `e.signal == 1`. |
| F103 | `kaladima/Bloodforge_Brigade.pl`, `a_Bloodforge_Captain.pl`, `qinimi/#Trigger_Qinimi_1.pl` | Despawn timer read the shared `$combat_state`; the group loop hit empty slots and died. | `$npc->IsEngaged()`; walk all six slots, skip empty. |
| F104 | `soldungb/player.pl` (Defending the Lair, version 44) | The dragon abilities read `$message`, which EVENT_SAY never sets (it exports `$text`), so no spoken ability ever fired. | `lc($text)`. |
| F105 | `thundercrest/encounters/throes_of_contagion.lua` | `SpellFinished(6776, mob:GetID())` errors (the Lua binding takes a mob), so the failure timer hit nobody and never ended the task. Same in ProjectEQ. | Passes `mob`. |
| F106 | `tacvi/encounters/tmcv.lua` | `SpellFinished(6495, e.self:GetID())` in `LP_Death` errored; Spiritual Wake was never cast. | Passes `e.self`, as ProjectEQ's current copy does. |
| F107 | `airplane/Eye_of_Veeshan.pl`, `a_greater_sphinx.pl` | `CastSpell(982, $target)` passed a Mob reference as the target id; an empty hate list died on `IsPet`. | `$target->GetID()`; returns when there is no target. |
| F108 | `global/St_Nicholas.pl` | `CastSpell(15911, $caster_id)`; `$caster_id` is only set in spell events. | `$npc->GetID()`. |
| F109 | `erudnext/Rarnan_Lapice.lua`, `erudnint/Akbaq_Salid.lua`, `everfrost/Megan_OReilly.lua`, `everfrost/Trankia.lua`, `felwithea/Seria_Woodwind.lua`, `felwithea/Terren_Starwatcher.lua`, `felwithea/Yeolarn_Bronzeleaf.lua`, `felwitheb/Yuin_Starchaser.lua`, `gfaydark/Regren.lua`, `greatdivide/Bekerak_Coldbones.lua`, `poinnovation/Nitram_Anizok.lua`, `poknowledge/Illusionist_Lobaen.lua`, `poknowledge/Jahzo_Hammertail.lua`, `qey2hh1/Vilnius_the_Small.lua`, `qeynos/Chesgard_Sydwen.lua`, `steamfont/` and `steamfontmts/#Findleznax_Grimblewimbus.lua`, `wallofslaughter/Korshawn.lua` | Perl-style `$name`, `$class` and `$race` inside Lua strings (20 lines) were said literally. | Concatenates `e.other:GetCleanName()`, `GetClassName()` or `GetRaceName()`. |
| F110 | `lakerathe/Princess_Lenya_Thex.pl`, `tox/38139.pl`, `wakening/Berzerker_Dolvad.pl`, `Berzerker_Voldak.pl`, `Corporal_Hlash.pl`, `Disciple_Atharm.pl` | `$timer == "name"` is numeric and true for any two names. Dolvad tested `onset` while his timer is `onset2`, which only worked through that. | `eq`; Dolvad tests `onset2`. |
| F111 | `kaladima/a_wedding_guest.lua` | The keg wedding's guests sent their checkpoint and objector signals from `event_spell_effect`, which the server only raises on the spell's own script (`global/spells/<id>`), never on an NPC's. The controller's buff poll covered checkpoints 1-4, but Keg Blast (Gale Force 8328) is an instant stun with no buff, so the objectors were never counted and the wedding could not be won. | `event_cast_on`, raised on the NPC's script for every spell that lands (area spells included), with `e.spell:ID()`. |
| F112 | `corathus/player.pl` | `elsif($task_id = 500153)` assigned instead of comparing, so every later task fell into the sandwich branch: the captain's tasks and Izzik's dailies never reached their own branches, which made F77 and F82 dead code. | `==`. |
| F113 | `katta/a_vah_shir_courier.pl` | File-scope `my $x = $npc->GetX()` (and `$y`, `$z`, `$h`) ran when the script loaded, before `$npc` was exported, so the load died: the courier never signalled Roshawna Rhorer to raise the reanimated Vah Shir (Rakshasa Skulls). `quest::forcedooropen()` also had no door id. | The declarations are gone; the waypoint test uses the exported position; door 16 (KATDOOR302 beside waypoint 8). ProjectEQ's commented-out dialogue is left. |
| F114 | `atiiki/418020.lua`, `418071.lua`, `zhisza/423936.lua`, `solteris/encounters/mistresses.lua` | `e.message:find("hail")` is case-sensitive, so the client's "Hail, <name>" never matched (also "ready", "repair", "help" typed with a capital, and the sisters' "prime N"). | `findi`; the prime match lowercases the message. |
| F115 | `lopingplains/player.lua` (new), `lua_modules/sof_loping_aa.lua` (new), `lopingplains/443155.lua`, `443164.lua` | Vrald and Dwinn paid 2 and 3 AA for 302000 and 302009 from `event_task_complete` in NPC scripts; the server raises that event only on player scripts, so nobody was paid. | The zone player script pays on completion (both tasks end in Loping Plains); a character bucket pays each once, and the givers pay on hail anyone who finished earlier. The same dead handlers in the Bloodmoon mission givers, `rage/374001.lua` and `dragonscale/442097.lua` changed nothing and were removed in F127. **Second pass (round 12):** task 302000 has 21 steps and the loader keeps 20, so the task completed when Wegar's Last Words were looted, one step early, and the hand-in to Vrald never existed. Fork SQL makes the loot step the hand-in. Vrald also handed back every task item he was given (the server credits a hand-in before the NPC's trade event, and the script returned everything); he now keeps what his task credited. A character who finished under the old data can still give him the last words, with no second reward. Payouts are unchanged: 2 AA once for 302000, 3 once for 302009, catch-up on hail. |
| F116 | `illsalinc/Guardian_of_the_Pit.lua` | `ipairs(cl.entries)`: `entries` is an iterator, not a table, so the call errored after the Captain spawned; he stood idle and the two legionnaires never spawned. | `for c in cl.entries do`. |
| F117 | `freeportwest/Taxonomist_Darwin_Grisk.lua` | ProjectEQ's copy compared `Class()` (which returns "Bard") with lower-case names, so every class got the caster reward; it never set the `grisk` flag Assistant T'os checks, handed the Warded Chest to anyone and could not reach its "returned safely" line. | The corrected `freportw/` script. |
| F118 | 33 hand-ins in 27 scripts (20 Lua, 13 Perl; list in the commit) | The hand-in check came first and a class, level, faction, flag, carried-item, spawn or currency test came after it, so a player who failed the later test lost the items (F100's pattern outside the Plane of War). | Every other condition runs before the hand-in check. Anson McBale also uses `HasClass(Class.ROGUE)`; the Purveyor of Glamour checks the Triune balance before taking the item. |
| F119 | `txevu/#Vrex_Stonemaster_Veset.lua` | `MT.SayEcho0` does not exist, so `MessageClose` got nil and the death line never appeared. | `MT.SayEcho`. |
| F120 | `global/items/CHRMGroupHPVal.lua`, `CHRMBrotherhood.lua` | Looped over group slots 1-6 with `if member` (a wrapper that is always true): slot 0 was skipped and an empty slot counted, so the HP charm gave every grouped owner the top 1.5 scale. Same in ProjectEQ. | Slots 0-5, `member.valid`; Brotherhood skips the owner (five matching members give 1.0); since F125 a member shares a class when any of their classes match. |
| F121 | `solteris/encounters/` (`aprosis`, `astire`, `balreth`, `commodus`, `irissa`, `mistresses`, `two_gods`) | A lookup for a dead NPC returns an empty object, never nil, and its HP reads 0. Commodus counted all eight Aspects alive and reset on every pull, so he could never be killed; Balreth's first phase tick saw the missing golem types at 0%: with 6+ in the expedition he was healed and adds spawned every 3 seconds, otherwise he split at once and 4 golems spawned at the zone's 0,0,0. A sister killed out of order could win the Mistresses duel (both living sisters depopped, the event stuck); a dead Solusek made Mayong gain attack every 5 seconds. Commodus's magma and Irrissa's summoners looped `pairs()` over the NPC list object, which raises an error. | `.valid` on every lookup; live lists walk `GetNPCList().entries` (Balreth collects every golem, not one per type); Balreth honours `get_tier() = -1` (no controller) as its comment says. |
| F122 | 28 scripts renamed (list in the checker's `F122_RENAMES`); `crescent/#Draton-ra,_Master_of_the_Void.pl`, `#Osh-vir_the_Windspirit.pl` | The server looks a script up by the NPC's name with `` ` `` turned into `-`, and keeps `#`, spaces and spelling exactly, so these scripts matched no NPC and their NPCs ran no script: ten Icefall Serpent's Spine givers, Wyl'ard and Zon'tak in the Steppes, Y'ssuria in Crescent, Halas's Artisan's Prize (Lebounde ab Dolmen), Akheva's merchant Shei (whose death spawns the true Shei), Nadox's Spiritseeker (shaman epic 1.5), the Plane of Air dust trigger, Vex Thal's warder depop and others. Crescent's Draton'ra and Osh'vir heritage scripts (Breath AA ranks 1-15) lost to ProjectEQ's eight-line stubs. | Renamed to the NPC's name, or to its id where the name has spaces, is shared, or the script is for one of several ids; the heritage scripts replace the stubs. Nerdala's reward pointed at item 184270, which does not exist; Pasta For All is 18427. **December follow-up.** The trophy tasks for ranks 14 and 15 (600260-600271) opened nothing, because their first step required itself, and named internal zone ids; fork SQL fixes both. All six givers now use `drakkin_breath.pl` to check heritage, level, the exact prior rank and that the task credited this trophy, return it otherwise, and confirm the new rank after granting it. 'receive' recovers rank 14 or 15 for a character who completed the task but did not get the rank. Velosk (999403) now carries the Skull of Velosk (64103), which nothing dropped; Kellet's head (64104) drops from loot drop 110661. |
| F123 | `Release-NMS-Server/utils/sql/fork/2026_12_16_perl_npc_qglobals.sql` (new); comments in F05's and F73's scripts | The server exports `%qglobals` to a Perl NPC script only when `npc_types.qglobal` is 1. 48 Perl scripts read it for 33 NPCs that have the flag at 0, so every quest-global check in them read "not set": Wraithguard Thentil's reward could be claimed again and again, the Ikkinz altar adherents never saw their trial flags, and the mage and wizard epic givers, the LDoN recruiters, the Wayfarers, Coirnav and the Halloween skinwalkers misread theirs. | Fork SQL that switches the flag on (see "Database changes"); F05's and F73's legacy global fallbacks then work as written. |
| F124 | `kithicor/#Void_Defense_Controller.pl`, `global/spells/122100.pl`, `gfaydark/Skinwalker.pl`, `gfaydark/1500200076.pl`-`078.pl` (were `a_revealed_skinwalker1-3.pl`) | The Nights of the Dead scripts spawned the old 600200xx ids, which no longer exist (the live ones are 1500200xxx and one lower), so the Void Legion waves (620017), the Grave Dig spawns (620013) and the Skinwalker look-alikes (620016) never appeared. The three look-alikes share one NPC name, so their scripts never loaded. | The live ids; the look-alikes' scripts are named by id. **Correction (round 12):** the release shovel (3001008) casts spell 44026, whose script already used the live ids, so the `122100.pl` change only covers the older spell and fixed nothing for the current shovel. The Halloween fixes made after Astra's review are under F70. |
| F125 | 79 scripts (lists in the checker's `F125_LUA` and `F125_PERL`), `lua_modules/multiclass.lua` (new) | Characters here can have up to three classes, but `$class`, `Client:Class()` and `GetClass()` report only the primary one, so givers, epic loot hooks, traps and hand-ins turned away a character whose qualifying class was the second or third. Under the release rules `Client:Class()` spells class 5 "Shadowknight", so every Lua compare with "Shadow Knight" failed (the Dranik SK epic 2.0 chest, Karsor's runes, the SK OoW armor). Corathus's research classes were 12-15 (Beastlord in, Necromancer out). | Yes/no checks use `HasClassID`, before any item is taken. One-piece-per-class rewards (Tenish, Kimem Saydel, the OoW armor vendors, the demi-plane spirits) take the primary class when listed, otherwise the first of the character's other classes, through `multiclass.lua`; Tenish and Kimem now keep the components when no class fits. Research classes are 11-14. Left on the primary class on purpose: picks where every class already gets one variant (Jurrock, Bolodakan, Kirostall, the three Veeshan rewards, Tavid's cocoons, Sandak, Stillmoon's mask chest), checks of an NPC's own class, and display text. |
| F126 | `frostcrypt/#Grenrik_the_Addled.pl` | His hand-in counted the Jagged Ice Key but never took it, so it came back and one key restarted the maze fight again and again. | `plugin::check_handin` takes it. |
| F127 | `lopingplains/443156.lua`, `443157.lua`, `443167.lua`, `rage/374001.lua`, `dragonscale/442097.lua` | `event_task_complete` handlers in NPC scripts, which never run (see F115): a mission count into a bucket nothing reads, a trophy payment the hail already makes, a flavor line. | Removed, with a note in each file. |
| F128 | `uqua/Tqiv_Araxt_the_Enraged.lua`, `Tqiv_Qukret_the_Furious.lua` | `if is_name_spawned` tested an object that is never nil, so each placeholder swapped itself for its # named five seconds after spawning. The placeholders (292077, 292078) do not spawn in the release database, so this was latent. Same in ProjectEQ. | `.valid`. |
| F129 | `skyshrine/#Supreme_Laochsmith_Psorin.pl`, `runnyeye/a_slime_mold.pl`, `greatdivide/Fergul_Frostsky.lua` | Item 202610 for the Legendary Frostreaver token, NPC 11188 for the slime mold's sporeling and NPC 118333 for Fergul's quest version do not exist. | 2002610 (the Legendary crown, as the sibling rewards show), 11164 (as `a_pile_of_mold.lua` uses), 118207 (#Fergul_Frostsky). |
| F130 | `acrylia/encounters/burrower.lua` (guard only) | The EQMacEmu Burrower port is not loaded, which is just as well: its ids 154011-154017 are grimlings and skeletons in this database. | The checker fails if anything in `acrylia/` loads it; remap the ids first (see below), then retire this check. |
| F131 | `Release-NMS-Server/common/item_instance.cpp` (`ItemInstance::Initialize`) | An item with a charm file id has its stats multiplied by a scale that only a charm script sets, and the scale started at 0. 2,847 items in the release database have a charm id and no charm script; 379 of them can be obtained (216 cultural charms such as Simple Charm of Physical Adaptation, 68 jewelcraft gems, 17 chest emblems sold by merchants, Wanderer's Whistle, Diabolic Chime and others), and the server counted none of their stats and refused their click effects. Bots never run charm scripts, so no charm gave a bot anything. Same in ProjectEQ. | Scaling items start at full scale (10000); a charm script still sets its own scale on the next scaling pass. Gameplay change: those items, and every charm a bot wears, now give their listed stats. |
| F132 | `lua_modules/sod_raids.lua` (`scale_hard`) | Hard mode raised a boss's max HP by half on every pull, and a wipe and reset never put it back, so each attempt stacked another 50% (`discord` 478717-478719, `bertoxtemple`, `discordtower`, `korascian`, `oceangreenhills`, `oldkithicor`, `rathechamber` 478715 and 478716). | The boss's own max HP is kept in an entity variable the first time, and every pull scales from it. |
| F133 | `Release-NMS-Server/utils/sql/fork/2026_12_16_item_script_ids.sql` (new) | The server names an item's script `script_<scriptfileid>` when that id is not 0, so the item-id scripts written for seven items never loaded: Mark of Vergalid (the Mark route into the Ashengate wings; beating Vergalid still qualified), Ashen Incubator (the drake-capture task 920370), Guardian Expediator Mark I-IV (floor teleports; nothing hands them out in this database yet) and the Bloodwolf Spirit Pouch's hint. Mark of Vergalid shares `script_32767` with 12,020 items, so renaming the script cannot fix it. | Fork SQL that sets `scriptfileid` to 0 on the seven (see "Database changes"), so the server falls back to the item id. See "Item scripts cannot hold back a click spell" below. **Second pass (round 12):** the UPDATE cleared any nonzero script id on the seven items, including one set locally; it now changes an item only while it still has its release script id, and world applies the SQL and reports a kept mapping (F137). |
| F134 | `dreadlands/a_petrifier_cockatrice.lua` | Revered Impressions (variant C, task 5787) credited activity 31, which does not exist. The cockatrice tail-feather step is activity 3, so the task could not be finished. Same in ProjectEQ. | Activity 3. |
| F135 | `toxxulia/player.pl`, `toxxulia/The_Norrath_Spires.lua` (new) | In the new Toxxulia Forest the player script read `nexus_toxxulia`, `spire_toxxulia` and `message_toxxulia`, but the zone's A_Mystic_Voice sets `nexus_tox`, and the spire NPC that spawns there (The_Norrath_Spires, 414092) had no script (`Odus_Spires.pl` is for an NPC that does not spawn there), so the portal to Luclin never took anyone. Same in ProjectEQ. | The player script reads the `_tox` names, and the spires get the old zone's script without its flavor handler, which nothing here signals and which calls `eq.SelfCast` (no such function). |
| F136 | `necropolis/encounters/vesthon.lua`, `necropolis/#Hsagra-s_Shade.lua` | The bard 1.5 event cooldowns (`drac_cooldown`, `hsagra_cooldown`) were set with option 0, for that one NPC, and `player.lua`, which checks them before respawning the events, cannot see an NPC-only global, so the events could be restarted at once. | Option 3 (every NPC and player in the zone), still for 20 minutes. |
| F137 | `Release-NMS-Server/common/database/database_update.cpp`, `common/database/fork_data_fixes.inc` and `utils/sql/fork_verify.sql` (both generated), `utils/scripts/generate_fork_data_fixes.py` (new) | The fork SQL files were one-off scripts to run by hand, outside the migration sequence, so a normal install or update never applied them: a new database, a re-imported one or an existing profile kept the bugs they fix (Astra, round 12). | World applies every file in `utils/sql/fork/` after the core, custom and bot migrations on each database update check and logs each file's read-only check (see "Database changes"). It takes no version number, so no upstream migration can collide with it. Server change: rebuild world. |
| F138 | `utils/sql/fork/2026_12_21_pet_definitions.sql`, `tools/fork_fixtures/sql/test_pet_definitions.py` | The December 1 database has spells and NPC templates but empty `pets` and `pets_beastlord_data` tables. This breaks Cavorting Bones, Mircyl's Animation and Beastlord warders. | Restore missing definitions during normal database updates. Rebuild world. No changes to player saves or client assets. |
| F139 | `plugins/NMS_sod_utils.pl` (`SodLoremaster`) | "reclaim" at the Void loremasters scribed every class's Rank III lore of the unlocked tiers, up to 768 spells, whatever the character's classes, and put the 87 combat abilities in the spell book, where they cannot be used. It worked at all only since F06. The generated lists also miss 25 spells whose names end in "Rk.III" or "Rk III", 21 of them Bard songs. | Only spells one of the character's classes gets, at any level, as scrolls allow here. Combat abilities are trained, not scribed. "reclaim" first strikes the misplaced entries from the book, and the hail counts the character's own spells. The 25 are added by level (`%SOD_RK3_MISSED`; the generated file is untouched). |
| F140 | `zone/effects.cpp` (`Client::TrainDiscipline`) | A character whose base class is Wizard, Enchanter, Magician or Necromancer could learn no tome, even one for their second or third class. | The base-class refusal applies only with multiclassing off; the item and spell checks after it already look at every class. Server change: rebuild zone. |
| F141 | `utils/sql/fork/2026_12_22_underfoot_armor_recipes.sql` (new) | The release has the seven Underfoot class armor sets (levels 80 to 85) and sells the bonding agents, but no recipe makes a piece or one of the templates. | 889 recipes: 49 Vanadium and Immaculate templates, 784 pieces, 56 wrist swaps. See "Level 80 to 85 content" below. |
| F142 | `utils/sql/fork/2026_12_22_seeds_armor_recipes.sql` (new) | Zebuxoruk sells the cocoons, tineas, cells and vortexes of the Seeds class armor, but no recipe uses them. | 5,184 recipes: three tiers in group and raid versions, wrist and essence swaps, and the vortexes that undo a step. |
| F143 | `utils/sql/fork/2026_12_22_armor_part_drops.sql` (new) | 30 of the 40 Seeds essences and 27 of the 49 Underfoot clays dropped nowhere. | Essences on the 96 named monsters of the drop lists that spawn here without one; one clay material per Underfoot zone as global loot. |
| F144 | `utils/sql/fork/2026_12_22_underfoot_raid_chests.sql` (new) | The 19 Underfoot raid chests gave their currency and stand-ins: level 90 gear nobody can wear, or Seeds armor. | The 254 official items, raid clay, Cosgrove shards and balls, and rarely a Heart weapon. The stand-ins go only while they are the release's own. |
| F145 | `utils/sql/fork/2026_12_22_seeds_raid_chests.sql` (new) | The 20 Seeds raid chests gave a Chronobine and a vendor piece or two. No raid item, hard-mode item or raid essence dropped, so the raid armor could not be made. | The 202 raid items, the 65 hard-mode items and the raid essences, on top of what was there. |
| F146 | `utils/sql/fork/2026_12_22_crystallos_raid_chests.sql` (new), `crystallos/446212.lua`, `446213.lua`, `lua_modules/sof_crystallos_raid.lua` | Nine Crystallos chests used the loot tables of clockwork monsters in another zone, and Kerafyrm's pointed at a table that does not exist. Zeixshi`Kar spawned Vyskudra's chest, and Vyskudra the Brood Mother's. | Each chest gets its own table with the official items, and both dragons their own chest. |
| F147 | `utils/sql/fork/2026_12_22_missing_spell_vendors.sql` (new) | 63 Rank I spells and tomes had no source, 57 of them the Underfoot ones of levels 83 to 85. | The Plane of Knowledge class merchants sell them, in slots 250 and up. |
| F148 | `ashengate/406000.pl` (new) | Glowing Obsidian Runes drop all over The Serpent's Spine, but Kalim`Kar the Gold had no script, and 150 Rank III spells of levels 71 to 75 had no source. | One rune gives the next spell of the class the player names. He keeps no rune he cannot repay. |
| F149 | `brellsrest/480104.pl` (new) | All 57 Trade-In Gems (Rank II, levels 83 to 85) drop in Underfoot, but Holdegar Bairdun had no script. | Each gem becomes its scroll or tome, stacks included. |
| F150 | `utils/sql/fork/2026_12_22_recipe_containers.sql` (new) | Upstream's recipe import left 19,701 enabled recipes without a container row. The server finds recipes only through their container, so players could not search or make them, and 55 copies also made the server refuse 47 working recipes in carried kits. | Containers for the 8,163 complete, unambiguous ones of Underfoot's time or earlier; the 55 copies are switched off. |
| F151 | `utils/sql/fork/2026_12_22_crafting_ingredients.sql` (new) | 82 ingredients with no source stopped about 5,600 otherwise complete recipes. | 52 go to the cultural historians in the Plane of Knowledge; 23 worn research papers and 7 raw hides drop from monsters of the right level. |
| F152 | `zone/tradeskills.cpp` (`GetCombineItemID`) | At stations and in kits with fewer than ten slots the server reads only the last six digits of an ingredient's id, so that Enchanted and Legendary copies count as the base item. Upstream's imported items are numbered from 9,000,000 up, so 9011049 was read as item 11049 and the combine refused. 139 of the recipes in F150 use such items. | Only ids from 1,000,000 to 2,999,999 are read as tiers. Server change: rebuild zone. |
| F153 | `utils/sql/fork/2026_12_22_swarm_pet_definitions.sql` (new), `global/a_holy_ward.lua`, `a_nature_ward.lua`, `an_ancestor_ward.lua`, `an_arcane_ward.lua`, `an_elemental_horde.lua` (new) | F138 brought back the regular pets, but 17 of the 26 pet AAs still summoned nothing from some rank on, 13 of them after ranks that worked, so buying the next rank of Host of the Elements or Celestial Hammer lost the ability. So did 30 spells of levels 75 to 85 and the click effects of 30 items, among them Necromancer robes and Cleric and Paladin breastplates of F141 and F142. | The definitions come from upstream's own pet overhaul, a script it ran by hand and then deleted; its creatures are in the release. Upstream had made them all level 85 gargoyles, so wolves, bears, hammers and the rest get the look of their line, wards stand still and cast their aura again, and the Servant of Ro hurls bolts. No rank hits less hard than the one before. See "Pet data provenance and upgrade checks". |
| F154 | `common/database/fork_schema_fixes.h` (new), `common/database/database_update.cpp`, `common/database/database_update.h` | The December 1 release says version 9332, but three table changes behind that number are missing from it, and World never looks again at a version it has passed. `merchantlist_temp` does not exist, so every sale to a merchant logged an error and the merchant forgot the item when the zone shut down. `spell_buckets` still has the layout from before base migration 9282, so `Spells:EnableSpellBuckets` never held a spell back. `npc_types.walkspeed` is still a whole number (9287). World now checks for the three on every update check, before the fork data fixes, and makes up what is missing. An existing table and its rows stay. When a migration later makes one of these changes the checker says so; keep the entry as long as worlds made from an older release are around. |
| F155 | `utils/sql/fork/2026_12_22_unused_task_copies.sql` (new) | Among the imported tasks 920175 to 920222 are 23 solo copies of Seeds of Destruction quests that players get under other ids (303000 to 303002, 303030 to 303035, 303074 to 303076, 303106, 303107, 303109, 303203, 303204, 303209, 303211 to 303213, 303218 and 304115). No script offers a copy, and nothing opens the nine task sets that list 16 of them. Each has a faction reward of type 6, which the server does not know, so every zone rejected all their rewards and logged 67 errors at startup. The file sets `enabled = 0` on them, except one a character holds, because the server removes a switched-off task from the journal. **If upstream adds reward type 6 or offers a copy**, the checker and the fixture say so: replace the UPDATE by one that sets `enabled = 1` on the same 23 ids. The group missions of the same import have such rewards too, but the server skips those quietly. |
| F156 | `common/database/database_update.cpp` and `.h` (`DatabaseUpdate::CreateBotTables`), `common/database/fork_bot_tables.inc` (new, generated), `common/database/database_update_manifest_bots.cpp`, `world/world_boot.cpp`, `world/cli/bots_enable.cpp` | No database release has bot tables. With the rule `Bots:Enabled` on, the first bot migration failed on the missing `bot_data` and World stopped at every start until the rule was off again. `world bots:enable` downloaded the tables from EQEmu's master; without the internet it created nothing and still switched the rule on. Once the tables existed, World switched the rule on again at every start. The bot migrations 9037 to 9039 had their condition and match swapped and never ran, and the check of 9037 was invalid SQL. | With the rule on, every update check first looks for `bot_data`. If it is missing, World creates the bot tables from the copy of `utils/sql/bot_tables_bootstrap.sql` built into the server, and the bot migrations bring them up to date. Bot tables that are there stay as they are. `bots_version` 1 marks a setup in progress: after an interruption the next start drops the unfinished tables and begins again, but never while a bot is stored. A stored `false` now holds: bots are off and keep their data. Only bot tables without any stored rule, from before the rule existed, still switch it on. `bots:enable` runs the same update and saves the rule last. The three migrations are corrected to the text the Android app already patches in, byte for byte. |
| F157 | `zone/zone_save_state.cpp` (`ReplaceZoneState`, `Zone::SaveZoneState`) | Zones that stop together replace their saved state at the same moment. At the database's default isolation level the DELETE also locks the gaps around its rows, in a nearly empty table up to the end, so the INSERTs of two zones waited for each other and the database ended one of them (error 1213). That zone came back in an older state or in none. World removes old states at every start, so the table is small everywhere. With eight zones, 23 of 32 saves were lost in four stops. | The transaction runs at READ COMMITTED, which locks the zone's own rows and no gaps. A save that does not go through is repeated after a short random pause, up to ten times and for ten seconds at most. Delete and insert are still one unit. A database whose binary log refuses that level (`binlog_format=STATEMENT`, error 1665) saves at the default level, with the repeats. |
| F158 | `zone/bot.cpp` (`Bot::DeleteBot`, `Bot::DeletePet`), `zone/bot_database.cpp` (`DeleteItems`, `DeletePetItems`, `DeleteBot`), `zone/bot_persistence.h` (comment) | Upstream had emptied `Bot::DeletePet`, and its answer "no" stopped every bot deletion: `^botdelete confirm` always reported a database error and the bot stayed. Behind that waited code that had never run. `DeleteItems` and `DeletePetItems` deleted by the row's own number instead of by bot or pet, so they would have taken an item of another bot and left the right ones. | `DeletePet` removes the pet's stored rows, if there are any: bots' pets are still not saved (`SavePetStats`), and `Depop` takes the live one. The two functions go by bot and by pet. The deletion is one strict transaction, so a statement the database refuses leaves the bot as it was and is reported. The bot leaves its group and raid after the commit. With `Bots:BotSoftDeletes` off, its inspect message and spell settings go too. With it on, the default, the bot is renamed as before and keeps its things. A stored pet that can no longer be summoned is removed at the bot's next spawn, as `Bot::LoadPet` always meant to. |
| F159 | `utils/sql/fork/2026_12_26_bazaar_merc_liaison.sql` (new) | Every mercenary liaison stands in the Plane of Knowledge or in Crescent Reach. The progression opens those after the five Luclin bosses and after Deathknell, so the first mercenary came at about level 60, although mercenaries have stats from level 1. | Mercenary Captain Merrick stands in the Bazaar, which is open from the start: outside the south wall of the east bank, on the way in from the Nexus (`/loc` -816, 100). He has a list of his own with the Apprentice and Journeyman mercenaries of the human liaisons in the Plane of Knowledge, and he sells extra contract slots, as every liaison does. Master and Legendary ones would be too strong from level 1, so they stay with the liaisons in the Plane of Knowledge and Crescent Reach. Tier I is open to everyone, and the Seeds of Destruction themes open the higher tiers, as before. Mercenaries cost nothing below level 10. **To change him:** his place is his `spawn2` row; his list is number 1700000100 in `merc_merchant_template_entries`; his row in `merc_merchant_entries` can name another list instead, such as 1 with all four grades (one list only, the window stays empty above 100 mercenaries); `spawnentry.chance` 0 switches him off. Such changes stay, and so does a single mercenary taken off his list. A deleted spawn or an emptied list comes back. No game client took part, so his looks, his window and the hire itself are untested. |

### Level 80 to 85 content (F139 to F152)

The release has the items, monsters and merchants for levels 80 to 85, but little of it
connects. Tracing every drop, merchant, quest and recipe in the December 1 database, a
player could get 1,037 of the 8,031 wearable items that need level 80 to 85, and finish
18,697 recipes. With these files it is 4,426 items and 33,088 recipes.

**How it was checked.** World and Zone were built from this branch and run on a copy of
the December 1 database. World applied the files in a few seconds and found nothing to do
the second time. Zone's own code made all 14,236 new and rewired recipes, at a station or
in a kit, rolled every raid chest 400 times, fired the death event of the ten Crystallos
bosses, and let test characters deal with Kalim`Kar, Holdegar Bairdun, a Void loremaster
and the new tomes. That run is what found F152. No game client took part, so windows,
messages and the raid fights themselves are untested.

**Where the numbers come from.** Underfoot formulas: the in-game book Bonding of
Cosgrove Clay and Armor and the Allakhazam guide; template amounts and trivials follow
the same slots of the release's Palladium and Exotic templates. Seeds formulas: the
Allakhazam guide and item notes, and Rasper's Realm. Raid items: Rasper's Realm. Spell
merchants, and the rune and gem trades: the RoF2 project's notes on original sources.
How often things drop is this fork's choice.

**Rates to tune.** They are `probability` (and `multiplier`, the number of picks) in
`loottable_entries`, for these `lootdrop_id` values. A changed rate stays changed.

| `lootdrop_id` | What | Now |
|---------------|------|-----|
| 1710000011 to 1710000035 | one essence from a Seeds named monster | 33 percent |
| 1710000101 to 1710000104 | one clay from any Underfoot monster of level 82 and up | 2 percent |
| 1710000201, 1710000202 | a worn research paper from monsters, a raw hide from animals | 2 and 5 percent |
| 1710001000 to 1710001999 | Underfoot raid chests | 4 items, 4 clays, and extras |
| 1710003000 to 1710003901, 1710000041 to 1710000055 | Seeds raid chests, raid essences | 2 to 4 items, 2 essences, one more of each kind in hard mode |
| 1710002000 to 1710002999 | Crystallos chests | 2 items, 3 from Kerafyrm |

**IDs.** Upstream numbers its rows explicitly, and its next recipe rows would collide
with anything numbered automatically here, so these files use their own blocks from
1710000000 up: recipes to 1715103032, lootdrops to 1710003901, loot tables to 1710002009,
global loot to 1710000202, recipe rows from 1720000000 and added containers from
1790000000. Merchant slots start at 250: past upstream's lists for these merchants, with
room behind for what players sell. A row added by hand gets the next number above these
ids, and the files treat it as local. A later fork file needs a block below 1710000000.

**When upstream adds the same content.** A recipe of ours goes when an enabled upstream
recipe makes the same product from the same ingredients in a container. An essence or a
raid chest goes back to upstream when it gets its own there, a spell or ingredient a
merchant already sells is not added, and a recipe that has a container is not touched.
World logs how many rows that changed. One thing to watch: `merchantlist` allows an item
once per merchant, so a migration that adds one of ours to the same merchant without a
`NOT EXISTS` or `IGNORE` would stop. Upstream's recent ones have it. If it happens,
delete our row (slot 250 or higher) and run the update again.

**Good to know.** To switch a recipe off set `enabled = 0`; a deleted one returns. Crafted
pieces come out at the top item tier, as all crafted gear does here. The templates keep
their official trivials (488 to 515), so at skill 300 they succeed about half the time
with the mastery abilities and rarely without. The recipe window leaves out recipes more
than 50 above the crafter's skill until they have been made once, so the first of each
goes into the forge or sewing kit by hand. The window also looks for the plain item only:
an Enchanted or Legendary clay has to be combined by hand, in the kiln.

**Left for later.** The Secrets of Faydwer core and Prismatic armor (six vendor containers,
no recipes); the cultural armor of levels 75 to 85 (Elegant and Stalwart), which still
lacks the racial patterns, the ancestral armor they are made from and most treated
metals; 1,344 imported recipes that share an ingredient list with another one, mostly
jewelry and arrows; and the imported recipes of House of Thule and later.

### Pet data provenance and upgrade checks

The baseline comes from [Triptych’s September 14 snapshot](https://github.com/saltamontes5k/Triptych-Triumvirate/tree/aef9fe594354af8983a22b1c274ace40f9aca768/Release-NMS-Server/database)
at custom version 44. Applying the writes for these two tables from custom
90, 129, 135, 165, 166, 371 and 374 yields 577 definitions and 16 appearances.
Keep the resulting definitions separate from character pet records.

The older snapshot lacks the higher ranks. In the December snapshot, 126
level 71–100 player summons have a unique exact match between
`spells_new.teleport_zone` and NPC names at IDs 1520001402 through 1520001527.
They continue each Triptych line's lower rank settings. Control and naming
were cross-checked against [Ascendant’s pet definitions](https://github.com/Ascendant-EQ-Emu/Ascendant-Server/tree/53c3593eb35fec8dc53761db7c7e72428b9fa5e9/database).
The seven Attack of the Warders ranks use the identical bestial spirit
templates at 1520001748 through 1520001754 and the race flag from custom 371.
No live player data or external NPC stats are imported.

A local base at power 0 or -1 satisfies the unfocused lookup. Existing focus
tiers and racial appearances win. The verification counts only expected keys
with an NPC. A missing template remains visible as a warning. Run
`tools/test_release_repairs.py` against the uncompressed December snapshot
to exercise power selection and transaction rollback. On a new upstream
snapshot, check for new ranks and retire the seed when upstream provides
the definitions. The player spell check covers primary effects 33, 71 and
106 through level 100. It does not cover every temporary or NPC-only spell.

**F153, the temporary pets.** Every upstream release since September 25 has an
empty `pets` table; the September 13 snapshot is the last with rows. On
September 29 upstream wrote `utils/sql/20260929_pet_overhaul.sql`: 361 pets,
each with its own NPC (1520001402 to 1520001762), and higher minimum stats for
248 older ones. It ran that file by hand and deleted it in `e2f20c7e`. The NPCs
and the new minimums are in the December 1 release, value for value, so only the
`pets` rows were lost. F138 had already found 133 of them by name and keeps its own
row for three more; F153 adds the other 225 from the file (`git show
e2f20c7e^:Release-NMS-Server/utils/sql/20260929_pet_overhaul.sql`).

- *Looks.* Upstream filled the overhaul from one template: race 464, size 3. A
  creature gets a new look only while it still has that race and its name, so
  a later upstream correction wins. The looks are those of pets that work
  already, so the client has the model in every zone. Pests of the Piper keep
  the gargoyle, because no pet uses a rat, and so do most swarms of levels 86
  to 100, which nobody can cast yet.
- *Wards.* The auras are in scripts found by NPC name, as for the lower ranks. An
  aura heals or burns more the higher the ward's level: Nature's Boon goes from
  205 a tick at rank 8 to 365 at rank 12.
- *Servant of Ro.* Bolts 5 to 9 are no stronger here than bolt 4 (1,200 to 2,000 against
  2,000), so ranks 7 to 11 keep bolt 4. The seven new spell lists are
  1700000010 to 1700000016.
- *Checked* in Zone built from this branch: a level 85 character of each class
  bought all 243 ranks for sale and used each one, and 195 regular and 40
  temporary pet spells of levels 1 to 85 found their pet. The wards healed,
  cleansed and burned, and the servants, elementals, wolves and hammers fought. No
  game client took part, so the looks are unseen.
- *After a merge*, if upstream ships a filled `pets` table or its overhaul, compare
  the looks and wards before retiring this file.

`ANDROID_TRASC.md`'s sync line was also brought up to `bdf5c716` (documentation only).

## Waiting on a decision

Left for the owner after Astra's round-12 review. Nothing here was changed.

- **Katta Castrum portal keys (F73).** No loot table, merchant, recipe, task reward
  or script in the release database gives the keys the portal tasks ask for. The
  only #Chaotic_Manifestation NPCs (246xxx) belong to Takish-Hiz: Royal Observatory,
  and the wand (32895) has no script (its spell, 11746, does nothing). A source needs
  the intended spawns; the release script compares absolute coordinates, so even
  their signs are unknown.
- **The Clockwork Key, 36445 (F26).** Nothing in the release database gives it (no
  loot, merchant, recipe, task reward or script). Gimblefixx's visitor key (36444)
  still opens the visitor route.
- **Charms on bots (F131).** Bots never run charm scripts, so with F131 every scaling
  item a bot wears gives its full listed stats. Confirm this balance on the target
  build.
- **Attempted casts (F111).** `EVENT_CAST_ON` runs before the immunity and resist
  checks (`zone/spells.cpp`), so a resisted or invalid cast on the seven objectors
  still counts. Decide whether an attempted cast should count.
- **Taxonomist Grisk's route (F117).** The revised Grisk works with old Toxxulia
  (`tox/Assistant_T-os.lua`). New Toxxulia's `toxxulia/Assistant_T-os.pl` checks
  `tsoma` and has its summon commented out. Confirm which route players use.
- **Windows build (F21).** The Visual Studio 2022 requirement is stated, but no
  clean Windows build has been run since.
- **Click-spell veto (F133).** See "Item scripts cannot hold back a click spell"
  below; test the Mark of Vergalid and the Ashen Incubator on a live client.

## Reviewed and left alone

- **Scimitar of the Mistwalker (56111)**, sold by Old Man McKenzie in the Plane of
  Knowledge. Its proc calls the pet `CLMMistwalker`, which nobody defined. The spell
  summons a permanent pet and no class owns it, so the one-pet-per-class rule does
  not apply: with a definition, every proc would add another wolf up to the server's
  pet limit (15). It stays without one.
- **World's backup on a plain Linux host.** `DatabaseDumpService` splits `PATH` at
  semicolons, so it never finds `mysqldump` on Linux and refuses a pending update.
  Both launchers make their own backup and pass `--skip-backup`; do the same.

- **TRASC merc content migration at server version 9333.** Moving it to the custom
  range would collide with upstream's very next custom migration (they add custom
  versions weekly), which is worse. If upstream ever adds its own server 9333
  (their v529 notes list engine 9333-9338 as pending), renumber ours above theirs
  during that merge. Databases already at 9333 got that schema from custom v529.
- **DoDH scene modules** (`rof2_dodh_*`) query `kithicor_poison_custody`, which no
  migration creates, and call `Zone:RequestDodhDesertingEnd`, which is not in the
  C++. Check `SHOW TABLES LIKE 'kithicor%'` on the live database before relying on
  them; finishing them means porting the missing server pieces.
- **Encounter handlers registered but never written** (Kod'Taz summoner adds, PoEarth
  A rubble, Carprin's adds, Misty corpse, and others). Lua silently skips them; they
  need the intended mechanics, not a typo fix. `takc.lua`'s `Qos_Signal` line is a
  harmless duplicate of the correct `QOS_Signal` registration below it.
- **`global/global_player.pl` `Custom:EnableFabledMobs`.** The rule no longer exists,
  so the line always sets spawn condition 99 to 1. The `#fabled` season system does
  not use condition 99, so this changes nothing; it was left alone to avoid conflicts
  in a file upstream edits often.
- **Jaggedpine gnoll war** (`jaggedpine/encounters/jpfwar.lua`). Nothing starts its
  first `gnollspawn` timer on NPC 181192, so the war never begins on its own. Starting
  it needs a decision (when, and how often gnolls arrive), so it was not guessed.
- **`katta/a_vah_shir_courier.pl`** is unfinished upstream: most of its dialogue is
  commented out. F113 made the live part work (the script loads, the waypoint door
  opens and its death signals Roshawna); the commented-out scene is left as is.
- **Vacurasa of the Dark** (`poknowledge`) offers [enter the chapel] with no handler;
  the wedding-chapel feature does not exist here (NMS marriages are player-run).
- **`client_process.cpp` `if (false && RuleB(Custom, ServerAuthStats) ...)`** is this
  fork's LAN choice. A rule would survive merges better, but adding one touches
  `ruletypes.h`, which upstream edits weekly.
- **Deity blessings read the `bless-deity` bucket on every melee hit** (plugin
  `deity_blessings.pl`). A zone-in check would be cheaper; left for a design pass.
- **Acrylia burrower cycle** (`acrylia/encounters/burrower.lua`) is never loaded:
  `acrylia/script_init.lua` loads the seven other encounters but not this one. It is
  an EQMacEmu port, and its stage ids 154011-154017 are grimlings and skeletons in
  this database (F130 keeps it unloaded). Only four of its seven stages exist here:
  #a_summoned_larva 154143, #a_summoned_pupa 154086, #a_summoned_burrower 154100 and
  #an_evolved_burrower 154142, and only the hatchling (154097) and the evolved
  burrower spawn on their own. Its `World:AdjustRespawnTimes` branch also reads a
  rule that no longer exists. Wiring it up means redesigning the stages.
- **Efreeti Death Visage (Atiiki).** Noble Sivrn's sphinx arc and the visage step
  use tasks 620070-620075, none of which exists in the release database or any
  migration (only achievement 500990100 names the puzzles), so the arc cannot start.
  Upstream scaffolding; it works as written once those tasks exist.
- **Balreth's split tree** (F121). Only Balreth runs the phase timer, so once he
  splits into two gargantuan golems nothing splits them further, and the event ends
  when the golems die. The full 1-2-4-8 tree needs a driver that outlives him.
- **OoW armor vendors** (Vorkiev, Nerask, Barowsar, Lenarsk, Trelak, Korshawn, Tibor,
  Shorvock) take a hand-in from a character with none of their classes and give
  nothing back. Since F125 any of the character's classes counts. They do not check
  the class before the hand-in, and are left that way at the owner's request.
- **Missing ids with nothing to point at**: Korf Brokenhammer's quest version
  (`greatdivide/Korf_Brokenhammer.lua`, 118356, and `#Korf_Brokenhammer.lua` has no
  NPC row), the Erudin sentinels' water elementals (24308, 23081), Wolten Grafe's
  reward 6537, the Nexus shade's Spire Stone of Maiden's Eye 145329 (nothing reads it
  either) and ProjectEQ tasks 216 and 218. The other missing ids found are in `.pl`
  files a `.lua` twin shadows.
- **ProjectEQ tasks this database does not have**: Barrenzin (207, in the Bazaar and
  the Plane of Knowledge), Vivian the True (200, 201, 202, 209), Guard Orcflayer (166),
  Kamidra Voragone (210), Guard Gregor and Brettaru Tyco (143), Delila (150) and
  Artisan Bill Whistletop (178, 180, 181) offer tasks that never appear. Brettaru
  Tyco and Nella Taraiss also check activity 2 of tasks 139 and 140, which here are
  the Chaos Rune tasks (activity 0 only), so their lines never show. Like tasks 216
  and 218, these need task data, not script changes. Left as is at the owner's
  request.
- **Grids that do not exist** (cosmetic: the NPC stands where it spawned): Great
  Divide's Fergul, Gralk, Korf and Relik (grids 137-142), Corathus's #TM_Spawner and
  #Taskmaster_XVII (17), Duggin Scumber in the Commonlands (2), the Plane of Justice
  torture wraith (51), Sleeper's Tomb 128054 (28, 29), South Ro's Terrorantula adds
  (15) and Lavastorm's Scorchfist (101, version 1). Jaggedpine's #Farkus_Grime scene
  is miswired as well: grids 256-258 do not exist, it spawns 181001 (a black pinewolf
  here) and `docile_bear.lua` matches no NPC name. Paying Oracle Jaarl Respect still
  works, because a_docile_bear (181102) spawns on its own carrying the Diseased Bear
  Liver. Left as is at the owner's request.
- **Small dead bits from the round-11 sweep**, left as is at the owner's request: the
  Spires flavor casts (`gfaydark/Faydwer_Spires.pl`, `greatdivide/Velious_Spires.pl`,
  `tox/Odus_Spires.pl`) pass the NPC's own id as the spell, so they do nothing
  (correcting them would make the NPC cast Journey: Luclin); `poknowledge/#Geboron.pl`
  reads `SoulWhisper` while the quest sets `Soulwhisper`, so a necromancer who has done
  it still gets the introduction; Quarm's `lockout` timer (`potimeb/zone_status.lua`)
  and the Marshall's `adds` timer (`bloodfields/encounters/ranger_1_5.lua`) have no
  handlers; the GM commands `tb_mins` and `tb_debug` (`potimeb/player.lua`) send
  signals the zone_status no longer handles; Jeplak (`postorms/#Jeplak_Lord_of_Srerendi.lua`)
  spawns adds 210473 and 210474, which do not exist; and the Plane of Tactics
  encounters read the old `pop_poi_behometh_flag` quest global (for a message only).
- **Three Perl item scripts that stop on their first line**: `global/items/87222.pl`
  (Arid Indicolite Shard), `84204.pl` (Jar of the Windspirit) and `84231.pl` (Bag of
  Seeds) start with `my $client = shift;`, which is always empty because event subs
  get no arguments, so they return at once (87222.pl never loads either). Newer code
  replaced all three: `vergalid_inner_access.lua` does the shard infusion from
  `vergalid/player.lua`, the Serenity chain (600246) is retired, and Farmer Joen's task
  3039603 with `crescent/player.lua` replaced Reclaim the Farm. Left as is at the
  owner's request.
- **Item scripts cannot hold back a click spell.** An item script's
  `event_item_click_cast` can return 1 to stop the click spell, but `global_player.pl`
  defines `EVENT_ITEM_CLICK_CAST_CLIENT`, and its result replaces the item script's
  (`zone/client_packet.cpp`, four places; stock code). After F133 this is cosmetic: a
  consumed Mark of Vergalid is gone before the cast, but a refused Mark casts its
  no-effect spell, and the Ashen Incubator's spell still starts on the drake the
  capture just removed. Keeping a veto from either script is a small server change
  that waits for a decision.
- **Retired Crescent scripts** ``Merchant_Wyn`las.pl`` and ``Councilmember_Vakk`dra.pl``
  never loaded and stay that way: the reconstructed council chain (394186.lua,
  merchant list 394135, tasks 3003677 and 3004203) replaced them.
- **Plane of Nightmare hedge maze.** `ponightmare/Hedge_Trigger.pl` is empty, and
  `Thelin_Poxbourne.pl` lost ProjectEQ's path and `EVENT_SIGNAL` logic, so no script
  spawns Thelin (204016) or the construct (204064) that drops the final shard. Unless
  the database spawns them, `pop.flags.construct`, and with it the Terris Thule
  flag, cannot be earned. Restoring it means porting ProjectEQ's hedge scripts to the
  bucket flags.
- **Lord Mithaniel Marr's Froglok unlock** (`hohonorb/Lord_Mithaniel_Marr.lua`)
  passes a string to `eq.world_wide_signal_client`, which takes a number, so the
  script stops before `eq.set_data("froglok-unlock", 1)`. Left as is at the owner's
  request.
- **PoK "signal Qadar" lines** (`Tratlan_Jowyr` and six other ProjectEQ scripts)
  signal 202273, which is now #Geboron and has no signal handler. Tratlan's
  `EVENT_ENTER` also has no proximity. Harmless flavor.
- **Plane of Air Pherlondien/Stormrider scripts.** This repo's own `poair/215446.pl`,
  `215448.pl`, `215002.pl`, `215013.pl` and `215014.pl` run beside ProjectEQ's
  `#Air_Trigger.pl` flow. `215448.pl` is looked up before `#Pherlondien_Clawpike.lua`
  (ID scripts come first), so his blur mechanics and the death signal to
  `#Air_Trigger` never run, and `my $airtrigger = (215013,215014,215002)` keeps only
  215002, so the Stormrider priest can spawn before all three triggers die. Which
  version to keep is a design call.
- **Throne of Heroes and Gate redirects** (`global/spells/9177.pl`, `36.pl`) send RoF2
  clients to guild lobby instance 5 (and Gate to Nektulos instance 1). ProjectEQ
  removed both as bugs in 2023/2024. Fine only if those instances exist here.
- **Tower of Frozen Shadow "Sixth Floor" branch** repeats the fifth floor's door ids
  and can never run. It is harmless: the Large Metal Key it checks is already handled
  by the door 157 branch.
- **`bazaar/` and `fearplane/A_Fading_Ally.pl`** (Froglok unlock) have the same
  hand-in problem as F70: one Fading Green Memory can be handed in again and again
  toward the unlock. Left as is with the rest of the Froglok feature, at the owner's
  request.
- **Archarcanist Kirstmycl's portal stage is server-wide** (`kattacastrum/` and
  `katta/Archarcanist_Kirstmycl.pl`). Since F73's revision the stage lives in the
  `kattacastrum_portal_stage` data bucket (it falls back to the old option-7
  `portal_task` global), so the first player to finish a stage still moves everyone
  forward and later players are told "You already walk that path". A per-character
  stage would be a character bucket. Left as is at the owner's request. The wand is
  now handed to each character who does not carry one.
- **Pickpocket item selection** (`zone/npc.cpp` `NPC::PickPocket`, mirrored by the
  bot command, F20). `steal_skill >= steal_chance` only opens the item path against
  targets of level 19 or higher (for a skill of 19 or more), and an item steal has no
  roll of its own while a coin steal rolls `steal_chance`. That is stock EQEmu.
  Choosing loot separately from a success roll is a balance change for players and
  bots alike, so it waits for a decision; the checker flags it if the two copies
  drift apart.
- **580 NPCs with both a `.lua` and a `.pl`.** The `.lua` always wins. Only the pairs
  above had logic in the losing `.pl` that mattered.

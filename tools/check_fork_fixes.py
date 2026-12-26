#!/usr/bin/env python3
"""Check that this fork's own bug fixes survived an upstream merge.

Run from anywhere after merging saltamontes5k/Triptych-Triumvirate:

    python3 tools/check_fork_fixes.py                # status of every fix
    python3 tools/check_fork_fixes.py --since HEAD~1 # also list fixed files the merge touched
    python3 tools/check_fork_fixes.py --syntax       # also parse fixed Lua/Perl if luac/perl exist
    python3 tools/check_fork_fixes.py --since HEAD~1 --syntax
                                                     # ...and every Lua/Perl file changed since HEAD~1
    python3 tools/check_fork_fixes.py --fixtures     # also run tools/fork_fixtures (behavior tests)

The checks only look at source patterns. --fixtures runs small behavior tests
for the fixes that changed game logic; a fixture whose toolchain is missing is
reported as SKIPPED, never as passed.

Each fix in FORK_FIXES.md has an entry below. Status meanings:

  OK          the fix is in place
  REGRESSED   the bug pattern is back (or a deleted file returned): reapply the fix
  CHANGED     the bug is gone but our edit is not there: upstream probably fixed it
              its own way, so keep theirs and drop our entry (avoid a duplicate fix)
  REVIEW      something around the fix changed upstream; read the note
  FILE GONE   upstream removed the file; check whether the fix is still needed
  SKIPPED     (syntax and fixtures only) the tool or a dependency was missing,
              so nothing was checked

Exit status is 1 if anything REGRESSED, a parsed file failed or a fixture
failed, else 0. Standard library only.
"""

import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = "Release-NMS-Quests/"
P = "Release-NMS-Plugins/"
S = "Release-NMS-Server/"


def absent(paths, pattern):
    """The bug pattern must not appear in any matching file."""
    return ("absent", paths, pattern)


def absent_raw(paths, pattern):
    """Like absent, but matches comments too (for bugs identified by a comment)."""
    return ("absent_raw", paths, pattern)


def present(paths, pattern):
    """Our fix must appear in every matching file (else CHANGED)."""
    return ("present", paths, pattern)


def required(paths, pattern):
    """Like present, for fixes that add code: missing means the bug is back (REGRESSED)."""
    return ("required", paths, pattern)


def missing(path):
    """A file we deleted or renamed must stay gone."""
    return ("missing", path, None)


def exists(path):
    """A file we added must still exist."""
    return ("exists", path, None)


def count(path, pattern, n):
    """Pattern must occur exactly n times."""
    return ("count", path, (pattern, n))


def review_if_missing(path, note):
    """Print a note when upstream removes this file."""
    return ("review_if_missing", path, note)


def review_if_unused(module, users_glob, note):
    """Print a note when nothing requires this Lua module any more."""
    return ("review_if_unused", users_glob, (module, note))


def review_if_present(paths, pattern, note):
    """Print a note when a pattern we took out (or chose not to add) appears."""
    return ("review_if_present", paths, (pattern, note))


def same_match(paths, pattern, note):
    """The first match of pattern must read the same (ignoring spacing) in
    every file: for code that has to stay in step with a stock copy."""
    return ("same_match", paths, (pattern, note))


def in_sync(script, note):
    """A generated file must match its sources: runs `script --check` (exit 0
    when the output it would write is what is committed)."""
    return ("in_sync", script, note)


ALL_LUA = Q + "**/*.lua"
ALL_PERL = [Q + "**/*.pl", P + "*.pl"]

SOLTERIS = [Q + "solteris/encounters/" + f for f in (
    "aprosis.lua", "astire.lua", "balreth.lua", "commodus.lua", "irissa.lua", "mistresses.lua", "two_gods.lua")]

# F122: (old name, new name) under Release-NMS-Quests/
F122_RENAMES = [
    ("akheva/#Shei_Vinitras_.lua", "akheva/Shei_Vinitras.lua"),
    ("crescent/Y`ssuria_the_Elder.pl", "crescent/Y-ssuria_the_Elder.pl"),
    ("dreadspire/#Leavor_L`Eriat.lua", "dreadspire/#Leavor_L-Eriat.lua"),
    ("droga/#a_savage_drogan_spider.pl", "droga/a_savage_drogan_spider.pl"),
    ("everfrost/Granin_O'Gill.pl", "everfrost/Granin_O-Gill.pl"),
    ("frozenshadow/Voknya.lua", "frozenshadow/#Voknya.lua"),
    ("halas/Lebounde_ab_Dolmen.lua", "halas/1120002000.lua"),
    ("icefall/Gnashclaw_Stonefed.pl", "icefall/#Gnashclaw_Stonefed.pl"),
    ("icefall/Gorbak.pl", "icefall/#Gorbak.pl"),
    ("icefall/Goreman.pl", "icefall/#Goreman.pl"),
    ("icefall/Ironskull.pl", "icefall/#Ironskull.pl"),
    ("icefall/Kregnad.pl", "icefall/#Kregnad.pl"),
    ("icefall/Longbrow.pl", "icefall/#Longbrow.pl"),
    ("icefall/Malgen.pl", "icefall/#Malgen.pl"),
    ("icefall/Pack_Leader_Orgak.pl", "icefall/#Pack_Leader_Orgak.pl"),
    ("icefall/Thunderfist.pl", "icefall/#Thunderfist.pl"),
    ("icefall/Verkorn.pl", "icefall/#Verkorn.pl"),
    ("innothule/Forager_Grik.lua", "innothule/Forager_Grikk.lua"),
    ("jaggedpine/Nerdala_Darkcloud.lua", "jaggedpine/#Nerdala_Darkcloud.lua"),
    ("jaggedpine/Pergan_Darkcloud.lua", "jaggedpine/#Pergan_Darkcloud.lua"),
    ("nadox/Spiritseeker_Nadox.lua", "nadox/227074.lua"),
    ("neriakb/Guard_D`Unnar.pl", "neriakb/Guard_D-Unnar.pl"),
    ("poair/Lossenmachar.pl", "poair/#Lossenmachar.pl"),
    ("ponightmare/Untel`Dak.lua", "ponightmare/Untel-Dak.lua"),
    ("steppes/#Cartographer_Wyl`ard.pl", "steppes/#Cartographer_Wyl-ard.pl"),
    ("steppes/#Commander_Drenkith_Zon`tak.pl", "steppes/#Commander_Drenkith_Zon-tak.pl"),
    ("thurgadina/Initiate_Sirchthain.pl", "thurgadina/115176.pl"),
    ("vexthal/#Diablo_Xi_Va_Temariel.pl", "vexthal/#Diabo_Xi_Va_Temariel.pl"),
]

F125_LUA = [Q + f for f in (
    "bloodfields/Barowsar.lua", "bloodfields/Lenarsk.lua", "bloodfields/player.lua",
    "causeway/#rng_trap.lua", "causeway/#warr_trap.lua", "causeway/Nerask.lua", "causeway/Vorkiev.lua",
    "causeway/player.lua", "cazicthule/a_sickly_mosquito.lua", "chardokb/a_leprous_chokidai.lua",
    "corathus/#Bellfast.lua", "dranik/earthshaker_trap.lua", "dranik/player.lua",
    "draniksscar/#Karsor_the_Mad.lua", "draniksscar/#druid_trap.lua", "draniksscar/Korbuk_Brimblade.lua",
    "draniksscar/Shorvock.lua", "draniksscar/Tibor.lua", "draniksscar/player.lua", "dreadlands/player.lua",
    "droga/a_bloated_drogan_spider.lua", "droga/v1/a_bloated_drogan_spider.lua", "dulak/Ritald.lua",
    "freeporteast/Cain_Darkmoore.lua", "freeporteast/Guard_Alayle.lua", "freeporteast/Kargek_Redblade.lua",
    "freeporteast/Larn_Brugal.lua", "freeporteast/Toxdil.lua", "freeporteast/Wenden_Blackhammer.lua",
    "freeporteast/peasant_woman.lua", "freeportwest/#Elder_Spirit_of_Enlightenment.lua",
    "freeportwest/Arinna_Trueblade.lua", "freeportwest/Hyrill_Pon.lua", "freeportwest/Klom_Jysun.lua",
    "freeportwest/Shana_Liskia.lua", "freportw/Larn_Brugal.lua", "global/items/CHRMBrotherhood.lua",
    "global/items/CHRMCasterWeapon.lua", "global/items/CHRMLightMeleeWeap.lua",
    "global/items/CHRMPlateWeapon.lua", "global/items/CHRMPriestWeapon.lua", "harbingers/player.lua",
    "highpass/Anson_McBale.lua", "highpasshold/a_shady_Highpass_citizen.lua", "iceclad/player.lua",
    "lua_modules/rof2_dodh_demi_spirits.lua", "mischiefplane/player.lua", "riftseekers/player.lua",
    "rivervale/Shakey_Scarecrow.lua", "scarlet/player.lua", "sebilis/encounters/berserkerepic_1_5.lua",
    "sirens/a_twitching_swordfish.lua", "steamfontmts/Godbin_Strumharp.lua", "steamfontmts/player.lua",
    "torgiran/player.lua", "wallofslaughter/#druid_trap.lua", "wallofslaughter/#rng_trap.lua",
    "wallofslaughter/Korshawn.lua", "wallofslaughter/Trelak.lua", "wallofslaughter/default.lua",
    "wallofslaughter/player.lua", "westwastes/player.lua"
)]
F125_PERL = [Q + f for f in (
    "crescent/Blacktalon_Teel-qa.pl", "crescent/Bloodreaver_Riza-farr.pl", "crescent/Clawstriker_Yusi-ru.pl",
    "crescent/Commander_Menaulus.pl", "crescent/Firetongue_Ethantis.pl", "crescent/Kimem_Saydel.pl",
    "crescent/Lavacaller_Aenda.pl", "crescent/Leafchaser_Leilu.pl", "crescent/Moonreader_Ewera.pl",
    "crescent/Ragefury_Qenushi.pl", "crescent/Savageclaw_Uluanes.pl", "crescent/Scalesinger_Veshma.pl",
    "crescent/Silverwing_Elushar.pl", "crescent/Spiritwatcher_Ahnkaul.pl", "crescent/Tenish.pl",
    "draniksscar/Elder_Priest_of_Discord.pl"
)]
F125_VENDORS = [Q + f for f in (
    "causeway/Vorkiev.lua", "causeway/Nerask.lua", "bloodfields/Barowsar.lua", "bloodfields/Lenarsk.lua",
    "wallofslaughter/Trelak.lua", "wallofslaughter/Korshawn.lua", "draniksscar/Tibor.lua",
    "draniksscar/Shorvock.lua", "draniksscar/#Karsor_the_Mad.lua"
)]

SOD_CONTROLLERS = [Q + p for p in (
    "bertoxtemple/478730.lua", "discord/478734.lua", "discord/478735.lua",
    "discord/478736.lua", "discordtower/478737.lua", "korascian/478739.lua",
    "oceangreenhills/478738.lua", "oldkithicor/478731.lua", "rathechamber/478733.lua")]
MAGI = [Q + p for p in (
    "abysmal/Magus_Pellen.lua", "butcher/Magus_Tira.lua", "ecommons/Magus_Zeir.lua",
    "everfrost/Magus_Delin.lua", "natimbi/Magus_Releua.lua", "nro/Magus_Arindri.lua",
    "sro/Magus_Jerira.lua")]
BATS = ["build_server.bat", "rebuild_server.bat", "Release-NMS-Client/build_eqgame_dll.bat"]
TBS_GIVERS = [Q + p for p in (
    "barren/#Trophy_Hunter_Locke.pl",
    "barren/Brynden_Snow.pl",
    "barren/Merchant_Wain.pl",
    "buriedsea/#Logan_Grimm.pl",
    "buriedsea/#Sid_Hacke.pl",
    "buriedsea/Bilgewater_Bill.pl",
    "buriedsea/Captain_Pete.pl",
    "buriedsea/Darius_Blythe.pl",
    "buriedsea/Johnny_the_Black_Crow.pl",
    "buriedsea/Murderous_Mal.pl",
    "buriedsea/Pirate_Symthe.pl",
    "buriedsea/Rickan.pl",
    "buriedsea/Scurv-acious_Bella_Straw.pl",
)]
COMPANIONS = [Q + "global/CompanionOfNecessity%s.lua" % n for n in ("", "2", "3", "4")]

FIXES = [
    ("F01", "SoD raid controllers: stray comment lines broke the Lua", [
        absent(SOD_CONTROLLERS, r"(?m)^\s*(follow the expedition name's|run as separate lockouts)"),
        present(SOD_CONTROLLERS, r"-- follow the expedition name's"),
    ]),
    ("F02", "Vergalid access module: return must end its block", [
        absent_raw(Q + "lua_modules/rof2_tss_vergalid_access.lua", r"(?m)^\s*return true -- EQS low-pop adaptation of the fork"),
        present(Q + "lua_modules/rof2_tss_vergalid_access.lua", r"do return true end"),
    ]),
    ("F03", "Butcherblock translocators: shipped the missing translocators module", [
        exists(Q + "lua_modules/translocators.lua"),
        review_if_unused("translocators", Q + "**/*.lua",
                         "no script requires 'translocators' now; upstream fixed it another way, so delete our module"),
    ]),
    ("F04", "Katta portal keys: quest::taskcomplete -> quest::completetask", [
        absent(ALL_PERL, r"quest::taskcomplete\("),
        present(Q + "katta/Archarcanist_Kirstmycl.pl", r"quest::completetask\(60022[123]\)"),
    ]),
    ("F05", "Librarian Hemfar: the named script runs; Charm of Lore state in character buckets", [
        missing(Q + "crescent/394227.pl"),
        exists(Q + "crescent/#Librarian_Hemfar.pl"),
        required(Q + "crescent/#Librarian_Hemfar.pl", r'GetBucket\("charm_of_lore"\)'),
        required(Q + "crescent/#Librarian_Hemfar.pl", r'GetBucket\("charm_of_lore_artifacts"\)'),
        # second pass: no upgrade roll on the charm, any tier counts, task 3666 follows the ledger
        required(Q + "crescent/#Librarian_Hemfar.pl", r"quest::summonfixeditem\(\$LORE_CHARM\)"),
        absent(Q + "crescent/#Librarian_Hemfar.pl", r"quest::summonitem\("),
        required(Q + "crescent/#Librarian_Hemfar.pl", r"@LORE_CHARMS = \(53505, 1053505, 2053505\)"),
        required(Q + "crescent/#Librarian_Hemfar.pl", r"sub lore_reconcile"),
        absent_raw(Q + "crescent/#Librarian_Hemfar.pl", r"\b52354\b"),
        exists(Q + "global/items/CHRMSerpentSeeker.lua"),
        required(Q + "global/items/CHRMSerpentSeeker.lua", r"e\.self:SetScale\(count / TOTAL\)"),
        exists(S + "utils/sql/fork/2026_12_17_charm_of_lore_task.sql"),
        # third pass: the release item ids are literals; MariaDB 11 refused the CAST (error 1267)
        required(S + "utils/sql/fork/2026_12_17_charm_of_lore_task.sql", r"WHEN 18 THEN '58733' END"),
        absent(S + "utils/sql/fork/*.sql", r"(?i)\bCAST\s*\([^;]*?\bAS\s+CHAR\b"),
    ]),
    ("F06", "SoD loremaster reclaim: GetFreeSpellBookSlot", [
        absent(ALL_PERL, r"->GetNextAvailableSpellBookSlot\("),
        present(P + "NMS_sod_utils.pl", r"->GetFreeSpellBookSlot\("),
    ]),
    ("F07", "Frostcrypt/Ashengate: SetSpecialAttacks -> NPCSpecialAttacks", [
        absent(ALL_PERL, r"->SetSpecialAttacks\("),
        absent(ALL_PERL, r"->SetNextHPEvent\("),
    ]),
    ("F08", "GoD arena leash checks: parenthesize the bounds after IsClient()", [
        absent(ALL_LUA, r"IsClient\(\) and ent:Get[XY]\(\) [<>] -?[\d.]+ or "),
    ]),
    ("F09", "Pixtt Master Hviqu: one event_spawn (40% enrage)", [
        count(Q + "riwwi/#Pixtt_Master_Hviqu.lua", r"(?m)^function event_spawn\(", 1),
        present(Q + "riwwi/#Pixtt_Master_Hviqu.lua", r"eq\.set_next_hp_event\(40\)"),
    ]),
    ("F10", "GetMobByNpcTypeId -> GetMobByNpcTypeID", [
        absent([ALL_LUA] + ALL_PERL, r"GetMobByNpcTypeId\("),
    ]),
    ("F11", "Guild Hall player.pl (dormant): Iceclad z, guild check, AA guard", [
        absent(Q + "guildhall/player.pl", r"5321,-664"),
        absent(Q + "guildhall/player.pl", r"\$uguild_id == 0"),
        present(Q + "guildhall/player.pl", r"return; # superseded by plugin::GrantClassesAA"),
        review_if_missing(Q + "guildhall/player.lua",
                          "guildhall/player.lua is gone, so player.pl now runs: keep its AA early return "
                          "(plugin::GrantClassesAA already grants those AAs)"),
    ]),
    ("F12", "Dreadlands Fabled Gorenaire gate: player.pl renamed to player_v2.pl", [
        exists(Q + "dreadlands/player_v2.pl"),
        missing(Q + "dreadlands/player.pl"),
        review_if_missing(Q + "dreadlands/player.lua",
                          "dreadlands/player.lua is gone; player_v2.pl still works but could move back to player.pl"),
    ]),
    ("F13", "Wayfarer magi: GoD gate on Nedaria/Natimbi; seasonal-aware Lua progression", [
        present(MAGI, r'prog\.gate_travel\(e\.other, "GoD"\)'),
        present(Q + "lua_modules/nms_progression.lua", r"function M\.gate_travel"),
        present(Q + "lua_modules/nms_progression.lua", r"local function raw_progress"),
        present(Q + "lua_modules/nms_progression.lua", r"out\[k:lower\(\)\] = v"),
    ]),
    ("F14", "Lua API names (eq.* functions and methods the server does not bind)", [
        absent(ALL_LUA, r"(?m)eq\.RandomNumber\(|:summonItem\(|eq\.get_globals\(|eq\.start_timer\("
                        r"|:WipeHate\(\)|:RemoveFromHateList\(|:SetATK\(|:ZoneEmote\(|eq\.del_global\("
                        r"|eq\.depop_withtimer\(|:RaceName\(|:GetBeardType\(|IsMobSpawnedByEntityID\("
                        r"|:DeathNotification\(|^function event_leave\("),
        present(Q + "lua_modules/steppes_encounter_native.lua", r"eq\.shared_task_member_count==nil"),
    ]),
    ("F15", "Perl API names (quest:: functions and methods the server does not export)", [
        absent(ALL_PERL, r"quest::pathto\(|quest::giveexp\(|quest::gainexp\(|quest::plugin_returnitems\("
                         r"|quest::zone_emote\(|->CheckLoreConflict\(|\$client->message\(|\$entitylist\s*->"
                         r"|(?<![:\w])quest:(say|emote)\s*\(|->SendPosition\("),
        # Morvain: one unaugmented item, handed in by itself, base item summoned without upgrade
        required(Q + "bazaar/Morvain_the_Diminisher.pl", r"\$item1_inst"),
        required(Q + "bazaar/Morvain_the_Diminisher.pl", r"->IsAugmented\(\)"),
        required(Q + "bazaar/Morvain_the_Diminisher.pl", r"quest::handin\(\{ \$item_id => 1 \}\)"),
        absent(Q + "bazaar/Morvain_the_Diminisher.pl", r"quest::handin\(\\%itemcount\)|LoadMysql"),
        # second pass: getitemname never returns empty, so the base form is confirmed by its id
        required(Q + "bazaar/Morvain_the_Diminisher.pl", r'\$base_id > 0 && quest::getitemstat\(\$base_id, "id"\) == \$base_id'),
        absent(Q + "bazaar/Morvain_the_Diminisher.pl", r"unless \(\$base_name\)"),
    ]),
    ("F16", "Lua arcade modules parse again", [
        absent(Q + "lua_modules/arcade.lua", r"(?m)^\s*obj\[field\] = from,"),
        absent(Q + "lua_modules/arcade_games/*.lua", r"escape = function\(g\) g\.you and|:GetClassID\("),
    ]),
    ("F17", "attack.cpp: no Speed of the Knight negation in the double-attack roll", [
        absent(S + "zone/attack.cpp", r"sotk_rank_base1_map\[i\]\[2\]"),
        absent(S + "zone/attack.cpp", r"GetAlternateAdvancementAbility\(203\)->GetMaxLevel\(this\)"),
        absent(S + "zone/attack.cpp", r"Negating Speed of the Knight|bonus_double_attack\s*-=\s*sotk_rank_base1_map"),
        present(S + "zone/attack.cpp", r"FORK_FIXES\.md F17"),
    ]),
    ("F18", "effects.cpp: PBAE cap used the function name IsDetrimentalSpell", [
        absent(S + "zone/effects.cpp", r"(?m)^\s*IsDetrimentalSpell &&\s*$"),
    ]),
    ("F19", "client_packet.cpp: augment socket check (type, visibility, occupancy by action)", [
        absent(S + "zone/client_packet.cpp", r"IsAugmentSlotAvailable\([^;]*\)\) != -1"),
        required(S + "zone/client_packet.cpp", r"static AugmentSocketCheck CheckAugmentSocket\("),
        required(S + "zone/client_packet.cpp", r"action == AugmentActions::Insert && filled"),
        required(S + "zone/client_packet.cpp", r"socket_type < 1 \|\| socket_type > 32"),
        required(S + "zone/client_packet.cpp", r"socket_check == AugmentSocketCheck::Fits"),
    ]),
    ("F20", "bot pickpocket: numeric skill and chance, same selector as the player's", [
        absent(S + "zone/bot_commands/pickpocket.cpp", r"bool\s+steal_(skill|chance)"),
        same_match([S + "zone/bot_commands/pickpocket.cpp", S + "zone/npc.cpp"],
                   r"bool\s+steal_item\s*=\s*\([^;]*\);",
                   "the bot and player item selectors differ now: keep bots and players on one balance (see F20)"),
    ]),
    ("F21", "Windows build scripts find CMake/MSBuild and state the VS 2022 requirement", [
        absent(BATS, r'(?m)^"C:\\Program Files\\Microsoft Visual Studio\\18\\'),
        present("build_server.bat", r"This build needs Visual Studio 2022 or its Build Tools"),
        present("Release-NMS-Client/build_eqgame_dll.bat", r"MSVC v143 build tools"),
    ]),
    ("F22", "Easter egg crack: DeleteItemInInventory took 4 args", [
        absent(Q + "global/global_player.pl", r"DeleteItemInInventory\(\$slot_id, 0, 1, 1\)"),
        present(Q + "global/global_player.pl", r"DeleteItemInInventory\(\$slot_id, 0, 1\)"),
    ]),
    ("F23", "Lua scripts called Perl's quest:: API as quest.*; Crescent throne door and whisper", [
        absent(ALL_LUA, r"(?<![\w.:])quest\.\w+\s*\("),
        present(Q + "crescent/player.lua", r"e\.self:SummonItem\(57974\)"),
        absent(Q + "crescent/player.lua", r"e\.door_id\b|e\.zone_id\b|if eq\.get_entity_list\(\):GetNPCByNPCTypeID\(394930\) then"),
        present(Q + "crescent/player.lua", r"e\.door:GetDoorID\(\) ~= 18"),
        present(Q + "crescent/player.lua", r"IsMobSpawnedByNpcTypeID\(394930\)"),
        present(Q + "crescent/player.lua", r"GetStartZone\(\) == eq\.get_zone_id\(\)"),
    ]),
    ("F24", "instance_version constants loaded for the zone script_init files", [
        required(Q + "global/script_init.lua", r'require\("constants/instance_versions"\)'),
    ]),
    ("F25", "PoN hedge trial reset timer name", [
        absent(Q + "ponightmare/#Thelin_Poxbourne.lua", r'set_timer\("Ready Trigger"'),
        present(Q + "ponightmare/#Thelin_Poxbourne.lua", r'set_timer\("Reset Trigger"'),
    ]),
    ("F26", "Majestic Mansion door / clicky items: e.self and e.owner; door id 120 (fork SQL); the key's script_8838", [
        absent([Q + "mechanotus/player.lua", Q + "global/items/100085.lua", Q + "global/items/88283.lua",
                Q + "global/items/9920004.lua"], r"\be\.other\b"),
        required(Q + "mechanotus/player.lua", r"local MANSION_DOOR = 120"),
        exists(S + "utils/sql/fork/2026_12_16_mechanotus_mansion_door_id.sql"),
        # second pass: the Clockwork Key (scriptfileid 8838) loads script_8838, for item 36445 only;
        # a first click with no tooth set explains the lock instead of erroring
        missing(Q + "global/items/8838.lua"),
        exists(Q + "global/items/script_8838.lua"),
        required(Q + "global/items/script_8838.lua", r"e\.self:GetID\(\) ~= prog\.ITEM\.key_configurable"),
        required(Q + "mechanotus/player.lua", r"tooth < 1 or tooth > 8"),
    ]),
    ("F27", "Soke of Storms: per-character challenge state, yields and resets; Edmuund finishes", [
        absent(Q + "potactics/Soke_of_Storms.lua", r"not e\.other or not e\.other:IsClient\(\)|local challengers\b"),
        present(Q + "potactics/Soke_of_Storms.lua", r"set_next_hp_event\(10\)"),
        required(Q + "potactics/Soke_of_Storms.lua", r'P\.set\(c, "soke_earned", "1"\)'),
        required(Q + "potactics/Soke_of_Storms.lua", r'eq\.set_timer\("ready_again", RESET_MS\)'),
        required(Q + "potactics/Soke_of_Storms.lua", r'if not P\.flagged\(c, "soke_challenge"\) and item_lib\.check_turn_in'),
        required(Q + "powar/Edmuund.lua", r'stage == 4 and P\.flagged\(c, "soke_done"\) and item_lib\.check_turn_in\(e\.trade, \{ item1 = SOKES_MISSIVE \}\)'),
        required(Q + "powar/Edmuund.lua", r'P\.set\(c, "edmuund_stage", "5"\)'),
        # second pass: the Bold belongs to the challenger who called him and credits only that character
        required(Q + "powar/Edmuund.lua", r'bold:SetEntityVariable\("challenger", mine\)'),
        required(Q + "powar/Edmuund.lua", r"Another's test already walks this room"),
        required(Q + "powar/Edmuund_the_Bold.lua", r"GetClientByCharID\(id\)"),
        absent(Q + "powar/Edmuund_the_Bold.lua", r"local top = P\.top_client\(e\)\s*if top then"),
        exists(S + "utils/sql/fork/2026_12_17_soke_icecore_spawns.sql"),
    ]),
    ("F28", "Generated TBS task givers: saylink words advance the dialog", [
        absent(TBS_GIVERS, r"for my \$i \(0 \.\. \$#hops\) \{\s*if \(\$text=~/\\Q\$hops\[\$i\]\[0\]\\E/i\)"),
        present(TBS_GIVERS, r"lc\(\$text\) eq lc\(\$w\)"),
    ]),
    ("F29", "Paladin / Mage epic variable typos", [
        absent(Q + "ponightmare/player.lua", r"\bpaladin_epic >= 5|paladen_epic_pon_qglobal"),
        absent(Q + "potranquility/Miak_the_Searedsoul.lua", r"mape_epic_global"),
    ]),
    ("F30", "Ward of Life timers in milliseconds (file retired by F99)", [
        missing(Q + "acrylia/#Ward_of_Life.lua"),
    ]),
    ("F31", "Pet aggro hook branches (gameplay)", [
        absent(Q + "global/global_npc.pl", r"IsTaunting\(\)\) \{\s*my \$ent = \$entity_list->GetMobByID\(\$entity_id\);\s*if \(\$ent\) \{\s*\$ent->AddToHateList\(\$npc->GetOwner\(\)\)"),
        present(Q + "global/global_npc.pl", r"if \(\$npc->IsTaunting\(\)\) \{\s*\$ent->AddToHateList\(\$npc, 100\)"),
    ]),
    ("F32", "Pottery Trial dress_golem caster", [
        absent(Q + "beholder/#Pottery_Trial_Controller.lua", r"local function dress_golem\(client, stage\)\s*dismiss_pets"),
        present(Q + "beholder/#Pottery_Trial_Controller.lua", r"local caster = eq\.get_owner\(\)"),
    ]),
    ("F33", "St. Nicholas zone emote type", [
        absent(Q + "global/St_Nicholas.pl", r'quest::ze\("'),
    ]),
    ("F34", "Lua argument counts", [
        absent(Q + "burningwood/Entalon.lua", r"MovePC\(87,-4039,6280,-53\)"),
        absent(Q + "burningwood/player.lua", r"unique_spawn\(87155,0,0,0,3000,-259,0,0\)"),
        absent(Q + "chambersf/encounters/mpg_corruption.lua", r"MoveTo\(move_to_x, move_to_y, move_to_z\)"),
        absent(Q + "lua_modules/sof_bloodmoon_raid.lua", r"c:Damage\(src, damage\)"),
        absent([Q + "mechanotus/436133.lua", Q + "shipworkshop/439707.lua", Q + "shipworkshop/439709.lua"], r"e\.self:Heal\(\s*\d"),
        absent(Q + "mechanotus/460521.lua", r"(?m)MoveTo\([^()\n]*, 0\)\s*$"),
        absent(Q + "solteris/encounters/commodus.lua", r"gain:Heal\(|lose:Damage\(math"),
    ]),
    ("F35", "Perl argument counts", [
        absent(Q + "commonlands/Mojax_Hikspin.pl", r"spawn2\(21136,0,0,2750,-307,-62\)"),
        absent(Q + "qinimi/#Trigger_Qinimi_1.pl", r"MovePC\(281,-1700,-1100,-4\)"),
        absent(P + "group_utility.pl", r"->MovePC\(\$zone_id, \$instance_id"),
    ]),
    ("F36", "Undefined Lua variables", [
        absent(Q + "qeynos2/Astaed_Wemor.lua", r"(?<![\w.])ChooseRandom\("),
        required(Q + "qinimi/#Councilman_Sislono_Nislan.lua", r"function MoveGroup\("),
        absent(Q + "qinimi/#Councilman_Sislono_Nislan.lua", r"for i = 0, group:GroupCount\(\) - 1"),
        absent(Q + "misty/encounters/Misty.lua", r"deputyold_"),
        absent(Q + "nadox/#Innoruuk.lua", r"function event_death_complete\(e\)\s*if killer and"),
        absent(Q + "akanon/clockwork_scrubber.lua", r"miner628 == 1"),
        absent([Q + "qeynos2/Flynn_Merrington.lua", Q + "qeytoqrg/Mira_Sayer.lua"], r"(?<![\w.])tax\.tax_collection"),
        absent(Q + "bazaar/Gliblixl_Rocktok.lua", r"if\(timer =="),
        absent(Q + "westwastes/disciple_of_moon_trap.lua", r"e_other:"),
        absent([Q + "pojustice/201437.lua", Q + "potimeb/zone_emoter.lua"], r"MovePCInstance\(\s*\d+\s*,\s*instance_id\b"),
        absent(Q + "acrylia/encounters/khati_sha.lua", r"elseif started then"),
    ]),
    ("F37", "Rombus / Narron Jenork: misplaced end", [
        absent(Q + "everfrost/Rombus.lua", r'Say\("How to get this spell to work!"\);\s*\n\tend\nend'),
        absent(Q + "akanon/Narron_Jenork.lua", r"High Watchman of[^\n]*\nend\n"),
    ]),
    ("F38", "Turn-in money requirements; a failed check restores the hand-in bucket", [
        absent([Q + "poknowledge/Borik_Darkanvil.lua", Q + "qeytoqrg/Baobob_Miller.lua", Q + "qeytoqrg/Chanda_Miller.lua"],
               r"\b(platinum|gold|silver|copper)\s*==\s*\d+\s*\}"),
        required(S + "zone/npc.cpp", r"if \(!items_met \|\| !money_met\) \{"),
    ]),
    ("F39", "Halls of Honor alternate access: the payer and every group client, all six slots", [
        required(Q + "povalor/Grenic_Drere.lua", r'SetAccountBucket\("pop\.alt\.hohonora"'),
        required(Q + "povalor/Grenic_Drere.lua", r"local recipients = \{ e\.other \}"),
        absent(Q + "povalor/Grenic_Drere.lua", r"GroupCount\(\) - 1"),
        review_if_missing(Q + "povalor/player.lua",
                          "povalor/player.lua is gone: check which flag the PoValor door now uses before keeping F39"),
    ]),
    ("F40", "Crescent Reach cast credit uses e.spell:ID()", [
        absent(Q + "crescent/player.lua", r"e\.spell_id"),
    ]),
    ("F41", "Timer names started vs handled", [
        absent(COMPANIONS, r'set_timer\("blur"'),
        absent(Q + "drachnidhive/#Drithnak_the_Exiled.lua", r'set_timer\("agro"'),
        absent(Q + "txevu/encounters/acm.lua", r'timer\("ae"|timer\("hatchling"'),
        absent(Q + "dranik/earthshaker_trap.lua", r"ranger_epic_depop"),
        required(Q + "potactics/encounters/rztw_event.lua", r"Event\.timer,\s*pit_add_1,\s*Pit_Add_\w+"),
    ]),
    ("F42", "Iceclad translocator saylink pattern", [
        absent(Q + "iceclad/#Translocator_Kurione.pl", r"\$text=~/teleport near there/i"),
    ]),
    ("F43", "lua_general.cpp: world_wide_add_ldon_win binding name", [
        absent(S + "zone/lua_general.cpp", r'"world_wide_add_ldon_loss",[^\n]*&lua_world_wide_add_ldon_win'),
        present(S + "zone/lua_general.cpp", r'"world_wide_add_ldon_win"'),
    ]),
    ("F44", "Shroud AA preview rejects a malformed entry (documented; both callers catch)", [
        required(S + "common/shroud/aa_preview.h", r'if \(!display\) throw std::invalid_argument'),
        absent(S + "common/shroud/aa_preview.h", r"if \(!display\) continue;"),
    ]),
    ("F45", "No-argument GetInstanceID()/GetZoneID() at file scope", [
        absent(ALL_PERL, r"(?m)^\s*\$(instanceid|zoneid)\s*=\s*quest::Get(InstanceID|ZoneID)\(\s*\)"),
    ]),
    ("F46", "Ridossan (Stonebrunt): event_spawn has its e parameter", [
        absent([Q + "stonebrunt/Ghost_of_Ridossan.lua", Q + "stonebrunt/Ridossan_the_Unliving.lua"],
               r"function event_spawn\(\)"),
    ]),
    ("F47", "PoJustice Trial of Torture boss signals the torture tribunal", [
        absent(Q + "pojustice/Punisher_Veshtaq.lua", r"eq\.signal\(201438\s*,\s*1\s*\)"),
        required(Q + "pojustice/Punisher_Veshtaq.lua", r"eq\.signal\(201436\s*,\s*1\s*\)"),
    ]),
    ("F48", "Boss HP phases are armed (Drelg, Tallon, Vallon, Arcstone split)", [
        required(Q + "powar/High_Tactician_Drelg.lua",
                 r"arm_next_wave\(\)[\s\S]*arm_next_wave\(\)[\s\S]*arm_next_wave\(\)"),
        absent(Q + "powar/High_Tactician_Drelg.lua", r"eq\.unique_spawn\(P\.NPC\.(blood|honor), 0, 0, x [+-] 15 [+-] i \* 5"),
        required(Q + "powar/High_Tactician_Drelg.lua", r"function event_combat\(e\)[\s\S]*eq\.depop_all\(P\.NPC\.honor\)"),
        required(Q + "powar/Tallon_Zek.lua", r"eq\.set_next_hp_event\(50\)"),
        required(Q + "powar/Vallon_Zek.lua", r"eq\.set_next_hp_event\(95\)[\s\S]*set_next_hp_event\(last_threshold - 5\)"),
        required(Q + "arcstone/369070.lua", r"function event_spawn\(e\)[^\n]*\n(?:[^\n]*\n){0,3}?[^\n]*eq\.set_next_hp_event\(SPLIT_PCT\)"),
    ]),
    ("F49", "Stillmoon Ascent loads Reflections of Silver (version 2)", [
        required(Q + "stillmoonb/script_init.lua", r'eq\.load_encounter\("reflections_of_silver"\)'),
    ]),
    ("F50", "Signal handlers: Acrylia grimlings (5) and Kromrif soldiers (1)", [
        required(Q + "eastwastes/116548.pl", r"sub EVENT_SIGNAL[\s\S]*attacknpctype\(116009\)"),
        absent(Q + "eastwastes/Commander_Bahreck.lua", r"attack_npc_type\(116119\)"),
    ]),
    ("F51", "Perl \"$name's\" strings braced", [
        absent([P + "ascendant_april_fools.pl", Q + "guildlobby/zone_controller.pl",
                Q + "cshome/Llara_the_Mysterious.pl"], r"\$(?:target_name|name)'s\b"),
    ]),
    ("F52", "No bareword false in Perl saylink/Damage calls", [
        absent(ALL_PERL, r'quest::saylink\("(?:\\.|[^"\\])*",\s*false\b'),
        absent(ALL_PERL, r"->Damage\([^;\n]*,\s*false\s*\)"),
    ]),
    ("F53", "The Warden: spawn handler uses the loop client", [
        absent(Q + "global/The_Warden.pl", r"sub EVENT_SPAWN \{(?:(?!\nsub )[\s\S])*?\$client->"),
    ]),
    ("F54", "Sunset Home Mal'zeth: world buffs through the TriuneOfFate plugin", [
        absent([Q + "cshome/Mal'zeth.pl", Q + "cshome/Mal'zeth_V'Tide.pl"], r"(?<!plugin::)\bApplyWorldWideBuff\("),
        absent([Q + "cshome/Mal'zeth.pl", Q + "cshome/Mal'zeth_V'Tide.pl"], r"ApplyWorldWideBuff\(\$value,\s*1\)"),
        present([Q + "cshome/Mal'zeth.pl", Q + "cshome/Mal'zeth_V'Tide.pl"], r"plugin::SpendTriuneOfFate\(\$client, 5\)"),
    ]),
    ("F55", "Dakkan's quest::ding and the Avatar of Below's despawn timer", [
        absent(Q + "crescent/#Initiate_Dakkan.pl", r"(?m)^\s*ding\(\)"),
        absent(Q + "iceclad/Avatar_of_Below.pl", r"sub EVENT_SIGNAL\s*\{\s*if \(\$timer"),
        required(Q + "iceclad/Avatar_of_Below.pl", r"sub EVENT_TIMER"),
    ]),
    ("F56", "Withdrawn: the Plane of Hate Innoruuk encounter stays unloaded", [
        review_if_present(Q + "hateplaneb/script_init.lua", r"eq\.load_encounter\(['\"]inny['\"]\)",
                          "hateplaneb now loads the inny encounter: its NPC ids do not match the zone's "
                          "npc_types (see F56) - check them before release"),
    ]),
    ("F57", "Tower of Frozen Shadow ports only player group members", [
        absent(Q + "frozenshadow/player.lua", r"GetMember\(i\):CastToClient\(\)"),
        required(Q + "frozenshadow/player.lua", r"mob_v:IsClient\(\)"),
        absent(Q + "frozenshadow/player.lua", r"for i = 0, player_list_count - 1"),
    ]),
    ("F58", "Droga goblin traitor sets RegalBandBathezid", [
        required(Q + "droga/v0/a_goblin_traitor.lua", r'eq\.set_global\("RegalBandBathezid"'),
    ]),
    ("F59", "Ambassador K`Ryn summons the reply letter by number", [
        absent(Q + "oggok/Ambassador_K-Ryn.lua", r'SummonItem\("18843"\)'),
    ]),
    ("F60", "Inktu'Ta curse trigger compares the signal as a number", [
        absent(Q + "inktuta/#curse_trigger.lua", r'e\.signal\s*==\s*"2"'),
        required(Q + "inktuta/#curse_trigger.lua", r"e\.signal == 2"),
    ]),
    ("F61", "Random rewards are summoned, not discarded", [
        absent([Q + "oggok/Lork.pl", Q + "kaladima/Hogunk_Ventille.pl", Q + "oceanoftears/Doran_Vargnus.pl",
                Q + "oot/Doran_Vargnus.pl"], r"(?m)^\s*quest::ChooseRandom\("),
    ]),
    ("F62", "Kizrak the Tyrant matches his [ascended] link", [
        absent(Q + "oggok/Kizrak_the_Tyrant.pl", r"how ascended\?/"),
    ]),
    ("F63", "Halloween spell scripts call SignalClient with one argument", [
        absent([Q + "global/spells/11575.pl", Q + "global/spells/11658.pl", Q + "global/spells/3089.pl"],
               r"->SignalClient\(\$\w+\s*,"),
    ]),
    ("F64", "No sigil-less qglobals{...} in Perl", [
        absent(ALL_PERL, r"(?<![$%\\\w])qglobals\{"),
    ]),
    ("F65", "Bindarah and Uklo compare instead of using =>", [
        absent(Q + "sharvahl/Registrar_Bindarah.pl", r"Shar_Vahl_Cit\}\s*=>\s*6"),
        absent(Q + "rathemtn/Master_Scribe_Uklo.pl", r"\$faction\s*=>\s*9"),
    ]),
    ("F66", "String checks use eq, not ==", [
        absent(Q + "lakeofillomen/Astral_Projection.pl", r'\$class\s*==\s*"Monk"'),
        absent(Q + "mistmoore/Black_Dire.pl", r'\$class\s*==\s*"Shaman"'),
        absent(Q + "neriakb/Morgalanth_Tal-Raeloen.pl", r"\$(?:class|race)\s*==\s*'"),
        absent(Q + "feerrott/#druid_epic_trap.pl", r'\$PetName\s*==\s*"'),
        absent(Q + "poknowledge/Yeril_Imsin.pl", r'\$timer\s*==\s*"despawn"'),
        # class checks use HasClassID (multiclass), eligibility before the hand-in
        required(Q + "lakeofillomen/Astral_Projection.pl", r"HasClassID\(7\) && plugin::check_handin"),
        required(Q + "mistmoore/Black_Dire.pl", r"HasClassID\(10\)"),
        required(Q + "neriakb/Morgalanth_Tal-Raeloen.pl", r"HasClassID\(12\)"),
    ]),
    ("F67", "Gunthak skeletons resolve the killer and test the Millius flags", [
        absent([Q + "gunthak/a_deadly_skeletal_sailor.lua", Q + "gunthak/a_savage_skeletal_sailor.lua", Q + "gunthak/a_vicious_skeleton.lua"], r"e\.other:CastToClient\(\)"),
        required(Q + "gunthak/a_deadly_skeletal_sailor.lua", r'GetGlobal\("Millius_Cleric"\) == "1"'),
        required(Q + "gunthak/a_savage_skeletal_sailor.lua", r'GetGlobal\("Millius_Cleric"\) == "1"'),
        required(Q + "gunthak/a_vicious_skeleton.lua", r'GetGlobal\("Millius_Cleric"\) == "1"'),
        absent([Q + "gunthak/a_deadly_skeletal_sailor.lua", Q + "gunthak/a_savage_skeletal_sailor.lua", Q + "gunthak/a_vicious_skeleton.lua"], r"GroupCount\(\)\s*-\s*1"),
    ]),
    ("F68", "Aerius passes a boolean to SetTargetable", [
        absent(Q + "crystallos/446205.lua", r"SetTargetable\(1\)"),
    ]),
    ("F69", "NPC:RandomRoam engaged check and random bounds", [
        absent(Q + "lua_modules/npc_ext.lua", r"IsEngaged\(\)\s*~=\s*1"),
        absent(Q + "lua_modules/npc_ext.lua", r"math\.random\(posx,\s*negx\)"),
    ]),
    ("F70", "Hand-ins take what they accept (Emil, Dieffer, Puppet, Cathil, Illis, Lavastorm DoN)", [
        absent(Q + "tox/Emil_Parsini.pl", r"if\(\$itemcount\{18833\}\s*==\s*1\)"),
        required(Q + "poknowledge/Dieffer_Wolfhugger.pl", r"check_handin\(\\%itemcount, 85062 => 1\)"),
        absent(Q + "poknowledge/Dieffer_Wolfhugger.pl", r"if\(\$itemcount\{85062\} && \$random_result"),
        required(Q + "kithicor/A_Silly_Puppet.pl", r"check_handin\(\\%itemcount, 85062 => 1\)"),
        required(Q + "kithicor/Cathil.pl", r"check_handin\(\\%itemcount, 3001014 => 1\)"),
        required(Q + "poknowledge/Illis_Taberish.pl", r"check_handin\(\\%itemcount, 3001011 => 4\)"),
        absent(Q + "poknowledge/Illis_Taberish.pl", r"\$itemcount\{3001011\}\s*>=\s*4"),
        required([Q + "lavastorm/27097.lua", Q + "lavastorm/27098.lua", Q + "lavastorm/v1/Chieftain_Relae_Aderi.lua", Q + "lavastorm/v1/Commander_Zaerr_Ty-Dar.lua"], r"item_lib\.check_turn_in\(e\.trade, \{item1 = item_id\}\)"),
        # second pass: Illis takes shards only once the kills are done; the kill step is fixed by fork SQL
        required(Q + "poknowledge/Illis_Taberish.pl", r"quest::istaskactivityactive\(620015, 1\) && plugin::check_handin"),
        exists(S + "utils/sql/fork/2026_12_17_illis_taberish_task.sql"),
        # second pass, Out With the Old (620017): real signals, credit for the recorded participants
        absent([Q + "kithicor/*.pl"], r"quest::signal\(1500200084"),
        required([Q + "kithicor/a_void_legionnaire.pl", Q + "kithicor/a_void_bloodmage.pl", Q + "kithicor/a_void_ravager.pl"],
                 r"quest::signalwith\(1500200084, 2\)"),
        required(Q + "kithicor/The_Legion_Commander_of_the_Void.pl", r"quest::signalwith\(1500200084, 99\)"),
        required(Q + "kithicor/A_Silly_Puppet.pl", r"sub defense_participants"),
        required(Q + "kithicor/#Void_Defense_Controller.pl", r"sub reset_defense"),
        required(Q + "kithicor/#Void_Defense_Controller.pl", r"\$entity_list->GetClientByCharID\(\$id\)"),
        absent(Q + "kithicor/Cathil.pl", r"/hail/i\)\s*\{[^}]*updatetaskactivity"),
        # second pass, Under Your Skin (620016): the Elder answers on step 2 and is not doubled
        required(Q + "gfaydark/Elder_Ritualist_Longshadow.pl", r"quest::istaskactivityactive\(620016, 2\)"),
        required([Q + "gfaydark/1500200076.pl", Q + "gfaydark/1500200077.pl", Q + "gfaydark/1500200078.pl"],
                 r"unless \$entity_list->GetNPCByNPCTypeID\(1500200079\)"),
    ]),
    ("F71", "Wraithguard Heimgul takes the marks; flag per character", [
        absent(Q + "valdeholm/Wraithguard_Heimgul.pl", r"valdeholm_bypass_heimgul_\$userid"),
        required(Q + "valdeholm/Wraithguard_Heimgul.pl", r"check_handin\(\\%itemcount, 67999 => 3\)"),
    ]),
    ("F72", "Portal of War takes one of each fragment", [
        required(Q + "steppes/#Portal_of_War.pl", r"check_handin\(\\%itemcount, 87206 => 1, 87207 => 1, 87208 => 1\)"),
    ]),
    ("F73", "Archarcanist Kirstmycl: takes only task-credited keys; server-wide stage in a bucket", [
        required(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r'my \$PORTAL_STAGE = "kattacastrum_portal_stage"'),
        required(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r"->GetTaskDeliveredCount\(\) > 0"),
        required(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r"plugin::check_handin\(\\%itemcount, %credited\)"),
        absent(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r"summonitem\(\$itm"),
        # second pass: the stage moves only when every key, both kill goals and the return step are done
        required(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r"sub portal_task_ready"),
        required(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r"%PORTAL_KILLS = \("),
    ]),
    ("F74", "Edmund Strangeways takes the items; counters per character", [
        absent(Q + "poknowledge/Edmund_Strangeways.pl", r"quest::(?:get|set)_data\('notd_"),
        required(Q + "poknowledge/Edmund_Strangeways.pl", r"check_handin\(\\%itemcount, 3001009 => 1, 3001008 => 1\)"),
    ]),
    ("F75", "Timer names match between set, stop and handler", [
        absent(Q + "corathus/#Velog.pl", r'stoptimer\("enrage"\)'),
        absent(Q + "corathus/a_reprogrammed_armored_clockwork.pl", r'stoptimer\("spawn_spawn"\)'),
        absent(Q + "acrylia/encounters/khati_sha.lua", r'set_timer\("combat check"'),
        absent([Q + "northkarana/#a_plains_dragon.lua", Q + "swampofnohope/#a_swamp_dragon.lua"], r'stop_timer\("depop\)"\)'),
    ]),
    ("F76", "Achievement spell scripts check IsNPC before CastToNPC", [
        absent([Q + "lua_modules/achievement_quest_blightfire_welcome.lua", Q + "lua_modules/achievement_quest_blightfire_spirits.lua", Q + "lua_modules/achievement_quest_blightfire_champion.lua", Q + "lua_modules/achievement_quest_mesa_wand.lua"], r"local n=e\.target:CastToNPC\(\)"),
        required([Q + "lua_modules/achievement_quest_blightfire_welcome.lua", Q + "lua_modules/achievement_quest_blightfire_spirits.lua", Q + "lua_modules/achievement_quest_blightfire_champion.lua", Q + "lua_modules/achievement_quest_mesa_wand.lua"], r"e\.target:IsNPC\(\) and e\.target:CastToNPC\(\)"),
    ]),
    ("F77", "Corathus: Izzik's dailies set their flags", [
        required(Q + "corathus/player.pl", r'setglobal\("corathus_scrap_daily"'),
        required(Q + "corathus/player.pl", r'setglobal\("corathus_bolt_daily"'),
        required(Q + "corathus/player.pl", r'setglobal\("corathus_gizmo_daily"'),
    ]),
    ("F78", "Plane of Hate zone-in scene duration is H1", [
        absent(Q + "hateplaneb/player.lua", r'"hpb_zone_emote",\s*"1",\s*3,\s*"1H"'),
    ]),
    ("F79", "Coin hand-ins name the coin in the hand-in check", [
        absent(Q + "bazaar/Keeper_of_Knowledge.pl", r"if\s*\(\s*\$platinum\s*==\s*\d+\s*\)"),
        present(Q + "bazaar/Keeper_of_Knowledge.pl", r"check_handin\(\\%itemcount, platinum => 300\)"),
        absent(Q + "soltemple/Syllina.pl", r"if\s*\(\s*\$gold\s*>=\s*50\s*\)"),
        absent(Q + "neriaka/Smaka.pl", r"\$cash\s*==\s*1000000"),
        absent(Q + "neriakb/Zanotix_Ixtaz.pl", r"if\s*\(\s*\$platinum\s*==\s*75\s*\)"),
        absent(Q + "neriakc/Mizr_N-Mar.pl", r"if\s*\(\s*\$(?:gold|platinum)\s*==\s*\d+\s*\)"),
        absent([Q + "sharvahl/Weapons_Master_Rahoul.pl", Q + "sro/#Bratoq_Jiplup.pl", Q + "southro/#Bratoq_Jiplup.pl"], r"if\s*\(\s*\$platinum\s*>=\s*2000\s*\)"),
        absent(Q + "thurgadina/Petcas_Coldbeard.pl", r"if\s*\(\s*\$gold\s*==\s*\d+\s*\)"),
        absent(Q + "thurgadina/Ungdin.pl", r"\$platinum\s*>=\s*50"),
        absent(Q + "timorous/The_Great_Oowomp.pl", r"if\s*\(\s*\$gold\s*==\s*5\s*\)"),
        absent(Q + "kaladimb/Nultal_Malfoot.pl", r"if\s*\(\s*\$gold\s*==\s*3\s*\)"),
        absent(Q + "warslikswood/Lurking_Hopeful.pl", r"\$cash\s*>=\s*1000000"),
        absent(Q + "kaladimb/Mater.pl", r"\$cash\s*>=\s*30000"),
        absent(Q + "gfaydark/Tylfon.pl", r"\$gold\s*>=\s*2\s*\)\s*&&"),
        absent([Q + "misty/#a_tired_farmer.pl", Q + "mistythicket/#a_tired_farmer.pl"], r"\$cash\s*>=\s*300000"),
        absent(Q + "overthere/Kurron_Ni.pl", r"\$platinum\s*>=\s*900\s*\)\s*&&"),
        absent(Q + "shadowhaven/Bestive_Farworth.pl", r"\$cash\s*>=\s*1000\s*\)"),
    ]),
    ("F80", "Assistant Jeyular tests the stage before each hand-in", [
        absent([Q + "oceanoftears/Assistant_Jeyular.pl", Q + "oot/Assistant_Jeyular.pl"], r"=>\s*1\s*&&\s*\$phylactory"),
        present([Q + "oceanoftears/Assistant_Jeyular.pl", Q + "oot/Assistant_Jeyular.pl"], r"\$phylactory == 6 && plugin::check_handin"),
    ]),
    ("F81", "Peace Be With You and the rat-hunt wand use six-digit ids", [
        absent([Q + "poknowledge/Dieffer_Wolfhugger.pl", Q + "unrest/Candy_Man.pl", Q + "poknowledge/#Roosevelt.pl"], r"summonitem\(\s*24688\s*\)"),
        absent(Q + "poknowledge/#Roosevelt.pl", r"summonitem\(\s*11901\s*\)"),
    ]),
    ("F82", "Corathus: captain and Izzik completions speak through their own NPC", [
        absent(Q + "corathus/player.pl", r'\$danika->Say\("(?:Excellent soldier|Perfect! I might)'),
        present(Q + "corathus/player.pl", r'\$captain->Say\("Excellent soldier'),
        present(Q + "corathus/player.pl", r'\$izzik->Say\("Perfect! I might'),
    ]),
    ("F83", "Tralyn Marsinger checks each Qeynos letter", [
        absent(Q + "qeynos/Tralyn_Marsinger.lua", r"item1\s*=\s*\(\s*\d+\s+or\s+\d+\s*\)"),
    ]),
    ("F84", "Emissary Shinsere casts the spawned Thugat", [
        absent(Q + "feerrott/#Emissary_Shinsere.pl", r"\$mob->CastToNPC\(\)"),
        present(Q + "feerrott/#Emissary_Shinsere.pl", r"\$mob1->CastToNPC\(\)"),
    ]),
    ("F85", "Lord Inquisitor Seru's timer checks $npc and resets only out of combat", [
        absent(Q + "sseru/#Lord_Inquisitor_Seru.pl", r"\$mob->IsEngaged\(\)"),
        present(Q + "sseru/#Lord_Inquisitor_Seru.pl", r"\$npc->IsEngaged\(\)"),
    ]),
    ("F86", "Trial of Flame tribunal signals itself when the trial times out", [
        absent(Q + "pojustice/201438.lua", r"eq\.signal\(\s*201434\s*,\s*0"),
        present(Q + "pojustice/201438.lua", r"eq\.signal\(201438, 0, 5\)"),
    ]),
    ("F87", "Plane of Time water wing spawns Watercrafted Hunters", [
        absent(Q + "potimeb/phase_two_controller.lua", r"eq\.spawn2\(\s*223141\s*,\s*0\s*,\s*0\s*,\s*170\s*,"),
    ]),
    ("F88", "Phenocryst reads $veliumfocus", [
        absent(Q + "wakening/Phenocryst.pl", r"\$veliumfcous"),
    ]),
    ("F89", "Ail the Elder's assist list has 127051", [
        absent(Q + "growthplane/Ail_the_Elder.lua", r"\b1270451\b"),
    ]),
    ("F90", "Bolli Hillfoot says the player's name", [
        absent(Q + "twilight/Bolli_Hillfoot.pl", r"\$nameyou"),
    ]),
    ("F91", "Fabled bosses store their base stats as strings and count the zone's expedition", [
        absent([Q + "lua_modules/nms_fabled_toolkit.lua", Q + "soldungb/The_Fabled_Lord_Nagafen.lua"], r'SetEntityVariable\("original_\w+",\s*e\.self:Get(?:MaxHP|NPCStat)\('),
        absent([Q + "lua_modules/nms_fabled_toolkit.lua", Q + "soldungb/The_Fabled_Lord_Nagafen.lua"], r"target:GetExpedition\(\)"),
        present([Q + "lua_modules/nms_fabled_toolkit.lua", Q + "soldungb/The_Fabled_Lord_Nagafen.lua"], r"eq\.get_expedition\(\)"),
    ]),
    ("F92", "Brell's Rest: one emblem check; refused raid requests return the key", [
        absent(Q + "brellsrest/490100.lua", r"check_turn_in\(e\.trade, \{ item1 = KEY_EMBLEM \}\)\s*and"),
        present(Q + "lua_modules/uf_progression.lua", r"function M\.request_raid\(e, dz_def, min_level, gate, refund_item\)"),
        absent([Q + "brellsrest/490100.lua", Q + "brellsrest/480260.lua", Q + "brellsrest/481200.lua", Q + "brellsrest/482400.lua", Q + "brellsrest/485210.lua", Q + "brellsrest/486200.lua", Q + "brellsrest/487100.lua"], r"request_raid\(e, \w+, 80, nil\)"),
    ]),
    ("F93", "Ring War heroes call check_turn_in(trade, required)", [
        absent([Q + "greatdivide/#Garadain_Glacierbane.lua", Q + "greatdivide/Corbin_Blackwell.lua", Q + "greatdivide/Kargin_the_Archer.lua", Q + "greatdivide/Churn_the_Axeman.lua", Q + "greatdivide/Dobbin_Crossaxe.lua"], r"check_turn_in\(\s*e\.self\s*,\s*e\.trade"),
    ]),
    ("F94", "De-van Szostek tests the tome bucket against an empty string", [
        absent(Q + "abysmal/#De-van_Szostek.lua", r'not e\.other:GetBucket\("tome_awarded"\)'),
    ]),
    ("F95", "Delve goblin escort compares its 'active' variable with an empty string", [
        absent(Q + "delveb/encounters/a_goblins_escort.lua", r'not e\.self:GetEntityVariable\("active"\)|GetEntityVariable\("active"\)\s+then'),
    ]),
    ("F96", "Watchman Dexlin's once-per-player bucket", [
        absent(Q + "northkarana/Watchman_Dexlin.lua", r'not e\.other:GetBucket\("drexlin_skeletons"\)'),
        absent(Q + "northkarana/Watchman_Dexlin.lua", r'SetBucket\("drexlin_skeletons",\s*1\s*,'),
    ]),
    ("F97", "Steamwork gardener tests 'provoked' against an empty string", [
        absent(Q + "mechanotus/436730.lua", r'not e\.self:GetEntityVariable\("provoked"\)'),
    ]),
    ("F98", "Krepp takes five tin ore; Krepp and Dyrginal check flags before taking items", [
        absent(Q + "powar/Krepp_the_Augurer.lua", r"item5\s*=\s*TIN"),
        present(Q + "powar/Krepp_the_Augurer.lua", r"eq\.handin\(\{ \[TIN\] = 5 \}\)"),
        required(Q + "powar/Krepp_the_Augurer.lua",
                 r'if P\.flagged\(c, "dyrg_symbol"\) and not P\.flagged\(c, "dyrg_tagged"\)\s*and item_lib\.check_turn_in'),
        required(Q + "powar/Refiner_Dyrginal.lua",
                 r'P\.flagged\(c, "dyrg_mark"\) and not P\.flagged\(c, "dyrg_marked"\)\s*and item_lib\.check_turn_in\(e\.trade, \{ item1 = MARK \}\)'),
    ]),
    ("F99", "Khati Sha: ProjectEQ's duplicate scripts stay out of acrylia/", [
        missing(Q + "acrylia/#Raidman.lua"),
        missing(Q + "acrylia/#Ward_of_Death.lua"),
        missing(Q + "acrylia/#Ward_of_Life.lua"),
        missing(Q + "acrylia/154052.lua"),
        missing(Q + "acrylia/154129.lua"),
        missing(Q + "acrylia/154151.lua"),
        missing(Q + "acrylia/154152.lua"),
        missing(Q + "acrylia/154156.lua"),
        missing(Q + "acrylia/154159.lua"),
        missing(Q + "acrylia/A_Spell_Jammer.lua"),
        missing(Q + "acrylia/Defiled_Minion.lua"),
        missing(Q + "acrylia/Khati_Sha_the_Twisted.lua"),
        missing(Q + "acrylia/Spiritist_Andro_Shimi.lua"),
        missing(Q + "acrylia/WDTrpMn.lua"),
        missing(Q + "acrylia/a_sacrifice.lua"),
        present(Q + "acrylia/encounters/khati_sha.lua", r'e\.signal == 5 then\s*\n(?:\s*--[^\n]*\n)*\s*eq\.set_timer\("fail", 1\)'),
        required(Q + "acrylia/encounters/khati_sha.lua", r"npc:GetID\(\) ~= self_id"),
        required(Q + "acrylia/encounters/khati_sha.lua", r"if unique_check\(e\) then"),
        required(Q + "acrylia/encounters/khati_sha.lua", r"function ClearTrialSurvivors\(\)[\s\S]*eq\.depop_all\(reanimated_acolyte\)"),
    ]),
    ("F100", "Plane of War and Seta Bakindo test conditions before taking items", [
        absent([Q + "powar/Captain_Dulkot.lua", Q + "powar/Edmuund.lua", Q + "powar/Fletcher_Forlen.lua", Q + "powar/General_Ugor_Gronno.lua", Q + "powar/High_Strategist_Galben.lua", Q + "powar/Inquisitor_Frellum.lua", Q + "powar/Strategist_Gromluk.lua"], r"check_turn_in\(e\.trade, \{[^{}]*\}\) and "),
        absent(Q + "qeynos2/Seta_Bakindo.pl", r"check_handin\(\\%itemcount, 27425 => 1\) &&"),
    ]),
    ("F101", "Fabled target check, Luggald death timer, Xebuxoruk hint", [
        absent([Q + "permafrost/player.pl", Q + "soldungb/player.pl"], r"\$client->GetTarget\(\)->GetOrigName\(\)"),
        absent(Q + "nadox/a_Luggald_High_Priest.lua", r"function event_death_complete\(e\)\s*\n\s*eq\.stop_timer\(e\.timer\)"),
        absent(Q + "potimea/Xebuxoruk_Sundial.lua", r"not eq\.get_data\(hint_key\)"),
    ]),
    ("F102", "Staginar, Bibsy and Moodoro dialogue reachable", [
        absent(Q + "grimling/General_Staginar.pl", r"\$signal\s*==\s*80[12]"),
        absent(Q + "rathemtn/Bibsy_Gakdoo.pl", r"sub EVENT_ITEM[\s\S]*\$text\s*=~"),
        absent(Q + "qeynos2/Moodoro_Finharn.lua", r"function event_signal\(e\)\s*\n\s*if\s*\(\s*e\.wp"),
    ]),
    ("F103", "Bloodforge despawn uses IsEngaged; Qinimi skips empty group slots", [
        absent([Q + "kaladima/Bloodforge_Brigade.pl", Q + "kaladima/a_Bloodforge_Captain.pl"], r"sub EVENT_TIMER[\s\S]*\$combat_state"),
        absent(Q + "qinimi/#Trigger_Qinimi_1.pl", r"GetMember\(\$count\)->GetName\(\)"),
    ]),
    ("F104", "Defending the Lair abilities read the spoken word from $text", [
        absent(Q + "soldungb/player.pl", r"lc\(\$message\)"),
    ]),
    ("F105", "Throes of Contagion failure timer passes the mob to SpellFinished", [
        absent(Q + "thundercrest/encounters/throes_of_contagion.lua", r"SpellFinished\(\s*6776\s*,\s*mob:GetID\(\)"),
    ]),
    ("F106", "Tacvi Spiritual Wake passes e.self to SpellFinished", [
        absent(Q + "tacvi/encounters/tmcv.lua", r"SpellFinished\(\s*6495\s*,\s*e\.self:GetID\(\)"),
    ]),
    ("F107", "Eye of Veeshan and greater sphinx cast at the target's id", [
        absent([Q + "airplane/Eye_of_Veeshan.pl", Q + "airplane/a_greater_sphinx.pl"], r"CastSpell\(\s*982\s*,\s*\$target\s*\)"),
        present([Q + "airplane/Eye_of_Veeshan.pl", Q + "airplane/a_greater_sphinx.pl"], r"return unless \$target;"),
    ]),
    ("F108", "St. Nicholas casts at his own id", [
        absent(Q + "global/St_Nicholas.pl", r"\$caster_id"),
    ]),
    ("F109", "Lua NPCs do not say a literal $name, $class or $race", [
        absent([Q + "erudnext/Rarnan_Lapice.lua", Q + "erudnint/Akbaq_Salid.lua", Q + "everfrost/Megan_OReilly.lua", Q + "everfrost/Trankia.lua", Q + "felwithea/Seria_Woodwind.lua", Q + "felwithea/Terren_Starwatcher.lua", Q + "felwithea/Yeolarn_Bronzeleaf.lua", Q + "felwitheb/Yuin_Starchaser.lua", Q + "gfaydark/Regren.lua", Q + "greatdivide/Bekerak_Coldbones.lua", Q + "poinnovation/Nitram_Anizok.lua", Q + "poknowledge/Illusionist_Lobaen.lua", Q + "poknowledge/Jahzo_Hammertail.lua", Q + "qey2hh1/Vilnius_the_Small.lua", Q + "qeynos/Chesgard_Sydwen.lua", Q + "steamfont/#Findleznax_Grimblewimbus.lua", Q + "steamfontmts/#Findleznax_Grimblewimbus.lua", Q + "wallofslaughter/Korshawn.lua"], r'"[^"\n]*\$(?:name|class|race)\b'),
    ]),
    ("F110", "Timer names are compared with eq", [
        absent([Q + "lakerathe/Princess_Lenya_Thex.pl", Q + "tox/38139.pl", Q + "wakening/Berzerker_Dolvad.pl", Q + "wakening/Berzerker_Voldak.pl", Q + "wakening/Corporal_Hlash.pl", Q + "wakening/Disciple_Atharm.pl"], r'\$timer\s*==\s*"'),
        absent(Q + "wakening/Berzerker_Dolvad.pl", r'\$timer\s*(?:==|eq)\s*"onset"'),
    ]),
    ("F111", "Kaladim keg wedding guests report spells through event_cast_on", [
        absent(Q + "kaladima/a_wedding_guest.lua", r"function event_spell_effect\b"),
        required(Q + "kaladima/a_wedding_guest.lua", r"function event_cast_on\(e\)[\s\S]*e\.spell:ID\(\)"),
    ]),
    ("F112", "Corathus task completions compare the task id (no assignment in a condition)", [
        absent(Q + "corathus/player.pl", r"\$task_id\s*=\s*500153"),
        absent(ALL_PERL, r"\b(?:if|elsif|unless)\s*\(\s*\$\w+\s*=\s*\d+\s*\)"),
    ]),
    ("F113", "Katta courier loads, uses the exported position and opens door 16", [
        absent(Q + "katta/a_vah_shir_courier.pl", r"(?m)^\s*my\s+\$[xyzh]\s*=\s*\$npc->|forcedooropen\(\)"),
        required(Q + "katta/a_vah_shir_courier.pl", r"quest::forcedooropen\(16\)"),
    ]),
    ("F114", "Lua say handlers match Hail case-insensitively", [
        absent(ALL_LUA, r'message:find\(\s*"[Hh]ail'),
        absent([Q + "atiiki/418020.lua", Q + "zhisza/423936.lua"], r'message:find\("(?:ready|repair)"\)'),
    ]),
    ("F115", "Loping Plains AA rewards are paid from the player script", [
        exists(Q + "lopingplains/player.lua"),
        exists(Q + "lua_modules/sof_loping_aa.lua"),
        required(Q + "lopingplains/player.lua", r"loping_aa\.grant\(e\.self, e\.task_id\)"),
        absent([Q + "lopingplains/443155.lua", Q + "lopingplains/443164.lua"], r"function event_task_complete"),
        # second pass: Vrald keeps what his task credits; the hand-in is the task's last loaded step (fork SQL)
        required(Q + "lopingplains/443155.lua", r"inst:GetTaskDeliveredCount\(\) > 0"),
        exists(S + "utils/sql/fork/2026_12_17_loping_vrald_task.sql"),
    ]),
    ("F116", "Lua lists are iterated with for x in list.entries", [
        absent(ALL_LUA, r"\bi?pairs\(\s*[\w.:()]*\.entries\s*\)"),
        required(Q + "illsalinc/Guardian_of_the_Pit.lua", r"for c in cl\.entries do"),
    ]),
    ("F117", "West Freeport's Taxonomist Grisk runs the corrected Luggald Rumors script", [
        absent(Q + "freeportwest/Taxonomist_Darwin_Grisk.lua", r':Class\(\)\s*==\s*"[a-z]'),
        required(Q + "freeportwest/Taxonomist_Darwin_Grisk.lua", r'eq\.set_global\("grisk", "2"'),
    ]),
    ("F118", "Hand-ins test every other condition first (all zones)", [
        absent(ALL_LUA, r"check_turn_in\(e\.trade,\s*\{[^{}]*\}\)\s*\)?\s*and\b"),
        absent(ALL_PERL, r"plugin::check_handin\([^()]*\)\s*\)?\s*(?:&&|\band\b)(?!\s*plugin::SpendTriuneOfFate)"),
    ]),
    ("F119", "Lua message types exist (Txevu Vrex Stonemaster)", [
        absent(ALL_LUA, r"\bMT\.SayEcho0\b"),
    ]),
    ("F120", "Group charms read group slots 0-5 and skip empty slots", [
        absent([Q + "global/items/CHRMGroupHPVal.lua", Q + "global/items/CHRMBrotherhood.lua"], r"for i = 1,6,1 do"),
        required([Q + "global/items/CHRMGroupHPVal.lua", Q + "global/items/CHRMBrotherhood.lua"], r"member\.valid"),
    ]),
    ("F121", "Sol Teris encounters test NPCs with .valid and walk the NPC list", [
        absent(SOLTERIS, r"\b(?:npc|ctrl|target|victim|chest|guardian|winner|aprosis|lochmaul|commodus|solusek|mayong|copy|t|astire|e\.other)\s*~=\s*nil\b"),
        absent(SOLTERIS, r"\bctrl\s*==\s*nil\b|GetNPCByNPCTypeID\(id\)\s*~=\s*nil"),
        absent(ALL_LUA, r"\bi?pairs\(\s*[\w.:()]*:Get(?:NPC|Client|Mob|Corpse|Bot)List\(\)"),
        required(Q + "solteris/encounters/balreth.lua", r"for npc in eq\.get_entity_list\(\):GetNPCList\(\)\.entries do"),
        required(Q + "solteris/encounters/balreth.lua", r"if lowest <= 20 and tier >= 0 then"),
        required(Q + "solteris/encounters/mistresses.lua", r"GetNPCByNPCTypeID\(id\)\.valid"),
    ]),
    ("F122", "Never-loaded quest scripts carry the names the server looks up", [
        check for old, new in F122_RENAMES for check in (missing(Q + old), exists(Q + new))
    ] + [
        missing(Q + "crescent/#Draton`ra,_Master_of_the_Void.pl"),
        missing(Q + "crescent/#Osh`vir_the_Windspirit.pl"),
        required(Q + "crescent/#Draton-ra,_Master_of_the_Void.pl", r"Breath of Draton`ra"),
        required(Q + "crescent/#Osh-vir_the_Windspirit.pl", r"Breath of Osh`vir"),
        required(Q + "jaggedpine/#Nerdala_Darkcloud.lua", r"QuestReward\(e\.self,0,0,0,0,18427,100\)"),
        required(P + "drakkin_breath.pl", r"sub drakkin_grant_rank"),
        required(P + "drakkin_breath.pl", r"->GetTaskDeliveredCount\(\)"),
        required([Q + "crescent/" + name for name in (
            "#Atathus_the_Red_Lord.pl", "#Draton-ra,_Master_of_the_Void.pl", "#Osh-vir_the_Windspirit.pl",
            "#Venesh_the_Greenblood.pl", "#Mysaphar,_Seeker_of_All.pl", "#Keikolin_the_Enlightened.pl"
        )], r"plugin::drakkin_trade"),
        exists(Q + "vergalid/999403.lua"),
        required(Q + "vergalid/999403.lua", r"AddItem\(64103, 1\)"),
        exists(S + "utils/sql/fork/2026_12_17_drakkin_heritage_tasks.sql"),
    ]),
    ("F123", "Fork SQL switches quest globals on for NPCs whose Perl scripts read them", [
        exists(S + "utils/sql/fork/2026_12_16_perl_npc_qglobals.sql"),
        required(S + "utils/sql/fork/2026_12_16_perl_npc_qglobals.sql", r"SET `qglobal` = 1"),
    ]),
    ("F124", "Halloween scripts spawn the live 1500200xxx ids; skinwalkers by id", [
        absent([ALL_LUA] + ALL_PERL, r"\b600200\d\d\b"),
        missing(Q + "gfaydark/a_revealed_skinwalker1.pl"),
        missing(Q + "gfaydark/a_revealed_skinwalker2.pl"),
        missing(Q + "gfaydark/a_revealed_skinwalker3.pl"),
        exists(Q + "gfaydark/1500200076.pl"),
        exists(Q + "gfaydark/1500200077.pl"),
        exists(Q + "gfaydark/1500200078.pl"),
    ]),
    ("F125", "Class checks accept any of a multiclass character's classes", [
        exists(Q + "lua_modules/multiclass.lua"),
        absent(ALL_LUA, r'(?:e\.other|e\.self):Class\(\)\s*(?:==|~=)\s*"'),
        absent(F125_LUA, r":GetClass\(\)\s*(?:==|~=)\s*(?:\d|Class\.|v\[1\]|playerclass)"),
        absent(F125_PERL, r"\$class\s+(?:eq|ne)\s+[\"']"),
        required(Q + "crescent/Tenish.pl", r"sub made_class[\s\S]*sub traded_piece"),
        required(Q + "crescent/Kimem_Saydel.pl", r"sub made_class"),
        required(F125_VENDORS, r'require\("multiclass"\)\.pick_name\(e\.other'),
        required(Q + "corathus/#Bellfast.lua", r"Class\.NECROMANCER, Class\.WIZARD, Class\.MAGICIAN, Class\.ENCHANTER"),
        required(Q + "lua_modules/rof2_dodh_demi_spirits.lua", r'require\("multiclass"\)\.pick_key'),
    ]),
    ("F126", "Grenrik the Addled takes the Jagged Ice Key", [
        absent(Q + "frostcrypt/#Grenrik_the_Addled.pl", r"defined \$itemcount\{88195\}"),
        required(Q + "frostcrypt/#Grenrik_the_Addled.pl", r"plugin::check_handin\(\\%itemcount, 88195 => 1\)"),
    ]),
    ("F127", "NPC scripts carry no task-complete handlers that can never run", [
        absent([Q + "lopingplains/443156.lua", Q + "lopingplains/443157.lua", Q + "lopingplains/443167.lua",
                Q + "rage/374001.lua", Q + "dragonscale/442097.lua"], r"function event_task_complete"),
    ]),
    ("F128", "Uqua Tqiv placeholders test the construct lookup with .valid", [
        required([Q + "uqua/Tqiv_Araxt_the_Enraged.lua", Q + "uqua/Tqiv_Qukret_the_Furious.lua"], r"if is_name_spawned\.valid then"),
    ]),
    ("F129", "Skyshrine, Runnyeye and Great Divide point at items and NPCs that exist", [
        absent(Q + "skyshrine/#Supreme_Laochsmith_Psorin.pl", r"summonfixeditem\(202610\)"),
        absent(Q + "runnyeye/a_slime_mold.pl", r"spawn2\(11188\b"),
        absent(Q + "greatdivide/Fergul_Frostsky.lua", r"spawn2\(118333\b"),
    ]),
    ("F130", "Acrylia's EQMac Burrower port is not loaded with that project's ids", [
        absent([Q + "acrylia/*.lua", Q + "acrylia/*.pl"], r"load_encounter\(\s*[\"']burrower[\"']"),
    ]),
    ("F131", "Scaling items start at full scale, so charms with no charm script keep their stats", [
        required(S + "common/item_instance.cpp",
                 r"m_scaling = true;\s*(?://[^\n]*\s*)*if \(m_exp == 0\) \{\s*m_exp = 10000;\s*\}\s*ScaleItem\(\);"),
    ]),
    ("F132", "SoD hard mode scales a boss from its own max HP once per spawn", [
        absent(Q + "lua_modules/sod_raids.lua", r"math\.floor\(mob:GetMaxHP\(\) \* \(mult or 1\.5\)\)"),
        required(Q + "lua_modules/sod_raids.lua", r'GetEntityVariable\("sod_hard_base_hp"\)'),
    ]),
    ("F133", "Fork SQL lets seven items load the item-id scripts written for them", [
        exists(S + "utils/sql/fork/2026_12_16_item_script_ids.sql"),
        required(S + "utils/sql/fork/2026_12_16_item_script_ids.sql", r"SET `scriptfileid` = 0"),
        # second pass: only the release (id, scriptfileid) pairs, so a local mapping is kept
        required(S + "utils/sql/fork/2026_12_16_item_script_ids.sql", r"\(`id` = 87292 AND `scriptfileid` = 32767\)"),
        absent_raw(S + "utils/sql/fork/2026_12_16_item_script_ids.sql", r"SET `scriptfileid` = 0\s*WHERE `scriptfileid` <> 0"),
    ] + [
        review_if_missing(Q + "global/items/%d.lua" % i,
                          "upstream removed global/items/%d.lua: drop item %d from F133's SQL" % (i, i))
        for i in (37950, 37951, 37952, 37953, 87185, 87292, 88283)
    ] + [
        review_if_present([Q + "global/items/script_%d.*" % s for s in (6782, 14939, 23544, 32767)], r"\S",
                          "upstream added a script_<id> file for an item F133 sends to its item-id script; "
                          "decide which script those items should use"),
    ]),
    ("F134", "Revered Impressions credits the cockatrice feather step (activity 3)", [
        absent(Q + "dreadlands/a_petrifier_cockatrice.lua", r"UpdateTaskActivity\(5787,\s*31\b"),
        required(Q + "dreadlands/a_petrifier_cockatrice.lua", r"UpdateTaskActivity\(5787,\s*3,\s*1\)"),
    ]),
    ("F135", "New Toxxulia's spires and player script use the globals the zone sets", [
        absent(Q + "toxxulia/player.pl", r"\b(?:nexus|spire|message)_toxxulia\b"),
        exists(Q + "toxxulia/The_Norrath_Spires.lua"),
        required(Q + "toxxulia/The_Norrath_Spires.lua", r'eq\.set_global\("spire_tox"'),
    ]),
    ("F136", "Necropolis bard 1.5 cooldowns are set where player.lua can see them", [
        absent([Q + "necropolis/encounters/vesthon.lua", Q + "necropolis/#Hsagra-s_Shade.lua"],
               r'set_global\("(?:drac|hsagra)_cooldown",\s*"1",\s*0\s*,'),
        required([Q + "necropolis/encounters/vesthon.lua", Q + "necropolis/#Hsagra-s_Shade.lua"],
                 r'set_global\("(?:drac|hsagra)_cooldown", "1", 3, "m20"\)'),
    ]),
    ("F137", "World applies and checks the fork SQL after the migrations on every update check", [
        required(S + "common/database/database_update.cpp", r'#include "fork_data_fixes\.inc"'),
        required(S + "common/database/database_update.cpp", r"bool DatabaseUpdate::ApplyForkDataFixes\(\)"),
        count(S + "common/database/database_update.cpp", r"\n\s*return ApplyForkSchemaFixes\(\) && ApplyForkDataFixes\(\);", 2),
        required(S + "common/database/database_update.cpp", r"TransactionRollbackStrict\("),
        required(S + "world/cli/database_updates.cpp", r"std::exit\(EXIT_FAILURE\)"),
        exists(S + "utils/scripts/generate_fork_data_fixes.py"),
        in_sync(S + "utils/scripts/generate_fork_data_fixes.py",
                "common/database/fork_data_fixes.inc, fork_bot_tables.inc or utils/sql/fork_verify.sql does not match "
                "utils/sql/; run utils/scripts/generate_fork_data_fixes.py"),
        review_if_present(S + "common/database/database_update_manifest*.cpp", r"fork_data_fixes|utils/sql/fork/",
                          "a migration now names the fork SQL; check that it is not applied twice"),
    ]),
    ("F138", "Restore missing pet definitions and Beastlord appearances on database update", [
        required(S + "utils/sql/fork/2026_12_21_pet_definitions.sql", r"INSERT INTO pets \("),
        required(S + "utils/sql/fork/2026_12_21_pet_definitions.sql", r"INSERT INTO pets_beastlord_data"),
        exists("tools/fork_fixtures/sql/test_pet_definitions.py"),
    ]),
    ("F139", "Void loremasters teach only the character's own Rank III lore, and the 25 spells the lists miss", [
        required(P + "NMS_sod_utils.pl", r"sub _sod_rk3_usable"),
        required(P + "NMS_sod_utils.pl", r"next unless _sod_rk3_usable\(\$sid, \$class_bits\);"),
        required(P + "NMS_sod_utils.pl", r"->TrainDiscBySpellID\(\$sid\)"),
        required(P + "NMS_sod_utils.pl", r"%SOD_RK3_MISSED = \("),
    ]),
    ("F140", "Multiclass characters with a caster base class can learn tomes", [
        required(S + "zone/effects.cpp", r"!RuleB\(Custom, MulticlassingEnabled\) &&\s*\(\s*player_class == Class::Wizard"),
        absent(S + "zone/effects.cpp", r"\n\tif \(player_class == Class::Wizard \|\|"),
    ]),
    ("F141", "Underfoot class armor and template recipes", [
        required(S + "utils/sql/fork/2026_12_22_underfoot_armor_recipes.sql", r"INSERT INTO tradeskill_recipe_entries"),
    ]),
    ("F142", "Seeds of Destruction class armor recipes", [
        required(S + "utils/sql/fork/2026_12_22_seeds_armor_recipes.sql", r"INSERT INTO tradeskill_recipe_entries"),
    ]),
    ("F143", "Armor essences and clay have a source", [
        required(S + "utils/sql/fork/2026_12_22_armor_part_drops.sql", r"INSERT INTO global_loot"),
    ]),
    ("F144", "Official loot in the Underfoot raid chests", [
        required(S + "utils/sql/fork/2026_12_22_underfoot_raid_chests.sql", r"INSERT INTO loottable_entries"),
    ]),
    ("F145", "Official loot in the Seeds raid chests", [
        required(S + "utils/sql/fork/2026_12_22_seeds_raid_chests.sql", r"INSERT INTO loottable_entries"),
    ]),
    ("F146", "Crystallos chests have their own loot, and each dragon spawns its own chest", [
        required(S + "utils/sql/fork/2026_12_22_crystallos_raid_chests.sql", r"UPDATE npc_types"),
        absent(Q + "crystallos/446212.lua", r"CHEST = 446267\b"),
        required(Q + "crystallos/446212.lua", r"CHEST = 446266\b"),
        absent(Q + "crystallos/446213.lua", r"CHEST = 446268\b"),
        required(Q + "crystallos/446213.lua", r"CHEST = 446267\b"),
    ]),
    ("F147", "The Rank I spells nothing gave out are sold", [
        required(S + "utils/sql/fork/2026_12_22_missing_spell_vendors.sql", r"INSERT INTO merchantlist"),
    ]),
    ("F148", "Kalim`Kar the Gold trades runes for level 71 to 75 Rank III spells", [
        required(Q + "ashengate/406000.pl", r"my \$RUNE = 52676;"),
        review_if_present([Q + "ashengate/Kalim`Kar_the_Gold.*", Q + "ashengate/406000.lua", Q + "ashengate/v2*/406000.*"], r"\S",
                          "upstream added its own script for Kalim`Kar the Gold; keep one"),
    ]),
    ("F149", "Holdegar Bairdun opens Trade-In Gems", [
        required(Q + "brellsrest/480104.pl", r"SummonItem\(\$gem \+ 6000\)"),
        review_if_present([Q + "brellsrest/#Holdegar_Bairdun.*", Q + "brellsrest/480104.lua"], r"\S",
                          "upstream added its own script for Holdegar Bairdun; keep one"),
    ]),
    ("F150", "Imported recipes have their containers", [
        required(S + "utils/sql/fork/2026_12_22_recipe_containers.sql", r"SELECT 1790000000 \+ 10 \* \(r\.id - 927865\)"),
    ]),
    ("F151", "The missing crafting ingredients have a source", [
        required(S + "utils/sql/fork/2026_12_22_crafting_ingredients.sql", r"INSERT INTO global_loot"),
        exists("tools/fork_fixtures/sql/test_level85_content.py"),
    ]),
    ("F152", "Imported items are not taken for item tiers in a combine", [
        required(S + "zone/tradeskills.cpp", r"item_id >= 3000000"),
        absent(S + "zone/tradeskills.cpp", r"BagSlots >= 10\) \? inst->GetItem\(\)->ID : inst->GetItem\(\)->ID % 1000000"),
    ]),
    ("F153", "Swarm pets, wards and familiars of the higher AA ranks have a definition", [
        required(S + "utils/sql/fork/2026_12_22_swarm_pet_definitions.sql", r"INSERT INTO pets \("),
        required(Q + "global/a_holy_ward.lua", r"\[1520001725\] = 12708"),
        required([Q + "global/a_nature_ward.lua", Q + "global/an_ancestor_ward.lua"], r"\[15200017\d\d\] = 4795"),
        required(Q + "global/an_arcane_ward.lua", r"\[1520001742\] = 4841"),
        required(Q + "global/an_elemental_horde.lua", r"ChangeTexture"),
        exists("tools/fork_fixtures/sql/test_swarm_pets.py"),
        exists("tools/fork_fixtures/lua/test_swarm_pets.lua"),
        review_if_present(S + "common/database/database_update_manifest*.cpp", r"'mageSwarm3'|pet_overhaul",
                          "upstream now ships its pet overhaul itself; compare it with F153 and retire what it covers"),
    ]),
    ("F154", "World makes up the table changes the database release lacks", [
        required(S + "common/database/database_update.cpp", r"bool DatabaseUpdate::ApplyForkSchemaFixes\(\)"),
        required(S + "common/database/fork_schema_fixes.h", r"CREATE TABLE `merchantlist_temp`"),
        required(S + "common/database/fork_schema_fixes.h", r"CHANGE COLUMN `spellid` `spell_id`"),
        required(S + "common/database/fork_schema_fixes.h", r"MODIFY COLUMN `walkspeed` float"),
        exists("tools/fork_fixtures/cpp/test_schema_fixes.cpp"),
        review_if_present([S + "common/database/database_update_manifest.cpp",
                           S + "common/database/database_update_manifest_custom.cpp"],
                          r"(?<!SHOW )CREATE TABLE (?:IF NOT EXISTS )?`?merchantlist_temp",
                          "a migration now creates merchantlist_temp; retire that part of F154"),
        review_if_present(S + "common/database/database_update_manifest_custom.cpp",
                          r"ALTER TABLE `?spell_buckets|MODIFY COLUMN `?walkspeed",
                          "a custom migration now changes spell_buckets or npc_types.walkspeed; retire that part of F154"),
    ]),
    ("F155", "The 23 unused task copies the server cannot reward are off", [
        required(S + "utils/sql/fork/2026_12_22_unused_task_copies.sql", r"UPDATE tasks\s+SET enabled = 0"),
        exists("tools/fork_fixtures/sql/test_unused_task_copies.py"),
        review_if_present(S + "common/reward_selection.h", r"enum class RewardType[^}]*=\s*6\b",
                          "the server now knows reward type 6; switch the F155 tasks on again (FORK_FIXES.md)"),
        review_if_present([ALL_LUA] + ALL_PERL,
                          r"\b92(?:017[5-7]|018[12]|019[0145689]|020[4-8]|021[6-9]|022[01])\b",
                          "a script now offers one of the F155 tasks; switch them on again (FORK_FIXES.md)"),
    ]),
    ("F156", "Switching bots on sets up their tables, and switching them off holds", [
        required(S + "common/database/database_update.cpp", r'#include "fork_bot_tables\.inc"'),
        required(S + "common/database/database_update.cpp",
                 r"if \(RuleB\(Bots, Enabled\) && !CreateBotTables\(\)\) \{\s*return false;\s*\}\s*auto v = GetDatabaseVersions\(\);"),
        required(S + "world/cli/bots_enable.cpp", r"->CheckDbUpdates\(\)"),
        absent(S + "world/cli/bots_enable.cpp", r"SourceSqlFromUrl"),
        required(S + "world/world_boot.cpp",
                 r'!RuleB\(Bots, Enabled\) && database\.DoesTableExist\("bot_data"\) && RuleValuesRepository::GetWhere\('),
        required(S + "common/database/database_update_manifest_bots.cpp", r"key_name = 'name'\""),
        absent(S + "common/database/database_update_manifest_bots.cpp", r'\.condition = ""'),
        exists("tools/fork_fixtures/cpp/test_bot_tables.cpp"),
        review_if_present([S + "common/**/*.cpp", S + "world/**/*.cpp"], r"bot_tables_bootstrap",
                          "the server now names the bot table script itself; check that F156 is still needed"),
    ]),
    ("F157", "Zones that stop together all keep their state", [
        required(S + "zone/zone_save_state.cpp", r"SET TRANSACTION ISOLATION LEVEL READ COMMITTED"),
        required(S + "zone/zone_save_state.cpp", r"failure = ReplaceZoneState\("),
        exists("tools/fork_fixtures/cpp/test_zone_save.cpp"),
        review_if_present(S + "zone/zone_save_state.cpp", r"\b1213\b|[Dd]eadlock",
                          "upstream now handles save collisions; keep one of the two (F157)"),
    ]),
    ("F158", "Deleting a bot deletes that bot, completely, and nobody else's things", [
        absent(S + "zone/bot.cpp", r"bool Bot::DeletePet\(\)\s*\{\s*return false;"),
        required(S + "zone/bot.cpp", r"~Rollback\(\) \{ database\.TransactionRollbackStrict\(\); \}"),
        absent(S + "zone/bot_database.cpp", r"BotInventoriesRepository::DeleteOne\(database, bot_id\)"),
        absent(S + "zone/bot_database.cpp", r"BotPetInventoriesRepository::DeleteOne\(database, saved_pet_index\)"),
        required(S + "zone/bot_database.cpp", r"BotInventoriesRepository::TableName\(\), bot_id\s*\)\)\.Success\(\)"),
        required(S + "zone/bot_database.cpp", r"return BotDataRepository::DeleteOne\(database, bot_id\) == 1;"),
        exists("tools/fork_fixtures/cpp/test_bot_delete.cpp"),
        review_if_present(S + "zone/bot_persistence.h", r"SavePetSnapshots = true",
                          "bots' pets are saved now; check that a deleted bot takes its saved pet along (F158)"),
    ]),
    ("F159", "A mercenary liaison stands in the Bazaar", [
        required(S + "utils/sql/fork/2026_12_26_bazaar_merc_liaison.sql", r"INSERT INTO npc_types"),
        exists("tools/fork_fixtures/sql/test_bazaar_merc_liaison.py"),
        review_if_present(P + "NMS_progression_utils.pl", r"'bazaar'\s*=>",
                          "the progression now gates the Bazaar, so its liaison is not there from the start (F159)"),
    ]),
]


def expand(paths):
    """Paths for a check. Wildcards skip retired content: glob already skips
    hidden folders such as .disabled/, and folders named *.DISABLED are dropped
    too, since the server never loads them."""
    if isinstance(paths, str):
        paths = [paths]
    out = []
    for p in paths:
        full = os.path.join(ROOT, p)
        if any(ch in p for ch in "*?["):
            out.extend(f for f in sorted(glob.glob(full, recursive=True))
                       if not any(part.endswith(".DISABLED") for part in rel(f).split("/")))
        else:
            out.append(full)
    return out


_cache = {}
_code_cache = {}


def code_only(path):
    """File text with comments removed (approximately), so a fix's own comment
    that quotes the old call does not count as the bug coming back."""
    if path not in _code_cache:
        text = read(path)
        if text is not None:
            if path.endswith(".lua"):
                text = re.sub(r"--\[(=*)\[.*?\]\1\]", "", text, flags=re.S)
                text = re.sub(r"--[^\n]*", "", text)
            elif path.endswith((".pl", ".pm")):
                text = re.sub(r"(?m)(^|[ \t;])#[^\n]*", r"\1", text)
            elif path.endswith((".cpp", ".h", ".c")):
                text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
                text = re.sub(r"//[^\n]*", "", text)
            elif path.endswith(".bat"):
                text = re.sub(r"(?im)^\s*rem\b[^\n]*", "", text)
        _code_cache[path] = text
    return _code_cache[path]


def read(path):
    if path not in _cache:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                _cache[path] = fh.read()
        except OSError:
            _cache[path] = None
    return _cache[path]


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def run_check(check):
    """Return (state, detail). state: ok | regressed | changed | gone | review."""
    kind, target, arg = check
    if kind in ("absent", "absent_raw"):
        hits = []
        for f in expand(target):
            text = code_only(f) if kind == "absent" else read(f)
            if text is not None and re.search(arg, text):
                hits.append(rel(f))
        return ("regressed", "bug pattern found in: " + ", ".join(hits[:8])) if hits else ("ok", "")
    if kind in ("present", "required"):
        files = expand(target)
        gone = [rel(f) for f in files if read(f) is None]
        if gone:
            return ("gone", "missing file(s): " + ", ".join(gone))
        lacking = [rel(f) for f in files if not re.search(arg, read(f))]
        if lacking and kind == "required":
            return ("regressed", "the added code is missing from: " + ", ".join(lacking[:8]))
        return ("changed", "our edit is not in: " + ", ".join(lacking[:8])) if lacking else ("ok", "")
    if kind == "missing":
        f = expand(target)[0]
        return ("regressed", rel(f) + " is back") if os.path.exists(f) else ("ok", "")
    if kind == "exists":
        f = expand(target)[0]
        return ("ok", "") if os.path.exists(f) else ("gone", rel(f) + " was removed")
    if kind == "count":
        f = expand(target)[0]
        text = read(f)
        if text is None:
            return ("gone", rel(f) + " was removed")
        pattern, n = arg
        found = len(re.findall(pattern, text))
        return ("ok", "") if found == n else ("regressed", f"{rel(f)}: expected {n} match(es), found {found}")
    if kind == "review_if_missing":
        f = expand(target)[0]
        return ("ok", "") if os.path.exists(f) else ("review", arg)
    if kind == "review_if_unused":
        module, note = arg
        pat = re.compile(r"require\s*\(?\s*[\"']" + re.escape(module) + r"[\"']")
        used = any(pat.search(read(f) or "") for f in expand(target))
        return ("ok", "") if used else ("review", note)
    if kind == "review_if_present":
        pattern, note = arg
        hits = [rel(f) for f in expand(target) if re.search(pattern, code_only(f) or "")]
        return ("review", note + " (" + ", ".join(hits) + ")") if hits else ("ok", "")
    if kind == "in_sync":
        f = expand(target)[0]
        if not os.path.exists(f):
            return ("gone", rel(f) + " was removed")
        r = subprocess.run([sys.executable, f, "--check"], capture_output=True, text=True)
        out = (r.stdout + r.stderr).strip().splitlines()
        return ("ok", "") if r.returncode == 0 else ("regressed", arg + ": " + (out[-1] if out else "check failed"))
    if kind == "same_match":
        pattern, note = arg
        seen = {}
        for f in expand(target):
            text = code_only(f)
            if text is None:
                return ("gone", rel(f) + " was removed")
            m = re.search(pattern, text)
            seen[rel(f)] = re.sub(r"\s+", " ", m.group(0)).strip() if m else None
        if None in seen.values() or len(set(seen.values())) > 1:
            return ("review", note)
        return ("ok", "")
    raise ValueError(kind)


RANK = {"ok": 0, "review": 1, "changed": 2, "gone": 3, "regressed": 4}
LABEL = {"ok": "OK", "review": "REVIEW", "changed": "CHANGED", "gone": "FILE GONE", "regressed": "REGRESSED"}


def fix_files(checks):
    """Explicit (non-recursive) paths named by a fix's checks. Recursive
    patterns (**) would name the whole tree; the files those fixes changed
    come from the Fork-Fix commits instead (files_by_fix), and --since adds
    every changed file, so --syntax still parses them."""
    files = set()
    for kind, target, _ in checks:
        if kind == "review_if_unused":
            continue
        targets = [target] if isinstance(target, str) else target
        for t in targets:
            if "**" in t:
                continue
            for f in expand(t):
                files.add(rel(f))
    return files


def files_by_fix():
    """Map file -> fix ids from this fork's fix commits (trailer "Fork-Fix: Fnn")."""
    try:
        out = subprocess.run(
            ["git", "-C", ROOT, "log", "--grep=^Fork-Fix: ", "--name-only", "--format=@@%B@@"],
            capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    mapping = {}
    parts = out.split("@@")
    # parts: ["", body1, files1, body2, files2, ...]
    for i in range(1, len(parts) - 1, 2):
        ids = re.findall(r"(?m)^Fork-Fix:\s*(.+)$", parts[i])
        ids = [x for line in ids for x in line.split()]
        for f in parts[i + 1].split("\n"):
            f = f.strip()
            if f:
                mapping.setdefault(f, set()).update(ids)
    return mapping


def changed_since(rev):
    try:
        # compare REV with the working tree, so this also works mid-merge
        out = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", rev],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"could not diff against {rev}: {exc}", file=sys.stderr)
        return None
    return set(line.strip() for line in out.splitlines() if line.strip())


def syntax_targets(named, by_fix, touched):
    """Lua/Perl files to parse: the files the checks name, every file a
    Fork-Fix commit changed and, with --since, every file changed since REV.
    Only files that still exist are parsed."""
    files = set(named) | set(by_fix) | set(touched or ())
    return sorted(f for f in files
                  if f.endswith((".lua", ".pl")) and os.path.isfile(os.path.join(ROOT, f)))


def syntax_check(files):
    """Return (problems, skipped, parsed, tools). A file that could not be
    checked (no parser on PATH, or a Perl module it uses is not installed)
    is listed as skipped, never counted as parsed."""
    luac = next((shutil.which(n) for n in ("luac5.1", "luac", "luajit") if shutil.which(n)), None)
    perl = shutil.which("perl")
    problems, skipped, parsed = [], [], 0
    lua_files = [f for f in files if f.endswith(".lua")]
    perl_files = [f for f in files if f.endswith(".pl")]
    if lua_files and not luac:
        skipped.append(f"{len(lua_files)} Lua file(s): no luac5.1, luac or luajit on PATH")
    if perl_files and not perl:
        skipped.append(f"{len(perl_files)} Perl file(s): perl is not on PATH")
    for f in lua_files if luac else ():
        full = os.path.join(ROOT, f)
        cmd = [luac, "-bl", full] if luac.endswith("luajit") else [luac, "-p", full]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            problems.append(f"{f}: {(r.stderr or r.stdout).strip()[:200]}")
        else:
            parsed += 1
    for f in perl_files if perl else ():
        full = os.path.join(ROOT, f)
        r = subprocess.run([perl, "-c", full], capture_output=True, text=True, cwd=os.path.dirname(full))
        missing_module = re.search(r"Can't locate (\S+)", r.stderr)
        if "syntax OK" in r.stderr:
            parsed += 1
        elif missing_module:
            skipped.append(f"{f}: needs {missing_module.group(1)}, which is not installed")
        else:
            problems.append(f"{f}: {r.stderr.strip()[:200]}")
    tools = ", ".join(t for t in (luac and os.path.basename(luac), perl and "perl") if t) or "none found"
    return problems, skipped, parsed, tools


def run_fixtures():
    """Run tools/fork_fixtures/run_fixtures.py; return (failed, output)."""
    runner = os.path.join(ROOT, "tools", "fork_fixtures", "run_fixtures.py")
    if not os.path.isfile(runner):
        return False, "SKIPPED    tools/fork_fixtures/run_fixtures.py is missing"
    r = subprocess.run([sys.executable, runner], capture_output=True, text=True)
    return r.returncode != 0, (r.stdout + r.stderr).rstrip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", metavar="REV", help="list fixed files changed since REV (working tree included)")
    ap.add_argument("--syntax", action="store_true",
                    help="parse fixed Lua/Perl files (and, with --since, every changed one) with luac/perl if installed")
    ap.add_argument("--fixtures", action="store_true", help="also run the behavior fixtures in tools/fork_fixtures")
    args = ap.parse_args()

    worst = "ok"
    failed = False
    all_files = set()
    by_fix = {}
    touched = None
    print(f"Checking fork fixes in {ROOT}\n")
    for fid, title, checks in FIXES:
        results = [run_check(c) for c in checks]
        state = max((r[0] for r in results), key=RANK.get)
        worst = max(worst, state, key=RANK.get)
        print(f"{LABEL[state]:10} {fid}  {title}")
        for st, detail in results:
            if st != "ok" and detail:
                print(f"{'':14}- {detail}")
        all_files |= fix_files(checks)

    if args.since or args.syntax:
        by_fix = files_by_fix()
    if args.since:
        touched = changed_since(args.since)
        if touched is not None:
            known = set(by_fix) | all_files
            hit = sorted(known & touched)
            print(f"\nFixed files changed since {args.since}: {len(hit)}"
                  + ("" if by_fix else " (no Fork-Fix commits found; using paths named in the checks)"))
            for f in hit:
                tags = " ".join(sorted(by_fix.get(f, [])))
                print(f"  {f}" + (f"  [{tags}]" if tags else ""))

    if args.syntax:
        targets = syntax_targets(all_files, by_fix, touched)
        problems, skipped, parsed, tools = syntax_check(targets)
        print(f"\nSyntax check ({tools}): {len(targets)} file(s), {parsed} parsed, "
              f"{len(problems)} problem(s), {len(skipped)} skipped")
        for p in problems:
            print(f"  PROBLEM  {p}")
        for s in skipped:
            print(f"  SKIPPED  {s}")
        if problems:
            failed = True

    if args.fixtures:
        fixtures_failed, output = run_fixtures()
        print("\nBehavior fixtures (tools/fork_fixtures):")
        print("\n".join("  " + line for line in output.splitlines()))
        if fixtures_failed:
            failed = True

    print("\nSee FORK_FIXES.md for what each fix does and how to resolve a non-OK status.")
    return 1 if worst == "regressed" or failed else 0


if __name__ == "__main__":
    sys.exit(main())

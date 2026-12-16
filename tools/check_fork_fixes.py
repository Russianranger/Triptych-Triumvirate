#!/usr/bin/env python3
"""Check that this fork's own bug fixes survived an upstream merge.

Run from anywhere after merging saltamontes5k/Triptych-Triumvirate:

    python3 tools/check_fork_fixes.py                # status of every fix
    python3 tools/check_fork_fixes.py --since HEAD~1 # also list fixed files the merge touched
    python3 tools/check_fork_fixes.py --syntax       # also parse changed Lua/Perl if luac/perl exist

Each fix in FORK_FIXES.md has an entry below. Status meanings:

  OK          the fix is in place
  REGRESSED   the bug pattern is back (or a deleted file returned): reapply the fix
  CHANGED     the bug is gone but our edit is not there: upstream probably fixed it
              its own way, so keep theirs and drop our entry (avoid a duplicate fix)
  REVIEW      something around the fix changed upstream; read the note
  FILE GONE   upstream removed the file; check whether the fix is still needed

Exit status is 1 if anything REGRESSED, else 0. Standard library only.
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


ALL_LUA = Q + "**/*.lua"
ALL_PERL = [Q + "**/*.pl", P + "*.pl"]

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
    ("F05", "Librarian Hemfar: removed the ID script that shadowed #Librarian_Hemfar.pl", [
        missing(Q + "crescent/394227.pl"),
        exists(Q + "crescent/#Librarian_Hemfar.pl"),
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
    ]),
    ("F16", "Lua arcade modules parse again", [
        absent(Q + "lua_modules/arcade.lua", r"(?m)^\s*obj\[field\] = from,"),
        absent(Q + "lua_modules/arcade_games/*.lua", r"escape = function\(g\) g\.you and|:GetClassID\("),
    ]),
    ("F17", "attack.cpp: Speed of the Knight rank lookup", [
        absent(S + "zone/attack.cpp", r"sotk_rank_base1_map\[i\]\[2\]"),
        absent(S + "zone/attack.cpp", r"GetAlternateAdvancementAbility\(203\)->GetMaxLevel\(this\)"),
    ]),
    ("F18", "effects.cpp: PBAE cap used the function name IsDetrimentalSpell", [
        absent(S + "zone/effects.cpp", r"(?m)^\s*IsDetrimentalSpell &&\s*$"),
    ]),
    ("F19", "client_packet.cpp: augment type check compared a bool with -1", [
        absent(S + "zone/client_packet.cpp", r"IsAugmentSlotAvailable\([^;]*\)\) != -1"),
    ]),
    ("F20", "bot pickpocket: skill and chance were bool", [
        absent(S + "zone/bot_commands/pickpocket.cpp", r"bool\s+steal_(skill|chance)"),
    ]),
    ("F21", "Windows build scripts find CMake/MSBuild", [
        absent(BATS, r'(?m)^"C:\\Program Files\\Microsoft Visual Studio\\18\\'),
    ]),
    ("F22", "Easter egg crack: DeleteItemInInventory took 4 args", [
        absent(Q + "global/global_player.pl", r"DeleteItemInInventory\(\$slot_id, 0, 1, 1\)"),
        present(Q + "global/global_player.pl", r"DeleteItemInInventory\(\$slot_id, 0, 1\)"),
    ]),
    ("F23", "Lua scripts called Perl's quest:: API as quest.*", [
        absent(ALL_LUA, r"(?<![\w.:])quest\.\w+\s*\("),
        present(Q + "crescent/player.lua", r"e\.self:SummonItem\(57974\)"),
    ]),
    ("F24", "instance_version constants loaded for the zone script_init files", [
        required(Q + "global/script_init.lua", r'require\("constants/instance_versions"\)'),
    ]),
    ("F25", "PoN hedge trial reset timer name", [
        absent(Q + "ponightmare/#Thelin_Poxbourne.lua", r'set_timer\("Ready Trigger"'),
        present(Q + "ponightmare/#Thelin_Poxbourne.lua", r'set_timer\("Reset Trigger"'),
    ]),
    ("F26", "Majestic Mansion door / clicky items: e.self and e.owner, not e.other", [
        absent([Q + "mechanotus/player.lua", Q + "global/items/100085.lua", Q + "global/items/88283.lua",
                Q + "global/items/9920004.lua"], r"\be\.other\b"),
    ]),
    ("F27", "Soke of Storms: HP event armed, challenger found on the hate list", [
        absent(Q + "potactics/Soke_of_Storms.lua", r"not e\.other or not e\.other:IsClient\(\)"),
        present(Q + "potactics/Soke_of_Storms.lua", r"set_next_hp_event\(10\)"),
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
    ("F38", "Turn-in money requirements (gameplay)", [
        absent([Q + "poknowledge/Borik_Darkanvil.lua", Q + "qeytoqrg/Baobob_Miller.lua", Q + "qeytoqrg/Chanda_Miller.lua"],
               r"\b(platinum|gold|silver|copper)\s*==\s*\d+\s*\}"),
    ]),
    ("F39", "Halls of Honor alternate access (gameplay)", [
        required(Q + "povalor/Grenic_Drere.lua", r'SetAccountBucket\("pop\.alt\.hohonora"'),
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
    ("F44", "Shroud AA preview null guard", [
        required(S + "common/shroud/aa_preview.h", r"if \(!display\) continue;"),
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
    ("F56", "Plane of Hate (hateplaneb) loads the Innoruuk encounter", [
        required(Q + "hateplaneb/script_init.lua", r"eq\.load_encounter\(['\"]inny['\"]\)"),
    ]),
    ("F57", "Tower of Frozen Shadow ports only player group members", [
        absent(Q + "frozenshadow/player.lua", r"GetMember\(i\):CastToClient\(\)"),
        required(Q + "frozenshadow/player.lua", r"mob_v:IsClient\(\)"),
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
    ]),
    ("F67", "Gunthak skeletons resolve the killer and test the Millius flags", [
        absent([Q + "gunthak/a_deadly_skeletal_sailor.lua", Q + "gunthak/a_savage_skeletal_sailor.lua", Q + "gunthak/a_vicious_skeleton.lua"], r"e\.other:CastToClient\(\)"),
        required(Q + "gunthak/a_deadly_skeletal_sailor.lua", r'GetGlobal\("Millius_Cleric"\) == "1"'),
        required(Q + "gunthak/a_savage_skeletal_sailor.lua", r'GetGlobal\("Millius_Cleric"\) == "1"'),
        required(Q + "gunthak/a_vicious_skeleton.lua", r'GetGlobal\("Millius_Cleric"\) == "1"'),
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
        required([Q + "lavastorm/27097.lua", Q + "lavastorm/27098.lua", Q + "lavastorm/v1/Chieftain_Relae_Aderi.lua", Q + "lavastorm/v1/Commander_Zaerr_Ty-Dar.lua"], r"item_lib\.check_turn_in\(e\.trade, \{item1 = item_id\}\)"),
    ]),
    ("F71", "Wraithguard Heimgul takes the marks; flag per character", [
        absent(Q + "valdeholm/Wraithguard_Heimgul.pl", r"valdeholm_bypass_heimgul_\$userid"),
        required(Q + "valdeholm/Wraithguard_Heimgul.pl", r"check_handin\(\\%itemcount, 67999 => 3\)"),
    ]),
    ("F72", "Portal of War takes one of each fragment", [
        required(Q + "steppes/#Portal_of_War.pl", r"check_handin\(\\%itemcount, 87206 => 1, 87207 => 1, 87208 => 1\)"),
    ]),
    ("F73", "Archarcanist Kirstmycl takes and counts each key once", [
        required(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r"check_handin\(\\%itemcount, \$key_id => 1\)"),
        required(Q + "kattacastrum/Archarcanist_Kirstmycl.pl", r"portal_keyset_"),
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
    ("F98", "Krepp the Augurer takes five tin ore", [
        absent(Q + "powar/Krepp_the_Augurer.lua", r"item5\s*=\s*TIN"),
        present(Q + "powar/Krepp_the_Augurer.lua", r"eq\.handin\(\{ \[TIN\] = 5 \}\)"),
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
]


def expand(paths):
    if isinstance(paths, str):
        paths = [paths]
    out = []
    for p in paths:
        full = os.path.join(ROOT, p)
        if any(ch in p for ch in "*?["):
            out.extend(sorted(glob.glob(full, recursive=True)))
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
    raise ValueError(kind)


RANK = {"ok": 0, "review": 1, "changed": 2, "gone": 3, "regressed": 4}
LABEL = {"ok": "OK", "review": "REVIEW", "changed": "CHANGED", "gone": "FILE GONE", "regressed": "REGRESSED"}


def fix_files(checks):
    """Explicit (non-recursive) paths named by a fix's checks."""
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


def syntax_check(files):
    luac = next((shutil.which(n) for n in ("luac5.1", "luac", "luajit") if shutil.which(n)), None)
    perl = shutil.which("perl")
    problems = []
    for f in sorted(files):
        full = os.path.join(ROOT, f)
        if not os.path.exists(full):
            continue
        if f.endswith(".lua") and luac:
            cmd = [luac, "-bl", full] if luac.endswith("luajit") else [luac, "-p", full]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                problems.append(f"{f}: {(r.stderr or r.stdout).strip()[:200]}")
        elif f.endswith(".pl") and perl:
            r = subprocess.run([perl, "-c", full], capture_output=True, text=True, cwd=os.path.dirname(full))
            if "syntax OK" not in r.stderr and "Can't locate" not in r.stderr:
                problems.append(f"{f}: {r.stderr.strip()[:200]}")
    tools = ", ".join(t for t in (luac and os.path.basename(luac), perl and "perl") if t) or "none found"
    return problems, tools


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", metavar="REV", help="list fixed files changed since REV (working tree included)")
    ap.add_argument("--syntax", action="store_true", help="parse fixed Lua/Perl files with luac/perl if installed")
    args = ap.parse_args()

    worst = "ok"
    all_files = set()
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

    if args.since:
        touched = changed_since(args.since)
        if touched is not None:
            by_fix = files_by_fix()
            known = set(by_fix) | all_files
            hit = sorted(known & touched)
            print(f"\nFixed files changed since {args.since}: {len(hit)}"
                  + ("" if by_fix else " (no Fork-Fix commits found; using paths named in the checks)"))
            for f in hit:
                tags = " ".join(sorted(by_fix.get(f, [])))
                print(f"  {f}" + (f"  [{tags}]" if tags else ""))

    if args.syntax:
        problems, tools = syntax_check(all_files)
        print(f"\nSyntax check ({tools}): {'no problems' if not problems else str(len(problems)) + ' problem(s)'}")
        for p in problems:
            print(f"  {p}")
        if problems:
            worst = "regressed"

    print("\nSee FORK_FIXES.md for what each fix does and how to resolve a non-OK status.")
    return 1 if worst == "regressed" else 0


if __name__ == "__main__":
    sys.exit(main())

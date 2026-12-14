# Fork fixes on top of upstream

These are bug fixes this fork carries on top of
`saltamontes5k/Triptych-Triumvirate` (integrated through `bdf5c716`). Almost all of
them fix upstream code, so an upstream merge can either bring the bug back or fix it
a second, different way. Keep this file and `tools/check_fork_fixes.py` in step.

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
duplicates show up. `--syntax` also parses them with `luac`/`perl` when installed.
When a fix here is accepted upstream, drop it from both files.

## Fixes

| ID | Where | Problem | Fix |
|----|-------|---------|-----|
| F01 | 9 SoD raid controllers (`bertoxtemple/478730`, `discord/478734-6`, `discordtower/478737`, `korascian/478739`, `oceangreenhills/478738`, `oldkithicor/478731`, `rathechamber/478733`) | Two comment lines added with v464 hard mode had no `--`, so the scripts failed to load: no chest loot event, lockout or achievement credit. | Added `--`. |
| F02 | `lua_modules/rof2_tss_vergalid_access.lua` | `return true` followed by more code is a Lua syntax error; `sunderock/player.lua` and `403095.lua` load this module, so Sunderock Springs' player script and Kazzar failed too. | `do return true end` (the six-member check below stays disabled, as intended). |
| F03 | `lua_modules/translocators.lua` (new) | `butcher/#Translocator_Fithop`, `_Gethia`, `_Stumpeh` require a module that was never shipped, so they were silent (and their `.pl` twins never run). | Added the module: hail text, travel on "travel to X", Timorous Deep gated on RoK like the Perl version. |
| F04 | `katta/Archarcanist_Kirstmycl.pl` | `quest::taskcomplete` does not exist: the keys were consumed, then the script died. | `quest::completetask`. |
| F05 | `crescent/394227.pl` (deleted) | Same NPC as `#Librarian_Hemfar.pl`; files named by ID win, and this one called plugins that do not exist, so Hemfar never answered and the Charm of Lore was stuck. `#Librarian_Hemfar.pl` already has everything it did. | Deleted. |
| F06 | `plugins/NMS_sod_utils.pl` | SoD Rank III "reclaim" called `GetNextAvailableSpellBookSlot` (the C++ name). | `GetFreeSpellBookSlot` (the Perl name). |
| F07 | 19 `frostcrypt/6002xx.pl`, `ashengate/600206.pl` | `$npc->SetSpecialAttacks(...)` and `$m->SetNextHPEvent(...)` do not exist in Perl; handlers died right after their shouts. | `NPCSpecialAttacks("F"/"R"/"RF", 0, 0)` (reset 0 keeps DB abilities); dropped the redundant `SetNextHPEvent` (Haevnar's own timer handles 70%) and the "silence" call (no such ability). |
| F08 | 27 GoD arena scripts (21 `riwwi`, 5 `tacvi/encounters`, `ikkinz/Altar_Overseer.lua`) | `IsClient() and a or b or c` lets pets, bots and mercs through, then calls player-only functions on them (undefined behaviour, can crash the zone; Riwwi also wiped the boss's hate). | `IsClient() and (a or b or c)`. |
| F09 | `riwwi/#Pixtt_Master_Hviqu.lua` | Second `event_spawn` replaced the first, so the 40% enrage was never set. | Merged them. |
| F10 | `potimeb/223229.lua`, `223230.lua` | Rallos Zek add fix called `GetMobByNpcTypeId` (binding is `...ID`), so the add still never joined. | Fixed case. |
| F11 | `guildhall/player.pl` (does not run) | `player.lua` still takes priority (upstream's comment says it was removed). If it ever runs, its portal to Iceclad used z -664, it treated `GuildID()==0` as "no guild" (it is 0xFFFFFFFF), and its `IncrementAA` grants would stack on `plugin::GrantClassesAA`, which already runs on every zone-in. | `player.lua` kept live. Fixed z (-17), used `IsInAGuild()`, made the AA grant return early, and noted all of this in the header. |
| F12 | `dreadlands/player.pl` -> `player_v2.pl` | `player.lua` hid this per-member FSoV gate for the Fabled Gorenaire instance (the Sage only checks the requester). | Renamed: `player_v2.pl` is checked before `player.lua`, for version 2 only. |
| F13 | 7 `Magus_*.lua` (abysmal, butcher, ecommons, everfrost, natimbi, nro, sro), `lua_modules/nms_progression.lua` | The live Lua magi skipped the GoD check their `.pl` twins had; players were sent, then bounced to the Bazaar by the global zone-in check. | Added `prog.gate_travel(e.other, "GoD")` before Nedaria/Natimbi. `nms_progression` gained `gate_travel` and now reads seasonal progress the way `plugin::GetProgressFlag` does (this also fixes the other Lua gates for seasonal characters). |
| F14 | Lua API names | Calls the server does not bind. | `eq.ChooseRandom` (Brohan), `SummonItem` (Garadain), `eq.get_qglobals` (Jurmak), `eq.set_timer` (Keldovan; its spawn handler is disabled anyway), `WipeHateList` (Soke of Storms; Aprosis, Commodus, Solusek in Solteris), `ModifyNPCStat("atk", ...)` (Astire, Two Gods), `eq.zone_emote` (Tallon Zek, Grandmaster), `eq.delete_global` (gfaydark, Norrath spires), `eq.depop_with_timer` (Stonebrunt spirit), `GetRaceName` (Guard Mandin), `GetBeard` (Mirror Reflection), `GetMobID(...).valid` (Jaggedpine war), `event_exit` (Acrylia statue), OMM speed record (bad call removed; killer resolved to a player first), and a Lua stand-in for `eq.shared_task_member_count` (Steppes). |
| F15 | Perl API names | Calls the server does not export. | `quest::moveto` (17 Kithicor Halloween NPCs), `quest::exp` (Overthere x2, Tratlan Jowyr), `plugin::return_items` (Crix Tzo-mok), `quest::ze` (oot/player), `Message` (Yendar Starpyre), `quest::say` (Ellen Daleson), a Perl lore-conflict check for Morvain the Diminisher, Meldrath's GM event script (`$entitylist`, `quest:emote`, `GetMobByNpcTypeId`, NPC 16174 for 56174), and `GMMove` in the unused `plugin::FaceBestHeading`. |
| F16 | `lua_modules/arcade.lua`, 5 `arcade_games/*.lua` | Syntax errors and a `GetClassID` call (unused today; the live arcade is Perl). | Fixed so they load if ever wired up. |
| F17 | `zone/attack.cpp` | 1H Paladin/SK "Speed of the Knight" negation compared a rank count with rank ids and read `[i][2]` out of bounds, so it never applied. | Looks up the owned rank and subtracts `[i][1]`. **Gameplay change:** the intended nerf now happens. |
| F18 | `zone/effects.cpp` | `IsDetrimentalSpell &&` (function name, always true) capped beneficial point-blank AEs too. | `is_detrimental_spell` (as stock EQEmu). Only matters if `Spells:PointBlankAOEMaxTargets` is set. |
| F19 | `zone/client_packet.cpp` | Augment check compared a bool with -1, so the server never rejected a wrong-type augment. | Real type/visibility/index check. It skips the "socket empty" test so swapping into a filled socket still works (stock EQEmu rejects that). |
| F20 | `zone/bot_commands/pickpocket.cpp` | Skill and chance were `bool`, so bots never stole platinum or gold. | `uint16`/`int`, as stock EQEmu. |
| F21 | `build_server.bat`, `rebuild_server.bat`, `Release-NMS-Client/build_eqgame_dll.bat` | Hardcoded the VS 2026 (`18`) path; the README says VS 2022. | Try VS 2026, then VS 2022, then PATH. Not tested on Windows from here. |

`ANDROID_TRASC.md`'s sync line was also brought up to `bdf5c716` (documentation only).

## Reviewed and left alone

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
- **580 NPCs with both a `.lua` and a `.pl`.** The `.lua` always wins. Only the pairs
  above had logic in the losing `.pl` that mattered.

# Triptych reliability update

**December 19, 2026** · Branch `fix/triptych-reliability-2026-12` · Base `ae16ef07`

This is a source branch for testing. Stage a complete build on a disposable copy of the profile before upgrading a saved world. Back up the database, binaries, scripts, rules, configuration and client changes as a matching set.

## What changes for players

- A player connecting to a remote PC server needs no client update for the item cache. The size reduction is on the host. The optional Windows client add-on has its own Win32 build.
- The existing TRASC Triptych profile can invoke the new ARM64 programs with its current commands. The deployed server bundle must be replaced. Updating only the quests leaves the new native functions unavailable.
- Item IDs, item tiers, character inventory keys, packet formats and the 20-activity client limit stay the same. Keep each profile's cache separate.
- Bot cooldowns pause while saved offline. An old row holds a process-relative deadline with no recoverable save timestamp. The first load conservatively uses one full recast. The next save stores the remaining milliseconds with bit 31 of the unsigned recast field identifying the format. Recurring saves stop at zero or a negative interval. Manual saves remain available.
- This fork intentionally disables pet-stat writes and pet deletion. That behavior is preserved. The new bot snapshot covers bot data, buffs, timers, stance, settings and enabled blocked buffs. It does not add durable pet snapshots.

## Change map

| Area | Commits | Review focus |
| --- | --- | --- |
| Database and migration safety | `4ecc23cf`, `28666f04`, `a9fc1780`, `bf89a88e` | Claude's literal comparison plus guarded repairs, missing-key checks, strict transactions, backup on pending manual repairs and failure propagation. Review warnings for local or absent content. |
| Task credit and navigation | `45a496c3`, `112f0eae` | Parse mixed comma and pipe item lists once. Resolve zone names and numeric alternatives. Log invalid definitions, configured nav paths, instance versions and fallback. |
| Quest progression | `270c58c4`, `a9fc1780`, `bf89a88e` | Preserve the final objectives, guard trophy grants across six heritages and restore the active Utenka trial. |
| Item cache and startup | `e375fc30`, `d9b8c1f2` | Derive capacity from count and highest ID, reject oversized layouts, stage and reopen a candidate before replacement, check startup status and rebuild the Windows add-on cleanly. The strict item snapshot also runs when `content_db` borrows the main connection (blank `content_database`). |
| Persistence and paid titles | `86e2b245`, `35f06d5f`, `34d84a8c`, `112f0eae` | Roll back failed bot snapshots, persist bucket changes before caching, distinguish completed preloads from misses, record Hemfar receipts before taking artifacts and charge Haliax's fee only on the active vow transition. |
| Regression tests | `65061f9f`, `d9b8c1f2`, `3065e95f`, `d18ecaf0`, `1851cbcc` | CTest propagates failures. The Linux workflow runs on pull requests, pushes to main and manual dispatch. Repository branch protection is unchanged. |

### Progress and content decisions

Lost Lumpling (300034) and Spy Reports (300036) retain their original database rows. The final client slot, 19, tracks a cumulative count and displays the current subgoal. A single event credits at most the remaining amount of that subgoal. Slots 0–18 and completed-task history keep their meaning. No retrospective reward is paid.

| Task | Saved count in slot 19 | Required next event |
| --- | --- | --- |
| Lost Lumpling | 0, 1, 2 | Loot the Tiny Toolkit, deliver it to Jemi, then defeat Veltar. Completion requires 3. |
| Spy Reports | 0–9 | Speak to the engineer, defeat three officers, report back, speak to the gardener, defeat the catapult engineer, loot and deliver the plans, then speak to the tinker. |
| Spy Reports | 10 | Fit one rotational, one advancement and one reversal gear in the same trade with the disabled steamwork. This programs and executes one run. |
| Spy Reports | 11, then 12–31 | Hail the valve inspector and say `ready`. Four waves of five eradicators supply the last 20 kills. Completion requires 32. |

The December release has named loot tables for the ring, work schedule and toolkit without matching lootdrop entries. Spawn scripts supply these quest items only on the matching tables when the item is absent. The work schedule uses the six copies specified in Gearwhir's existing script. Test the intended drop counts and steamwork interaction in game before shipping.

Utenka's numeric Lua script explicitly offers 600272. The snapshot has the giver and 12 training-dummy spawn positions in Crescent Reach. The repair checks both objectives as a pair. The remaining 17 self-dependent starts, 600240–600256, include replaced chains. Leave these alone until script precedence and replacements are verified individually.

Santug no longer offers 612004 because the release starts at activity 5. Existing active characters retain the guarded hand-ins. Restore an authoritative opening with a saved-progress mapping before enabling it again. Of the eight zero-activity definitions, 500179–500181 describe themselves as placeholders. The four Hills tasks 8619 and 8622–8624 lack objectives in this release. Scripts reference Halloween 500219 but the matching objectives are absent. No extra routes, Katta key drops, map geometry or balancing rules were added.

## Results on Linux x86-64

GCC 14.2 built `world`, `zone`, `shared_memory`, `loginserver`, `ucs`, `queryserv` and `eqlaunch` with Lua and Perl enabled. This was a correctness build with optimization and debug information disabled.

| Check | Observed result |
| --- | --- |
| Native suite | 108 tests passed. The runner now returns a nonzero status on failed assertions. |
| Project checks | 137 checks, 762 changed scripts parsed with zero skips, 549 checks in 35 behavior fixtures, and 63 achievement utility tests passed. |
| MariaDB 11.8.9 | On selected tables from the December 1 release, all nine files changed 109 rows and changed zero on repeat under Latin-1, UTF-8 general and UTF-8 UCA 1400. All final verification queries returned zero rows. |
| Failure and preservation | Customized Hemfar and Vrald rows and item 88283's override survived. Missing prerequisites were reported. An injected duplicate-key failure after Vrald's first write left both original rows intact on restart. |
| Resulting tasks | Hemfar has 20 activities and 37 contributions. Vrald has 20 activities ending with the hand-in. All six heritage pairs and Utenka verify. The stock mapping for item 88283 becomes zero. |
| Compiled filter probe | All 7,225 enabled release activity rows parsed. All 387 IDs across 130 comma lists and 290 across 57 pipe lists matched. All 323 named-zone rows and 12 numeric pipe rows resolved. |
| Persistence fixtures | Extracted server functions with a simulated database passed rollback, retry, scoped cache, eviction and failed-write tests. These tests do not exercise a live bot party. |

### Item-cache experiment

The Linux harness used the production publisher, mapping and reader with all release IDs and sentinel fields. Each case checked every populated ID and gap after reopening. This does not compare every gameplay field generated from SQL.

| Input | Rows | Highest ID | File bytes including header | Mismatches |
| --- | ---: | ---: | ---: | ---: |
| Release | 262,960 | 9,921,017 | 390,998,652 | 0 |
| Script mapping only | 262,960 | 9,921,017 | 390,998,652 | 0 |
| Add 10,000 IDs | 272,960 | 10,500,000 | 406,674,584 | 0 |
| Restore release | 262,960 | 9,921,017 | 390,998,652 | 0 |

The release payload fell from about 3,072 MiB to 373 MiB for the tested 1,336-byte record layout. This measures file mapping size. Physical RAM, startup latency, FPS, temperature and battery impact remain unmeasured. Additional native tests fill 10,000 gaps without raising the maximum and exercise malformed indexes, interrupted writes and oversized IDs.

Ordinary item additions need a content update and regeneration. A script-only change can keep both dimensions unchanged, so the supported startup paths rebuild every time. No reuse shortcut relies on row count alone. A new schema, record format or extreme sparse range needs review. Keep the previous cache until the candidate validates. Do not renumber items to fit.

## Reproduction

Run from the repository root with the Linux build prerequisites, Lua 5.1, Perl DBI, CMake, Ninja and a C++20 compiler. The optional revision includes every script changed since that commit.

```sh
bash tools/check_server.sh 8dd1cd0
python3 tools/test_release_repairs.py /path/to/release-peq.sql --mariadbd /usr/sbin/mariadbd
```

The second command imports selected tables from a trusted, unpacked December 1 release into a temporary directory with networking disabled. Use MariaDB 11.8 or later with the tested collations. It needs no credentials or access to a personal profile. The database test runs separately from the pull-request job.

## Deployment and rollback

1. Stop all readers and make a restorable backup of the profile. Use a separate test copy. Stage binaries from one revision with `Release-NMS-Quests`, its Lua modules and `Release-NMS-Plugins`. Include `drakkin_breath.pl` and remove superseded scripts as described in [FORK_FIXES.md](FORK_FIXES.md).
2. On a standalone Linux host run `world database:updates`, inspect verification warnings and then run `shared_memory` synchronously in the profile runtime. Start services only after both succeed. On Windows use `start-servers.bat` after installing the matched x64 server build. The helper checks for running services and waits for both commands. If a backup fails, fix the dump tools or destination first.
3. The [TRASC startup sequence](https://github.com/Russianranger/trasc-server-android/blob/c4d6063f2a587dfed979d4cd7aa0dfd207bcf82b/backend/engine.py) backs up, calls the [migration helper](https://github.com/Russianranger/trasc-server-android/blob/c4d6063f2a587dfed979d4cd7aa0dfd207bcf82b/backend/gameplay_rules.py) and checks the generator's exit before launching services. [Matched installation](https://github.com/Russianranger/trasc-server-android/blob/c4d6063f2a587dfed979d4cd7aa0dfd207bcf82b/backend/matched_release.py) also invokes it. Deploy an ARM64 build or matching package to the Triptych profile. Traditional and TAKP remain separate.
4. On failure, leave services stopped. Restore binaries, scripts, database and configuration together, then regenerate or restore their matching cache. A binary-only downgrade can misinterpret the new cooldown representation and in-progress finales. Never replace a working profile with a test database.

### Before release

- Rehearse the full World migration and backup restore on a cloned installation. Check a second boot, the runtime item script for 88283, custom data, interrupted updates and a failed dump.
- Test Windows x64 upgrade, shrink from a prior file, a locked file, low disk space and a separate PC client. Build the Win32 add-on with `build_eqgame_dll.bat` if using the overlay.
- On the Thor, verify the actual ARM64 bundle, offline cold and warm starts, profile switch and restore, and that a failed generator stops startup. Compare memory once per shared mapping and measure startup and zoning on the same dataset.
- Play through tiered Jail Break keys, Hemfar, each heritage, both finales across a relog, Utenka, paid title recovery and a party of bots across a zone transfer. Check inventory, augments, links and tier behavior. Verify navigation around a wall with standard, capitalized, absolute and missing map paths. Check the deployed pack for `grelleth`, `kaelshard`, `oldhighpass` and `bazaar_old` before adding assets.

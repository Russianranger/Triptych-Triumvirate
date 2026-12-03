# TRASC matched release: old database prerequisites

Core migration 9333 runs before the Custom migrations. It supplies missing static data that upstream migrations assume has already been imported. It does not import a replacement database.

Source: `saltamontes5k/Triptych-Triumvirate`, release `release-2026-12-01`, asset `release-peq.zip`, SHA-256 `3908a260b68d2507d4a470bf1a29bf8ee7a3840943c3b66c5482280018a7e836`.

Regenerate with `python utils/scripts/generate_trasc_content_prerequisites.py /path/to/release-peq.zip`. The generator verifies the complete archive hash. Per-table hashes and catalog row counts are recorded in `trasc-content-provenance.json`.

Only absent static mercenary tables are created, through staging tables and atomic rename. Existing static tables, owned `mercs`, and `merc_buffs` are retained. Missing achievement definitions, components, categories, category associations, component associations, and base criteria (IDs below 100000; the later Custom overlay is excluded) use `INSERT IGNORE`; existing definitions and character achievement state are retained. The normal Custom migrations then update these definitions in order.

## Compatibility repairs

- 222 replaces only the known Zebuxoruk/Xebuxoruk placeholder at its reserved ID.
- 236 gives the new Takish porter a free spawn ID, retaining Forgetender Bolgorn's existing spawn.
- 302 isolates Scar's quest shield into a dedicated loot table/drop before increasing its chance; the raid creature sharing the old table keeps its original loot.
- 304 adds the two known Akins prerequisites before their first use; the later 311 backfill remains safe.
- 314 preserves the earned Vex Thal key while retaining upstream entry checks.
- 335 accepts equivalent normalized single-creature spawn weights and retains known existing PEQ recipe IDs, ingredients, trivials, and learned progress. Unexpected recipe identities still fail closed.
- 335, 336, 338, and 341 remove only the exact retail Seeds of Destruction lock placeholder for the quest packages they implement.
- 337 clears its own temporary guard table before each independent stage, including when migration 306 ran in the same connection. It retains the old Bixie hostility faction and verifies the shipped reviewed ambush settings rather than requiring an unshipped installer token. Packaging separately verifies the exact settings file hash.

- 338 retains the known fork item augment, trade, lore and level settings. Foreign housing columns are excluded from its item guard; all other columns still compare.
- 341 remaps the two new Steppes actors to 399911/399912, matching the shipped Lua config and preserving merchants 399900/399901.
- 342 and 343 retain successful per-file guard results until their final activation checks; the concatenated upstream files incorrectly cleared those results early. Known fork NPC faction/regen/stats and courier loot/cash preimages are accepted without resetting their values.
- 343 gives newly introduced Skullrend/Vuryn encounters explicit 10% defaults when no rate exists; existing configured rates are retained. Equivalent single-actor weight 50 is accepted before adding them.
- 344 accepts equivalent single-actor spawn weights and known older faction identities before installing the new quest factions.
- 349 tolerates its column having been introduced by an earlier migration.
- 366/385 supply the housing storage prerequisite before container migration.
- 120/431 supply the legacy shroud branch/rank columns with the old one-rank/all-branches semantics.
- 480 uses Petra's final upstream ID 345007 from the start, retaining Bazporter at 345005.
- 346 checks `reward_source_entries`, which actually owns the source columns, rather than querying nonexistent columns on `reward_option_entries`.

Earlier repairs also fix malformed C++ SQL strings in 81–84, numeric task fields in 154, and the 154 recipe ID collision. Unknown content collisions are not bypassed.

Migration 468 intentionally removes five AA activation-only spell IDs from character spellbooks (5234, 5939, 11033, 12802, 37196). This upstream fix does not reset ordinary spells, AA progress, or character inventories.

The launcher backs up the database and journals saved gameplay rules around native migrations. Native ARM64 qualification must pass the original seed upgrade and saved character/bot/equipment/stance/keyring checks before any release is installable.

## Migration ordering

The native runner previews the version interval, then evaluates each migration condition again immediately before execution, in ascending order. The previous runner permanently omitted entries whose prerequisite tables did not exist during preview (including shroud catalogs 426/427 and bot spell-type correction 9049). Backup and interactive-change checks still happen before execution. The SQL diagnostic mirrors this behavior; final qualification uses the compiled ARM64 runner.

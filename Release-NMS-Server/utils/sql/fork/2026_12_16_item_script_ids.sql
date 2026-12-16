-- ============================================================================
-- Fork fix F133 (FORK_FIXES.md): items that point at item scripts that do not
-- exist.
--
-- The server picks an item's script name in this order
-- (zone/quest_parser_collection.cpp): script_<scriptfileid> when scriptfileid
-- is not 0, else the charm file, else the item id. The items below have a
-- scriptfileid but no script_<scriptfileid> file exists, so the item-id
-- scripts written for them in Release-NMS-Quests/global/items never load and
-- the items do nothing when clicked. With scriptfileid 0 (they have no charm
-- file) the server loads global/items/<item id>.lua.
--
--   item id  name                         scriptfileid  script that now loads
--   37950    Guardian Expediator Mark I   6782          global/items/37950.lua (floor 2 of the Guardian)
--   37951    Guardian Expediator Mark II  6782          global/items/37951.lua (floor 3)
--   37952    Guardian Expediator Mark III 6782          global/items/37952.lua (floor 4)
--   37953    Guardian Expediator Mark IV  6782          global/items/37953.lua (floor 5)
--   87185    Ashen Incubator              14939         global/items/87185.lua (Ashengate drake capture, task 920370)
--   87292    Mark of Vergalid             32767         global/items/87292.lua (consumes an earned Mark for Ashengate wing entry)
--   88283    Bloodwolf Spirit Pouch       23544         global/items/88283.lua (hint message)
--
-- script_32767 is shared by about 12,000 items, so Mark of Vergalid cannot be
-- fixed by renaming its script, so one UPDATE handles all seven the same way.
-- Left out on purpose: Arid Indicolite Shard (87222), whose infusion
-- vergalid/player.lua already handles, and Tinmyn's Oil Can (100085), whose
-- charm file decides its script.
--
-- Not a custom-manifest migration on purpose: a fork entry in the custom
-- version range would collide with upstream's next custom version. Run it once
-- on each database (and again after re-importing release-peq.sql):
--
--   mariadb -u <user> -p <database> < 2026_12_16_item_script_ids.sql
--
-- Safe to re-run: it changes nothing once the items have scriptfileid 0, and it
-- skips an item that has since been given a charm file.
-- ============================================================================

UPDATE `items`
   SET `scriptfileid` = 0
 WHERE `scriptfileid` <> 0
   AND (`charmfile` IS NULL OR `charmfile` = '')
   AND `id` IN (37950, 37951, 37952, 37953, 87185, 87292, 88283);

-- Expect no rows: every item listed above now loads its item-id script.
SELECT `id`, `Name`, `scriptfileid`
  FROM `items`
 WHERE `scriptfileid` <> 0
   AND `id` IN (37950, 37951, 37952, 37953, 87185, 87292, 88283);

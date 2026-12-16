-- ============================================================================
-- Fork fix F26 (FORK_FIXES.md): Mechanotus, Majestic Mansion entrance door.
--
-- The door row has doorid 300, but the server keeps door ids in 8 bits
-- (zone/doors.h), so it became 44 at load. Door 44 in mechanotus version 0 is
-- already OBJ_HANDLE_B, and the server looks doors up by that short id, so a
-- click on the Mansion door resolved to the handle across the zone, failed the
-- click-distance check and never reached mechanotus/player.lua.
--
-- This moves the Mansion door to id 120, which is unused in mechanotus
-- versions 0 and 100 in the 2026-12-01 release database, and
-- mechanotus/player.lua now expects 120.
--
-- Not a custom-manifest migration on purpose: a fork entry in the custom
-- version range would collide with upstream's next custom version. Run it once
-- on each database (and again after re-importing release-peq.sql):
--
--   mariadb -u <user> -p <database> < 2026_12_16_mechanotus_mansion_door_id.sql
--
-- Safe to re-run: it changes nothing once the door has moved, and it does
-- nothing if a local edit already uses id 120 in that zone version.
-- ============================================================================

UPDATE `doors`
   SET `doorid` = 120
 WHERE `zone` = 'mechanotus'
   AND `version` = 0
   AND `name` = 'OBJ_MANSION_DOOR'
   AND `doorid` = 300
   AND NOT EXISTS (
         SELECT 1 FROM (
           SELECT `id` FROM `doors`
            WHERE `zone` = 'mechanotus' AND `version` = 0 AND `doorid` = 120
         ) AS `taken`
       );

-- Expect one row: OBJ_MANSION_DOOR with doorid 120.
SELECT `id`, `doorid`, `version`, `name`
  FROM `doors`
 WHERE `zone` = 'mechanotus' AND `name` = 'OBJ_MANSION_DOOR';

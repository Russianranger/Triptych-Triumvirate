-- F155. Twenty-three Seeds of Destruction tasks (920175 to 920221) are imported
-- copies. Players get the same quests under other ids (3030xx, 3031xx, 3032xx and
-- 304115), which pay out normally. No script offers a copy, and nothing opens the
-- nine task sets that list 16 of them. Each copy has a faction reward (type 6),
-- a type the server does not know (common/reward_selection.h ends at 5). So every
-- zone rejected the whole reward of all 23 and logged 67 errors at startup.
-- This switches the copies off. Zones then skip them and their rewards.
-- A copy that a character somehow holds stays on, since a switched-off task is
-- removed from its journal. Once upstream supports type 6 or offers a copy, this
-- file has to switch them back on (see F155 in FORK_FIXES.md).

UPDATE tasks
   SET enabled = 0
 WHERE id IN (
    920175,920176,920177,920181,920182,920190,920191,920194,920195,920196,920198,920199,
    920204,920205,920206,920207,920208,920216,920217,920218,920219,920220,920221)
   AND enabled <> 0
   AND EXISTS (SELECT 1
                 FROM reward_sources s
                 JOIN reward_option_entries e ON e.reward_set_id = s.reward_set_id
                 JOIN rewards r ON r.reward_id = e.reward_id
                WHERE s.source_type = 2 AND s.source_id = tasks.id AND r.reward_type = 6)
   AND NOT EXISTS (SELECT 1 FROM character_tasks c WHERE c.taskid = tasks.id);

-- VERIFY (read-only): copies still on with a reward the server rejects, and how many characters hold one.
SELECT 'F155 unused task copy still on' AS `check`, tasks.id, tasks.title,
       (SELECT COUNT(*) FROM character_tasks c WHERE c.taskid = tasks.id) AS held_by
  FROM tasks
 WHERE id IN (
    920175,920176,920177,920181,920182,920190,920191,920194,920195,920196,920198,920199,
    920204,920205,920206,920207,920208,920216,920217,920218,920219,920220,920221)
   AND enabled <> 0
   AND EXISTS (SELECT 1
                 FROM reward_sources s
                 JOIN reward_option_entries e ON e.reward_set_id = s.reward_set_id
                 JOIN rewards r ON r.reward_id = e.reward_id
                WHERE s.source_type = 2 AND s.source_id = tasks.id AND r.reward_type = 6);

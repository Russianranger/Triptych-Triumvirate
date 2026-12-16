-- #Vrald (443155) -- Secrets of Faydwer faction task (302000) plus the
-- Bloodmoon Keep group missions (Were-orc claws and Ancient Emerald Faycite
-- Bisections).
-- Giver shape follows the retired sof_content/gen_givers.py output; the
-- task's ability points moved from an event_task_complete handler here to
-- lopingplains/player.lua.
local TASKS = {302000, 301200, 301201, 301202, 301203, 301204, 301205, 301206}

local loping_aa = require("sof_loping_aa")

function event_say(e)
	if e.message:findi("hail") then
		loping_aa.catch_up(e.other, 302000) -- see lopingplains/player.lua
		e.self:Say("The Bloodmoon rises over the plains. Ask me about a [task] if you would hunt.")
	elseif e.message:findi("task") or e.message:findi("work") or e.message:findi("offer") or e.message:findi("jobs") then
		e.self:Say("These are the duties I can entrust to you, " .. e.other:GetCleanName() .. ".")
		eq.task_selector(TASKS)
	end
end

-- The 2 ability points for 302000 are granted by lopingplains/player.lua:
-- EVENT_TASK_COMPLETE never reaches an NPC script (FORK_FIXES.md F115).

function event_trade(e)
	local item_lib = require("items")
	item_lib.return_items(e.self, e.other, e.trade)
end

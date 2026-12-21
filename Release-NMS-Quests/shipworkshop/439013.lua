-- Spy Reports, source activity 27. Slot 19 has ten completed units on
-- arrival. Fitting the three gears programs and executes a single run.
local items = require("items")
local function ready(p)
	return p:IsTaskActivityActive(300036, 19) and p:GetTaskActivityDoneCount(300036, 19) == 10
end

function event_say(e)
	if ready(e.other) then
		e.self:Say("Insert a rotational, an advancement and a reversal gear together to program and run the steamwork.")
	end
end

function event_trade(e)
	if ready(e.other) then
		local gears = {}
		for i = 1, 4 do
			local inst = e.trade["item" .. i]
			if inst and inst.valid then
				local id = inst:GetID()
				if id >= 79608 and id <= 79616 then
					gears[1 + math.floor((id - 79608) / 3)] = id
				end
			end
		end
		if gears[1] and gears[2] and gears[3] and items.check_turn_in(e.trade,
			{item1 = gears[1], item2 = gears[2], item3 = gears[3]}) then
			e.self:Emote("turns, advances and reverses. The test run is complete.")
			e.other:UpdateTaskActivity(300036, 19, 1)
		end
	end
	items.return_items(e.self, e.other, e.trade)
end

local root = assert(os.getenv("QUESTS")) .. "/"
package.path = root .. "lua_modules/?.lua;" .. package.path
local function ok(label, result)
	assert(result, label)
	print("ok   " .. label)
end
function string:findi(other) return self:lower():find(other:lower(), 1, true) end
local count, used, returned, waves = 9, 0, 0, 0
package.loaded.items = {
	check_turn_in = function(_, required)
		used = used + 1
		return required.item1 ~= nil
	end,
	return_items = function() returned = returned + 1 end,
}
local vars = {}
local p = {
	IsTaskActivityActive = function(_, t, a) return t == 300036 and a == 19 end,
	GetTaskActivityDoneCount = function() return count end,
	UpdateTaskActivity = function(_, t, a, n)
		assert(t == 300036 and a == 19 and n == 1)
		count = count + n
	end,
	IsTaskActive = function() return false end,
}
local npc = {
	Say = function() end, Emote = function() end,
	GetEntityVariable = function(_, k) return vars[k] end,
	SetEntityVariable = function(_, k, v) vars[k] = v end,
	SetTimer = function(_, name) if name == "wave" then waves = waves + 1 end end,
}
local function item(id, delivered)
	return {valid = true, GetID = function() return id end, GetTaskDeliveredCount = function() return delivered or 0 end}
end
local e = {self = npc, other = p, trade = {item1 = item(79610), item2 = item(79611), item3 = item(79616)}}
dofile(root .. "shipworkshop/439013.lua")
event_trade(e)
ok("out-of-order gears returned", used == 0 and count == 9)
count = 10
e.trade.item3 = item(79609)
event_trade(e)
ok("two rotational gears cannot replace a reversal gear", used == 0 and count == 10)
e.trade.item3 = item(79615)
event_trade(e)
event_trade(e)
ok("one run, no repeated credit and leftovers returned", count == 11 and used == 1 and returned == 4)
dofile(root .. "mansion/437167.lua")
e.message = "ready"
event_say(e)
ok("no ring before inspector hail", waves == 0)
count = 12
event_say(e)
event_say(e)
ok("one ring on repeated ready", waves == 1)
local fort = require("sof_fortress")
e.trade = {item1 = item(9920003)}
ok("uncredited toolkit returned", not fort.delivered(e, 9920003))
e.trade.item1 = item(9920003, 1)
ok("credited toolkit taken once", fort.delivered(e, 9920003) and used == 2)
local dropped = 0
npc.GetLoottableID = function() return 1520007326 end
npc.HasItem = function() return dropped > 0 end
npc.AddItem = function() dropped = dropped + 1 end
dofile(root .. "shipworkshop/439701.lua")
event_spawn(e)
event_spawn(e)
ok("missing toolkit supplied without duplicating a drop", dropped == 1)
local assigned = 0
package.loaded.frostfell = {TASK = {TINAM = 612004}, assign = function() assigned = assigned + 1 end}
dofile(root .. "poknowledge/202405.lua")
e.message = "ebenizer"
event_say(e)
ok("incomplete Tinam definition unavailable", assigned == 0)

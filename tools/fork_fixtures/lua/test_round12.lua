-- Round 12 (fixes reopened by review): F05/F131 charm scaling, F26, F27/F100, F115.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local function said(pat)
  for _, c in ipairs(M.calls) do
    if (c[1] == "Say" or c[1] == "Emote" or c[1] == "Message") and tostring(c[3]):find(pat, 1, true) then return true end
  end
  return false
end
local function matching(name, first, want)
  return M.count(name, function(c)
    for i, v in ipairs(want) do if c[first + i - 1] ~= v then return false end end
    return true
  end)
end
local function calls(name, ...) return matching(name, 3, { ... }) end
local function eqcalls(name, ...) return matching(name, 2, { ... }) end
local function near(a, b) return a and math.abs(a - b) < 1e-9 end

-- F05/F131: the Serpent Seeker's charm grows with the Charm of Lore ledger -------
M.load("global/items/CHRMSerpentSeeker.lua")
local reader = M.mob({ client = true })
local function scale_for(ledger, legacy, item_id)
  M.qglobals = legacy and { charm_of_lore_count = tostring(legacy) } or {}
  reader.buckets = { charm_of_lore_artifacts = ledger }
  local charm = M.item(item_id or 53505)
  event_scale_calc({ self = charm, owner = reader })
  return charm.scale
end
M.check("F05: no artifacts yet: the charm gives nothing", near(scale_for(""), 0))
M.check("F05: one artifact: 1/37 of the charm's listed stats", near(scale_for("58716"), 1 / 37))
M.check("F05: 18 artifacts: 18/37", near(scale_for(table.concat({58715,58716,58717,58718,58719,58720,58721,58722,58723,58724,58725,58726,58727,58728,58729,58730,58731,58732}, ",")), 18 / 37))
local all = {}
for id = 58715, 58750 do all[#all + 1] = id end
all[#all + 1] = 58767
M.check("F05: all 37: full power", near(scale_for(table.concat(all, ",")), 1))
M.check("F05: the Enchanted and Legendary charms scale the same way",
  near(scale_for("58716,58720", nil, 1053505), 2 / 37) and near(scale_for("58716,58720", nil, 2053505), 2 / 37))
M.check("F05: ids that are not artifacts, and repeats, do not count", near(scale_for("58716,58716,12345,58720"), 2 / 37))
M.check("F05: a legacy count in the old quest global is a floor", near(scale_for("58716", 8), 8 / 37))

-- F26: the Mansion key with the real lock module (sof_progression) -------------
M.reset()
M.load("mechanotus/player.lua")
local function door(id) return { GetDoorID = function() return id end } end
local owner = M.add(M.mob({ client = true, char_id = 30, items = { 36445 } }))
owner.KeyRingCheck = function(self, id) return (self.keyring or {})[id] == true end
owner.KeyRingAdd = function(self, id) self.keyring = self.keyring or {}; self.keyring[id] = true end
local ok_click = pcall(event_click_door, { self = owner, door = door(120) })
M.check("F26: the first door click with the key and no slide yet runs and explains the key",
  ok_click and said("Right-click the key to slide its first tooth"))
M.clear_calls()
event_click_door({ self = owner, door = door(44) })
M.check("F26: the handle (door 44) does nothing", #M.calls == 0)
M.load("global/items/script_8838.lua")
event_item_click({ self = M.item(8838), owner = owner })
M.check("F26: clicking the Rough Darkwood Compound Bow (item 8838) leaves the lock alone", owner:GetBucket("sof.prog.lockstate") == "")
event_item_click({ self = M.item(36445), owner = owner })
M.check("F26: clicking the key slides its first tooth", owner:GetBucket("sof.prog.lockstate"):match("^1,0,0,0,0,0,0,0|1|") ~= nil)
owner.buckets["sof.prog.lockstate"] = "3,1,7,0,5,2,6,4|8|" .. os.time()
M.clear_calls()
event_click_door({ self = owner, door = door(120) })
M.check("F26: all eight teeth aligned: the key goes on the keyring and the door takes you in",
  owner.keyring and owner.keyring[36445] and calls("call:MovePC", 437) == 1)
owner.items = {}
M.clear_calls()
event_click_door({ self = owner, door = door(120) })
M.check("F26: with the key on the keyring the door lets you back in", calls("call:MovePC", 437) == 1)
local f = io.open((os.getenv("QUESTS") or ".") .. "/global/items/8838.lua", "r")
M.check("F26: the bow has no item script of its own any more", f == nil)
if f then f:close() end
-- F27/F100: Edmuund the Bold belongs to the challenger who called him ----------
local BOLD = 1120002536
local function powar_reset() M.reset(); M.load("powar/Edmuund.lua") end
local function ask(edmuund, c, text) event_say({ self = edmuund, other = c, message = text }) end
local function bold_up() return eq.get_entity_list():GetNPCByNPCTypeID(BOLD) end
local function kill_bold(top)
  local bold = bold_up()
  bold.top = top
  M.load("powar/Edmuund_the_Bold.lua")
  event_death({ self = bold })
  M.remove(bold)
end
local function stage(c) return M.data["pow-" .. c.char_id .. "-edmuund_stage"] end
local function worthy(c) return M.data["pow-" .. c.char_id .. "-edmuund"] == "1" end
local edmuund
local function scene(...)
  powar_reset()
  edmuund = M.add(M.mob({ npc_type = 1120002535, x = 100, y = 100, z = 0 }))
  local out = {}
  for i, id in ipairs({ ... }) do
    out[i] = M.add(M.mob({ client = true, char_id = id }))
    M.data["pow-" .. id .. "-edmuund_stage"] = "5"
  end
  return unpack(out)   -- eqmock sets unpack for Lua 5.1 and later
end
local solo = scene(41)
ask(edmuund, solo, "test")
M.check("F27: stage 5, 'test' calls the Bold and marks him as the caller's", bold_up().valid and bold_up():GetEntityVariable("challenger") == "41")
kill_bold(solo)
M.check("F27: solo kill credits the challenger", worthy(solo) and stage(solo) == "0")
local owner = scene(42)
local bot = M.add(M.mob({ npc_type = 99001, bot = true }))
ask(edmuund, owner, "test")
kill_bold(bot)
M.check("F100: a bot topping the damage still credits its owner, the challenger", worthy(owner))
local challenger, helper = scene(43, 44)
M.data["pow-44-edmuund_stage"] = "0"
ask(edmuund, challenger, "test")
kill_bold(helper)
M.check("F100: a helper who out-damages the challenger is not credited, the challenger is", worthy(challenger) and not worthy(helper))
local first, second = scene(45, 46)
ask(edmuund, first, "test"); ask(edmuund, second, "test")
M.check("F100: a second challenger cannot take over the Bold already in the room",
  bold_up():GetEntityVariable("challenger") == "45" and said("Another's test already walks this room"))
ask(edmuund, first, "test")
M.check("F100: the first challenger can call again after a wipe without a second Bold", M.count("unique_spawn") == 1)
kill_bold(second)
M.check("F100: the Bold's death credits the first challenger only", worthy(first) and not worthy(second) and stage(second) == "5")
ask(edmuund, second, "test")
M.check("F100: then the second challenger calls a Bold of their own", bold_up().valid and bold_up():GetEntityVariable("challenger") == "46")
M.remove(second)
kill_bold(first)
M.check("F100: a challenger who left the zone is not replaced by whoever killed the Bold", not worthy(second) and stage(second) == "5")
-- F115 (second pass): Vrald keeps the hand-ins his task credits ---------------
M.reset()
M.load("lopingplains/443155.lua")
local vrald = M.add(M.mob({ npc_type = 443155, name = "Vrald" }))
local function give(c, ids, credited)
  M.clear_calls()
  local t = M.trade(vrald, c, ids)
  for slot, n in pairs(credited or {}) do t["item" .. slot].delivered = n end
  event_trade({ self = vrald, other = c, trade = t })
end
local walker = M.add(M.mob({ client = true, char_id = 51 }))
walker.tasks_done = { [302000] = true } -- the hand-in completed the task before the trade event
give(walker, { 36636 }, { [1] = 1 })
M.check("F115: the credited last hand-in stays with Vrald", M.trade_left[36636] == 0 and M.count("ReturnHandinItems") == 1)
M.check("F115: and draws no second line", not said("my brother can rest"))
walker.tasks_done = {}
give(walker, { 36632, 13005 }, { [1] = 1 })
M.check("F115: an earlier credited hand-in (the journal) stays too, anything else comes back",
  M.trade_left[36632] == 0 and M.trade_left[13005] == 1)
local stranger = M.add(M.mob({ client = true, char_id = 52 }))
give(stranger, { 36636 })
M.check("F115: uncredited last words from a character who has not finished come back", M.trade_left[36636] == 1)
local veteran = M.add(M.mob({ client = true, char_id = 53, tasks_done = { [302000] = true } }))
give(veteran, { 36636 })
M.check("F115: a character who finished under the old data can give Vrald the last words",
  M.trade_left[36636] == 0 and said("my brother can rest"))
M.check("F115: with no second reward", M.count("call:AddAAPoints") == 0 and M.count("QuestReward") == 0)

-- the payout on the corrected path, then hail and relog
M.reset()
M.load("lopingplains/player.lua")
local hero = M.add(M.mob({ client = true, char_id = 54 }))
event_task_complete({ self = hero, task_id = 302000 })
event_task_complete({ self = hero, task_id = 302009 })
event_task_complete = nil
hero.tasks_done = { [302000] = true, [302009] = true }
M.load("lopingplains/443155.lua")
local vrald2 = M.add(M.mob({ npc_type = 443155, name = "Vrald" }))
event_say({ self = vrald2, other = hero, message = "Hail, Vrald" })
M.load("lopingplains/443164.lua")
local dwinn = M.add(M.mob({ npc_type = 443164, name = "Dwinn" }))
event_say({ self = dwinn, other = hero, message = "Hail, Dwinn" })
local relogged = M.add(M.mob({ client = true, char_id = 54, buckets = hero.buckets, tasks_done = hero.tasks_done }))
event_say({ self = dwinn, other = relogged, message = "Hail, Dwinn" })
M.load("lopingplains/443155.lua")
event_say({ self = vrald2, other = relogged, message = "Hail, Vrald" })
M.check("F115: 2 AA once for 302000 and 3 once for 302009, through hails and a relog",
  M.count("call:AddAAPoints", function(c) return c[3] == 2 end) == 1
  and M.count("call:AddAAPoints", function(c) return c[3] == 3 end) == 1
  and M.count("call:AddAAPoints") == 2)
M.done()

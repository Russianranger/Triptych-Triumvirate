-- F111, F114, F115, F116, F117, F120: the round-9 script fixes.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local function spell(id) return { ID = function() return id end } end
local function signals(n) return M.count("signal", function(c) return c[3] == n end) end
local function said(pat)
  for _, c in ipairs(M.calls) do
    if (c[1] == "Say" or c[1] == "Emote" or c[1] == "Message") and tostring(c[3]):find(pat, 1, true) then return true end
  end
  return false
end

-- F111: the keg wedding guests report spells through event_cast_on --------------
M.load("kaladima/a_wedding_guest.lua")
M.check("F111: the guest script no longer relies on event_spell_effect", event_spell_effect == nil)
local matron = M.add(M.mob({ npc_type = 1520001900 }))
event_cast_on({ self = matron, spell = spell(8300) })
M.check("F111: Stale Brew on the Matron signals checkpoint 1", signals(1) == 1)
for i = 0, 6 do
  local objector = M.add(M.mob({ npc_type = 1520001910 + i }))
  event_cast_on({ self = objector, spell = spell(8328) })
end
local all = true
for i = 0, 6 do all = all and signals(20 + i) == 1 end
M.check("F111: Keg Blast on each of the seven objectors signals 20-26", all)
M.clear_calls()
event_cast_on({ self = M.add(M.mob({ npc_type = 1520001910 })), spell = spell(8300) })
M.check("F111: the wrong spell on an objector signals nothing", M.count("signal") == 0)

-- F114: case-insensitive say checks ------------------------------------------
M.reset()
M.load("atiiki/418020.lua")
local tongue = M.add(M.mob({ npc_type = 418020, name = "tongue" }))
local seeker = M.add(M.mob({ client = true, char_id = 1, tasks_active = { [620100] = true } }))
event_say({ self = tongue, other = seeker, message = "Hail, a stone tongue" })
M.check("F114: Atiiki tongue answers \"Hail, ...\"", said("ready"))
event_say({ self = tongue, other = seeker, message = "Ready" })
M.check("F114: Atiiki tongue wakes the guardian on \"Ready\"", M.count("spawn2", function(c) return c[2] == 423915 end) == 1)
M.reset()
M.load("zhisza/423936.lua")
local crack = M.add(M.mob({ npc_type = 423936 }))
event_say({ self = crack, other = seeker, message = "Hail, a crack" })
M.check("F114: Zhisza crack answers \"Hail, ...\"", said("repair"))

-- F115: Loping Plains AA ------------------------------------------------------
M.reset()
M.load("lopingplains/player.lua")
local hero = M.add(M.mob({ client = true, char_id = 2 }))
event_task_complete({ self = hero, task_id = 302000 })
M.check("F115: finishing Vrald's Lost Brother grants 2 AA", M.count("call:AddAAPoints", function(c) return c[3] == 2 end) == 1)
event_task_complete({ self = hero, task_id = 302000 })
M.check("F115: a second completion grants nothing", M.count("call:AddAAPoints") == 1)
event_task_complete({ self = hero, task_id = 302009 })
M.check("F115: finishing It Ends Now grants 3 AA", M.count("call:AddAAPoints", function(c) return c[3] == 3 end) == 1)
event_task_complete({ self = hero, task_id = 301200 })
M.check("F115: other tasks grant nothing", M.count("call:AddAAPoints") == 2)
event_task_complete = nil -- forget player.lua's handler before loading the giver
M.load("lopingplains/443155.lua")
local vrald = M.add(M.mob({ npc_type = 443155, name = "Vrald" }))
local early = M.add(M.mob({ client = true, char_id = 3, tasks_done = { [302000] = true } }))
M.clear_calls()
event_say({ self = vrald, other = early, message = "Hail, Vrald" })
M.check("F115: Vrald pays on hail a player who finished before the fix", M.count("call:AddAAPoints", function(c) return c[2] == early and c[3] == 2 end) == 1)
event_say({ self = vrald, other = early, message = "Hail, Vrald" })
M.check("F115: and only once", M.count("call:AddAAPoints") == 1)
M.check("F115: no NPC-script event_task_complete is left", event_task_complete == nil)

-- F116: the Guardian of the Pit raises the Captain and two legionnaires ---------
M.reset()
M.load("illsalinc/Guardian_of_the_Pit.lua")
local p1 = M.add(M.mob({ client = true, char_id = 4 }))
local p2 = M.add(M.mob({ client = true, char_id = 5 }))
local guardian = M.add(M.mob({ npc_type = 350100 }))
event_death_complete({ self = guardian })
M.check("F116: the Captain and two legionnaires spawn",
  M.count("spawn2", function(c) return c[2] == 350095 end) == 1 and M.count("spawn2", function(c) return c[2] == 350035 end) == 2)
M.check("F116: each of the three is set on both players", M.count("AddToHateList") == 6)

-- F117: West Freeport's Grisk -------------------------------------------------
M.reset()
M.load("freeportwest/Taxonomist_Darwin_Grisk.lua")
local grisk = M.add(M.mob({ npc_type = 383227, name = "Grisk" }))
local bard = M.add(M.mob({ client = true, char_id = 6, classes = { [Class.BARD] = true } }))
local wizard = M.add(M.mob({ client = true, char_id = 7, classes = { [Class.WIZARD] = true } }))
event_trade({ self = grisk, other = bard, trade = M.trade(grisk, bard, { 63009 }) })
M.check("F117: the samples set grisk to 1", M.count("set_global", function(c) return c[2] == "grisk" and c[3] == "1" end) == 1)
event_trade({ self = grisk, other = bard, trade = M.trade(grisk, bard, { 63015 }) })
M.check("F117: a bard gets Bonebite", M.count("SummonItem", function(c) return c[2] == bard and c[3] == 63050 end) == 1)
event_trade({ self = grisk, other = wizard, trade = M.trade(grisk, wizard, { 63015 }) })
M.check("F117: a wizard gets the Signet of Grisk", M.count("SummonItem", function(c) return c[2] == wizard and c[3] == 63051 end) == 1)
M.clear_calls()
event_say({ self = grisk, other = wizard, message = "aid" })
M.check("F117: 'aid' gives nothing without grisk 1", M.count("SummonItem") == 0)
M.qglobals = { grisk = "1" }
event_say({ self = grisk, other = wizard, message = "aid" })
M.check("F117: 'aid' gives the Warded Chest at grisk 1", M.count("SummonItem", function(c) return c[3] == 17591 end) == 1)

-- F120: group charms ------------------------------------------------------------
M.reset()
M.load("global/items/CHRMGroupHPVal.lua")
local owner = M.add(M.mob({ client = true, char_id = 8, maxhp = 10000 }))
local friend = M.add(M.mob({ client = true, char_id = 9, maxhp = 9500 }))
M.group({ [0] = friend, [1] = owner }) -- slots 2-5 empty
owner.IsGrouped = function() return true end
local charm = M.mob({})
event_scale_calc({ self = charm, owner = owner })
M.check("F120: owner 500 HP above the lowest member gets 0.75, not 1.5", charm.scale == 0.75)
friend.maxhp = 5000
event_scale_calc({ self = charm, owner = owner })
M.check("F120: owner 5000 HP above the member in slot 0 gets 1.5", charm.scale == 1.5)
M.load("global/items/CHRMBrotherhood.lua")
owner.class, owner.race = Class.WARRIOR, 8
friend.class, friend.race = Class.WIZARD, 8
local stranger = M.add(M.mob({ client = true, char_id = 10, class = Class.CLERIC, race = 1 }))
M.group({ [0] = friend, [1] = owner, [3] = stranger })
event_scale_calc({ self = charm, owner = owner })
M.check("F120: Brotherhood counts the same-race member in slot 0, not the owner or a stranger", charm.scale == 1 / 5)
M.done()

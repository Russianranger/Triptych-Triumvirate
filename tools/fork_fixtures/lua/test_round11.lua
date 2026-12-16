-- F132, F133, F134, F135, F136: the round-11 script fixes.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local function said(pat)
  for _, c in ipairs(M.calls) do
    if (c[1] == "Say" or c[1] == "Emote" or c[1] == "Message") and tostring(c[3]):find(pat, 1, true) then return true end
  end
  return false
end
-- method calls are recorded as { name, self, args... }; eq.* calls as { name, args... }
local function matching(name, first, want)
  return M.count(name, function(c)
    for i, v in ipairs(want) do if c[first + i - 1] ~= v then return false end end
    return true
  end)
end
local function calls(name, ...) return matching(name, 3, { ... }) end
local function eqcalls(name, ...) return matching(name, 2, { ... }) end

-- F132: SoD hard mode scales a boss from its own max HP once per spawn -----------
local raid = require("sod_raids")
local boss = M.mob({ npc_type = 478717, maxhp = 1000, hp = 1000 })
raid.scale_hard(boss, 1.5)
M.check("F132: hard mode raises max HP by half and tops the boss up", boss.maxhp == 1500 and boss.hp == 1500)
raid.scale_hard(boss, 1.5)
M.check("F132: scaling the same spawn again leaves max HP at 1.5x", boss.maxhp == 1500)
local other = M.mob({ npc_type = 478718, maxhp = 2000 })
raid.scale_hard(other)
M.check("F132: another boss scales from its own max HP (default 1.5x)", other.maxhp == 3000)

-- the same through Pallorax's script: pull, wipe (reset heals him), pull again
M.reset()
M.expedition_members, M.expedition_name = 1, "Korafax (Hard)"
M.load("discord/478717.lua")
local pallorax = M.add(M.mob({ npc_type = 478717, maxhp = 1000, hp = 1000 }))
event_combat({ self = pallorax, joined = true })
M.check("F132: Pallorax pulled in a hard expedition has 1.5x max HP", pallorax.maxhp == 1500)
for pull = 2, 3 do
  pallorax.hp = 100
  event_combat({ self = pallorax, joined = false })
  event_timer({ self = pallorax, timer = "resetcheck" })
  event_combat({ self = pallorax, joined = true })
end
M.check("F132: after two wipes and new pulls his max HP is still 1.5x", pallorax.maxhp == 1500 and pallorax.hp == 1500)
M.reset()
M.expedition_members, M.expedition_name = 1, "Korafax"
M.load("discord/478717.lua")
local normal = M.add(M.mob({ npc_type = 478717, maxhp = 1000, hp = 1000 }))
event_combat({ self = normal, joined = true })
M.check("F132: a normal expedition leaves his max HP alone", normal.maxhp == 1000)

-- F133: the item scripts the SQL lets load run against the server API -----------
M.reset()
M.load("global/items/37950.lua")
local traveler = M.add(M.mob({ client = true, char_id = 7 }))
event_item_click({ owner = traveler, slot_id = 23 })
M.check("F133: Guardian Expediator Mark I moves the player to floor 2 of the Guardian",
  calls("call:MovePC", 447, 148.25, -266.0, -202.5, 0) == 1)

M.reset()
M.load("global/items/87292.lua")
local raider = M.add(M.mob({ client = true, char_id = 8 }))
local consumed_slot
raider.ConsumeAshengateMark = function(self, slot) consumed_slot = slot; return true end
local r = event_item_click_cast({ owner = raider, slot_id = 30 })
M.check("F133: an earned Mark of Vergalid is consumed from the clicked slot and the click spell is held back",
  consumed_slot == 30 and r == 1)
raider.ConsumeAshengateMark = function() return false end
r = event_item_click_cast({ owner = raider, slot_id = 30 })
M.check("F133: a Mark that was not earned is refused with a message", r == 1 and said("earned Mark"))

M.reset()
M.zone_id = 406
M.load("global/items/87185.lua")
local drake = M.add(M.mob({ npc_type = 406013 }))
local hatcher = M.add(M.mob({ client = true, char_id = 9, target = drake,
  tasks_active = { [920370] = true }, task_activities = { [920370] = { [0] = true } } }))
r = event_item_click_cast({ owner = hatcher, slot_id = 0 })
local baby
for _, e in ipairs(M.entities) do if e.npc_type == 406936 then baby = e end end
M.check("F133: the Ashen Incubator turns a drake into a hatchling for the hatcher",
  r == 1 and drake.depopped and baby ~= nil and baby.vars["tss_ashengate:baby_owner"] == "9"
  and calls("call:UpdateTaskActivity", 920370, 0, 1) == 1)
hatcher.task_activities = { [920370] = { [1] = true } }
hatcher.target = baby
r = event_item_click_cast({ owner = hatcher, slot_id = 0 })
M.check("F133: the incubator then captures the hatchling (Captured Drakeling 87187)",
  r == 1 and baby.depopped and hatcher:HasItem(87187) and calls("call:UpdateTaskActivity", 920370, 1, 1) == 1)
local stranger_baby = M.add(M.mob({ npc_type = 406936, vars = { ["tss_ashengate:baby_owner"] = "1" } }))
hatcher.target = stranger_baby
M.check("F133: someone else's hatchling is left alone", event_item_click_cast({ owner = hatcher, slot_id = 0 }) == 0
  and not stranger_baby.depopped)
M.instance_id = 55
hatcher.target, hatcher.task_activities = M.add(M.mob({ npc_type = 406013 })), { [920370] = { [0] = true } }
M.check("F133: the incubator does nothing inside an instance", event_item_click_cast({ owner = hatcher, slot_id = 0 }) == 0)

M.reset()
M.load("global/items/88283.lua")
local finder = M.add(M.mob({ client = true }))
event_item_click({ owner = finder })
M.check("F133: the Bloodwolf Spirit Pouch gives its hint", said("Cogwittle"))

-- F134: Revered Impressions (5787) credits the cockatrice feather step (activity 3)
M.reset()
M.load("dreadlands/a_petrifier_cockatrice.lua")
local random = math.random
math.random = function() return 1 end
local artisan = M.add(M.mob({ client = true, tasks_active = { [5787] = true }, items = { 34998 } }))
event_killed_merit({ self = M.mob({ npc_type = 86000 }), other = artisan })
M.check("F134: a kill with the impression book updates activity 3 of task 5787",
  calls("call:UpdateTaskActivity", 5787, 3, 1) == 1 and M.count("call:UpdateTaskActivity") == 1)
M.clear_calls()
artisan.items = {}
event_killed_merit({ self = M.mob({ npc_type = 86000 }), other = artisan })
M.check("F134: without the book it only says the book is missing", M.count("call:UpdateTaskActivity") == 0 and said("impression book"))
math.random = function() return 50 end
artisan.items = { 34998 }
M.clear_calls()
event_killed_merit({ self = M.mob({ npc_type = 86000 }), other = artisan })
M.check("F134: most kills (80%) give no impression", M.count("call:UpdateTaskActivity") == 0)
math.random = random

-- F135: the new Toxxulia spires mark a player standing in the circle ------------
M.reset()
M.load("toxxulia/The_Norrath_Spires.lua")
local spires = M.add(M.mob({ npc_type = 414092, x = 100, y = -50 }))
event_spawn({ self = spires })
M.check("F135: the spires set a 120-unit proximity around themselves",
  eqcalls("set_proximity", -20, 220, -170, 70) == 1)
event_enter({ self = spires, other = M.mob({ client = true }) })
M.check("F135: entering the circle sets spire_tox for that player (what player.lua reads)",
  eqcalls("set_global", "spire_tox", "1", 1, "F") == 1)
event_exit({ self = spires, other = M.mob({ client = true }) })
M.check("F135: leaving the circle clears spire_tox", eqcalls("delete_global", "spire_tox") == 1)

-- F136: the bard 1.5 cooldowns are set for every NPC and player in the zone ------
M.reset()
M.load("necropolis/encounters/vesthon.lua")
DracDeath({ self = M.mob({ npc_type = 123189 }) })
M.check("F136: the Drac death sets drac_cooldown with option 3 (zone-wide, readable by player.lua)",
  eqcalls("set_global", "drac_cooldown", "1", 3, "m20") == 1)
M.reset()
M.load("necropolis/#Hsagra-s_Shade.lua")
M.qglobals = { bard15 = "2" }
local shade = M.add(M.mob({ npc_type = 123172 }))
local bard = M.add(M.mob({ client = true, class = 8 }))
event_trade({ self = shade, other = bard, trade = M.trade(shade, bard, { 77608, 77609, 77610, 77611 }) })
M.check("F136: handing Hsagra her relics sets hsagra_cooldown with option 3",
  eqcalls("set_global", "hsagra_cooldown", "1", 3, "m20") == 1)
M.check("F136: and still starts the Vesthon event", eqcalls("spawn2", 123167) == 1)
M.done()

-- F125: class checks accept any of a multiclass character's classes. In the
-- mock, `class` is the primary class and `classes` the others; Client:Class()
-- spells class 5 "Shadowknight", as the release rules make the server do.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local function said(pat)
  for _, c in ipairs(M.calls) do
    if (c[1] == "Say" or c[1] == "Emote") and tostring(c[3]):find(pat, 1, true) then return true end
  end
  return false
end
local function rewards()
  local out = {}
  for _, c in ipairs(M.calls) do if c[1] == "QuestReward" then out[#out + 1] = c[8] end end
  return table.concat(out, ",")
end
local function client(primary, others, extra)
  local t = { client = true, class = primary, classes = {}, race = 1 }
  for _, id in ipairs(others or {}) do t.classes[id] = true end
  for k, v in pairs(extra or {}) do t[k] = v end
  return M.add(M.mob(t))
end

-- the helper module
local mc = require("multiclass")
local wiz_pal = client(Class.WIZARD, { Class.PALADIN, Class.WARRIOR })
M.check("F125: pick_name keeps the primary class when it is listed",
  mc.pick_name(client(Class.PALADIN, { Class.WARRIOR }), { "Warrior", "Paladin" }) == "Paladin")
M.check("F125: pick_name falls back to the first listed class the character has",
  mc.pick_name(wiz_pal, { "Warrior", "Paladin", "Shadow Knight" }) == "Warrior")
M.check("F125: pick_name returns the list's spelling for a Shadow Knight",
  mc.pick_name(client(Class.SHADOWKNIGHT), { "Warrior", "Shadow Knight" }) == "Shadow Knight")
M.check("F125: pick_key and pick_id return nil when no class fits",
  mc.pick_key(client(Class.WIZARD), { [1] = 1, [3] = 3 }) == nil and mc.pick_id(client(Class.MONK), { 11, 12 }) == nil)

-- Freeport West: Shana Liskia's Arcane Scientist armor talks to any caster class
M.reset()
M.load("freeportwest/Shana_Liskia.lua")
local shana = M.add(M.mob({ npc_type = 9001, name = "Shana" }))
event_say({ self = shana, other = client(Class.WARRIOR, { Class.WIZARD }), message = "special sewing kit" })
M.check("F125: Shana explains the sewing kit to a Warrior with Wizard as a second class", said("This kit"))
M.clear_calls()
event_say({ self = shana, other = client(Class.WARRIOR), message = "special sewing kit" })
M.check("F125: Shana does not explain it to a pure Warrior", not said("This kit"))

-- Dranik: the Shadow Knight epic 2.0 chest (the "Shadow Knight" name never matched)
for _, who in ipairs({ { Class.SHADOWKNIGHT }, { Class.WARRIOR, { Class.SHADOWKNIGHT } } }) do
  M.reset()
  M.load("dranik/player.lua")
  M.qglobals = { shadowknight_epic = "11" }
  event_loot({ self = client(who[1], who[2]), item = M.item(55903), corpse = M.mob({ npc_type = 336000 }) })
  M.check(("F125: looting the SK epic item spawns its chest (primary class %d)"):format(who[1]),
    M.count("spawn2", function(c) return c[2] == 893 end) == 1)
end

-- Causeway: Vorkiev's plate gloves (one piece, the primary class first)
local function vorkiev(primary, others)
  M.reset()
  M.load("causeway/Vorkiev.lua")
  local npc = M.add(M.mob({ npc_type = 303100 }))
  local c = client(primary, others, { GetFaction = function() return 1 end, GetGM = function() return false end })
  event_trade({ self = npc, other = c, trade = M.trade(npc, c, { 51446, 51453, 51453 }) })
  return rewards()
end
M.check("F125: Vorkiev gives a Wizard/Paladin/Warrior one pair of gloves, the Warrior's", vorkiev(Class.WIZARD, { Class.PALADIN, Class.WARRIOR }) == "70744")
M.check("F125: Vorkiev gives a Paladin the Paladin gloves", vorkiev(Class.PALADIN) == "70758")
M.check("F125: Vorkiev gives a Shadow Knight the Shadow Knight gloves", vorkiev(Class.SHADOWKNIGHT) == "70772")

-- Dranik's Scar: Karsor the Mad deciphers a Shadow Knight's rune
M.reset()
M.load("draniksscar/#Karsor_the_Mad.lua")
local karsor = M.add(M.mob({ npc_type = 302000 }))
local sk = client(Class.SHADOWKNIGHT, {}, { GetRaceName = function() return "Dark Elf" end, HasSpellScribed = function() return false end,
  GetFaction = function() return 1 end })
event_trade({ self = karsor, other = sk, trade = M.trade(karsor, sk, { 59983 }) })
M.check("F125: Karsor gives a Shadow Knight the first Shadow Knight spell", rewards() == "77066")

-- Caster weapon charm: scales on any of the owner's caster classes
M.reset()
M.load("global/items/CHRMCasterWeapon.lua")
local charm = M.mob({})
event_scale_calc({ self = charm, owner = client(Class.WARRIOR, { Class.WIZARD }, { GetSkill = function() return 200 end }) })
M.check("F125: a Warrior/Wizard with maxed caster skills gets the full caster charm scale", charm.scale == 1)
event_scale_calc({ self = charm, owner = client(Class.WARRIOR, {}, { GetSkill = function() return 200 end }) })
M.check("F125: a pure Warrior gets no caster charm scale", charm.scale == 0)

-- Brotherhood charm: a member shares a class when any of their classes match
M.reset()
M.load("global/items/CHRMBrotherhood.lua")
local owner = client(Class.WIZARD, { Class.WARRIOR }, { race = 2 })
local mate = client(Class.WARRIOR, {}, { race = 3 })
local stranger = client(Class.MONK, {}, { race = 4 })
owner.group = M.group({ [0] = owner, [1] = mate, [2] = stranger })
charm = M.mob({})
event_scale_calc({ self = charm, owner = owner })
M.check("F125: Brotherhood counts a member who shares the owner's second class", math.abs(charm.scale - 0.2) < 1e-9)

M.done()

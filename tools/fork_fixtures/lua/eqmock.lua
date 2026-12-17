-- Minimal stand-in for the EQEmu Lua quest API, for the fork's behavior
-- fixtures (tools/fork_fixtures/run_fixtures.py sets QUESTS and FIXTURES).
-- It covers only what the fixtures' scripts call; an unknown CamelCase method
-- on a mob is recorded and returns nothing. Works on LuaJIT and Lua 5.1-5.4.
local M = {}
local QUESTS = os.getenv("QUESTS") or ((os.getenv("FIXTURES") or ".") .. "/../../../Release-NMS-Quests")
package.path = QUESTS .. "/lua_modules/?.lua;" .. package.path
unpack = unpack or table.unpack
-- LuaJIT (the server) has the "bit" library; plain Lua 5.x gets a small band()
if not pcall(require, "bit") then
  package.preload.bit = function()
    local function band(a, b)
      a, b = math.floor(a), math.floor(b)
      local r, v = 0, 1
      while a > 0 and b > 0 do
        local x, y = a % 2, b % 2
        if x == 1 and y == 1 then r = r + v end
        a, b, v = (a - x) / 2, (b - y) / 2, v * 2
      end
      return r
    end
    return { band = band }
  end
end
string.findi = function(s, p) return string.find(s:lower(), p:lower(), 1, true) ~= nil end
Event = setmetatable({}, { __index = function(_, k) return k end })
MT = setmetatable({}, { __index = function(_, k) return k end })
SpecialAbility = setmetatable({}, { __index = function(_, k) return k end })
Class = { WARRIOR = 1, CLERIC = 2, PALADIN = 3, RANGER = 4, SHADOWKNIGHT = 5, DRUID = 6, MONK = 7,
  BARD = 8, ROGUE = 9, SHAMAN = 10, NECROMANCER = 11, WIZARD = 12, MAGICIAN = 13, ENCHANTER = 14,
  BEASTLORD = 15, BERSERKER = 16 }

local next_id = 1000
M.calls, M.data, M.entities, M.handlers, M.timers = {}, {}, {}, {}, {}
M.self = nil
M.zone_id = 0

local function rec(name, ...) M.calls[#M.calls + 1] = { name, ... } end
M.rec = rec
function M.count(name, pred)
  local n = 0
  for _, c in ipairs(M.calls) do if c[1] == name and (not pred or pred(c)) then n = n + 1 end end
  return n
end
function M.clear_calls() M.calls = {} end

-- Mobs ---------------------------------------------------------------------
local Mob = {}
Mob.__index = function(t, k)
  local m = Mob[k]
  if m then return m end
  -- unknown CamelCase method on a mock: record and return nothing
  if type(k) == "string" and k:match("^%u") then
    return function(self, ...) rec("call:" .. k, self, ...) end
  end
  return nil
end
local INVALID = setmetatable({ valid = false }, Mob)
M.INVALID = INVALID

function M.mob(t)
  t = t or {}
  next_id = next_id + 1
  t.id = t.id or next_id
  t.valid = true
  t.x, t.y, t.z = t.x or 0, t.y or 0, t.z or 0
  t.hp, t.maxhp = t.hp or 100, t.maxhp or 100
  t.items = t.items or {}
  return setmetatable(t, Mob)
end
function M.add(m) M.entities[#M.entities + 1] = m; return m end
function M.remove(m)
  for i, e in ipairs(M.entities) do if e == m then table.remove(M.entities, i); break end end
  m.depopped = true
end

function Mob:GetID() return self.valid and self.id or 0 end
function Mob:GetNPCTypeID() return self.npc_type or 0 end
function Mob:IsClient() return self.valid and self.client == true end
function Mob:IsNPC() return self.valid and self.npc_type ~= nil end
function Mob:IsBot() return self.valid and self.bot == true end
function Mob:IsMerc() return self.valid and self.merc == true end
function Mob:IsPet() return self.pet == true end
function Mob:CastToClient() return self end
function Mob:CastToNPC() return self end
function Mob:CastToMob() return self end
function Mob:CharacterID() return self.char_id or 0 end
function Mob:GetName() return self.name or "mob" end
function Mob:GetCleanName() return self.name or "mob" end
-- like the server's null-safe wrappers, an empty (invalid) mob answers 0 / ""
function Mob:GetX() return self.valid and self.x or 0 end
function Mob:GetY() return self.valid and self.y or 0 end
function Mob:GetZ() return self.valid and self.z or 0 end
function Mob:GetHeading() return 0 end
function Mob:CalculateDistance(x, y, z)
  return math.sqrt((self.x - x) ^ 2 + (self.y - y) ^ 2 + (self.z - z) ^ 2)
end
function Mob:GetHP() return self.valid and self.hp or 0 end
function Mob:GetMaxHP() return self.valid and self.maxhp or 0 end
function Mob:GetHPRatio() return self.valid and self.hp * 100 / self.maxhp or 0 end
function Mob:Heal() rec("Heal", self); if self.valid then self.hp = self.maxhp end end
function Mob:GetNPCStat(stat) return self.valid and (self.stats or {})[stat] or 0 end
function Mob:GetEntityVariable(k) return self.valid and (self.vars or {})[k] or "" end
function Mob:SetEntityVariable(k, v)
  if self.valid then self.vars = self.vars or {}; self.vars[k] = v end
  rec("SetEntityVariable", self, k, v)
end
function Mob:SetHP(v) self.hp = v; rec("SetHP", self, v) end
function Mob:Message(t, text) rec("Message", self, text) end
function Mob:Say(text) rec("Say", self, text) end
function Mob:Shout(text) rec("Shout", self, text) end
function Mob:Emote(text) rec("Emote", self, text) end
function Mob:SummonItem(id, charges) rec("SummonItem", self, id); self.items[#self.items + 1] = id end
function Mob:IsGrouped() return self.group ~= nil end
function Mob:GetGroup() return self.group or INVALID end
function Mob:GetOwner() return self.owner or INVALID end
function Mob:GetGlobal(name) return (self.globals or {})[name] or "Undefined" end
function Mob:SetGlobal(name, v) self.globals = self.globals or {}; self.globals[name] = v; rec("SetGlobal", self, name, v) end
function Mob:Depop() rec("Depop", self); M.remove(self) end
function Mob:GetStartZone() return self.start_zone or 0 end
function Mob:CountItem(id)
  local n = 0
  for _, i in ipairs(self.items) do if i == id then n = n + 1 end end
  return n
end
function Mob:HasItem(id) return self:CountItem(id) > 0 end
function Mob:ReturnHandinItems(client) rec("ReturnHandinItems", self, client) end
function Mob:CheckHandin(client, handin, required, items)
  rec("CheckHandin", self, client)
  -- like NPC::CheckHandin, later calls in one trade draw on what earlier calls
  -- left (M.trade_left), so an item cannot be taken twice
  for k, n in pairs(required) do
    if math.min(handin[k] or 0, M.trade_left[k] or (handin[k] or 0)) < n then return false end
  end
  for k, n in pairs(required) do
    M.trade_left[k] = (M.trade_left[k] or 0) - n
  end
  return true
end
function Mob:GetHateDamageTop() return self.top or INVALID end
function Mob:GetHateList()
  local list, i = self.hate or {}, 0
  return { entries = function() i = i + 1; if list[i] then return { ent = list[i] } end end }
end
function Mob:WipeHateList() rec("WipeHateList", self); self.hate = {} end
function Mob:SetInvul(v) self.invul = v; rec("SetInvul", self, v) end
function Mob:GetBucket(k) return (self.buckets or {})[k] or "" end
function Mob:SetBucket(k, v) self.buckets = self.buckets or {}; self.buckets[k] = tostring(v); rec("SetBucket", self, k, v) end
function Mob:IsTaskCompleted(t) return (self.tasks_done or {})[t] == true end
function Mob:IsTaskActive(t) return (self.tasks_active or {})[t] == true end
function Mob:HasClass(id) return (self.classes or {})[id] == true end
-- multiclass: `class` is the primary class, `classes` holds the others
function Mob:HasClassID(id) return self.valid and (self.class == id or (self.classes or {})[id] == true) or false end
function Mob:GetClassesBitmask()
  local m = 0
  for id = 1, 16 do if self:HasClassID(id) then m = m + 2 ^ (id - 1) end end
  return m
end
-- Client:Class() (client_ext) returns GetClassName(): the release rules
-- (World:UseOldShadowKnightClassExport = true) spell class 5 "Shadowknight"
local CLASS_NAME = { "Warrior", "Cleric", "Paladin", "Ranger", "Shadowknight", "Druid", "Monk", "Bard",
  "Rogue", "Shaman", "Necromancer", "Wizard", "Magician", "Enchanter", "Beastlord", "Berserker" }
function Mob:Class() return CLASS_NAME[self.class] or "" end
function Mob:GetClassName() return CLASS_NAME[self.class] or "" end
function Mob:GetClass() return self.class or 0 end
function Mob:GetRace() return self.race or 0 end
function Mob:IsRaidGrouped() return self.raid == true end
function Mob:AddToHateList(m, h) rec("AddToHateList", self, m, h) end
function Mob:SetScale(v) self.scale = v; rec("SetScale", self, v) end
function Mob:RemoveItem(id, n)
  for i, it in ipairs(self.items) do if it == id then table.remove(self.items, i); break end end
end
function Mob:QuestReward(...) rec("QuestReward", self, ...) end
-- recorded under the generic "call:" name, as before it had a body
function Mob:ModifyNPCStat(stat, v)
  rec("call:ModifyNPCStat", self, stat, v)
  if self.valid and stat == "max_hp" then self.maxhp = tonumber(v) end
end
function Mob:GetTarget() return self.target or INVALID end
-- task_activities = { [task] = { [activity] = true } }
function Mob:IsTaskActivityActive(t, a) return ((self.task_activities or {})[t] or {})[a] == true end

-- Groups -------------------------------------------------------------------
local Group = {}
Group.__index = Group
function M.group(slots) -- slots: table indexed 0..5
  local g = setmetatable({ valid = true, slots = slots }, Group)
  for i = 0, 5 do if slots[i] and slots[i].client then slots[i].group = g end end
  return g
end
function Group:GetMember(i) return self.slots[i] or INVALID end
function Group:GroupCount()
  local n = 0
  for i = 0, 5 do if self.slots[i] then n = n + 1 end end
  return n
end

-- Items in a trade -----------------------------------------------------------
local Item = {}
Item.__index = Item
function M.item(id) return setmetatable({ valid = id ~= nil and id ~= 0, id = id or 0 }, Item) end
function Item:GetID() return self.id end
-- the native deliver update marks what it credited (set .delivered in a test)
function Item:GetTaskDeliveredCount() return self.delivered or 0 end
function Item:SetScale(v) self.scale = v; rec("SetScale", self, v) end
function M.trade(npc, client, ids)
  local t = { self = npc, other = client }
  M.trade_left = {}
  for i = 1, 8 do
    t["item" .. i] = M.item(ids[i])
    if ids[i] then M.trade_left[ids[i]] = (M.trade_left[ids[i]] or 0) + 1 end
  end
  return t
end

-- Entity list ----------------------------------------------------------------
local EL = {}
EL.__index = EL
local function npc_iter()
  local list = {}
  for _, e in ipairs(M.entities) do if e.npc_type then list[#list + 1] = e end end
  local i = 0
  return function() i = i + 1; return list[i] end
end
function EL:GetNPCList() return { entries = npc_iter() } end
function EL:GetMobByNpcTypeID(t) for _, e in ipairs(M.entities) do if e.npc_type == t then return e end end return INVALID end
EL.GetNPCByNPCTypeID = EL.GetMobByNpcTypeID
function EL:IsMobSpawnedByNpcTypeID(t) return EL.GetMobByNpcTypeID(self, t).valid end
function EL:GetClientList()
  local list = {}
  for _, e in ipairs(M.entities) do if e.client then list[#list + 1] = e end end
  local i = 0
  return { entries = function() i = i + 1; return list[i] end }
end
function EL:GetSpawnByID(id) return M.mob({ spawn_id = id }) end
function EL:GetClientByCharID(id)
  for _, e in ipairs(M.entities) do if e.client and e.valid and e.char_id == id then return e end end
  return INVALID
end
function EL:GetMobID(id) for _, e in ipairs(M.entities) do if e.id == id then return e end end return INVALID end

-- eq.* -----------------------------------------------------------------------
eq = {}
function eq.get_entity_list() return setmetatable({}, EL) end
function eq.spawn2(npc_type, grid, unused, x, y, z, h)
  local m = M.add(M.mob({ npc_type = npc_type, x = x, y = y, z = z }))
  rec("spawn2", npc_type, m)
  if M.on_spawn then M.on_spawn(m) end
  return m
end
function eq.unique_spawn(npc_type, grid, unused, x, y, z, h)
  local existing = EL.GetMobByNpcTypeID(nil, npc_type)
  if existing.valid then rec("unique_spawn_reused", npc_type); return existing end
  local m = M.add(M.mob({ npc_type = npc_type, x = x, y = y, z = z }))
  rec("unique_spawn", npc_type, m)
  if M.on_spawn then M.on_spawn(m) end
  return m
end
function eq.depop(npc_type)
  if npc_type then
    local m = EL.GetMobByNpcTypeID(nil, npc_type)
    rec("depop", npc_type)
    if m.valid then M.remove(m) end
  else
    rec("depop_self", M.self)
    if M.self then M.remove(M.self) end
  end
end
function eq.depop_with_timer() rec("depop_with_timer", M.self); if M.self then M.remove(M.self) end end
function eq.depop_all(npc_type)
  rec("depop_all", npc_type)
  for i = #M.entities, 1, -1 do
    if M.entities[i].npc_type == npc_type then M.entities[i].depopped = true; table.remove(M.entities, i) end
  end
end
function eq.set_timer(name, ms) rec("set_timer", name, ms); M.timers[name] = ms end
function eq.stop_timer(name) rec("stop_timer", name); M.timers[name] = nil end
function eq.stop_all_timers() rec("stop_all_timers"); M.timers = {} end
function eq.signal(t, s, d) rec("signal", t, s, d) end
function eq.zone_emote(t, text) rec("zone_emote", text) end
function eq.set_next_hp_event(hp) rec("set_next_hp_event", hp); M.next_hp = hp end
function eq.get_data(k) return M.data[k] or "" end
function eq.set_data(k, v) M.data[k] = v; rec("set_data", k, v) end
function eq.get_zone_instance_id() return 0 end
M.expedition_members = 0
function eq.get_expedition()
  return { valid = M.expedition_members > 0,
    GetName = function() return M.expedition_name or "" end,
    GetMemberCount = function() return M.expedition_members end,
    SetLootEventBySpawnID = function(_, id, name) rec("SetLootEventBySpawnID", id, name) end }
end
function eq.get_zone_id() return M.zone_id end
M.zone_vars = {}
function eq.get_zone()
  return { GetZoneID = function() return M.zone_id end,
    GetInstanceID = function() return M.instance_id or 0 end,
    GetInstanceVersion = function() return M.instance_version or 0 end,
    GetVariable = function(_, k) return M.zone_vars[k] or "" end,
    SetVariable = function(_, k, v) M.zone_vars[k] = v end }
end
function eq.set_proximity(...) rec("set_proximity", ...) end
M.qglobals = {}
function eq.get_qglobals() return M.qglobals end
function eq.delete_global(n) rec("delete_global", n) end
function eq.set_global(...) rec("set_global", ...) end
function eq.ChooseRandom(a, ...) return a end
function eq.move_to(...) rec("move_to", ...) end
function eq.say_link(text, silent, label) return "[" .. (label or text) .. "]" end
function eq.register_npc_event(name, evt, npc_id, fn)
  M.handlers[npc_id] = M.handlers[npc_id] or {}
  M.handlers[npc_id][evt] = fn
end
function eq.handin(req)
  rec("handin", req)
  for id, n in pairs(req) do if (M.trade_left[id] or 0) < n then return false end end
  for id, n in pairs(req) do M.trade_left[id] = M.trade_left[id] - n end
  return true
end

-- Test helpers ---------------------------------------------------------------
M.failures = 0
function M.check(name, cond)
  if cond then print("ok   " .. name) else print("FAIL " .. name); M.failures = M.failures + 1 end
end
function M.done()
  print(M.failures == 0 and "all passed" or (M.failures .. " FAILED"))
  os.exit(M.failures == 0 and 0 or 1)
end
function M.reset()
  M.calls, M.data, M.entities, M.handlers, M.timers = {}, {}, {}, {}, {}
  M.self, M.on_spawn, M.next_hp = nil, nil, nil
  M.expedition_members = 0
  M.expedition_name = nil
  M.zone_id, M.instance_id, M.instance_version, M.zone_vars = 0, 0, 0, {}
  M.qglobals = {}
end
function M.load(path)
  local f = assert(loadfile(QUESTS .. "/" .. path, "t"))
  f()
end
return M

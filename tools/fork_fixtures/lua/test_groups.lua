-- F39, F36, F57, F67: group credit and group moves read all six group slots
-- (a departed member can leave a gap below GroupCount()).
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local QUESTS = os.getenv("QUESTS") or "../../../Release-NMS-Quests"
local function client(id, extra)
  local t = { client = true, char_id = id, name = "char" .. id }
  for k, v in pairs(extra or {}) do t[k] = v end
  return M.add(M.mob(t))
end
local function rings(c)
  local n = 0
  for _, call in ipairs(M.calls) do if call[1] == "SummonItem" and call[2] == c and call[3] == 29214 then n = n + 1 end end
  return n
end

-- Grenic Drere (F39) ------------------------------------------------------
M.load("povalor/Grenic_Drere.lua")
local grenic = M.add(M.mob({ npc_type = 211108, name = "Grenic" }))
local leader, member, payer = client(1), client(4), client(5)
local bot = M.add(M.mob({ npc_type = 99999, bot = true }))
M.group({ [0] = leader, [2] = bot, [4] = member, [5] = payer }) -- gaps at 1 and 3
event_trade({ self = grenic, other = payer, trade = M.trade(grenic, payer, { 29281, 29292, 29293, 29294 }) })
M.check("Grenic: payer in slot 5 behind gaps and a bot gets the ring", rings(payer) == 1)
M.check("Grenic: leader in slot 0 gets the ring once", rings(leader) == 1)
M.check("Grenic: member in slot 4 gets the ring", rings(member) == 1)
M.check("Grenic: three rings in all (bot skipped, no duplicates)", M.count("SummonItem") == 3)
M.check("Grenic: three access flags", M.count("call:SetAccountBucket") == 3)
M.clear_calls()
local solo = client(9)
event_trade({ self = grenic, other = solo, trade = M.trade(grenic, solo, { 29281, 29292, 29293, 29294 }) })
M.check("Grenic: solo payer gets the ring", rings(solo) == 1 and M.count("SummonItem") == 1)
M.clear_calls()
event_trade({ self = grenic, other = solo, trade = M.trade(grenic, solo, { 29281, 29292 }) })
M.check("Grenic: incomplete hand-in gives nothing", M.count("SummonItem") == 0)

-- Gunthak skeletons (F67): a cleric in slot 5 behind a gap is found ---------
for _, f in ipairs({ "gunthak/a_deadly_skeletal_sailor.lua", "gunthak/a_savage_skeletal_sailor.lua", "gunthak/a_vicious_skeleton.lua" }) do
  M.reset()
  M.load(f)
  local killer = client(10)
  local cleric = client(11, { globals = { Millius_Cleric = "1" } })
  M.group({ [0] = killer, [5] = cleric }) -- GroupCount 2: the old loop read slots 0 and 1 only
  local rnd = math.random
  math.random = function() return 1 end
  event_death_complete({ self = M.add(M.mob({ npc_type = 224000 })), other = killer })
  math.random = rnd
  M.check(f .. ": cleric in slot 5 gets the spirit", cleric.globals.Millius_Cleric == "2")
end

-- Tower of Frozen Shadow PortChars (F57) -------------------------------------
M.reset()
M.load("frozenshadow/player.lua")
local self_c = client(20, { x = 0, y = 0, z = 0 })
local near = client(21, { x = 5, y = 0, z = 0 })
M.group({ [0] = self_c, [5] = near })
PortChars({ self = self_c }, 50, 1, 2, 3, 4)
local moved = {}
for _, c in ipairs(M.calls) do if c[1] == "call:MovePCInstance" then moved[c[2]] = true end end
M.check("Frozen Shadow: member in slot 5 is moved", moved[near] == true)
M.check("Frozen Shadow: the clicker is moved", moved[self_c] == true)

-- Qinimi councilman MoveGroup (F36), loaded with the local made reachable ------
M.reset()
local src = io.open(QUESTS .. "/qinimi/#Councilman_Sislono_Nislan.lua"):read("*a")
src = src:gsub("local function MoveGroup", "function MoveGroup", 1)
assert((loadstring or load)(src, "qinimi"))()
local a, b = client(30, { x = 0, y = 0, z = 0 }), client(31, { x = 3, y = 0, z = 0 })
local g = M.group({ [0] = a, [5] = b })
MoveGroup(g, 0, 0, 0, 50, 1, 2, 3, 4)
moved = {}
for _, c in ipairs(M.calls) do if c[1] == "call:MovePCInstance" then moved[c[2]] = true end end
M.check("Qinimi: member in slot 5 is moved", moved[b] == true and moved[a] == true)
M.done()

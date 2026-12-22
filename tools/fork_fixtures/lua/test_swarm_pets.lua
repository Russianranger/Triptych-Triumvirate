-- F153: the wards of the higher AA ranks cast their aura the way WARDClericPet9
-- and its siblings do, and only on the pets' NPC ids.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")

local function ward(file, npc_type)
  M.load("global/" .. file .. ".lua")
  local w = M.add(M.mob({ npc_type = npc_type, name = file }))
  M.self = w; M.timers = {}; M.clear_calls()
  event_spawn({ self = w })
  local first, every = M.timers["first_cast"], M.timers["cast_spell"]
  if first then event_timer({ self = w, timer = "first_cast" }) end
  local cast
  for _, c in ipairs(M.calls) do if c[1] == "call:CastSpell" then cast = c[3] end end
  return first, every, cast, M.timers["first_cast"]
end

local same = true
for file, casts in pairs({
  a_holy_ward = { [1520001725] = 12708, [1520001726] = 12709, [1520001727] = 12710, [1520001728] = 12710,
    [1520001729] = 12710, [1520001730] = 12710 },
  a_nature_ward = { [1520001731] = 4795, [1520001734] = 4795, [1520001737] = 4795 },
  an_ancestor_ward = { [1520001738] = 4795, [1520001739] = 4795, [1520001740] = 4795 },
  an_arcane_ward = { [1520001741] = 4841, [1520001742] = 4841, [1520001743] = 4841, [1520001744] = 4841,
    [1520001745] = 4841 },
}) do
  for id, spell in pairs(casts) do
    local first, every, cast, left = ward(file, id)
    if not (first == 1000 and every == 10000 and cast == spell and not left) then
      same = false
      print("FAIL " .. file .. " " .. id .. " casts " .. tostring(cast))
    end
  end
end
M.check("each ward casts its rank's aura after one second, then every ten", same)

local first, every = ward("an_arcane_ward", 730258)
M.check("the Pillars of Alra NPC of the same name casts nothing", not first and not every)

M.load("global/an_elemental_horde.lua")
local looks = {}
for _ = 1, 200 do
  M.clear_calls()
  event_spawn({ self = M.mob({ npc_type = 1520001756 }) })
  looks[M.calls[1][3]] = true
end
M.check("Host of the Elements calls all four elements", looks[0] and looks[1] and looks[2] and looks[3])
M.done()

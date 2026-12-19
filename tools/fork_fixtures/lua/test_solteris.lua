-- F121: Sol Teris encounters test NPCs with .valid (a lookup for a dead NPC
-- returns an empty object, never nil) and walk the NPC list with .entries.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local function said(text) return M.count("Say", function(c) return c[3] == text end) end
local function timer_set(name, mob)
  return M.count("call:SetTimerMS", function(c) return c[3] == name and (mob == nil or c[2] == mob) end)
end
local function spawned(npc_type, pred)
  return M.count("spawn2", function(c) return c[2] == npc_type and (pred == nil or pred(c[3])) end)
end

-- Commodus --------------------------------------------------------------------
M.load("solteris/encounters/commodus.lua")
local commodus = M.add(M.mob({ npc_type = 421065 }))
local player = M.add(M.mob({ client = true }))
M.check("F121: Commodus counts no Aspects when none are up", #live_aspects() == 0)
Commodus_Combat({ self = commodus, other = player, joined = true })
M.check("F121: Commodus can be fought once every Aspect is dead",
  M.count("WipeHateList") == 0 and said("My Aspects are not yet finished with you.") == 0 and timer_set("strike", commodus) == 1)
M.add(M.mob({ npc_type = 421070 }))
M.clear_calls()
Commodus_Combat({ self = commodus, other = player, joined = true })
M.check("F121: Commodus still resets while an Aspect lives",
  M.count("WipeHateList") == 1 and said("My Aspects are not yet finished with you.") == 1)
M.clear_calls()
local ok = pcall(Commodus_Timer, { self = commodus, timer = "magma" })
M.check("F121: Commodus's magma timer walks the NPC list and spawns magma", ok and spawned(421080) == 2)
for i = 1, 8 do M.add(M.mob({ npc_type = 421080 })) end
M.clear_calls()
Commodus_Timer({ self = commodus, timer = "magma" })
M.check("F121: Commodus's magma stops at the cap", spawned(421080) == 0)

-- Balreth ---------------------------------------------------------------------
local function balreth_setup(members, with_controller)
  M.reset()
  M.load("solteris/encounters/balreth.lua")
  M.expedition_members = members
  local ctrl
  if with_controller then ctrl = M.add(M.mob({ npc_type = 421000, vars = { balreth_tier = "0" } })) end
  local balreth = M.add(M.mob({ npc_type = 421040, x = 500, y = 500, z = 50 }))
  return balreth, ctrl
end
for _, members in ipairs({ 6, 1 }) do
  local balreth = balreth_setup(members, true)
  Balreth_Timer({ self = balreth, timer = "phase" })
  M.check(("F121: Balreth at full HP does nothing on the first tick (%d in the expedition)"):format(members),
    M.count("Heal") == 0 and spawned(421043) == 0 and spawned(421041) == 0 and not balreth.depopped)
end
local balreth, ctrl = balreth_setup(6, true)
balreth.hp = 15
Balreth_Timer({ self = balreth, timer = "phase" })
M.check("F121: Balreth at 15% splits into two golems beside him and leaves",
  spawned(421041, function(m) return math.abs(m.x - 500) <= 25 and math.abs(m.y - 500) <= 25 end) == 2
  and spawned(421043) == 0 and balreth.depopped == true and ctrl.vars.balreth_tier == "1")
balreth = balreth_setup(6, false)
balreth.hp = 15
Balreth_Timer({ self = balreth, timer = "phase" })
M.check("F121: without the instance controller Balreth does not split", spawned(421041) == 0 and not balreth.depopped)
balreth = balreth_setup(6, true)
local g1 = M.add(M.mob({ npc_type = 421041, hp = 15 }))
local g2 = M.add(M.mob({ npc_type = 421041, hp = 60 }))
M.check("F121: Balreth's golem list finds every golem of a type", #live_golems() == 3)

-- Mayong's Mistresses ---------------------------------------------------------
local function mistresses_setup()
  M.reset()
  M.load("solteris/encounters/mistresses.lua")
  local ctrl = M.add(M.mob({ npc_type = 421000, vars = { mistresses_artifacts = "8" } }))
  local brenda = M.add(M.mob({ npc_type = 421002 }))
  local christine = M.add(M.mob({ npc_type = 421003 }))
  return ctrl, brenda, christine
end
local mctrl, brenda, christine = mistresses_setup() -- Althea was killed out of order
Guardian_Death({ self = M.add(M.mob({ npc_type = 421038 })) })
local on_living = M.count("call:SetTimerMS", function(c) return c[3] == "duel" and c[2].valid end)
M.check("F121: the ninth artifact starts the duel on a living sister", mctrl.vars.mistresses_duel == "1" and on_living == 1)
local bad = 0
for i = 1, 60 do
  mctrl, brenda, christine = mistresses_setup()
  Sister_Timer({ self = brenda, timer = "duel" })
  if (brenda.depopped and christine.depopped) or (not brenda.depopped and not christine.depopped) then bad = bad + 1 end
end
M.check("F121: the duel always leaves exactly one living sister", bad == 0)

-- Irrissa ---------------------------------------------------------------------
M.reset()
M.load("solteris/encounters/irissa.lua")
local irissa = M.add(M.mob({ npc_type = 421055, hp = 97 }))
local summoner = M.add(M.mob({ npc_type = 421056, vars = { summoner_state = "waiting" } }))
ok = pcall(Irrissa_Timer, { self = irissa, timer = "phase" })
M.check("F121: Irrissa's first gate wakes a summoner", ok and summoner.vars.summoner_state == "active")

-- The Two Gods ----------------------------------------------------------------
M.reset()
M.load("solteris/encounters/two_gods.lua")
M.add(M.mob({ npc_type = 421000, vars = { gods_phase = "3" } }))
local mayong = M.add(M.mob({ npc_type = 421098, hp = 60 }))
Mayong_Timer({ self = mayong, timer = "gods_phase_check" })
M.check("F121: with Solusek dead, Mayong gains no attack in phase 3", M.count("call:ModifyNPCStat") == 0)
local solusek = M.add(M.mob({ npc_type = 421097, hp = 90 }))
M.clear_calls()
Mayong_Timer({ self = mayong, timer = "gods_phase_check" })
M.check("F121: the balance still empowers the healthier living god",
  M.count("call:ModifyNPCStat", function(c) return c[2] == solusek end) == 1)

M.done()

-- F99: Khati Sha spell jammers do not stack, failure clears the trial's NPCs,
-- and the next setup starts clean.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
math.randomseed(7)
M.load("acrylia/encounters/khati_sha.lua")
event_encounter_load({})

local JAMMER, PRISONER, ACOLYTE, SACRIFICE, GUARD, WDTRPMN = 154147, 154157, 154458, 154150, 154344, 154130
local function alive(t) local n = 0 for _, e in ipairs(M.entities) do if e.npc_type == t then n = n + 1 end end return n end
local function fire(m, evt, extra)
  local h = M.handlers[m.npc_type] and M.handlers[m.npc_type][evt]
  if not h then return end
  local prev = M.self; M.self = m
  local e = extra or {}; e.self = m
  h(e)
  M.self = prev
end
M.on_spawn = function(m) fire(m, Event.spawn) end

-- 1. A jammer does not count itself; a second one on the same spot is removed.
local a = eq.spawn2(JAMMER, 0, 0, 321, -258, -7, 56)
M.check("first jammer at a spot stays up", not a.depopped)
local b = eq.spawn2(JAMMER, 0, 0, 321, -258, -7, 56)
M.check("second jammer on the same spot is removed", b.depopped and not a.depopped)
local c = eq.spawn2(JAMMER, 0, 0, 363, -259, -7, 456)
M.check("jammer on another spot stays up", not c.depopped)
M.depopped = nil
eq.depop_all(JAMMER)

-- 2. The trial's waves never stack jammers on a spot that is still held.
local trap = M.add(M.mob({ npc_type = WDTRPMN, x = 0, y = 0, z = 0 }))
fire(trap, Event.signal, { signal = 1 })
M.check("start spawns 3 + 3 jammers", alive(JAMMER) == 6)
fire(trap, Event.timer, { timer = "jammers" })
M.check("respawn wave with every spot held adds none", alive(JAMMER) == 6)
fire(trap, Event.signal, { signal = 5 })
M.check("signal 5 (a spiritist died) arms the failure clean-up", M.timers["fail"] == 1)

-- 3. Failure clears every encounter-owned survivor.
M.add(M.mob({ npc_type = PRISONER })); M.add(M.mob({ npc_type = ACOLYTE })); M.add(M.mob({ npc_type = ACOLYTE }))
M.add(M.mob({ npc_type = SACRIFICE }))
fire(trap, Event.timer, { timer = "fail" })
M.check("failure clears jammers", alive(JAMMER) == 0)
M.check("failure clears reanimated prisoners", alive(PRISONER) == 0)
M.check("failure clears reanimated acolytes (154458)", alive(ACOLYTE) == 0)
M.check("failure clears sacrifices", alive(SACRIFICE) == 0)
M.check("the trap depops with its respawn timer", M.count("depop_with_timer") == 1 and trap.depopped)

-- 4. Immediate retry: the respawned trap's setup starts clean.
M.add(M.mob({ npc_type = GUARD })); M.add(M.mob({ npc_type = GUARD })); M.add(M.mob({ npc_type = JAMMER, x = 1 }))
local trap2 = M.add(M.mob({ npc_type = WDTRPMN }))
fire(trap2, Event.timer, { timer = "setup" })
M.check("setup leaves exactly eight grimling guards", alive(GUARD) == 8)
M.check("setup clears a leftover jammer", alive(JAMMER) == 0)
fire(trap2, Event.signal, { signal = 1 })
M.check("retry starts with 3 + 3 jammers again", alive(JAMMER) == 6)

-- 5. The Ward of Life's success path clears both add types.
M.add(M.mob({ npc_type = PRISONER })); M.add(M.mob({ npc_type = ACOLYTE }))
local wol = M.add(M.mob({ npc_type = 154154 }))
M.self = wol
ChantSumCheck({ self = wol }, 8, 8)
M.check("Ward of Life activation clears prisoners and acolytes", alive(PRISONER) == 0 and alive(ACOLYTE) == 0)
M.done()

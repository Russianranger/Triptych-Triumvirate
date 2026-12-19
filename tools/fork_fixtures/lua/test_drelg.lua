-- F48: High Tactician Drelg's HP waves add their full count, the guards timer
-- stays capped, and a wipe resets the fight.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local HONOR, BLOOD = 1120002519, 1120002520
M.load("powar/High_Tactician_Drelg.lua")
local function alive(t) local n = 0 for _, e in ipairs(M.entities) do if e.npc_type == t then n = n + 1 end end return n end
local drelg = M.add(M.mob({ npc_type = 1120002518, hp = 90000, maxhp = 90000 }))
M.self = drelg
event_spawn({ self = drelg })
M.check("spawn arms the 95% wave", M.next_hp == 95)
drelg.hp = 13500 -- 15%: one big drop through every threshold
event_hp({ self = drelg })
M.check("one big drop adds all seven wave guards", alive(HONOR) + alive(BLOOD) == 7)
M.check("five honor and two blood guards (honor, honor, honor+blood, honor+blood+honor)", alive(HONOR) == 5 and alive(BLOOD) == 2)
event_timer({ self = drelg, timer = "guards" })
M.check("guards timer adds nothing while guards of both types live", alive(HONOR) + alive(BLOOD) == 7)
-- wipe
event_combat({ self = drelg, joined = false })
M.check("wipe removes every guard", alive(HONOR) + alive(BLOOD) == 0)
M.check("wipe heals Drelg to full", drelg.hp == drelg.maxhp)
M.check("wipe re-arms the 95% wave", M.next_hp == 95)
-- second attempt, gradual
for _, pct in ipairs({ 94, 59, 39, 19 }) do drelg.hp = drelg.maxhp * pct / 100; event_hp({ self = drelg }) end
M.check("second attempt gets every wave again (1+1+2+3)", alive(HONOR) + alive(BLOOD) == 7)
event_combat({ self = drelg, joined = true })
M.check("joining combat changes nothing", alive(HONOR) + alive(BLOOD) == 7)
-- timer cap once the wave guards are dead
eq.depop_all(HONOR); eq.depop_all(BLOOD)
event_timer({ self = drelg, timer = "guards" })
event_timer({ self = drelg, timer = "guards" })
M.check("guards timer keeps one of each, no more", alive(HONOR) == 1 and alive(BLOOD) == 1)
M.done()

-- F27, F100: Soke of Storms' paid challenge, yield and reset, and Edmuund
-- taking Soke's Missive.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local P = require("powar_shared")
local MSG, MISSIVE, BOLD = 86294, 86295, 1120002536
local function summoned(c, id)
  local n = 0
  for _, call in ipairs(M.calls) do if call[1] == "SummonItem" and call[2] == c and call[3] == id then n = n + 1 end end
  return n
end
local function alive(t) local n = 0 for _, e in ipairs(M.entities) do if e.npc_type == t then n = n + 1 end end return n end

M.load("potactics/Soke_of_Storms.lua")
local soke = M.add(M.mob({ npc_type = 1120002509, name = "Soke", hp = 1000, maxhp = 1000 }))
M.self = soke
local runner = M.add(M.mob({ client = true, char_id = 1 }))
local helper = M.add(M.mob({ client = true, char_id = 2 }))
local friend = M.add(M.mob({ client = true, char_id = 3 }))
P.set(runner, "edmuund_stage", "4"); P.set(friend, "edmuund_stage", "4")
event_spawn({ self = soke })
M.check("Soke arms his 10% event on spawn", M.next_hp == 10)

event_trade({ self = soke, other = runner, trade = M.trade(soke, runner, { MSG }) })
M.check("paying with Edmuund's Message starts the challenge", P.flagged(runner, "soke_challenge") and M.trade_left[MSG] == 0)
event_trade({ self = soke, other = friend, trade = M.trade(soke, friend, { MSG }) })
M.clear_calls()
event_trade({ self = soke, other = runner, trade = M.trade(soke, runner, { MSG }) })
M.check("a second message from the same runner is returned", M.trade_left[MSG] == 1 and M.count("ReturnHandinItems") == 1)

-- the fight: both paid challengers and an unpaid helper are on the hate list
soke.hate = { runner, helper, friend }
event_hp({ self = soke, hp_event = 10 })
M.check("every paid challenger on the hate list earns the word", P.flagged(runner, "soke_earned") and P.flagged(friend, "soke_earned"))
M.check("an unpaid helper earns nothing", not P.flagged(helper, "soke_earned"))
M.check("Soke yields: invulnerable, hate wiped, reset timer set", soke.invul == true and #soke.hate == 0 and M.timers["ready_again"] == 60000)
M.clear_calls()
event_hp({ self = soke, hp_event = 10 })
M.check("a second 10% event while yielded does nothing", M.count("set_data") == 0)

M.clear_calls()
event_say({ self = soke, other = runner, message = "message" })
M.check("asking for the message gives the missive", summoned(runner, MISSIVE) == 1 and P.flagged(runner, "soke_done"))
M.clear_calls()
event_say({ self = soke, other = runner, message = "message" })
M.check("asking again while carrying it gives nothing", summoned(runner, MISSIVE) == 0)

event_timer({ self = soke, timer = "ready_again" })
M.check("after the reset timer Soke heals, is attackable and re-armed", soke.invul == false and soke.hp == soke.maxhp and M.next_hp == 10)

-- Edmuund takes the missive alone once Soke's word is earned
M.load("powar/Edmuund.lua")
local edm = M.add(M.mob({ npc_type = 1120002400, name = "Edmuund" }))
M.self = edm
M.clear_calls()
event_trade({ self = edm, other = helper, trade = M.trade(edm, helper, { MISSIVE }) })
M.check("a missive from someone without soke_done is returned", M.trade_left[MISSIVE] == 1 and alive(BOLD) == 0)
runner.items = {} -- handed over
event_trade({ self = edm, other = runner, trade = M.trade(edm, runner, { MISSIVE }) })
M.check("the missive alone moves the runner to stage 5", P.get(runner, "edmuund_stage") == "5")
M.check("Edmuund the Bold is called", alive(BOLD) == 1)
M.clear_calls()
event_say({ self = edm, other = runner, message = "test" })
M.check("'test' at stage 5 does not add a second Bold while one lives", alive(BOLD) == 1)
eq.depop_all(BOLD) -- a wipe: the Bold one leaves
event_say({ self = edm, other = runner, message = "test" })
M.check("'test' at stage 5 calls him again after a wipe", alive(BOLD) == 1)

-- Soke replaces a lost missive only while the errand is still open
M.load("potactics/Soke_of_Storms.lua")
M.self = soke
M.clear_calls()
P.set(friend, "soke_done", "1") -- friend asked earlier, then lost the missive
event_say({ self = soke, other = friend, message = "message" })
M.check("a lost missive is replaced at stage 4", summoned(friend, MISSIVE) == 1)
M.clear_calls()
event_say({ self = soke, other = runner, message = "message" })
M.check("no replacement once the missive was delivered (stage 5)", summoned(runner, MISSIVE) == 0)

M.load("powar/Edmuund_the_Bold.lua")
local bold = M.entities[#M.entities]
bold.top = runner
event_death({ self = bold })
M.check("the Bold one's death finishes the plight", P.flagged(runner, "edmuund") and P.get(runner, "edmuund_stage") == "0")
M.done()

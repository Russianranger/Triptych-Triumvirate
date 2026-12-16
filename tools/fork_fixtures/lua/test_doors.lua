-- F26, F23: the Mechanotus mansion door answers on id 120; the Crescent Reach
-- throne door and Wayfarers whisper read the right fields.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
-- stub the zone modules these player scripts require
local function mkstub()
  return setmetatable({}, {
    __index = function(t, k) local s = mkstub(); rawset(t, k, s); return s end,
    __call = function() return 0, 1, 0 end,
  })
end
local stub = mkstub()
stub.ITEM = { key_configurable = 36445 }
for _, name in ipairs({ "sof_progression", "sof_fortress", "achievement_quest_blightfire_welcome", "achievement_quest_blightfire_champion" }) do
  package.preload[name] = function() return stub end
end
local function door(id) return { GetDoorID = function() return id end } end
local function messages(c, pat)
  local n = 0
  for _, call in ipairs(M.calls) do if call[1] == "Message" and call[2] == c and (not pat or tostring(call[3]):find(pat, 1, true)) then n = n + 1 end end
  return n
end

-- Mechanotus (F26) ---------------------------------------------------------
M.load("mechanotus/player.lua")
local p = M.add(M.mob({ client = true, char_id = 1 }))
event_click_door({ self = p, door = door(44) })
M.check("Mechanotus: OBJ_HANDLE_B (44) is ignored", messages(p) == 0)
event_click_door({ self = p, door = door(120) })
M.check("Mechanotus: door 120 reaches the mansion lock", messages(p, "clockwork lock") == 1)

-- Crescent Reach (F23) -----------------------------------------------------
M.reset()
M.zone_id = 394
eq.get_qglobals = function() return {} end
eq.is_lost_dungeons_of_norrath_enabled = function() return true end
M.load("crescent/player.lua")
local hero = M.add(M.mob({ client = true, char_id = 2, x = -226.163, y = -1239.01, z = 123.218 }))
hero.IsTaskActive = function(self, id) return id == 3039606 end
event_click_door({ self = hero, door = door(17) })
M.check("Crescent: another door does nothing", M.count("spawn2") == 0)
event_click_door({ self = hero, door = door(18) })
M.check("Crescent: the throne door calls Regan's echo", M.count("spawn2", function(c) return c[2] == 394930 end) == 1)
event_click_door({ self = hero, door = door(18) })
M.check("Crescent: no second echo while one is up", M.count("spawn2", function(c) return c[2] == 394930 end) == 1)
hero.IsTaskActive = function() return false end
eq.depop_all(394930)
event_click_door({ self = hero, door = door(18) })
M.check("Crescent: no echo without the task", M.count("spawn2", function(c) return c[2] == 394930 end) == 1)

hero.GetLevel = function() return 20 end
hero.start_zone = 394
M.clear_calls()
event_enter_zone({ self = hero })
M.check("Crescent: a level-15+ character who started here hears the whisper", messages(hero, "Wayfarers") == 1)
hero.start_zone = 1
M.clear_calls()
event_enter_zone({ self = hero })
M.check("Crescent: a character who started elsewhere does not", messages(hero, "Wayfarers") == 0)
M.done()

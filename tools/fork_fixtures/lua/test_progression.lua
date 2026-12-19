-- F13: the Lua progression reader treats objective names case-insensitively.
local M = dofile((os.getenv("FIXTURES") or ".") .. "/eqmock.lua")
local rules = { ["Custom:EnableSeasonalCharacters"] = "0" }
eq.get_rule = function(k) return rules[k] or "" end
local prog = require("nms_progression")
local c = M.mob({ client = true, char_id = 1 })
c.AccountID = function() return 77 end
c.buckets = {}
c.GetBucket = function(self, k) return self.buckets[k] or "" end
M.data["77-progress-flag-GoD"] = "Saryrn=1"
M.check("imported mixed-case flag 'Saryrn=1' unlocks GoD", prog.stage_complete(c, "GoD"))
M.check("reader returns the lowercased key", prog.get_stage_progress(c, "GoD").saryrn == "1")
M.data["77-progress-flag-GoD"] = "saryrn=1"
M.check("standard lowercase flag still unlocks GoD", prog.stage_complete(c, "GoD"))
M.data["77-progress-flag-GoD"] = "Saryrn=0"
M.check("a 0 value does not unlock", not prog.stage_complete(c, "GoD"))
M.data["77-progress-flag-RoK"] = "Lord Nagafen=1;LADY VOX=1"
M.check("mixed-case multi-objective stage unlocks RoK", prog.stage_complete(c, "RoK"))
M.data["77-progress-flag-RoK"] = "Lord Nagafen=1"
M.check("a missing objective still blocks RoK", not prog.stage_complete(c, "RoK"))
rules["Custom:EnableSeasonalCharacters"] = "3"
c.buckets["SeasonalCharacter"] = "3"
M.data["77-season-3-progress-flag-GoD"] = "SARYRN=1"
M.check("seasonal mixed-case flag unlocks GoD", prog.stage_complete(c, "GoD"))
M.done()

local fort = require("sof_fortress")

function event_spawn(e)
	fort.ensure_quest_drop(e.self, 1520007322, fort.ITEM.ring, 1)
end

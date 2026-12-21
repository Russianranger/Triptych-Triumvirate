local fort = require("sof_fortress")

function event_spawn(e)
	fort.ensure_quest_drop(e.self, 1520007326, fort.ITEM.toolkit, 1)
end

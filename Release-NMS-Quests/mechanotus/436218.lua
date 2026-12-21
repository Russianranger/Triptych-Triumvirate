-- An inconspicuous mechanic. Deliveries 9-12 may arrive separately.
local fort = require("sof_fortress")
local items = require("items")

function event_trade(e)
	fort.delivered(e, fort.ITEM.siege_notes)
	for _, id in ipairs({fort.ITEM.driveshaft, fort.ITEM.calibration, fort.ITEM.screws, fort.ITEM.schematics}) do
		if fort.delivered(e, id) and id == fort.ITEM.schematics and
			e.other:IsTaskActivityActive(fort.TASK_SPY_REPORTS, 13) then
			e.other:SummonItem(fort.ITEM.mis_driveshaft)
		end
	end
	items.return_items(e.self, e.other, e.trade)
end

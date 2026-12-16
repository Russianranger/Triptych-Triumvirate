-- Named by NPC id (fork fix F122): as Spiritseeker_Nadox.lua it never loaded, because no NPC has that name.
-- Static Version

function event_signal(e)
	e.self:AddItem(57085,1); -- Item: Ring of the Undead Spiritcharmer
	eq.set_data("shaman_epic15_nadox", "1",tostring(eq.seconds("2h"))); -- 2H Cooldown on event
end

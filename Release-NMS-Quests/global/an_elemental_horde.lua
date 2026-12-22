-- F153. Host of the Elements, ranks 7 and up (pets mageSwarm3 to 10): a mix of the
-- four elements, as mageSwarm.lua and mageSwarm2.lua do for the lower ranks.
function event_spawn(e)
	e.self:ChangeTexture(math.random(0, 3));
end

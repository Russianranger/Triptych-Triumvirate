-- Innoruk Event

-- Spawn (Timer in ms)
function event_spawn(e)
    e.self:Shout("You fools! I shall tear the life from your bodies for this trespass, and what you have done to my creations!");
end

function event_death_complete(e)
    -- `killer` was never defined; credit the killer (or a pet's owner) if a client
    local killer = e.other
    if killer ~= nil and killer.valid and killer:IsPet() then killer = killer:GetOwner() end
    if killer ~= nil and killer.valid and killer:IsClient() and math.random(1, 100) == 1 then
        killer:CastToClient():SetBucket('flag-semaphore', '204')
        killer:Signal(100)
    end
end

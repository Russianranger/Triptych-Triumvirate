-- CHRMBrotherhood

function event_scale_calc(e)

    local playerrace = e.owner:GetRace();
    local playerclass = e.owner:GetClass();
    local group = e.owner:GetGroup();
    local member;
    local matchcount = 0;

    -- Group slots are 0-5 and GetMember returns an object even for an empty
    -- slot, so read all six and skip empty ones and the owner: up to five other
    -- members share class or race, and five matches give the full 1.0 scale.
    -- The old 1-6 loop skipped slot 0 (FORK_FIXES.md F120).
    if(group.valid) then
        for i = 0, 5 do
            member = group:GetMember(i);
            if(member.valid and member:GetID() ~= e.owner:GetID()) then
                if((member:GetClass() == playerclass) or (member:GetRace() == playerrace)) then
                    matchcount = matchcount + 1
                end
            end
        end
    end

    e.self:SetScale(matchcount/5)

end

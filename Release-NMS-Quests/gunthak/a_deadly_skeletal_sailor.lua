-- mobs in Gunthak that potentially spawn Erudite Spirits for Cleric and Paladin quests

-- set spawn and NPC types for quest spirits
cleric_spawn, cleric_mob = 58663, 224338;
paladin_spawn, paladin_mob = 46892, 224008;



function event_death_complete(e)
    local result = math.random(100);
    local cleric = false;
    local paladin = false;
    local spirit_spawn_threshold = 20;

    if result > spirit_spawn_threshold then return end -- if we can't spawn anything, don't bother with the rest of the logic!

    -- the killer may be a pet (credit its owner) or not a player at all
    local killer = e.other;
    if killer.valid and not killer:IsClient() then killer = killer:GetOwner() end
    if not (killer.valid and killer:IsClient()) then return end
    local client = killer:CastToClient();

    -- GetGlobal returns "Undefined" (a true value) when unset; "1" means the quest is started and no spirit has spawned yet
    if client:IsGrouped() then -- if client is grouped, loop through client's group and look for people who need the spirits
        local other_group = client:GetGroup();
        for i = 0, 5 do -- all six slots: a departed member can leave a gap below GroupCount()
            local player = other_group:GetMember(i);
            if player.valid and player:IsClient() then -- skip mercs and bots
                -- check for clerics and paladins. stop looking for each one once you find it (so they don't get overwritten by other group members)
                if not cleric then cleric = player:GetGlobal("Millius_Cleric") == "1" and player or false end
                if not paladin then paladin = player:GetGlobal("Millius_Paladin") == "1" and player or false end
                if cleric and paladin then break end
            end
        end

    else -- if not grouped, just grab globals directly
        cleric = client:GetGlobal("Millius_Cleric") == "1" and client or false;
        paladin = client:GetGlobal("Millius_Paladin") == "1" and client or false;
    end

    -- see if anyone gets lucky!
    if cleric and (result <= (spirit_spawn_threshold / 2)) then
        local spawn_check = spawn_and_assign(cleric_spawn, cleric_mob)
        if spawn_check then cleric:SetGlobal("Millius_Cleric", "2", 1, "F") end

    elseif paladin and (result > (spirit_spawn_threshold / 2) and result <= spirit_spawn_threshold) then
        local spawn_check = spawn_and_assign(paladin_spawn, paladin_mob)
        if spawn_check then paladin:SetGlobal("Millius_Paladin", "2", 1, "F") end
    end
end

function spawn_and_assign(spawn_id, npc_id)
    local spawn = eq.get_entity_list():GetSpawnByID(spawn_id);
    local spirit = eq.unique_spawn(npc_id, 0, 0, spawn:GetX(), spawn:GetY(), spawn:GetZ(), spawn:GetHeading());

    if spirit then
        -- depop current... in the most painful way possible!
        for npc in eq.get_entity_list():GetNPCList().entries do
            if npc:GetSpawnPointID() == spawn_id then npc:Depop() end
        end
        
        spawn:SetNPCPointer(spirit:CastToNPC());
        return spirit
    end

    return false
end

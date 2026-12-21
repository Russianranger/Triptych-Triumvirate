-- F138. The 2026-12-01 release contains the spells and NPC templates but
-- no summon definitions or warder appearances. These are content tables.
-- Source: saltamontes5k/Triptych-Triumvirate aef9fe594354af8983a22b1c274ace40f9aca768
-- Release-NMS-Server/database/release-peq.zip (custom version 44), plus
-- only the two tables' changes in custom 90, 129, 135, 165, 166, 371 and 374.
-- Omit the surrogate id. Zone looks up (type, petpower), with the greatest
-- power no higher than the actual focus. Never overwrite an existing key
-- or create a dangling NPC reference. Keep batches under 32 KiB each.

INSERT INTO pets (type, petpower, npcID, temp, petcontrol, petnaming, monsterflag, equipmentset)
SELECT s.type, s.petpower, s.npcID, s.temp, s.petcontrol, s.petnaming, s.monsterflag, s.equipmentset
  FROM (
    SELECT '#Pixtt_Battlestrategist_pet' AS type, 0 AS petpower, 293201 AS npcID, 0 AS temp, 0 AS petcontrol, 0 AS petnaming, 0 AS monsterflag, -1 AS equipmentset
    UNION ALL SELECT '#Pixtt_Slaughteress_pet',0,293205,0,0,0,0,-1
    UNION ALL SELECT '#Pixtt_Venomblade_pet',0,293207,0,0,0,0,-1
    UNION ALL SELECT '15AVTallonSwarm',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'animateDead',-1,669,1,0,0,0,-1
    UNION ALL SELECT 'animateDead10',-1,1326,1,0,0,0,0
    UNION ALL SELECT 'animateDead11',-1,1327,1,0,0,0,0
    UNION ALL SELECT 'animateDead12',-1,1328,1,0,0,0,0
    UNION ALL SELECT 'animateDead13',-1,1329,1,0,0,0,0
    UNION ALL SELECT 'animateDead14',-1,1330,1,0,0,0,0
    UNION ALL SELECT 'animateDead15',-1,1331,1,0,0,0,0
    UNION ALL SELECT 'animateDead16',-1,1332,1,0,0,0,0
    UNION ALL SELECT 'animateDead17',-1,1333,1,0,0,0,0
    UNION ALL SELECT 'animateDead18',-1,1334,1,0,0,0,0
    UNION ALL SELECT 'animateDead2',-1,1318,1,0,0,0,0
    UNION ALL SELECT 'animateDead3',-1,1319,1,0,0,0,0
    UNION ALL SELECT 'animateDead4',-1,1320,1,0,0,0,0
    UNION ALL SELECT 'animateDead5',-1,1321,1,0,0,0,0
    UNION ALL SELECT 'animateDead6',-1,1322,1,0,0,0,0
    UNION ALL SELECT 'animateDead7',-1,1323,1,0,0,0,0
    UNION ALL SELECT 'animateDead8',-1,1324,1,0,0,0,0
    UNION ALL SELECT 'animateDead9',-1,1325,1,0,0,0,0
    UNION ALL SELECT 'Animation1',-1,500,0,1,3,0,-1
    UNION ALL SELECT 'Animation10',-1,509,0,1,3,0,-1
    UNION ALL SELECT 'Animation11',-1,510,0,1,3,0,-1
    UNION ALL SELECT 'Animation12',-1,511,0,1,3,0,-1
    UNION ALL SELECT 'Animation13',-1,512,0,1,3,0,-1
    UNION ALL SELECT 'Animation13',15,1120001200,0,1,3,0,-1
    UNION ALL SELECT 'Animation14',-1,513,0,1,3,0,-1
    UNION ALL SELECT 'Animation14',25,1120001091,0,1,3,0,-1
    UNION ALL SELECT 'Animation14',30,1120001129,0,1,3,0,-1
    UNION ALL SELECT 'Animation15',-1,514,0,1,3,0,-1
    UNION ALL SELECT 'Animation2',-1,501,0,1,3,0,-1
    UNION ALL SELECT 'Animation3',-1,502,0,1,3,0,-1
    UNION ALL SELECT 'Animation4',-1,503,0,1,3,0,-1
    UNION ALL SELECT 'Animation5',-1,504,0,1,3,0,-1
    UNION ALL SELECT 'Animation6',-1,505,0,1,3,0,-1
    UNION ALL SELECT 'Animation7',-1,506,0,1,3,0,-1
    UNION ALL SELECT 'Animation8',-1,507,0,1,3,0,-1
    UNION ALL SELECT 'Animation9',-1,508,0,1,3,0,-1
    UNION ALL SELECT 'AnimationXuzl',-1,212073,1,2,0,0,-1
    UNION ALL SELECT 'a_jester_of_bristlebane',0,671,0,0,0,0,-1
    UNION ALL SELECT 'bardSwarm',-1,650,1,0,0,0,-1
    UNION ALL SELECT 'BestialAid',-1,776,1,1,0,0,2
    UNION ALL SELECT 'BestialAid',15,824,1,1,0,0,2
    UNION ALL SELECT 'BestialAid',20,825,1,1,0,0,2
    UNION ALL SELECT 'BestialAid',25,826,1,1,0,0,2
    UNION ALL SELECT 'BestialAid',30,827,1,1,0,0,2
    UNION ALL SELECT 'BestialAid',35,828,1,1,0,0,2
    UNION ALL SELECT 'BestialAid',40,854,1,1,0,0,2
    UNION ALL SELECT 'BestialAid',45,855,1,1,0,0,2
    UNION ALL SELECT 'blood_skeleton',-1,642,1,0,0,0,-1
    UNION ALL SELECT 'blood_skeleton2',-1,643,1,0,0,0,-1
    UNION ALL SELECT 'BLpet09',-1,515,0,2,2,0,-1
    UNION ALL SELECT 'BLpet09',25,523,0,2,2,0,-1
    UNION ALL SELECT 'BLpet16',-1,516,0,2,2,0,-1
    UNION ALL SELECT 'BLpet22',-1,517,0,2,2,0,-1
    UNION ALL SELECT 'BLpet26',-1,518,0,2,2,0,-1
    UNION ALL SELECT 'BLpet31',-1,519,0,2,2,0,-1
    UNION ALL SELECT 'BLpet39',-1,520,0,2,2,0,-1
    UNION ALL SELECT 'BLpet41',-1,521,0,2,2,0,-1
    UNION ALL SELECT 'BLpet43',-1,522,0,2,2,0,-1
    UNION ALL SELECT 'BLpet45',-1,523,0,2,2,0,-1
    UNION ALL SELECT 'BLpet47',-1,524,0,2,2,0,-1
    UNION ALL SELECT 'BLpet47',20,894,0,2,2,0,-1
    UNION ALL SELECT 'BLpet47',25,1120001100,0,2,2,0,-1
    UNION ALL SELECT 'BLpet49',-1,525,0,2,2,0,-1
    UNION ALL SELECT 'BLpet49',15,895,0,2,2,0,-1
    UNION ALL SELECT 'BLpet49',25,896,0,2,2,0,-1
    UNION ALL SELECT 'BLpet49',30,897,0,2,2,0,-1
    UNION ALL SELECT 'BLpet51',-1,526,0,2,2,0,-1
    UNION ALL SELECT 'BLpet51',20,898,0,2,2,0,-1
    UNION ALL SELECT 'BLpet51',25,899,0,2,2,0,-1
    UNION ALL SELECT 'BLpet51',30,900,0,2,2,0,-1
    UNION ALL SELECT 'BLpet51',35,901,0,2,2,0,-1
    UNION ALL SELECT 'BLpet51',40,1120001128,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',-1,527,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',15,794,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',20,795,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',25,796,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',30,797,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',35,798,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',40,838,0,2,2,0,-1
    UNION ALL SELECT 'BLpet67',45,839,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',-1,528,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',15,799,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',20,800,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',25,801,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',30,802,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',35,803,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',40,856,0,2,2,0,-1
    UNION ALL SELECT 'Blpet70',45,837,0,2,2,0,-1
    UNION ALL SELECT 'Burnout',-1,647,1,5,0,0,-1
    UNION ALL SELECT 'CasterWolfFamiliar',-1,744,0,0,1,0,-1
    UNION ALL SELECT 'cleric_hammer_67_',-1,664,0,5,0,0,-1
    UNION ALL SELECT 'CollectorGnollPup',0,692,0,0,1,0,-1
    UNION ALL SELECT 'CompanionOfNecessity',-1,889,1,1,0,0,-1
    UNION ALL SELECT 'CompanionOfNecessity2',-1,890,1,1,0,0,-1
    UNION ALL SELECT 'CompanionOfNecessity3',-1,891,1,1,0,0,-1
    UNION ALL SELECT 'CompanionOfNecessity4',-1,892,1,1,0,0,-1
    UNION ALL SELECT 'DruidPet',-1,638,0,2,3,0,-1
    UNION ALL SELECT 'DruidPet',15,1120001245,0,2,3,0,-1
    UNION ALL SELECT 'DruidPet',20,1120001246,0,2,3,0,-1
    UNION ALL SELECT 'DruidPet',25,1120001249,0,2,3,0,-1
    UNION ALL SELECT 'Familiar1',0,529,0,0,1,0,-1
    UNION ALL SELECT 'Familiar2',0,530,0,0,1,0,-1
    UNION ALL SELECT 'Familiar3',0,531,0,0,1,0,-1
    UNION ALL SELECT 'Familiar4',0,532,0,0,1,0,-1
    UNION ALL SELECT 'Familiar5',0,533,0,0,1,0,-1
    UNION ALL SELECT 'Familiar6',0,534,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarAquaGoblin',0,710,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarAshBunny',0,491,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarAzureDragon',0,711,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarBattleOgre',0,712,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarBazu',0,694,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarBitterBrownie',0,713,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarBixie',0,714,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarBluntForce',0,715,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarBrewworks',0,716,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarClickingBeetle',0,718,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarClockworkToy',0,704,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarCoralSerpent',0,719,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarCrimsonSpiroc',0,720,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarDCSporali',-1,999702,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarDragon',0,721,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarDragonSeer',0,722,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarEmeraldDragon',0,723,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarEmeraldSokokar',0,724,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarEmpatheticOoze',0,726,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarFairy',0,686,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarFestiveBunny',0,497,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarFieryPyrelin',0,687,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarFire',0,535,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarFPBolrog',0,725,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarFrostDragon',0,690,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarGildedDragon',0,999700,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarGirplan',0,691,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarGorgedEye',0,693,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarGreaterFire',0,536,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarGreaterIce',0,537,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarGreaterMagic',0,538,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarGreyBunny',0,493,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarHoodedScrykin',0,695,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarIce',0,539,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarIcyGelidran',0,697,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarKillerAttackDoll',0,717,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarKoboldKing',0,698,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarKunarkGoblin',0,734,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarLeopardCub',0,699,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarLesserAir',0,700,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarLesserEarth',0,701,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarLightningWarrior',0,702,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarLionCub',0,703,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarMagic',0,540,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarMinotaur',0,705,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarMottledBunny',0,492,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarOldBunny',0,494,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarOldFroglok',0,688,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarOrangeScorpion',0,733,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarPantherCub',0,706,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarPhasedScrykin',0,707,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarPinkBunny',0,495,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarPolarBear',0,696,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarProtectiveMimic',0,708,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarPureNature',0,999701,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarQueenHarpy',0,730,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarRazorsEdge',0,709,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarRedBat',0,727,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarRuneboundGoblin',0,728,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarRunicGargoyle',0,729,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarSeaSerpent',0,731,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarShadowWolf',0,732,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarSnowBunny',0,490,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarSpectralBanshee',0,735,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarSpikedWorg',0,736,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarSpringworkSpider',0,999703,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarStoneGargoyle',0,737,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarTigerCub',0,738,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarUndeadOldFroglok',0,689,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarVanishingPoint',0,745,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarVenomousRaptor',0,999704,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarWailingBanshee',0,739,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarZombieBunny',0,496,0,0,1,0,-1
    UNION ALL SELECT 'FamiliarZombieHostess',0,740,0,0,1,0,-1
    UNION ALL SELECT 'GoblinFamiliar',0,741,0,0,1,0,-1
    UNION ALL SELECT 'LyricalDG1',-1,684,0,0,0,0,0
    UNION ALL SELECT 'LyricalDG2',-1,684,0,0,0,0,0
    UNION ALL SELECT 'LyricalDG3',-1,684,0,0,0,0,0
    UNION ALL SELECT 'LyricalDG4',-1,684,0,0,0,0,0
    UNION ALL SELECT 'mageSwarm',-1,646,1,0,0,0,-1
    UNION ALL SELECT 'mageSwarm2',-1,829,1,0,0,0,-1
    UNION ALL SELECT 'mageSwarm2',20,1120001133,1,0,0,0,-1
    UNION ALL SELECT 'mageSwarm2',25,1120001134,1,0,0,0,-1
    UNION ALL SELECT 'mageSwarm2',30,1120001135,1,0,0,0,-1
    UNION ALL SELECT 'mageSwarm2',40,1120001136,1,0,0,0,-1
    UNION ALL SELECT 'MeleeWolfFamiliar',-1,743,0,0,1,0,-1
    UNION ALL SELECT 'Mistwalker',-1,635,0,0,0,0,-1
    UNION ALL SELECT 'MonsterSum1',-1,541,0,2,3,1,-1
    UNION ALL SELECT 'MonsterSum2',-1,542,0,2,3,1,-1
    UNION ALL SELECT 'MonsterSum3',-1,543,0,2,3,1,-1
    UNION ALL SELECT 'MonsterSum3',15,1120001199,0,2,3,1,-1
    UNION ALL SELECT 'MonsterSum3',20,1120001201,0,2,3,1,-1
    UNION ALL SELECT 'MonsterSum4',-1,544,0,2,3,1,-1
    UNION ALL SELECT 'packhunt1',-1,1358,1,0,0,0,0
    UNION ALL SELECT 'packhunt2',-1,1359,1,0,0,0,0
    UNION ALL SELECT 'packhunt3',-1,1360,1,0,0,0,0
    UNION ALL SELECT 'packhunt4',-1,1361,1,0,0,0,0
    UNION ALL SELECT 'packhunt5',-1,1362,1,0,0,0,0
    UNION ALL SELECT 'packhunt6',-1,1363,1,0,0,0,0
    UNION ALL SELECT 'packhunt7',-1,1364,1,0,0,0,0
    UNION ALL SELECT 'PetVeteranRewardJester',-1,671,1,0,0,0,-1
    UNION ALL SELECT 'PETVeteranRewardServant',-1,672,1,0,0,0,-1
    UNION ALL SELECT 'PyronicAssault',-1,334107,0,2,0,0,-1
    UNION ALL SELECT 'RagingServant',-1,778,1,1,0,0,2
    UNION ALL SELECT 'RagingServant',15,779,1,1,0,0,2
    UNION ALL SELECT 'RagingServant',20,780,1,1,0,0,2
    UNION ALL SELECT 'RagingServant',25,781,1,1,0,0,2
    UNION ALL SELECT 'RagingServant',30,782,1,1,0,0,2
    UNION ALL SELECT 'RagingServant',35,783,1,1,0,0,2
    UNION ALL SELECT 'RagingServant',40,844,1,1,0,0,2
    UNION ALL SELECT 'RagingServant',45,845,1,1,0,0,2
    UNION ALL SELECT 'riseofbones1',-1,1348,1,0,0,0,0
    UNION ALL SELECT 'riseofbones10',-1,1357,1,0,0,0,0
    UNION ALL SELECT 'riseofbones2',-1,1349,1,0,0,0,0
    UNION ALL SELECT 'riseofbones3',-1,1350,1,0,0,0,0
    UNION ALL SELECT 'riseofbones4',-1,1351,1,0,0,0,0
    UNION ALL SELECT 'riseofbones5',-1,1352,1,0,0,0,0
    UNION ALL SELECT 'riseofbones6',-1,1353,1,0,0,0,0
    UNION ALL SELECT 'riseofbones7',-1,1354,1,0,0,0,0
    UNION ALL SELECT 'riseofbones8',-1,1355,1,0,0,0,0
    UNION ALL SELECT 'riseofbones9',-1,1356,1,0,0,0,0
    UNION ALL SELECT 'ServantRo',-1,645,0,0,0,0,-1
    UNION ALL SELECT 'ServantRo2',-1,834,0,0,0,0,-1
    UNION ALL SELECT 'ServantRo3',-1,835,0,0,0,0,-1
    UNION ALL SELECT 'ServantRo4',-1,836,0,0,0,0,-1
    UNION ALL SELECT 'shaman_wolf_67_',-1,551,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_11_',-1,617,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_16_',-1,618,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_19_',-1,619,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_1_',-1,614,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_1_',25,904,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_22_',-1,620,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_25_',-1,621,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_29_',-1,622,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_33_',-1,623,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_37_',-1,624,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_41_',-1,625,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_41_',10,902,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_41_',30,999258,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_43_',-1,626,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_43_',10,903,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_44_',-1,627,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_44_',10,904,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_47_',-1,628,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_47_',10,905,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_47_',15,907,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_47_',20,906,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_47_',25,906,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_5_',-1,615,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_61_',-1,629,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_61_',15,908,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_61_',20,909,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_61_',25,910,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_61_',30,911,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_61_',35,912,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_63_',-1,630,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_63_',10,913,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_63_',20,914,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_63_',25,915,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_63_',30,916,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_63_',35,917,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_65_',-1,631,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_65_',10,918,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_65_',20,919,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_65_',25,920,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_65_',30,921,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_65_',35,922,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_65_',40,1120001131,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_66_',-1,663,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',-1,632,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',15,789,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',20,790,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',25,791,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',30,792,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',35,793,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',40,840,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_67_',45,841,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',-1,633,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',15,784,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',20,785,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',25,786,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',30,787,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',35,788,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',40,842,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_70_',45,843,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_9_',-1,616,0,2,3,0,-1
    UNION ALL SELECT 'SKSkeletonSwarm',-1,649,1,0,0,0,-1
    UNION ALL SELECT 'sk_pet_68_',-1,634,0,2,3,0,-1
    UNION ALL SELECT 'SpireDoppelganger1',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SpireDoppelganger2',-1,684,0,0,0,0,-1
  ) s
  JOIN npc_types n ON n.id=s.npcID
  LEFT JOIN pets p ON p.type=s.type AND (p.petpower=s.petpower
         OR (s.petpower<=0 AND p.petpower<=0))
 WHERE p.id IS NULL;

INSERT INTO pets (type, petpower, npcID, temp, petcontrol, petnaming, monsterflag, equipmentset)
SELECT s.type, s.petpower, s.npcID, s.temp, s.petcontrol, s.petnaming, s.monsterflag, s.equipmentset
  FROM (
    SELECT 'SpireDoppelganger3' AS type, -1 AS petpower, 684 AS npcID, 0 AS temp, 0 AS petcontrol, 0 AS petnaming, 0 AS monsterflag, -1 AS equipmentset
    UNION ALL SELECT 'SpiritWolf224',-1,545,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf227',-1,546,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf230',-1,547,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf234',-1,548,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf237',-1,549,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf237',15,1120001243,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf237',20,1120001244,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf242',-1,550,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf242',20,1120001247,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf242',25,1120001248,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf242',30,1120001090,0,2,3,0,-1
    UNION ALL SELECT 'SpiritWolf242',40,1120001132,0,2,3,0,-1
    UNION ALL SELECT 'SporaliFamiliar',-1,678,0,0,1,0,-1
    UNION ALL SELECT 'SporaliFamiliar2',-1,742,0,0,1,0,-1
    UNION ALL SELECT 'SporaliSwarmPet50',-1,666,0,0,0,0,-1
    UNION ALL SELECT 'SumAirR10',-1,560,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR10',5,1120001144,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR11',-1,561,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR11',5,1120001145,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR12',-1,562,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR12',5,1120001146,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR12',10,1120001166,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR13',-1,563,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR13',5,1120001147,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR13',10,1120001169,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR14',-1,564,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR14',10,1120001172,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR14',15,1120001180,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR14',20,1120001175,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR15',-1,565,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR15',15,752,0,2,3,0,1
    UNION ALL SELECT 'SumAirR15',20,753,0,2,3,0,1
    UNION ALL SELECT 'SumAirR15',25,754,0,2,3,0,1
    UNION ALL SELECT 'SumAirR15',30,755,0,2,3,0,1
    UNION ALL SELECT 'SumAirR15',35,756,0,2,3,0,1
    UNION ALL SELECT 'SumAirR16',-1,566,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR16',15,804,0,2,3,0,1
    UNION ALL SELECT 'SumAirR16',20,805,0,2,3,0,1
    UNION ALL SELECT 'SumAirR16',25,806,0,2,3,0,1
    UNION ALL SELECT 'SumAirR16',30,807,0,2,3,0,1
    UNION ALL SELECT 'SumAirR16',35,808,0,2,3,0,1
    UNION ALL SELECT 'SumAirR16',40,846,0,2,3,0,1
    UNION ALL SELECT 'SumAirR16',45,847,0,2,3,0,1
    UNION ALL SELECT 'SumAirR2',-1,552,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR2',5,768,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR3',-1,553,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR4',-1,554,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR5',-1,555,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR6',-1,556,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR7',-1,557,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR8',-1,558,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR9',-1,559,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR9',5,1120001143,0,2,3,0,-1
    UNION ALL SELECT 'SumBaneSpirit',-1,1420,1,0,0,0,0
    UNION ALL SELECT 'SumBearSpirit',-1,857,0,2,3,0,-1
    UNION ALL SELECT 'SumBearSpirit2',-1,1120001025,0,2,3,0,-1
    UNION ALL SELECT 'SumCelestialSpirit',-1,775,0,2,3,0,-1
    UNION ALL SELECT 'SumCelestialSpirit2',-1,1120001028,0,2,3,0,-1
    UNION ALL SELECT 'SumDecoy',-1,662,0,0,0,0,-1
    UNION ALL SELECT 'SumDireWolf',-1,676,0,0,0,0,-1
    UNION ALL SELECT 'SumEarthR10',-1,575,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR10',5,1120001139,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR11',-1,576,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR11',5,1120001140,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR12',-1,577,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR12',5,1120001141,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR12',10,1120001162,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR13',-1,578,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR13',5,1120001142,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR13',10,1120001158,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR14',-1,579,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR14',10,1120001159,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR14',15,1120001177,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR14',20,1120001161,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR15',-1,580,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR15',15,757,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR15',20,758,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR15',25,759,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR15',30,760,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR15',40,761,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR16',-1,581,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR16',15,809,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR16',20,810,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR16',25,811,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR16',30,812,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR16',35,813,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR16',40,848,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR16',45,849,0,2,3,0,1
    UNION ALL SELECT 'SumEarthR2',-1,567,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR2',5,767,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR3',-1,568,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR4',-1,569,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR5',-1,570,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR6',-1,571,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR7',-1,572,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR8',-1,573,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR9',-1,574,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR9',5,1120001138,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR10',-1,590,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR10',5,1120001154,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR11',-1,591,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR11',5,1120001155,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR12',-1,592,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR12',5,1120001156,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR12',10,1120001165,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR13',-1,593,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR13',5,1120001157,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR13',10,1120001168,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR14',-1,594,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR14',10,1120001171,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR14',15,1120001179,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR14',20,1120001174,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR15',-1,595,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR15',15,762,0,2,3,0,1
    UNION ALL SELECT 'SumFireR15',20,763,0,2,3,0,1
    UNION ALL SELECT 'SumFireR15',25,764,0,2,3,0,1
    UNION ALL SELECT 'SumFireR15',30,765,0,2,3,0,1
    UNION ALL SELECT 'SumFireR15',35,766,0,2,3,0,1
    UNION ALL SELECT 'SumFireR16',-1,596,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR16',15,814,0,2,3,0,1
    UNION ALL SELECT 'SumFireR16',20,815,0,2,3,0,1
    UNION ALL SELECT 'SumFireR16',25,816,0,2,3,0,1
    UNION ALL SELECT 'SumFireR16',30,817,0,2,3,0,1
    UNION ALL SELECT 'SumFireR16',35,818,0,2,3,0,1
    UNION ALL SELECT 'SumFireR16',40,850,0,2,3,0,1
    UNION ALL SELECT 'SumFireR16',45,851,0,2,3,0,1
    UNION ALL SELECT 'SumFireR2',-1,582,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR2',5,770,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR3',-1,583,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR4',-1,584,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR5',-1,585,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR6',-1,586,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR7',-1,587,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR8',-1,588,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR9',-1,589,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR9',5,1120001153,0,2,3,0,-1
    UNION ALL SELECT 'SumFireSword',-1,685,0,2,3,0,-1
    UNION ALL SELECT 'SumHammer',-1,597,1,5,0,0,-1
    UNION ALL SELECT 'SumMageMultiElement',-1,598,0,2,3,0,-1
    UNION ALL SELECT 'SumMageMultiElement',15,1120001176,0,2,3,0,-1
    UNION ALL SELECT 'SumMageMultiElement',20,1120001035,0,2,3,0,-1
    UNION ALL SELECT 'SumMageMultiElement',25,1120001036,0,2,3,0,-1
    UNION ALL SELECT 'SumMageMultiElement',30,1120001089,0,2,3,0,-1
    UNION ALL SELECT 'SumMageMultiElement',40,1120001130,0,2,3,0,-1
    UNION ALL SELECT 'SummonClockworkBanker',0,772,0,0,1,0,-1
    UNION ALL SELECT 'SummonEye',-1,644,1,0,0,0,-1
    UNION ALL SELECT 'SummonEyeSeeInvis2',-1,1421,0,2,0,0,0
    UNION ALL SELECT 'SummonResupplyAgent',0,771,0,2,3,0,-1
    UNION ALL SELECT 'SumSword',-1,641,1,0,0,0,-1
    UNION ALL SELECT 'SumWaterR10',-1,607,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR10',5,1120001149,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR11',-1,608,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR11',5,1120001150,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR12',-1,609,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR12',5,1120001151,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR12',10,1120001164,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR13',-1,610,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR13',5,1120001152,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR13',10,1120001167,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR14',-1,611,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR14',10,1120001170,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR14',15,1120001178,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR14',20,1120001173,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR15',-1,612,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR15',15,747,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR15',20,748,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR15',25,749,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR15',30,750,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR15',35,751,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR16',-1,613,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR16',15,819,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR16',20,820,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR16',25,821,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR16',30,822,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR16',35,823,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR16',40,852,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR16',45,853,0,2,3,0,1
    UNION ALL SELECT 'SumWaterR2',-1,599,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR2',5,769,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR2',25,611,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR3',-1,600,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR4',-1,601,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR5',-1,602,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR6',-1,603,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR7',-1,604,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR8',-1,605,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR9',-1,606,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR9',5,1120001148,0,2,3,0,-1
    UNION ALL SELECT 'SUM_storm_dervish',-1,340021,0,0,0,0,-1
    UNION ALL SELECT 'SwarmGolem',-1,681,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPet809',-1,651,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPet810',-1,652,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPet811',-1,653,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetBard',-1,654,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetBeastlord',-1,656,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetBunny',-1,950,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG1',-1,682,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG10',-1,960,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG11',-1,961,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG12',-1,962,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG13',-1,963,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG14',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG15',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG16',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG17',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG18',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG2',-1,683,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG3',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG4',-1,954,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG5',-1,955,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG6',-1,956,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG7',-1,957,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG8',-1,958,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDG9',-1,959,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDGWarProj',-1,1412,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetDGWarProj2',-1,1413,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetIA01',-1,1419,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetIA02',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetIA03',-1,684,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetImp',-1,648,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetLDONSar',-1,777,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetLon8Blunt',-1,999707,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetLon8Pierce',-1,999706,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetLon8Slash',-1,999705,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetMonk',-1,660,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetPaladin',-1,659,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetRanger',-1,655,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetRogue',-1,661,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetShadowknight',-1,658,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetSoF1',-1,675,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetSwarmofDecay2',-1,831,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetSwarmofDecay3',-1,832,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetSwarmofDecay4',-1,833,0,0,0,0,-1
    UNION ALL SELECT 'SwarmPetWarrior',-1,657,0,0,0,0,-1
    UNION ALL SELECT 'TunareBane',-1,636,1,0,0,0,-1
    UNION ALL SELECT 'UkunPet250',-1,677,0,2,0,0,-1
    UNION ALL SELECT 'UkunPet253',-1,680,0,2,0,0,-1
    UNION ALL SELECT 'UkunPet256',-1,679,0,2,0,0,-1
    UNION ALL SELECT 'VetReward12DistillerMerchant',-1,773,0,0,2,0,-1
    UNION ALL SELECT 'VetReward13TributeMaster',-1,774,0,0,2,0,-1
    UNION ALL SELECT 'VSP2HoshkarPet',-1,668,0,2,0,0,-1
    UNION ALL SELECT 'VSP2NexonaPet',-1,673,0,2,0,0,-1
    UNION ALL SELECT 'VSP2SilverwingPet',-1,667,0,2,0,0,-1
    UNION ALL SELECT 'WARDClericPet1',-1,830,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet10',-1,866,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet11',-1,867,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet2',-1,858,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet3',-1,859,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet4',-1,860,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet5',-1,861,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet6',-1,862,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet7',-1,863,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet8',-1,864,1,0,5,0,0
    UNION ALL SELECT 'WARDClericPet9',-1,865,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet1',-1,868,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet2',-1,869,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet3',-1,870,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet4',-1,871,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet5',-1,872,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet6',-1,873,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet7',-1,874,1,0,5,0,0
    UNION ALL SELECT 'WARDDruidPet8',-1,875,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet1',-1,876,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet2',-1,877,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet3',-1,878,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet4',-1,879,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet5',-1,880,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet6',-1,881,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet7',-1,882,1,0,5,0,0
    UNION ALL SELECT 'WARDShamanPet8',-1,883,1,0,5,0,0
    UNION ALL SELECT 'WARDWizardPet1',-1,884,1,0,5,0,0
    UNION ALL SELECT 'WARDWizardPet2',-1,885,1,0,5,0,0
    UNION ALL SELECT 'WARDWizardPet3',-1,886,1,0,5,0,0
    UNION ALL SELECT 'WARDWizardPet4',-1,887,1,0,5,0,0
    UNION ALL SELECT 'WARDWizardPet5',-1,888,1,0,5,0,0
    UNION ALL SELECT 'wizard_sword_67_',-1,665,0,5,0,0,-1
  ) s
  JOIN npc_types n ON n.id=s.npcID
  LEFT JOIN pets p ON p.type=s.type AND (p.petpower=s.petpower
         OR (s.petpower<=0 AND p.petpower<=0))
 WHERE p.id IS NULL;

-- Levels 71-100. The release pairs 126 player spell keys with unique,
-- identically named NPC templates. Carry forward each Triptych line's
-- control, naming, scaling (-1), monster and equipment conventions.
-- Require the matching NPC name in addition to the id for these ranks.

INSERT INTO pets (type, petpower, npcID, temp, petcontrol, petnaming, monsterflag, equipmentset)
SELECT s.type, s.petpower, s.npcID, s.temp, s.petcontrol, s.petnaming, s.monsterflag, s.equipmentset
  FROM (
    SELECT 'Animation16' AS type, -1 AS petpower, 1520001402 AS npcID, 0 AS temp, 1 AS petcontrol, 3 AS petnaming, 0 AS monsterflag, -1 AS equipmentset
    UNION ALL SELECT 'Animation17_Rk1',-1,1520001403,0,1,3,0,-1
    UNION ALL SELECT 'Animation17_Rk2',-1,1520001404,0,1,3,0,-1
    UNION ALL SELECT 'Animation17_Rk3',-1,1520001405,0,1,3,0,-1
    UNION ALL SELECT 'Animation18_Rk1',-1,1520001406,0,1,3,0,-1
    UNION ALL SELECT 'Animation18_Rk2',-1,1520001407,0,1,3,0,-1
    UNION ALL SELECT 'Animation18_Rk3',-1,1520001408,0,1,3,0,-1
    UNION ALL SELECT 'Animation19_Rk1',-1,1520001409,0,1,3,0,-1
    UNION ALL SELECT 'Animation19_Rk2',-1,1520001410,0,1,3,0,-1
    UNION ALL SELECT 'Animation19_Rk3',-1,1520001411,0,1,3,0,-1
    UNION ALL SELECT 'Animation20_Rk1',-1,1520001412,0,1,3,0,-1
    UNION ALL SELECT 'Animation20_Rk2',-1,1520001413,0,1,3,0,-1
    UNION ALL SELECT 'Animation20_Rk3',-1,1520001414,0,1,3,0,-1
    UNION ALL SELECT 'Animation21_Rk1',-1,1520001415,0,1,3,0,-1
    UNION ALL SELECT 'Animation21_Rk2',-1,1520001416,0,1,3,0,-1
    UNION ALL SELECT 'Animation21_Rk3',-1,1520001417,0,1,3,0,-1
    UNION ALL SELECT 'SumAirR17',-1,1520001418,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR18',-1,1520001419,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR19',-1,1520001420,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR20',-1,1520001421,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR21',-1,1520001422,0,2,3,0,-1
    UNION ALL SELECT 'SumAirR22',-1,1520001423,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR17',-1,1520001424,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR18',-1,1520001425,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR19',-1,1520001426,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR20',-1,1520001427,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR21',-1,1520001428,0,2,3,0,-1
    UNION ALL SELECT 'SumWaterR22',-1,1520001429,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR17',-1,1520001430,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR18',-1,1520001431,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR19',-1,1520001432,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR20',-1,1520001433,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR21',-1,1520001434,0,2,3,0,-1
    UNION ALL SELECT 'SumFireR22',-1,1520001435,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR17',-1,1520001436,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR18',-1,1520001437,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR19',-1,1520001438,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR20',-1,1520001439,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR21',-1,1520001440,0,2,3,0,-1
    UNION ALL SELECT 'SumEarthR22',-1,1520001441,0,2,3,0,-1
    UNION ALL SELECT 'MonsterSum5',-1,1520001442,0,2,3,1,-1
    UNION ALL SELECT 'MonsterSum6',-1,1520001443,0,2,3,1,-1
    UNION ALL SELECT 'skel_pet_72_',-1,1520001444,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_75_',-1,1520001445,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_77_',-1,1520001446,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_80_',-1,1520001447,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_82_',-1,1520001448,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_85_',-1,1520001449,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_87_',-1,1520001450,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_90_',-1,1520001451,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_92_',-1,1520001452,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_95_',-1,1520001453,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_97_',-1,1520001454,0,2,3,0,-1
    UNION ALL SELECT 'skel_pet_100_',-1,1520001455,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_73_',-1,1520001456,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_78_Rk1',-1,1520001457,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_78_Rk2',-1,1520001458,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_78_Rk3',-1,1520001459,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_83_Rk1',-1,1520001460,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_83_Rk2',-1,1520001461,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_83_Rk3',-1,1520001462,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_88_Rk1',-1,1520001463,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_88_Rk2',-1,1520001464,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_88_Rk3',-1,1520001465,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_93_Rk1',-1,1520001466,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_93_Rk2',-1,1520001467,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_93_Rk3',-1,1520001468,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_98_Rk1',-1,1520001469,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_98_Rk2',-1,1520001470,0,2,3,0,-1
    UNION ALL SELECT 'sk_pet_98_Rk3',-1,1520001471,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_72_',-1,1520001472,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_77_Rk1',-1,1520001473,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_77_Rk2',-1,1520001474,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_77_Rk3',-1,1520001475,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_82_Rk1',-1,1520001476,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_82_Rk2',-1,1520001477,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_82_Rk3',-1,1520001478,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_87_Rk1',-1,1520001479,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_87_Rk2',-1,1520001480,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_87_Rk3',-1,1520001481,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_92_Rk1',-1,1520001482,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_92_Rk2',-1,1520001483,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_92_Rk3',-1,1520001484,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_97_Rk1',-1,1520001485,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_97_Rk2',-1,1520001486,0,2,3,0,-1
    UNION ALL SELECT 'shaman_wolf_97_Rk3',-1,1520001487,0,2,3,0,-1
    UNION ALL SELECT 'BLpet75',-1,1520001488,0,2,2,0,-1
    UNION ALL SELECT 'BLpet80',-1,1520001489,0,2,2,0,-1
    UNION ALL SELECT 'BLpet85',-1,1520001490,0,2,2,0,-1
    UNION ALL SELECT 'BLpet90',-1,1520001491,0,2,2,0,-1
    UNION ALL SELECT 'BLpet95',-1,1520001492,0,2,2,0,-1
    UNION ALL SELECT 'BLpet100',-1,1520001493,0,2,2,0,-1
    UNION ALL SELECT 'cleric_hammer_73_Rk1',-1,1520001494,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_73_Rk2',-1,1520001495,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_73_Rk3',-1,1520001496,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_78_Rk1',-1,1520001497,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_78_Rk2',-1,1520001498,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_78_Rk3',-1,1520001499,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_83_Rk1',-1,1520001500,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_83_Rk2',-1,1520001501,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_83_Rk3',-1,1520001502,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_88_Rk1',-1,1520001503,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_88_Rk2',-1,1520001504,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_88_Rk3',-1,1520001505,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_94_Rk1',-1,1520001506,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_94_Rk2',-1,1520001507,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_94_Rk3',-1,1520001508,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_99_Rk1',-1,1520001509,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_99_Rk2',-1,1520001510,0,5,0,0,-1
    UNION ALL SELECT 'cleric_hammer_99_Rk3',-1,1520001511,0,5,0,0,-1
    UNION ALL SELECT 'wizard_sword_74_',-1,1520001512,0,5,0,0,-1
    UNION ALL SELECT 'wizard_sword_79_Rk1',-1,1520001513,0,5,0,0,-1
    UNION ALL SELECT 'wizard_sword_79_Rk2',-1,1520001514,0,5,0,0,-1
    UNION ALL SELECT 'wizard_sword_79_Rk3',-1,1520001515,0,5,0,0,-1
    UNION ALL SELECT 'wizard_sword_84_Rk1',-1,1520001516,0,5,0,0,-1
    UNION ALL SELECT 'wizard_sword_84_Rk2',-1,1520001517,0,5,0,0,-1
    UNION ALL SELECT 'wizard_sword_84_Rk3',-1,1520001518,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword89Rk1',-1,1520001519,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword89Rk2',-1,1520001520,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword89Rk3',-1,1520001521,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword94Rk1',-1,1520001522,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword94Rk2',-1,1520001523,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword94Rk3',-1,1520001524,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword99Rk1',-1,1520001525,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword99Rk2',-1,1520001526,0,5,0,0,-1
    UNION ALL SELECT 'WizSwarmSword99Rk3',-1,1520001527,0,5,0,0,-1
  ) s
  JOIN npc_types n ON n.id=s.npcID AND n.name=s.type
  LEFT JOIN pets p ON p.type=s.type AND (p.petpower=s.petpower
         OR (s.petpower<=0 AND p.petpower<=0))
 WHERE p.id IS NULL;

-- Attack of the Warders. Custom 371 identifies the seven ranks, the
-- a_bestial_spirit template and the caster-race appearance flag.

INSERT INTO pets (type, petpower, npcID, temp, petcontrol, petnaming, monsterflag, equipmentset)
SELECT s.type, s.petpower, s.npcID, s.temp, s.petcontrol, s.petnaming, s.monsterflag, s.equipmentset
  FROM (
    SELECT 'bstSwarm1' AS type, -1 AS petpower, 1520001748 AS npcID, 1 AS temp, 0 AS petcontrol, 2 AS petnaming, 0 AS monsterflag, 0 AS equipmentset
    UNION ALL SELECT 'bstSwarm2',-1,1520001749,1,0,2,0,0
    UNION ALL SELECT 'bstSwarm3',-1,1520001750,1,0,2,0,0
    UNION ALL SELECT 'bstSwarm4',-1,1520001751,1,0,2,0,0
    UNION ALL SELECT 'bstSwarm5',-1,1520001752,1,0,2,0,0
    UNION ALL SELECT 'bstSwarm6',-1,1520001753,1,0,2,0,0
    UNION ALL SELECT 'bstSwarm7',-1,1520001754,1,0,2,0,0
  ) s
  JOIN npc_types n ON n.id=s.npcID AND n.name='a_bestial_spirit'
  LEFT JOIN pets p ON p.type=s.type AND (p.petpower=s.petpower
         OR (s.petpower<=0 AND p.petpower<=0))
 WHERE p.id IS NULL;

INSERT INTO pets_beastlord_data (player_race, pet_race, texture, helm_texture, gender, size_modifier, face)
SELECT s.player_race, s.pet_race, s.texture, s.helm_texture, s.gender, s.size_modifier, s.face
  FROM (
    SELECT 1 AS player_race, 439 AS pet_race, 0 AS texture, 0 AS helm_texture, 2 AS gender, 1 AS size_modifier, 0 AS face
    UNION ALL SELECT 2,42,2,0,2,1,0
    UNION ALL SELECT 3,468,0,0,2,1,0
    UNION ALL SELECT 4,244,0,0,2,1,0
    UNION ALL SELECT 5,69,0,0,2,0.6,0
    UNION ALL SELECT 6,440,1,0,2,1,0
    UNION ALL SELECT 7,416,0,0,2,0.6,0
    UNION ALL SELECT 8,83,0,0,2,0.6,0
    UNION ALL SELECT 9,91,0,0,2,1,0
    UNION ALL SELECT 10,305,1,0,2,1,0
    UNION ALL SELECT 11,415,0,0,2,0.6,0
    UNION ALL SELECT 12,273,0,0,2,0.25,0
    UNION ALL SELECT 128,42,0,0,1,1,0
    UNION ALL SELECT 130,63,0,0,2,1,0
    UNION ALL SELECT 330,104,0,0,2,0.6,0
    UNION ALL SELECT 522,432,5,0,2,1,0
  ) s
  LEFT JOIN pets_beastlord_data b ON b.player_race=s.player_race
 WHERE b.player_race IS NULL;

-- VERIFY (read-only): Count only required keys. Extra local rows cannot hide
-- missing powers, unresolved NPC references or missing player races.
-- A local baseline at 0 or -1 already works for an unfocused cast.
SELECT 'F138 base summons' AS issue, COUNT(DISTINCT p.type) AS resolved, 516 AS expected
  FROM pets p JOIN npc_types n ON n.id=p.npcID
 WHERE p.petpower<=0 AND p.type IN (
    '#Pixtt_Battlestrategist_pet','#Pixtt_Slaughteress_pet','#Pixtt_Venomblade_pet','15AVTallonSwarm','animateDead',
    'animateDead10','animateDead11','animateDead12','animateDead13','animateDead14',
    'animateDead15','animateDead16','animateDead17','animateDead18','animateDead2',
    'animateDead3','animateDead4','animateDead5','animateDead6','animateDead7',
    'animateDead8','animateDead9','Animation1','Animation10','Animation11',
    'Animation12','Animation13','Animation14','Animation15','Animation2',
    'Animation3','Animation4','Animation5','Animation6','Animation7',
    'Animation8','Animation9','AnimationXuzl','a_jester_of_bristlebane','bardSwarm',
    'BestialAid','blood_skeleton','blood_skeleton2','BLpet09','BLpet16',
    'BLpet22','BLpet26','BLpet31','BLpet39','BLpet41',
    'BLpet43','BLpet45','BLpet47','BLpet49','BLpet51',
    'BLpet67','Blpet70','Burnout','CasterWolfFamiliar','cleric_hammer_67_',
    'CollectorGnollPup','CompanionOfNecessity','CompanionOfNecessity2','CompanionOfNecessity3','CompanionOfNecessity4',
    'DruidPet','Familiar1','Familiar2','Familiar3','Familiar4',
    'Familiar5','Familiar6','FamiliarAquaGoblin','FamiliarAshBunny','FamiliarAzureDragon',
    'FamiliarBattleOgre','FamiliarBazu','FamiliarBitterBrownie','FamiliarBixie','FamiliarBluntForce',
    'FamiliarBrewworks','FamiliarClickingBeetle','FamiliarClockworkToy','FamiliarCoralSerpent','FamiliarCrimsonSpiroc',
    'FamiliarDCSporali','FamiliarDragon','FamiliarDragonSeer','FamiliarEmeraldDragon','FamiliarEmeraldSokokar',
    'FamiliarEmpatheticOoze','FamiliarFairy','FamiliarFestiveBunny','FamiliarFieryPyrelin','FamiliarFire',
    'FamiliarFPBolrog','FamiliarFrostDragon','FamiliarGildedDragon','FamiliarGirplan','FamiliarGorgedEye',
    'FamiliarGreaterFire','FamiliarGreaterIce','FamiliarGreaterMagic','FamiliarGreyBunny','FamiliarHoodedScrykin',
    'FamiliarIce','FamiliarIcyGelidran','FamiliarKillerAttackDoll','FamiliarKoboldKing','FamiliarKunarkGoblin',
    'FamiliarLeopardCub','FamiliarLesserAir','FamiliarLesserEarth','FamiliarLightningWarrior','FamiliarLionCub',
    'FamiliarMagic','FamiliarMinotaur','FamiliarMottledBunny','FamiliarOldBunny','FamiliarOldFroglok',
    'FamiliarOrangeScorpion','FamiliarPantherCub','FamiliarPhasedScrykin','FamiliarPinkBunny','FamiliarPolarBear',
    'FamiliarProtectiveMimic','FamiliarPureNature','FamiliarQueenHarpy','FamiliarRazorsEdge','FamiliarRedBat',
    'FamiliarRuneboundGoblin','FamiliarRunicGargoyle','FamiliarSeaSerpent','FamiliarShadowWolf','FamiliarSnowBunny',
    'FamiliarSpectralBanshee','FamiliarSpikedWorg','FamiliarSpringworkSpider','FamiliarStoneGargoyle','FamiliarTigerCub',
    'FamiliarUndeadOldFroglok','FamiliarVanishingPoint','FamiliarVenomousRaptor','FamiliarWailingBanshee','FamiliarZombieBunny',
    'FamiliarZombieHostess','GoblinFamiliar','LyricalDG1','LyricalDG2','LyricalDG3',
    'LyricalDG4','mageSwarm','mageSwarm2','MeleeWolfFamiliar','Mistwalker',
    'MonsterSum1','MonsterSum2','MonsterSum3','MonsterSum4','packhunt1',
    'packhunt2','packhunt3','packhunt4','packhunt5','packhunt6',
    'packhunt7','PetVeteranRewardJester','PETVeteranRewardServant','PyronicAssault','RagingServant',
    'riseofbones1','riseofbones10','riseofbones2','riseofbones3','riseofbones4',
    'riseofbones5','riseofbones6','riseofbones7','riseofbones8','riseofbones9',
    'ServantRo','ServantRo2','ServantRo3','ServantRo4','shaman_wolf_67_',
    'skel_pet_11_','skel_pet_16_','skel_pet_19_','skel_pet_1_','skel_pet_22_',
    'skel_pet_25_','skel_pet_29_','skel_pet_33_','skel_pet_37_','skel_pet_41_',
    'skel_pet_43_','skel_pet_44_','skel_pet_47_','skel_pet_5_','skel_pet_61_',
    'skel_pet_63_','skel_pet_65_','skel_pet_66_','skel_pet_67_','skel_pet_70_',
    'skel_pet_9_','SKSkeletonSwarm','sk_pet_68_','SpireDoppelganger1','SpireDoppelganger2',
    'SpireDoppelganger3','SpiritWolf224','SpiritWolf227','SpiritWolf230','SpiritWolf234',
    'SpiritWolf237','SpiritWolf242','SporaliFamiliar','SporaliFamiliar2','SporaliSwarmPet50',
    'SumAirR10','SumAirR11','SumAirR12','SumAirR13','SumAirR14',
    'SumAirR15','SumAirR16','SumAirR2','SumAirR3','SumAirR4',
    'SumAirR5','SumAirR6','SumAirR7','SumAirR8','SumAirR9',
    'SumBaneSpirit','SumBearSpirit','SumBearSpirit2','SumCelestialSpirit','SumCelestialSpirit2',
    'SumDecoy','SumDireWolf','SumEarthR10','SumEarthR11','SumEarthR12',
    'SumEarthR13','SumEarthR14','SumEarthR15','SumEarthR16','SumEarthR2',
    'SumEarthR3','SumEarthR4','SumEarthR5','SumEarthR6','SumEarthR7',
    'SumEarthR8','SumEarthR9','SumFireR10','SumFireR11','SumFireR12',
    'SumFireR13','SumFireR14','SumFireR15','SumFireR16','SumFireR2',
    'SumFireR3','SumFireR4','SumFireR5','SumFireR6','SumFireR7',
    'SumFireR8','SumFireR9','SumFireSword','SumHammer','SumMageMultiElement',
    'SummonClockworkBanker','SummonEye','SummonEyeSeeInvis2','SummonResupplyAgent','SumSword',
    'SumWaterR10','SumWaterR11','SumWaterR12','SumWaterR13','SumWaterR14',
    'SumWaterR15','SumWaterR16','SumWaterR2','SumWaterR3','SumWaterR4',
    'SumWaterR5','SumWaterR6','SumWaterR7','SumWaterR8','SumWaterR9',
    'SUM_storm_dervish','SwarmGolem','SwarmPet809','SwarmPet810','SwarmPet811',
    'SwarmPetBard','SwarmPetBeastlord','SwarmPetBunny','SwarmPetDG1','SwarmPetDG10',
    'SwarmPetDG11','SwarmPetDG12','SwarmPetDG13','SwarmPetDG14','SwarmPetDG15',
    'SwarmPetDG16','SwarmPetDG17','SwarmPetDG18','SwarmPetDG2','SwarmPetDG3',
    'SwarmPetDG4','SwarmPetDG5','SwarmPetDG6','SwarmPetDG7','SwarmPetDG8',
    'SwarmPetDG9','SwarmPetDGWarProj','SwarmPetDGWarProj2','SwarmPetIA01','SwarmPetIA02',
    'SwarmPetIA03','SwarmPetImp','SwarmPetLDONSar','SwarmPetLon8Blunt','SwarmPetLon8Pierce',
    'SwarmPetLon8Slash','SwarmPetMonk','SwarmPetPaladin','SwarmPetRanger','SwarmPetRogue',
    'SwarmPetShadowknight','SwarmPetSoF1','SwarmPetSwarmofDecay2','SwarmPetSwarmofDecay3','SwarmPetSwarmofDecay4',
    'SwarmPetWarrior','TunareBane','UkunPet250','UkunPet253','UkunPet256',
    'VetReward12DistillerMerchant','VetReward13TributeMaster','VSP2HoshkarPet','VSP2NexonaPet','VSP2SilverwingPet',
    'WARDClericPet1','WARDClericPet10','WARDClericPet11','WARDClericPet2','WARDClericPet3',
    'WARDClericPet4','WARDClericPet5','WARDClericPet6','WARDClericPet7','WARDClericPet8',
    'WARDClericPet9','WARDDruidPet1','WARDDruidPet2','WARDDruidPet3','WARDDruidPet4',
    'WARDDruidPet5','WARDDruidPet6','WARDDruidPet7','WARDDruidPet8','WARDShamanPet1',
    'WARDShamanPet2','WARDShamanPet3','WARDShamanPet4','WARDShamanPet5','WARDShamanPet6',
    'WARDShamanPet7','WARDShamanPet8','WARDWizardPet1','WARDWizardPet2','WARDWizardPet3',
    'WARDWizardPet4','WARDWizardPet5','wizard_sword_67_','Animation16','Animation17_Rk1',
    'Animation17_Rk2','Animation17_Rk3','Animation18_Rk1','Animation18_Rk2','Animation18_Rk3',
    'Animation19_Rk1','Animation19_Rk2','Animation19_Rk3','Animation20_Rk1','Animation20_Rk2',
    'Animation20_Rk3','Animation21_Rk1','Animation21_Rk2','Animation21_Rk3','SumAirR17',
    'SumAirR18','SumAirR19','SumAirR20','SumAirR21','SumAirR22',
    'SumWaterR17','SumWaterR18','SumWaterR19','SumWaterR20','SumWaterR21',
    'SumWaterR22','SumFireR17','SumFireR18','SumFireR19','SumFireR20',
    'SumFireR21','SumFireR22','SumEarthR17','SumEarthR18','SumEarthR19',
    'SumEarthR20','SumEarthR21','SumEarthR22','MonsterSum5','MonsterSum6',
    'skel_pet_72_','skel_pet_75_','skel_pet_77_','skel_pet_80_','skel_pet_82_',
    'skel_pet_85_','skel_pet_87_','skel_pet_90_','skel_pet_92_','skel_pet_95_',
    'skel_pet_97_','skel_pet_100_','sk_pet_73_','sk_pet_78_Rk1','sk_pet_78_Rk2',
    'sk_pet_78_Rk3','sk_pet_83_Rk1','sk_pet_83_Rk2','sk_pet_83_Rk3','sk_pet_88_Rk1',
    'sk_pet_88_Rk2','sk_pet_88_Rk3','sk_pet_93_Rk1','sk_pet_93_Rk2','sk_pet_93_Rk3',
    'sk_pet_98_Rk1','sk_pet_98_Rk2','sk_pet_98_Rk3','shaman_wolf_72_','shaman_wolf_77_Rk1',
    'shaman_wolf_77_Rk2','shaman_wolf_77_Rk3','shaman_wolf_82_Rk1','shaman_wolf_82_Rk2','shaman_wolf_82_Rk3',
    'shaman_wolf_87_Rk1','shaman_wolf_87_Rk2','shaman_wolf_87_Rk3','shaman_wolf_92_Rk1','shaman_wolf_92_Rk2',
    'shaman_wolf_92_Rk3','shaman_wolf_97_Rk1','shaman_wolf_97_Rk2','shaman_wolf_97_Rk3','BLpet75',
    'BLpet80','BLpet85','BLpet90','BLpet95','BLpet100',
    'cleric_hammer_73_Rk1','cleric_hammer_73_Rk2','cleric_hammer_73_Rk3','cleric_hammer_78_Rk1','cleric_hammer_78_Rk2',
    'cleric_hammer_78_Rk3','cleric_hammer_83_Rk1','cleric_hammer_83_Rk2','cleric_hammer_83_Rk3','cleric_hammer_88_Rk1',
    'cleric_hammer_88_Rk2','cleric_hammer_88_Rk3','cleric_hammer_94_Rk1','cleric_hammer_94_Rk2','cleric_hammer_94_Rk3',
    'cleric_hammer_99_Rk1','cleric_hammer_99_Rk2','cleric_hammer_99_Rk3','wizard_sword_74_','wizard_sword_79_Rk1',
    'wizard_sword_79_Rk2','wizard_sword_79_Rk3','wizard_sword_84_Rk1','wizard_sword_84_Rk2','wizard_sword_84_Rk3',
    'WizSwarmSword89Rk1','WizSwarmSword89Rk2','WizSwarmSword89Rk3','WizSwarmSword94Rk1','WizSwarmSword94Rk2',
    'WizSwarmSword94Rk3','WizSwarmSword99Rk1','WizSwarmSword99Rk2','WizSwarmSword99Rk3','bstSwarm1',
    'bstSwarm2','bstSwarm3','bstSwarm4','bstSwarm5','bstSwarm6',
    'bstSwarm7'
 )
HAVING COUNT(DISTINCT p.type) <> 516
 UNION ALL
SELECT 'F138 focus ranks', COUNT(*), 194
  FROM pets p JOIN npc_types n ON n.id=p.npcID
 WHERE (p.type,p.petpower) IN (
    ('Animation13',15),('Animation14',25),('Animation14',30),('BestialAid',15),
    ('BestialAid',20),('BestialAid',25),('BestialAid',30),('BestialAid',35),
    ('BestialAid',40),('BestialAid',45),('BLpet09',25),('BLpet47',20),
    ('BLpet47',25),('BLpet49',15),('BLpet49',25),('BLpet49',30),
    ('BLpet51',20),('BLpet51',25),('BLpet51',30),('BLpet51',35),
    ('BLpet51',40),('BLpet67',15),('BLpet67',20),('BLpet67',25),
    ('BLpet67',30),('BLpet67',35),('BLpet67',40),('BLpet67',45),
    ('Blpet70',15),('Blpet70',20),('Blpet70',25),('Blpet70',30),
    ('Blpet70',35),('Blpet70',40),('Blpet70',45),('DruidPet',15),
    ('DruidPet',20),('DruidPet',25),('mageSwarm2',20),('mageSwarm2',25),
    ('mageSwarm2',30),('mageSwarm2',40),('MonsterSum3',15),('MonsterSum3',20),
    ('RagingServant',15),('RagingServant',20),('RagingServant',25),('RagingServant',30),
    ('RagingServant',35),('RagingServant',40),('RagingServant',45),('skel_pet_1_',25),
    ('skel_pet_41_',10),('skel_pet_41_',30),('skel_pet_43_',10),('skel_pet_44_',10),
    ('skel_pet_47_',10),('skel_pet_47_',15),('skel_pet_47_',20),('skel_pet_47_',25),
    ('skel_pet_61_',15),('skel_pet_61_',20),('skel_pet_61_',25),('skel_pet_61_',30),
    ('skel_pet_61_',35),('skel_pet_63_',10),('skel_pet_63_',20),('skel_pet_63_',25),
    ('skel_pet_63_',30),('skel_pet_63_',35),('skel_pet_65_',10),('skel_pet_65_',20),
    ('skel_pet_65_',25),('skel_pet_65_',30),('skel_pet_65_',35),('skel_pet_65_',40),
    ('skel_pet_67_',15),('skel_pet_67_',20),('skel_pet_67_',25),('skel_pet_67_',30),
    ('skel_pet_67_',35),('skel_pet_67_',40),('skel_pet_67_',45),('skel_pet_70_',15),
    ('skel_pet_70_',20),('skel_pet_70_',25),('skel_pet_70_',30),('skel_pet_70_',35),
    ('skel_pet_70_',40),('skel_pet_70_',45),('SpiritWolf237',15),('SpiritWolf237',20),
    ('SpiritWolf242',20),('SpiritWolf242',25),('SpiritWolf242',30),('SpiritWolf242',40),
    ('SumAirR10',5),('SumAirR11',5),('SumAirR12',5),('SumAirR12',10),
    ('SumAirR13',5),('SumAirR13',10),('SumAirR14',10),('SumAirR14',15),
    ('SumAirR14',20),('SumAirR15',15),('SumAirR15',20),('SumAirR15',25),
    ('SumAirR15',30),('SumAirR15',35),('SumAirR16',15),('SumAirR16',20),
    ('SumAirR16',25),('SumAirR16',30),('SumAirR16',35),('SumAirR16',40),
    ('SumAirR16',45),('SumAirR2',5),('SumAirR9',5),('SumEarthR10',5),
    ('SumEarthR11',5),('SumEarthR12',5),('SumEarthR12',10),('SumEarthR13',5),
    ('SumEarthR13',10),('SumEarthR14',10),('SumEarthR14',15),('SumEarthR14',20),
    ('SumEarthR15',15),('SumEarthR15',20),('SumEarthR15',25),('SumEarthR15',30),
    ('SumEarthR15',40),('SumEarthR16',15),('SumEarthR16',20),('SumEarthR16',25),
    ('SumEarthR16',30),('SumEarthR16',35),('SumEarthR16',40),('SumEarthR16',45),
    ('SumEarthR2',5),('SumEarthR9',5),('SumFireR10',5),('SumFireR11',5),
    ('SumFireR12',5),('SumFireR12',10),('SumFireR13',5),('SumFireR13',10),
    ('SumFireR14',10),('SumFireR14',15),('SumFireR14',20),('SumFireR15',15),
    ('SumFireR15',20),('SumFireR15',25),('SumFireR15',30),('SumFireR15',35),
    ('SumFireR16',15),('SumFireR16',20),('SumFireR16',25),('SumFireR16',30),
    ('SumFireR16',35),('SumFireR16',40),('SumFireR16',45),('SumFireR2',5),
    ('SumFireR9',5),('SumMageMultiElement',15),('SumMageMultiElement',20),('SumMageMultiElement',25),
    ('SumMageMultiElement',30),('SumMageMultiElement',40),('SumWaterR10',5),('SumWaterR11',5),
    ('SumWaterR12',5),('SumWaterR12',10),('SumWaterR13',5),('SumWaterR13',10),
    ('SumWaterR14',10),('SumWaterR14',15),('SumWaterR14',20),('SumWaterR15',15),
    ('SumWaterR15',20),('SumWaterR15',25),('SumWaterR15',30),('SumWaterR15',35),
    ('SumWaterR16',15),('SumWaterR16',20),('SumWaterR16',25),('SumWaterR16',30),
    ('SumWaterR16',35),('SumWaterR16',40),('SumWaterR16',45),('SumWaterR2',5),
    ('SumWaterR2',25),('SumWaterR9',5)
 )
HAVING COUNT(*) <> 194
 UNION ALL
SELECT 'F138 warder appearances', COUNT(*), 16
  FROM pets_beastlord_data
 WHERE player_race IN (1,2,3,4,5,6,7,8,9,10,11,12,128,130,330,522)
HAVING COUNT(*) <> 16;

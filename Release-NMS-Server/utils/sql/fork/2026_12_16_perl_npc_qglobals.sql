-- ============================================================================
-- Fork fix F123 (FORK_FIXES.md): quest globals for NPCs whose Perl scripts read
-- %qglobals.
--
-- The server hands %qglobals to a Perl NPC script only when the NPC's
-- npc_types.qglobal flag is 1 (Lua scripts read quest globals either way). The
-- NPCs below run Perl scripts that read %qglobals, but their flag is 0 in the
-- 2026-12-01 release database, so every quest-global check in those scripts
-- read "not set" (for example Wraithguard Thentil's reward could be claimed
-- again and again, and the Ikkinz altar adherents never saw their trial flags).
--
--   npc id     name                               script(s)
--   21043      Jahsohn_Aksot                      commonlands/Jahsohn_Aksot.pl, commons/Jahsohn_Aksot.pl
--   85153      Astral_Projection                  overthere/Astral_Projection.pl
--   216048     Coirnav_the_Avatar_of_Water        powater/Coirnav_the_Avatar_of_Water.pl
--   277082     Baelin_Xir`Rixoan                  chardokb/Baelin_Xir-Rixoan.pl
--   279039     #Marius_Alyonn                     abysmal/#Marius_Alyonn.pl
--   279256     Cristov_Clementstein               abysmal/Cristov_Clementstein.pl
--   294615     #Altar_Adherent                    ikkinz/#Altar_Adherent.pl
--   294637     #Altar_Adherent_                   ikkinz/#Altar_Adherent_.pl
--   294638     #Altar_Adherent__                  ikkinz/#Altar_Adherent__.pl
--   294639     #Altar_Adherent___                 ikkinz/#Altar_Adherent___.pl
--   294640     #Altar_Adherent____                ikkinz/#Altar_Adherent____.pl
--   392025     Ruanya_Windleaf                    northro/Ruanya_Windleaf.pl, nro/Ruanya_Windleaf.pl
--   392087     #Verrell_Cogswin                   northro/#Verrell_Cogswin.pl, nro/#Verrell_Cogswin.pl
--   393030     Farwein_Windrun                    southro/Farwein_Windrun.pl, sro/Farwein_Windrun.pl
--   393041     Selephra_Giztral                   southro/Selephra_Giztral.pl, sro/Selephra_Giztral.pl
--   394227     #Librarian_Hemfar                  crescent/#Librarian_Hemfar.pl
--   401052     Wraithguard_Thentil_Strongarm      valdeholm/Wraithguard_Thentil_Strongarm.pl
--   408022     Bealya_Tanilsuia                   commonlands/Bealya_Tanilsuia.pl, commons/Bealya_Tanilsuia.pl
--   408027     Jahsohn_Aksot                      commonlands/Jahsohn_Aksot.pl, commons/Jahsohn_Aksot.pl
--   408152     Chaenz_Abella                      commonlands/Chaenz_Abella.pl
--   408158     Barstre_Songweaver                 commonlands/Barstre_Songweaver.pl, ecommons/Barstre_Songweaver.pl
--   409139     #Marrey_McGrannel                  oceanoftears/#Marrey_McGrannel.pl
--   413060     Deblik_Grumblok                    innothule/Deblik_Grumblok.pl, innothuleb/Deblik_Grumblok.pl
--   414089     Assistant_T`os                     toxxulia/Assistant_T-os.pl
--   416062     Archarcanist_Kirstmycl             katta/Archarcanist_Kirstmycl.pl, kattacastrum/Archarcanist_Kirstmycl.pl
--   448171     Yama_Twerik                        steamfont/Yama_Twerik.pl, steamfontmts/Yama_Twerik.pl
--   705005     #Mortimer                          global/#Mortimer.pl
--   999213     A_Corpse_Harvester                 guildlobby/A_Corpse_Harvester.pl, shadowrest/A_Corpse_Harvester.pl
--   2000431    Shumpi_Wimahnn                     highpass/Shumpi_Wimahnn.pl, highpasshold/Shumpi_Wimahnn.pl
--   1120001400 Lexi_Lexicon                       bazaar/1120001400.pl
--   1500200076 a_revealed_skinwalker              gfaydark/1500200076.pl
--   1500200077 a_revealed_skinwalker              gfaydark/1500200077.pl
--   1500200078 a_revealed_skinwalker              gfaydark/1500200078.pl
--
-- Not a custom-manifest migration on purpose: a fork entry in the custom
-- version range would collide with upstream's next custom version. Run it once
-- on each database (and again after re-importing release-peq.sql), then restart
-- the zones (NPC types are cached when a zone boots):
--
--   mariadb -u <user> -p <database> < 2026_12_16_perl_npc_qglobals.sql
--
-- Safe to re-run: it only switches the flag on, so the second run changes
-- nothing.
-- ============================================================================

UPDATE `npc_types`
   SET `qglobal` = 1
 WHERE `qglobal` = 0
   AND `id` IN (
   21043, 85153, 216048, 277082, 279039, 279256, 294615, 294637,
   294638, 294639, 294640, 392025, 392087, 393030, 393041, 394227,
   401052, 408022, 408027, 408152, 408158, 409139, 413060, 414089,
   416062, 448171, 705005, 999213, 2000431, 1120001400, 1500200076, 1500200077,
   1500200078
   );

-- Expect no rows: every NPC listed above now has qglobal = 1.
SELECT `id`, `name`
  FROM `npc_types`
 WHERE `qglobal` = 0
   AND `id` IN (
   21043, 85153, 216048, 277082, 279039, 279256, 294615, 294637,
   294638, 294639, 294640, 392025, 392087, 393030, 393041, 394227,
   401052, 408022, 408027, 408152, 408158, 409139, 413060, 414089,
   416062, 448171, 705005, 999213, 2000431, 1120001400, 1500200076, 1500200077,
   1500200078
   );

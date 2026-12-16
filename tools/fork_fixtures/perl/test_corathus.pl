#!/usr/bin/perl
# F112 (with F77 and F82): corathus/player.pl task completions reach their own
# branches. elsif($task_id = 500153) used to catch every later task.
#   perl test_corathus.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (%GLOBALS, @SAID, @MESSAGES);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
package MockMob; sub new { my ($c, $id) = @_; bless { id => $id }, $c } sub Say { push @main::SAID, "$_[0]{id}: $_[1]" }
package EntityList; sub new { bless {}, shift } sub GetMobByNpcTypeID { my ($s, $id) = @_; return ($id == 365147 || $id == 365144 || $id == 365146) ? MockMob->new($id) : undef }
package Client; sub new { bless {}, shift } sub Message { push @main::MESSAGES, $_[2] }
package quest;
sub setglobal { my ($n, $v) = @_; $main::GLOBALS{$n} = $v }
sub is_lost_dungeons_of_norrath_enabled { 0 }
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/corathus/player.pl" or die $!; <$f> };
eval "package PLAYER; no strict; our (\$task_id,\$activity_id,\$client,\$entity_list,\%qglobals,\$name,\$ulevel);\n$src\n1;" or die $@;
sub complete { my ($task, $activity) = @_; @SAID = (); @MESSAGES = ();
  $PLAYER::task_id = $task; $PLAYER::activity_id = $activity; $PLAYER::client = Client->new; $PLAYER::entity_list = EntityList->new;
  %PLAYER::qglobals = (); PLAYER::EVENT_TASK_STAGE_COMPLETE(); return $PLAYER::task_id }

my $after = complete(500154, 1);
ok("Izzik's scrap daily keeps its task id", $after == 500154);
ok("Izzik's scrap daily sets corathus_scrap_daily (F77)", ($GLOBALS{corathus_scrap_daily} || 0) == 1);
ok("Izzik thanks the player, not Danika (F82)", grep({ /^365146:/ } @SAID) && !grep({ /^365147:/ } @SAID));
ok("the scrap daily pays Starshatter points", grep({ /Starshatter points/ } @MESSAGES));
%GLOBALS = ();
complete(500155, 1);
ok("Izzik's bolt daily sets corathus_bolt_daily", ($GLOBALS{corathus_bolt_daily} || 0) == 1 && !exists $GLOBALS{corathus_sandwich_daily});
%GLOBALS = ();
complete(500147, 1);
ok("a captain task reaches the captain's branch (F82)", grep({ /^365144:/ } @SAID) && !exists $GLOBALS{corathus_sandwich_daily});
%GLOBALS = ();
complete(500153, 0);
ok("the sandwich task still sets corathus_sandwich_daily", ($GLOBALS{corathus_sandwich_daily} || 0) == 1);
%GLOBALS = ();
complete(500156, 0);
ok("another task at activity 0 no longer pays the sandwich daily", !exists $GLOBALS{corathus_sandwich_daily});
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

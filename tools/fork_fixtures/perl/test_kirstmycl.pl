#!/usr/bin/perl
# F73: kattacastrum/Archarcanist_Kirstmycl.pl with mocked quest APIs and the
# release rows of tasks 600221-600223. Which steps are active follows the
# server (common/tasks.h GetActiveElements): a step with a prerequisite is
# active once that step is done, so after the opening step every key is active
# at once, the return step needs only the last key (or the kill step, which
# needs only the last key). Updates to a step that is not active are ignored,
# as in ClientTaskState::UpdateTaskActivity, and a trade credits active Deliver
# steps before EVENT_ITEM, as UpdateTasksOnDeliver does.
#   perl test_kirstmycl.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (%DATA, @SAID, %TASKS, %INV, @CONSUMED, $WHO);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }

# [activity id, req_activity_id, step, type (255 quest, 1 deliver, 2 kill), goal, item]
my @K0 = (32865, 32869, 32868, 32866, 32867, 32870, 32872, 32871, 32873);
my @K1 = (32876, 32875, 32884, 32883, 32885, 32881, 32880, 32882, 32878, 32877, 32879, 32874);
my @K2 = (32866, 32887, 32886, 32891, 32893, 32889, 32892, 32890, 32894);
sub rows { my ($keys, $kill_goal) = @_; my @r = ([0, -1, 0, 255, 1, 0]);
  my $i = 1; for my $k (@$keys) { push @r, [$i, 0, $i, 1, 1, $k]; $i++ }
  my $last = $i - 1;
  if ($kill_goal) { push @r, [$i, $last, $i, 2, $kill_goal, 0]; $last = $i; $i++ }
  push @r, [$i, $last, $i, 255, 1, 0]; return \@r }
my %DEF = (600221 => rows(\@K0), 600222 => rows(\@K1, 12), 600223 => rows(\@K2, 15));

sub state { my $t = shift; $TASKS{$WHO}{$t} }
sub active_ids { my $t = shift; my $s = state($t) or return (); return () if $s->{complete};
  my @a = @{$DEF{$t}}; my %done = map { $_->[0] => ($s->{done}[$_->[0]] || 0) >= $_->[4] } @a;
  my $cur = 1e9; for (@a) { $cur = $_->[2] if !$done{$_->[0]} && $_->[2] < $cur }
  return map { $_->[0] } grep { !$done{$_->[0]} && ($_->[1] >= 0 ? $done{$_->[1]} : $_->[2] <= $cur) } @a }
sub is_active { my ($t, $a) = @_; return scalar grep { $_ == $a } active_ids($t) }
sub credit { my ($t, $a, $n) = @_; my $s = state($t); my $goal = $DEF{$t}[$a][4];
  $s->{done}[$a] = ($s->{done}[$a] || 0) + $n; $s->{done}[$a] = $goal if $s->{done}[$a] > $goal;
  $s->{complete} = 1 unless grep { ($s->{done}[$_->[0]] || 0) < $_->[4] } @{$DEF{$t}} }

package QuestItem; sub new { my ($c, %a) = @_; bless {%a}, $c } sub GetID { $_[0]{id} } sub GetTaskDeliveredCount { $_[0]{tdc} || 0 }
package Client; sub new { bless {}, shift } sub CountItem { my ($s, $id) = @_; $main::INV{$main::WHO}{$id} || 0 }
package quest;
sub say { push @main::SAID, $_[0] }
sub get_data { exists $main::DATA{$_[0]} ? $main::DATA{$_[0]} : "" }
sub set_data { $main::DATA{$_[0]} = "$_[1]" }
sub summonitem { $main::INV{$main::WHO}{$_[0]}++; push @main::SAID, "[summon $_[0]]" }
sub assigntask { my $t = shift; $main::TASKS{$main::WHO}{$t} ||= { done => [], complete => 0 } }
sub istaskactive { my $s = main::state($_[0]); $s && !$s->{complete} ? 1 : 0 }
sub istaskactivityactive { main::is_active(@_) ? 1 : 0 }
sub gettaskactivitydonecount { my ($t, $a) = @_; my $s = main::state($t); $s ? ($s->{done}[$a] || 0) : 0 }
sub updatetaskactivity { my ($t, $a, $n) = @_; return unless main::is_active($t, $a); main::credit($t, $a, $n || 1) }
package plugin;
sub check_handin { my ($h, %req) = @_; for my $id (keys %req) { return 0 unless ($h->{$id} || 0) >= $req{$id} } for my $id (keys %req) { $h->{$id} -= $req{$id}; delete $h->{$id} if $h->{$id} <= 0; push @main::CONSUMED, ($id) x $req{$id} } return 1 }
sub return_items {}
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/kattacastrum/Archarcanist_Kirstmycl.pl" or die $!; <$f> };
# loading the script again is a zone restart: only buckets and task state survive
sub boot { eval "package NPC; no warnings 'redefine'; our (\$text,\$client,\%qglobals,\%itemcount,\$item1_inst,\$item2_inst,\$item3_inst,\$item4_inst);\n$src\n1;" or die $@ }
boot();
sub as { $WHO = shift }
sub say_ { @SAID = (); $NPC::text = shift; $NPC::client = Client->new; NPC::EVENT_SAY(); join(' | ', @SAID) }
sub trade { my @ids = @_; @SAID = (); @CONSUMED = (); my @inst;
  for my $id (@ids) { my $tdc = 0;
    TASK: for my $t (sort keys %{$TASKS{$WHO} || {}}) { for my $a (active_ids($t)) {
      my $row = $DEF{$t}[$a]; next unless $row->[3] == 1 && $row->[5] == $id; credit($t, $a, 1); $tdc = 1; last TASK } }
    push @inst, QuestItem->new(id => $id, tdc => $tdc) }
  %NPC::itemcount = (); $NPC::itemcount{$_}++ for @ids; ($NPC::item1_inst, $NPC::item2_inst, $NPC::item3_inst, $NPC::item4_inst) = (@inst, 0, 0, 0, 0)[0..3];
  $NPC::client = Client->new; NPC::EVENT_ITEM();
  my @back; for my $id (sort keys %NPC::itemcount) { push @back, ($id) x $NPC::itemcount{$id} }
  return { took => join(',', sort @CONSUMED), back => join(',', @back), said => join(' | ', @SAID) } }
sub kills { my ($t, $n) = @_; for (1 .. $n) { for my $a (active_ids($t)) { credit($t, $a, 1) if $DEF{$t}[$a][3] == 2 } } }
sub stage { quest::get_data('kattacastrum_portal_stage') }

# Sanctuary (600221): four, four and one, with zone restarts between
as('Ayla'); say_("Hail"); say_("Give me instructions");
ok("after the opening step every key step is active at once (release rows)", scalar(grep { $DEF{600221}[$_][3] == 1 } active_ids(600221)) == 9);
my $r = trade(@K0[0..3]);
ok("four keys are taken", $r->{took} eq '32865,32866,32868,32869' && $r->{back} eq '' && stage() eq '');
boot();
$r = trade(@K0[4..7]);
ok("after a restart four more are taken and the stage has not moved", $r->{took} eq '32867,32870,32871,32872' && stage() eq '' && $r->{said} =~ /8 of 9/);
boot();
$r = trade($K0[8]);
ok("after another restart the ninth key finishes the task and opens stage 1",
   stage() eq '1' && state(600221)->{complete} && $r->{said} =~ /all nine Sanctuary portal keys/);

# Dangerous Ground (600222): the last key first, then the kills, opens nothing
as('Bram'); say_("The next set?");
$r = trade($K1[11]);
ok("the last key brought first is taken but leaves the shared stage unchanged", $r->{took} eq '32874' && stage() eq '1' && $r->{said} =~ /1 of 12/);
$r = trade($K1[11]);
ok("bringing it again: the duplicate is handed back", $r->{took} eq '' && $r->{back} eq '32874' && $r->{said} =~ /does not call for that key/);
kills(600222, 12);
ok("with one key and all twelve kills the return step is active (server rows)", is_active(600222, 14));
say_("Hail");
ok("but a hail does not open stage 2 with eleven keys missing", stage() eq '1' && quest::istaskactive(600222));
trade(@K1[0..3]); trade(@K1[4..7]);
$r = trade(@K1[8..10]);
ok("the remaining keys, any order: all twelve and the kills open stage 2", stage() eq '2' && state(600222)->{complete});

# the kill goals are enforced
as('Cass'); say_("The next set?");
ok("stage 2 already open: the next-set request is refused", !quest::istaskactive(600222));
$TASKS{Cass}{600222} = { done => [1], complete => 0 };
trade(@K1[0..3]); trade(@K1[4..7]); trade(@K1[8..11]);
kills(600222, 11);
ok("twelve keys and eleven of twelve kills: not finished", say_("Hail") !~ /already opened/ && quest::istaskactive(600222));
kills(600222, 1);
ok("the twelfth kill lets a hail finish it (stage already open: says so)", say_("Hail") =~ /already opened by another/ && state(600222)->{complete});

# War Torn (600223): last key first and fifteen kills, then fourteen kills
as('Bram'); say_("Instructions");
ok("the final task hands out one wand", ($INV{Bram}{32895} || 0) == 1);
say_("Instructions");
ok("asking again does not hand out a second wand", ($INV{Bram}{32895} || 0) == 1);
trade($K2[8]); kills(600223, 15);
say_("Hail");
ok("last key first plus fifteen kills leaves stage 2", stage() eq '2' && is_active(600223, 11) && quest::istaskactive(600223));
trade(@K2[0..3]); trade(@K2[4..7]);
ok("the other eight keys open the War Torn portals (stage 3)", stage() eq '3' && state(600223)->{complete});
as('Dara'); %DATA = (kattacastrum_portal_stage => 2); say_("Instructions");
trade(@K2[0..3]); trade(@K2[4..7]); trade($K2[8]); kills(600223, 14);
ok("nine keys and fourteen of fifteen kills: stage stays 2", say_("Hail") =~ /Dangerous Ground portals are now active/ && stage() eq '2');
kills(600223, 1); say_("Hail");
ok("the fifteenth kill finishes it", stage() eq '3');

# a second character sees the shared stage; a stage advanced too early stays
as('Eli');
ok("a character with no task sees the shared stage", say_("Hail") =~ /All of Katta Castrum's portals are now at your disposal/);
%DATA = (kattacastrum_portal_stage => 1);
$TASKS{Finn}{600221} = { done => [1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1], complete => 0 };   # the old early finish
as('Finn'); trade(@K0[0..3]); $r = trade(@K0[4..7]);
ok("an early-advanced stage is not reset, and that character can still finish the task",
   stage() eq '1' && state(600221)->{complete} && $r->{took} eq '32867,32870,32871,32872');
%DATA = ();
as('Gus'); say_("Give me instructions");
$r = trade($K0[8]);
say_("Hail");
ok("Sanctuary: key 32873 alone makes the return step active but leaves the world at stage 0",
   stage() eq '' && is_active(600221, 10) && $r->{took} eq '32873' && quest::istaskactive(600221));
%NPC::qglobals = (portal_task => 2);
ok("a legacy portal_task global is honoured when the bucket is empty", say_("Hail") =~ /Dangerous Ground portals are now active/);
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

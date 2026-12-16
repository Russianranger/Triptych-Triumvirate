#!/usr/bin/perl
# F73: kattacastrum/Archarcanist_Kirstmycl.pl with mocked quest APIs.
# Only keys the task credited are taken, the server-wide stage advances when
# the task's final step is done, and the wand is not handed out twice.
#   perl test_kirstmycl.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (%DATA, @SAID, %TASKS, %INV, @CONSUMED);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
# task model: steps [type, item]; the active step is the lowest incomplete one
my %DEF = (
 600221 => { steps => [ ['q'], map({ ['d',$_] } 32865,32869,32868,32866,32867,32870,32872,32871,32873), ['q'] ] },
 600222 => { steps => [ ['q'], map({ ['d',$_] } 32876,32875,32884,32883,32885,32881,32880,32882,32878,32877,32879,32874), ['k',12], ['q'] ] },
 600223 => { steps => [ ['q'], map({ ['d',$_] } 32866,32887,32886,32891,32893,32889,32892,32890,32894), ['k',15], ['q'] ] },
);
sub active_step { my $t = shift; return undef unless $TASKS{$t} && !$TASKS{$t}{complete}; my $d = $TASKS{$t}{done}; for my $i (0..$#{$DEF{$t}{steps}}) { return $i unless $d->[$i] } return undef }
package QuestItem; sub new { my ($c, %a) = @_; bless {%a}, $c } sub GetID { $_[0]{id} } sub GetTaskDeliveredCount { $_[0]{tdc} || 0 }
package Client; sub new { bless {}, shift } sub CountItem { my ($s, $id) = @_; $main::INV{$id} || 0 }
package quest;
sub say { push @main::SAID, $_[0] }
sub get_data { exists $main::DATA{$_[0]} ? $main::DATA{$_[0]} : "" }
sub set_data { $main::DATA{$_[0]} = "$_[1]" }
sub summonitem { $main::INV{$_[0]}++; push @main::SAID, "[summon $_[0]]" }
sub assigntask { my $t = shift; $main::TASKS{$t} ||= { done => [], complete => 0 } }
sub istaskactive { my $t = shift; $main::TASKS{$t} && !$main::TASKS{$t}{complete} ? 1 : 0 }
sub istaskactivityactive { my ($t, $a) = @_; my $s = main::active_step($t); defined $s && $s == $a ? 1 : 0 }
sub gettaskactivitydonecount { my ($t, $a) = @_; $main::TASKS{$t} && $main::TASKS{$t}{done}[$a] ? 1 : 0 }
sub updatetaskactivity { my ($t, $a) = @_; my $s = main::active_step($t); return unless defined $s && $s == $a; $main::TASKS{$t}{done}[$a] = 1; $main::TASKS{$t}{complete} = 1 unless defined main::active_step($t) }
package plugin;
sub check_handin { my ($h, %req) = @_; for my $id (keys %req) { return 0 unless ($h->{$id} || 0) >= $req{$id} } for my $id (keys %req) { $h->{$id} -= $req{$id}; delete $h->{$id} if $h->{$id} <= 0; push @main::CONSUMED, ($id) x $req{$id} } return 1 }
sub return_items {}
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/kattacastrum/Archarcanist_Kirstmycl.pl" or die $!; <$f> };
eval "package NPC; our (\$text,\$client,\%qglobals,\%itemcount,\$item1_inst,\$item2_inst,\$item3_inst,\$item4_inst);\n$src\n1;" or die $@;
sub say_ { @SAID = (); $NPC::text = shift; $NPC::client = Client->new; NPC::EVENT_SAY(); join(' | ', @SAID) }
# a trade: the task credits delivered keys in slot order before EVENT_ITEM, like UpdateTasksOnDeliver
sub trade { my @ids = @_; @SAID = (); @CONSUMED = (); my @inst;
  for my $id (@ids) { my $tdc = 0; for my $t (keys %TASKS) { my $s = active_step($t); next unless defined $s; my $st = $DEF{$t}{steps}[$s]; if ($st->[0] eq 'd' && $st->[1] == $id) { $TASKS{$t}{done}[$s] = 1; $tdc = 1; last } } push @inst, QuestItem->new(id => $id, tdc => $tdc) }
  %NPC::itemcount = (); $NPC::itemcount{$_}++ for @ids; ($NPC::item1_inst, $NPC::item2_inst, $NPC::item3_inst, $NPC::item4_inst) = (@inst, 0, 0, 0, 0)[0..3];
  $NPC::client = Client->new; NPC::EVENT_ITEM();
  my @back; for my $id (sort keys %NPC::itemcount) { push @back, ($id) x $NPC::itemcount{$id} }
  return { took => join(',', sort @CONSUMED), back => join(',', @back), said => join(' | ', @SAID) } }
sub kill_step { my $t = shift; my $s = active_step($t); die "no kill step" unless $DEF{$t}{steps}[$s][0] eq 'k'; $TASKS{$t}{done}[$s] = 1 }

my @k0 = (32865,32869,32868,32866,32867,32870,32872,32871,32873);
say_("Hail"); say_("Give me instructions");
ok("the first task is assigned", quest::istaskactive(600221));
my $r = trade(@k0[0..3]);
ok("four keys in task order are all taken", $r->{took} eq '32865,32866,32868,32869' && $r->{back} eq '');
$r = trade(32865);
ok("a key the task already counted is handed back", $r->{took} eq '' && $r->{back} eq '32865' && $r->{said} =~ /not the key your task calls for/);
$r = trade($k0[8], $k0[4]);
ok("out of order: only the key the task credits is taken", $r->{took} eq '32867' && $r->{back} eq '32873');
$r = trade(@k0[4..7]);
ok("a repeated key in a batch comes back, the rest are taken", $r->{took} eq '32870,32871,32872' && $r->{back} eq '32867');
ok("the stage does not move before the last key", quest::get_data('kattacastrum_portal_stage') eq '');
$r = trade($k0[8]);
ok("the ninth key completes the task and opens stage 1", $TASKS{600221}{complete} && quest::get_data('kattacastrum_portal_stage') eq '1');
say_("Hail"); say_("The next set?");
my @k1 = (32876,32875,32884,32883,32885,32881,32880,32882,32878,32877,32879,32874);
trade(@k1[0..3]); trade(@k1[4..7]);
$r = trade(@k1[8..11]);
ok("all twelve keys but no shissar kills: stage stays 1", quest::get_data('kattacastrum_portal_stage') eq '1' && $r->{said} =~ /shissar/);
kill_step(600222);
say_("Hail");
ok("after the kills a hail opens stage 2", quest::get_data('kattacastrum_portal_stage') eq '2');
say_("Instructions");
ok("the final task hands out one wand", ($INV{32895} || 0) == 1);
say_("Instructions");
ok("asking again does not hand out a second wand", ($INV{32895} || 0) == 1);
%DATA = (); %NPC::qglobals = (portal_task => 2);
ok("a legacy portal_task global is honoured when the bucket is empty", say_("Hail") =~ /Dangerous Ground portals are now active/);
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

#!/usr/bin/perl
# F122 (second pass): crescent/#Draton-ra,_Master_of_the_Void.pl and
# #Osh-vir_the_Windspirit.pl with mocked quest APIs. Ranks 14 and 15 come from
# the trophy tasks; a trade credits the task's open Deliver step before
# EVENT_ITEM (and completes the task); the native AA grant loops from the
# current rank up to the one asked for, so asking for 14 at rank 0 would hand
# out ranks 1-14.
#   perl test_drakkin.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (@SAID, $C, %INSTDC, $FAIL_GRANT);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }

package QuestItem; sub new { my ($c, %a) = @_; bless {%a}, $c } sub GetID { $_[0]{id} } sub GetTaskDeliveredCount { $_[0]{tdc} || 0 }
package Client;
sub new { my ($c, %a) = @_; bless { rank => 0, tasks => {}, done => {}, %a }, $c }
sub GetAA { $_[0]{rank} } sub GetDrakkinHeritage { $_[0]{heritage} } sub GetLevel { $_[0]{level} }
sub GrantAlternateAdvancementAbility { my ($s, $aa, $to) = @_; return 0 if $main::FAIL_GRANT;
  $s->{granted}++ for ($s->{rank} + 1) .. $to; $s->{rank} = $to if $to > $s->{rank}; 1 }
package quest;
sub say { push @main::SAID, $_[0] } sub ding {} sub saylink { $_[0] }
sub istaskactive { my $t = $main::C->{tasks}{$_[0]}; $t && !$t->{complete} ? 1 : 0 }
sub istaskcompleted { $main::C->{tasks}{$_[0]} && $main::C->{tasks}{$_[0]}{complete} ? 1 : 0 }
sub assigntask { $main::C->{tasks}{$_[0]} ||= { looted => 0, complete => 0 } }
package plugin;
sub check_handin { my ($h, %req) = @_; for my $id (keys %req) { return 0 unless ($h->{$id} || 0) >= $req{$id} } for my $id (keys %req) { $h->{$id} -= $req{$id}; delete $h->{$id} if $h->{$id} <= 0 } return 1 }
sub return_items {}
package main;
my $plugin = do { local $/; open my $fh, '<', "$QUESTS/../Release-NMS-Plugins/drakkin_breath.pl" or die $!; <$fh> };
eval "package plugin; $plugin" or die $@;
my %NPC = (
  Atathus => { file => 'crescent/#Atathus_the_Red_Lord.pl', heritage => 0, t14 => 600260, t15 => 600261 },
  Venesh => { file => 'crescent/#Venesh_the_Greenblood.pl', heritage => 3, t14 => 600266, t15 => 600267 },
  Mysaphar => { file => 'crescent/#Mysaphar,_Seeker_of_All.pl', heritage => 4, t14 => 600268, t15 => 600269 },
  Keikolin => { file => 'crescent/#Keikolin_the_Enlightened.pl', heritage => 5, t14 => 600270, t15 => 600271 },
  Draton => { file => 'crescent/#Draton-ra,_Master_of_the_Void.pl', heritage => 1, t14 => 600262, t15 => 600263 },
  Oshvir => { file => 'crescent/#Osh-vir_the_Windspirit.pl', heritage => 2, t14 => 600264, t15 => 600265 },
);
for my $pkg (keys %NPC) {
  my $src = do { local $/; open my $f, '<', "$QUESTS/$NPC{$pkg}{file}" or die $!; <$f> };
  eval "package $pkg; no strict; our (\$text,\$client,\%itemcount,\$item1_inst,\$item2_inst,\$item3_inst,\$item4_inst);\n$src\n1;" or die "$pkg: $@";
}
sub say_ { my ($pkg, $c, $text) = @_; @SAID = (); $C = $c; no strict 'refs'; ${"${pkg}::client"} = $c; ${"${pkg}::text"} = $text; &{"${pkg}::EVENT_SAY"}(); join(' | ', @SAID) }
# the trophy task: step 0 loot, step 1 deliver to this NPC
sub loot { my ($c, $task) = @_; $c->{tasks}{$task}{looted} = 1 if $c->{tasks}{$task} }
sub trade { my ($pkg, $c, $item) = @_; @SAID = (); $C = $c;
  my %task_for = (64103 => $NPC{$pkg}{t14}, 64104 => $NPC{$pkg}{t15});
  my $t = $c->{tasks}{$task_for{$item}};
  my $tdc = 0; if ($t && $t->{looted} && !$t->{complete}) { $t->{complete} = 1; $tdc = 1 }   # native delivery before EVENT_ITEM
  no strict 'refs';
  ${"${pkg}::client"} = $c; %{"${pkg}::itemcount"} = ($item => 1, 999 => 1);
  (${"${pkg}::item1_inst"}, ${"${pkg}::item2_inst"}, ${"${pkg}::item3_inst"}, ${"${pkg}::item4_inst"}) = (QuestItem->new(id => $item, tdc => $tdc), 0, 0, 0);
  &{"${pkg}::EVENT_ITEM"}();
  return { spare => ${"${pkg}::itemcount"}{999}, kept => (${"${pkg}::itemcount"}{$item} || 0), said => join(' | ', @SAID) } }

for my $pkg (sort keys %NPC) {
  my $h = $NPC{$pkg}{heritage};
  my $c = Client->new(heritage => $h, level => 75, rank => 13);
  say_($pkg, $c, "strengthen");
  ok("$pkg: rank 13 at level 75 is given the skull task", quest::istaskactive($NPC{$pkg}{t14}));
  my $r = trade($pkg, $c, 64103);
  ok("$pkg: the skull before it is looted for the task is handed back, no rank", $r->{kept} == 1 && $c->{rank} == 13);
  loot($c, $NPC{$pkg}{t14});
  $r = trade($pkg, $c, 64103);
  ok("$pkg: rank 13 -> 14 with the credited skull", $r->{kept} == 0 && $c->{rank} == 14 && $c->{granted} == 1);
  $r = trade($pkg, $c, 64103);
  ok("$pkg: a second skull is handed back", $r->{kept} == 1 && $c->{rank} == 14);
  say_($pkg, $c, "complete"); loot($c, $NPC{$pkg}{t15});
  $r = trade($pkg, $c, 64104);
  ok("$pkg: rank 14 -> 15 with the credited head", $r->{kept} == 0 && $c->{rank} == 15 && $c->{granted} == 2);

  ok("$pkg: unrelated trade slot is returned", $r->{spare} == 1);
  my $young = Client->new(heritage => $h, level => 69, rank => 13);
  $young->{tasks}{$NPC{$pkg}{t14}} = { looted => 1, complete => 0 };
  my $denied = trade($pkg, $young, 64103);
  ok("$pkg: under-level trophy returned", $denied->{kept} == 1 && $young->{rank} == 13);

  my $other = Client->new(heritage => ($h + 1) % 6, level => 75, rank => 13);
  $other->{tasks}{$NPC{$pkg}{t14}} = { looted => 1, complete => 0 };
  $r = trade($pkg, $other, 64103);
  ok("$pkg: wrong heritage: the skull comes back, no rank", $r->{kept} == 1 && $other->{rank} == 13);
  my $fresh = Client->new(heritage => $h, level => 75, rank => 0);
  $r = trade($pkg, $fresh, 64103);
  ok("$pkg: at rank 0 a skull earns nothing (no ranks 1-14 for free) and comes back", $r->{kept} == 1 && $fresh->{rank} == 0);
  say_($pkg, $fresh, "strengthen");
  ok("$pkg: rank 0 is not given the skull task", !quest::istaskactive($NPC{$pkg}{t14}));

  my $unlucky = Client->new(heritage => $h, level => 75, rank => 13);
  say_($pkg, $unlucky, "strengthen"); loot($unlucky, $NPC{$pkg}{t14});
  $FAIL_GRANT = 1;
  $r = trade($pkg, $unlucky, 64103);
  ok("$pkg: a refused grant does not report success", $unlucky->{rank} == 13 && $r->{said} !~ /You have improved/ && $r->{said} =~ /receive/);
  $FAIL_GRANT = 0;
  $unlucky = Client->new(%$unlucky); # relog with completed task and prior rank
  my $said = say_($pkg, $unlucky, "receive");
  ok("$pkg: [receive] then grants rank 14 from the completed task", $unlucky->{rank} == 14 && $said =~ /rank 14/);
  say_($pkg, $unlucky, "receive");
  ok("$pkg: and asking again grants nothing more", $unlucky->{rank} == 14);
}
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

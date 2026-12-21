#!/usr/bin/perl
# F05: crescent/#Librarian_Hemfar.pl with mocked quest APIs. Enrolment and the
# artifacts scribed live in character buckets; each artifact counts once.
# The charm is a fixed summon and any tier of it counts (quest::summonitem can
# roll the Enchanted or Legendary upgrade, as with Custom:DoItemUpgrades on).
# Task 3666 is modeled the way the server runs it: at most 20 steps load, which
# steps are open follows common/tasks.h, a trade credits open Deliver steps
# before EVENT_ITEM, and a script update to a step that is not open is ignored.
#   perl test_hemfar.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (%BUCKET, %DATA, @SAID, %INV, @CONSUMED, %TITLES, $XP, %TASK, $UPGRADE);
$XP = 0;
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }

my @IDS = (58715 .. 58750, 58767);
# [activity, req, step, goal, item list, goalmethod]
my @RELEASE = map { [$_, -1, $_ + 1, 1, $IDS[$_], 0] } 0 .. 36;
my @GROUPED = ((map { [$_, -1, 1, 1, $IDS[$_], 0] } 0 .. 18), [19, -1, 1, 18, join('|', @IDS[19 .. 36]), 2]);
my @ROWS;
sub use_rows { my $r = shift; @ROWS = @$r[0 .. ($#$r < 19 ? $#$r : 19)] }   # the loader keeps 20
sub done { $TASK{done}[$_[0]] || 0 }
sub open_ids { return () unless $TASK{active};
  my $cur = 1e9; for (@ROWS) { $cur = $_->[2] if done($_->[0]) < $_->[3] && $_->[2] < $cur }
  map { $_->[0] } grep { done($_->[0]) < $_->[3] && ($_->[1] >= 0 ? done($_->[1]) >= $ROWS[$_->[1]][3] : $_->[2] <= $cur) } @ROWS }
sub is_open { my $a = shift; scalar grep { $_ == $a } open_ids() }
sub credit { my ($a, $n) = @_; $TASK{done}[$a] = done($a) + $n; $TASK{done}[$a] = $ROWS[$a][3] if done($a) > $ROWS[$a][3];
  unless (grep { done($_->[0]) < $_->[3] } @ROWS) { $TASK{active} = 0; $TASK{completed} = 1 } }

package Client; sub new { bless {}, shift } sub CountItem { $main::INV{$_[1]} || 0 }
sub GetBucket { exists $main::BUCKET{$_[1]} ? $main::BUCKET{$_[1]} : "" } sub TrySetBucket { return 0 if $main::FAIL_WRITE; $main::BUCKET{$_[1]} = "$_[2]"; return 1 }
sub AddLevelBasedExp { $main::XP += $_[1] }
package quest;
sub say { push @main::SAID, $_[0] } sub emote { push @main::SAID, "*" . $_[0] } sub saylink { $_[0] }
sub summonitem { my $id = $_[0]; $id += $main::UPGRADE if $main::UPGRADE; $main::INV{$id}++; push @main::SAID, "[summon $id]" }
sub summonfixeditem { $main::INV{$_[0]}++; push @main::SAID, "[summon $_[0]]" }
sub get_data { exists $main::DATA{$_[0]} ? $main::DATA{$_[0]} : "" }
sub istaskactivityactive { my ($t, $a) = @_; $t == 3666 && main::is_open($a) ? 1 : 0 }
sub istaskactive { $_[0] == 3666 && $main::TASK{active} ? 1 : 0 }
sub istaskcompleted { $_[0] == 3666 && $main::TASK{completed} ? 1 : 0 }
sub assigntask { %main::TASK = (active => 1, done => []) if $_[0] == 3666 }
sub gettaskactivitydonecount { $_[0] == 3666 ? main::done($_[1]) : 0 }
sub updatetaskactivity { my ($t, $a, $n) = @_; return unless $t == 3666 && main::is_open($a); main::credit($a, $n || 1) }
sub checktitle { $main::TITLES{$_[0]} ? 1 : 0 } sub enabletitle { $main::TITLES{$_[0]} = 1 }
sub settimer {} sub stoptimer {} sub signalwith {}
package plugin;
sub check_handin { my ($h, %req) = @_; for my $id (keys %req) { return 0 unless ($h->{$id} || 0) >= $req{$id} } for my $id (keys %req) { $h->{$id} -= $req{$id}; delete $h->{$id} if $h->{$id} <= 0; push @main::CONSUMED, ($id) x $req{$id} } return 1 }
sub return_items {}
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/crescent/#Librarian_Hemfar.pl" or die $!; <$f> };
# loading the script again is a zone or log-in restart: buckets, items and task state survive
sub boot { eval "package NPC; no warnings 'redefine'; our (\$text,\$client,\$name,\%qglobals,\%itemcount);\n$src\n1;" or die $@; $NPC::name = "Tester" }
boot();
sub say_ { @SAID = (); $NPC::text = shift; $NPC::client = Client->new; NPC::EVENT_SAY(); join(' | ', @SAID) }
sub trade { @SAID = (); @CONSUMED = (); %NPC::itemcount = ();
  for my $id (@_) { $NPC::itemcount{$id}++;
    for my $a (open_ids()) { my $r = $ROWS[$a]; if ($r->[5] == 0 && grep { $_ == $id } split /\|/, $r->[4]) { credit($a, 1); last } } }
  $NPC::client = Client->new; NPC::EVENT_ITEM();
  my @back; for my $id (sort keys %NPC::itemcount) { push @back, ($id) x $NPC::itemcount{$id} }
  return { took => join(',', sort @CONSUMED), back => join(',', @back), said => join(' | ', @SAID) } }
sub charms { ($INV{53505} || 0) + ($INV{1053505} || 0) + ($INV{2053505} || 0) }

# the migrated task: steps 0-18 open together, step 19 counts the last 18
use_rows(\@GROUPED); $DATA{'nms_fork:charm_of_lore_tasks'} = 'grouped';
my $r = trade(58715);
ok("an artifact before enrolment is handed back", $r->{took} eq '' && $r->{back} eq '58715' && $r->{said} =~ /aid/);
$UPGRADE = 1000000;   # every quest::summonitem roll comes up Enchanted
say_("aid");
ok("'aid' enrols and gives one base Charm of Lore (a fixed summon, no upgrade roll)", charms() == 1 && ($INV{53505} || 0) == 1 && $BUCKET{charm_of_lore});
%INV = (1053505 => 1);
say_("aid"); boot(); say_("aid"); boot(); say_("aid");
ok("with an Enchanted charm, aid three times across restarts gives no more charms", charms() == 1 && $INV{1053505} == 1);
%INV = (2053505 => 1); say_("aid");
ok("a Legendary charm also counts as having one", charms() == 1);
%INV = (); say_("aid");
ok("a lost charm is replaced once, by the base charm", charms() == 1 && $INV{53505} == 1);
say_("aid");
ok("and asking again does not add another", charms() == 1);
$UPGRADE = 0;

ok("the task is assigned with steps 0-18 and the group step all open", scalar(open_ids()) == 20);
$r = trade(58716);
ok("the second artifact first is taken and credited to its own step", $r->{took} eq '58716' && done(1) == 1 && done(0) == 0);
our $FAIL_WRITE = 1;
$r = trade(58715);
ok("failed ledger insert returns the artifact", $r->{took} eq '' && $r->{back} eq '58715');
$FAIL_WRITE = 0;
$r = trade(58715, 58716, 58715);
ok("the first artifact is taken, duplicates come back", $r->{took} eq '58715' && $r->{back} eq '58715,58716' && done(0) == 1);
$FAIL_WRITE = 1;
$r = trade(58734);
ok("failed ledger update preserves prior receipt and returns the artifact",
  $r->{back} eq '58734' && $BUCKET{charm_of_lore_artifacts} eq '58715,58716');
$FAIL_WRITE = 0;
$r = trade(58733, 58734, 58735);
ok("the 19th, 20th and 21st artifacts: the 19th on its step, the 20th and 21st count on the group step",
   $r->{took} eq '58733,58734,58735' && done(18) == 1 && done(19) == 2);
ok("the charm reports five artifacts", say_("charm") =~ /absorbed 5 artifacts/);
my @rest = grep { my $x = $_; !grep { $_ == $x } (58715, 58716, 58733, 58734, 58735, 58767) } @IDS;
while (my @b = splice(@rest, 0, 4)) { trade(@b) }
ok("36 artifacts: the task is still open and no title yet", $TASK{active} && !$TITLES{4102} && done(19) == 17);
$r = trade(58767);
ok("the final artifact finishes the task and grants the Cartographer title together", $TASK{completed} && $TITLES{4102} && $r->{took} eq '58767');
ok("milestones paid experience", $XP > 0);

# a character whose artifacts went into the ledger before the task could count them
%TASK = (); %TITLES = (); $BUCKET{charm_of_lore_artifacts} = join(',', 58716, 58720, 58740, 58750);
say_("aid");
ok("on the next 'aid' the task catches up with the ledger", done(1) == 1 && done(5) == 1 && done(19) == 2 && done(0) == 0);
say_("aid");
ok("catching up twice does not count twice", done(19) == 2);

# an unmigrated database: the release rows, only the first 20 load, one open at a time
use_rows(\@RELEASE); delete $DATA{'nms_fork:charm_of_lore_tasks'};
%TASK = (); %BUCKET = (charm_of_lore => 1, charm_of_lore_artifacts => join(',', 58715, 58740)); %INV = (53505 => 1);
say_("aid");
ok("unmigrated: the ledger credits the open step and leaves the last loaded step (58734) alone", done(0) == 1 && done(19) == 0 && $TASK{active});

# legacy progress kept in the old quest global
%BUCKET = (); %NPC::qglobals = (charm_of_lore => 1, charm_of_lore_count => 8);
ok("a legacy count is honoured as a floor", say_("charm") =~ /absorbed 8 artifacts/);
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

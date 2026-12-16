#!/usr/bin/perl
# F05: crescent/#Librarian_Hemfar.pl with mocked quest APIs. Enrolment and the
# artifacts scribed live in character buckets; each artifact counts once.
#   perl test_hemfar.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (%BUCKET, @SAID, %INV, @CONSUMED, %TITLES, $XP);
$XP = 0;
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
package Client; sub new { bless {}, shift } sub CountItem { $main::INV{$_[1]} || 0 }
sub GetBucket { exists $main::BUCKET{$_[1]} ? $main::BUCKET{$_[1]} : "" } sub SetBucket { $main::BUCKET{$_[1]} = "$_[2]" }
sub AddLevelBasedExp { $main::XP += $_[1] }
package quest;
sub say { push @main::SAID, $_[0] } sub emote { push @main::SAID, "*" . $_[0] } sub saylink { $_[0] }
sub summonitem { $main::INV{$_[0]}++; push @main::SAID, "[summon $_[0]]" }
sub istaskactivityactive { 0 } sub istaskactive { 0 } sub istaskcompleted { 0 } sub assigntask {}
sub checktitle { $main::TITLES{$_[0]} ? 1 : 0 } sub enabletitle { $main::TITLES{$_[0]} = 1 }
sub settimer {} sub stoptimer {} sub signalwith {}
package plugin;
sub check_handin { my ($h, %req) = @_; for my $id (keys %req) { return 0 unless ($h->{$id} || 0) >= $req{$id} } for my $id (keys %req) { $h->{$id} -= $req{$id}; delete $h->{$id} if $h->{$id} <= 0; push @main::CONSUMED, ($id) x $req{$id} } return 1 }
sub return_items {}
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/crescent/#Librarian_Hemfar.pl" or die $!; <$f> };
eval "package NPC; our (\$text,\$client,\$name,\%qglobals,\%itemcount);\n$src\n1;" or die $@;
$NPC::name = "Tester";
sub say_ { @SAID = (); $NPC::text = shift; $NPC::client = Client->new; NPC::EVENT_SAY(); join(' | ', @SAID) }
sub trade { @SAID = (); @CONSUMED = (); %NPC::itemcount = (); $NPC::itemcount{$_}++ for @_; $NPC::client = Client->new; NPC::EVENT_ITEM();
  my @back; for my $id (sort keys %NPC::itemcount) { push @back, ($id) x $NPC::itemcount{$id} }
  return { took => join(',', sort @CONSUMED), back => join(',', @back), said => join(' | ', @SAID) } }

my $r = trade(58715);
ok("an artifact before enrolment is handed back", $r->{took} eq '' && $r->{back} eq '58715' && $r->{said} =~ /aid/);
say_("aid");
ok("'aid' enrols and gives one Charm of Lore", ($INV{53505} || 0) == 1 && $BUCKET{charm_of_lore});
say_("aid");
ok("'aid' again does not give a second charm", $INV{53505} == 1);
$INV{53505} = 0;
say_("aid");
ok("a lost charm is replaced", $INV{53505} == 1);
$r = trade(58715, 58716, 58715);
ok("two new artifacts are taken, the duplicate comes back", $r->{took} eq '58715,58716' && $r->{back} eq '58715');
$r = trade(58716);
ok("an artifact already scribed is handed back", $r->{took} eq '' && $r->{back} eq '58716' && $r->{said} =~ /already scribed/);
ok("the charm reports two artifacts", say_("charm") =~ /absorbed 2 artifacts/);
my @rest = grep { my $x = $_; !grep { $_ == $x } (58715, 58716) } (58715..58750, 58767);
while (my @b = splice(@rest, 0, 4)) { trade(@b) }
ok("the 37th distinct artifact grants title 4102", $TITLES{4102});
ok("milestones paid experience", $XP > 0);
%BUCKET = (); %NPC::qglobals = (charm_of_lore => 1, charm_of_lore_count => 8);
ok("a legacy count is honoured as a floor", say_("charm") =~ /absorbed 8 artifacts/);
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

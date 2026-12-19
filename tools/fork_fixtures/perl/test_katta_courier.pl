#!/usr/bin/perl
# F113: katta/a_vah_shir_courier.pl loads without an NPC exported (as when the
# server first loads it), uses the exported position and passes a door id.
#   perl test_katta_courier.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (@CALLS);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
package quest;
sub forcedooropen { die "forcedooropen needs a door id\n" unless @_; push @main::CALLS, "door:$_[0]" }
sub me { push @main::CALLS, "me" }
sub signal { push @main::CALLS, "signal:$_[0]" }
sub depop { push @main::CALLS, "depop" }
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/katta/a_vah_shir_courier.pl" or die $!; <$f> };
my $loaded = eval "package NPC; no strict; our (\$npc, \$x, \$y);\n$src\n1;";
ok("the script loads before any event has set \$npc", $loaded);
if ($loaded) {
  @CALLS = (); ($NPC::x, $NPC::y) = (122.0, -264.0); NPC::EVENT_WAYPOINT_DEPART();
  ok("departing waypoint 8 opens door 16", "@CALLS" eq "door:16");
  @CALLS = (); ($NPC::x, $NPC::y) = (85.0, -265.0); NPC::EVENT_WAYPOINT_DEPART();
  ok("other waypoints open nothing", !@CALLS);
  @CALLS = (); NPC::EVENT_DEATH_COMPLETE();
  ok("its death signals Roshawna Rhorer (160126)", grep { $_ eq "signal:160126" } @CALLS);
}
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

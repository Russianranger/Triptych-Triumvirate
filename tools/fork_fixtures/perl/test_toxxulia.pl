#!/usr/bin/perl
# F135: the new Toxxulia Forest's player script reads the spire globals the zone
# sets (nexus_tox from A_Mystic_Voice.pl, spire_tox from The_Norrath_Spires.lua),
# so a player standing in the circle with the stone is sent to Luclin.
#   perl test_toxxulia.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (@CAST, @GLOBALS, @DELETED, @NUKED, @MSG);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
package Client;
sub new { my ($c, %items) = @_; bless { items => { %items } }, $c }
sub NukeItem { push @main::NUKED, $_[1]; delete $_[0]{items}{$_[1]} }
sub Message { push @main::MSG, $_[2] }
package quest;
sub settimer {} sub stoptimer {} sub updatetaskactivity {} sub failtask {}
sub selfcast { push @main::CAST, $_[0] }
sub setglobal { push @main::GLOBALS, join(',', @_) }
sub delglobal { push @main::DELETED, $_[0] }
package plugin;
sub check_hasitem { my ($client, $id) = @_; return $client->{items}{$id} ? 1 : 0 }
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/toxxulia/player.pl" or die "toxxulia/player.pl: $!"; <$f> };
eval "package ToxxuliaPlayer; no strict; our (\$client, \%qglobals, \$timer, \$signal);\n$src\n1;" or die "toxxulia/player.pl: $@";

sub tick {
  my ($client, %globals) = @_;
  @CAST = (); @GLOBALS = (); @DELETED = (); @NUKED = (); @MSG = ();
  no strict 'refs';
  ${"ToxxuliaPlayer::client"} = $client;
  %{"ToxxuliaPlayer::qglobals"} = %globals;
  ${"ToxxuliaPlayer::timer"} = "spires";
  &{"ToxxuliaPlayer::EVENT_TIMER"}();
}

my $c = Client->new(19720 => 1);
tick($c, nexus_tox => 1, spire_tox => 1);
ok("portal open, standing in the spires, carrying the stone: cast to Luclin", "@CAST" eq "2433");
ok("the stone is used up and spire_tox is cleared", "@NUKED" eq "19720" && grep({ $_ eq "spire_tox,0,1,F" } @GLOBALS));

$c = Client->new();
tick($c, nexus_tox => 1, spire_tox => 1);
ok("without the stone: no cast, a one-time warning", !@CAST && @MSG == 1 && $MSG[0] =~ /correct component/
   && grep({ $_ eq "message_tox,1,1,M20" } @GLOBALS));
tick($c, nexus_tox => 1, spire_tox => 1, message_tox => 1);
ok("the warning is not repeated while message_tox is set", !@CAST && !@MSG);

$c = Client->new(19720 => 1);
tick($c, spire_tox => 1);
ok("the portal is closed (no nexus_tox): nothing happens", !@CAST && !@NUKED);
tick($c, nexus_tox => 1);
ok("not standing in the spires (no spire_tox): nothing happens", !@CAST && !@NUKED);

print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

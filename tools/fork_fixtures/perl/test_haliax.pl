# Exercise the real Haliax popup and recovery dialogue against a mock of the
# atomic C++ operation. A refused transition must not report success.
use strict;
use warnings;
no warnings 'once';
our (%titles, $vow, $money, $fail, $calls, $said, $prefix, $suffix);
package quest;
sub get_data { return $main::vow }
sub removetitle {
    delete $main::titles{$_[0]};
    $main::prefix = '' if $_[0] == 416;
    $main::suffix = '' if $_[0] == 417;
}
sub checktitle { return $main::titles{$_[0]} }
sub saylink { return $_[0] }
package plugin;
sub Whisper { $main::said = $_[0] }
package Player;
sub CharacterID { 72 }
sub GetCarriedMoney { $main::money }
sub Message {}
sub RenounceTomeless {
    my ($self, $repair) = @_;
    return 0 if $main::fail;
    return !$main::vow && $main::titles{418} if $repair;
    return 0 unless $main::vow && $main::money >= 100_000_000;
    $main::money -= 100_000_000;
    $main::calls++;
    $main::titles{418} = 1;
    $main::vow = 0;
    return 1;
}
package main;
my $root = shift;
my $source = do {local $/; open my $f, '<', "$root/bazaar/Haliax_Greycloak.pl" or die $!; <$f>};
eval "package NPC; no strict; no warnings; $source\n1;" or die $@;
$NPC::client = bless {}, 'Player';
$NPC::name = 'Tester';
$NPC::popupid = 9901;
$NPC::text = 'hail';
sub ok { die "$_[0]\n" unless $_[1]; print "ok   $_[0]\n" }
%titles = (416=>1,417=>1,999=>1);
($vow, $money, $calls, $prefix, $suffix) = (1, 99999999, 0, 'Vow', 'Tomeless');
NPC::EVENT_POPUPRESPONSE();
ok("insufficient funds", $vow && !$calls && $titles{416});
$money = 200000000;
$fail = 1;
NPC::EVENT_POPUPRESPONSE();
ok("rollback does not announce success", $vow && $money == 200000000 && $titles{417} && !$titles{418} && $said !~ /has been released/);
$fail = 0;
NPC::EVENT_POPUPRESPONSE();
ok("one charge revokes just the vow titles", !$vow && $money == 100000000 && !$titles{416} && !$titles{417} && $titles{418} && $titles{999});
ok("equipped titles cleared", !$prefix && !$suffix);
NPC::EVENT_POPUPRESPONSE();
ok("replayed confirmation is free", $calls == 1);
$titles{416} = $titles{417} = 1;
NPC::EVENT_SAY();
ok("legacy renouncer repaired on hail", !$titles{416} && !$titles{417} && $titles{418} && $titles{999} && $calls == 1);
delete $titles{418};
$titles{416} = 1;
NPC::EVENT_SAY();
ok("no proof of payment leaves titles alone", $titles{416} && !$titles{418});

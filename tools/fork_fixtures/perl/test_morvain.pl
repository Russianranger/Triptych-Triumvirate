#!/usr/bin/perl
# F15: bazaar/Morvain_the_Diminisher.pl with mocked quest APIs. One unaugmented
# item at a time, no lore conflict (worn, carried, banked or socketed), handed
# in by itself; the base item comes back without an upgrade roll.
#   perl test_morvain.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (@SAID, @SUMMONED, @HANDIN, %ITEMS, %INVSLOT, %AUG);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
# item id => lore flag, lore group, stackable, name
%ITEMS = (1001001 => {lore => 0, group => 0, stack => 0, name => 'Cloth Cap (Enchanted)'}, 1001 => {lore => 0, group => 0, stack => 0, name => 'Cloth Cap'},
          2005000 => {lore => 0, group => 0, stack => 0, name => 'Lore Ring (Legendary)'}, 5000 => {lore => 1, group => -1, stack => 0, name => 'Lore Ring'},
          1006000 => {lore => 0, group => 0, stack => 0, name => 'Grouped Amulet (Enchanted)'}, 6000 => {lore => 1, group => 77, stack => 0, name => 'Grouped Amulet'},
          6001 => {lore => 1, group => 77, stack => 0, name => 'Other Group Member'}, 13755 => {lore => 0, group => 0, stack => 1, name => 'Wolf Skin'},
          2176017 => {lore => 0, group => 0, stack => 0, name => 'Orphaned Legendary'});   # its base, 176017, does not exist
package QuestItem; sub new { my ($c, %a) = @_; bless {%a}, $c } sub GetID { $_[0]{id} } sub IsStackable { $main::ITEMS{$_[0]{id}}{stack} }
sub GetCharges { $_[0]{charges} // 1 } sub IsAugmented { $_[0]{aug} ? 1 : 0 } sub IsAttuned { $_[0]{att} ? 1 : 0 }
package Client; sub new { bless {}, shift } sub GetItemAt { exists $main::INVSLOT{$_[1]} } sub GetItemIDAt { $main::INVSLOT{$_[1]} // 0 }
sub GetAugmentAt { exists $main::AUG{"$_[1]:$_[2]"} } sub GetAugmentIDAt { $main::AUG{"$_[1]:$_[2]"} // 0 }
sub SummonFixedItem { push @main::SUMMONED, "$_[1](att=$_[3])" }
package NPCo; sub new { bless {}, shift } sub Emote {}
package quest;
my %slot = ('possessions.begin' => 0, 'possessions.end' => 33, 'generalbags.begin' => 251, 'generalbags.end' => 350, 'bank.begin' => 2000, 'bank.end' => 2023,
            'bankbags.begin' => 2031, 'bankbags.end' => 2270, 'cursor' => 33, 'cursorbag.begin' => 351, 'cursorbag.end' => 360, 'augsocket.begin' => 0,
            'augsocket.end' => 5, 'sharedbank.begin' => 2500);
# as zone/questmgr.cpp and zone/inventory.cpp answer for an item that does not exist
sub getinventoryslotid { $slot{$_[0]} } sub getitemname { $main::ITEMS{$_[0]} ? $main::ITEMS{$_[0]}{name} : 'INVALID ITEM ID IN GETITEMNAME' }
sub getitemstat { my ($id, $s) = @_; my $i = $main::ITEMS{$id} or return 0;
  return $s eq 'id' ? $id : $s eq 'loreflag' ? ($i->{lore} || 0) : $s eq 'loregroup' ? ($i->{group} || 0) : 0 }
sub handin { my $h = shift; push @main::HANDIN, join(',', map { "$_=$h->{$_}" } sort keys %$h); 1 }
package plugin; sub Whisper { push @main::SAID, $_[0] } sub return_items {}
package main;
my $src = do { local $/; open my $f, '<', "$QUESTS/bazaar/Morvain_the_Diminisher.pl" or die $!; <$f> };
$src =~ s/^use strict;\s*$//m;
eval "package NPC;\n$src\n1;" or die $@;
sub trade { my @insts = @_; @SAID = (); @SUMMONED = (); @HANDIN = (); $NPC::client = Client->new; $NPC::npc = NPCo->new;
  ($NPC::item1_inst, $NPC::item2_inst, $NPC::item3_inst, $NPC::item4_inst) = (@insts, 0, 0, 0, 0)[0..3];
  %NPC::itemcount = (); $NPC::itemcount{$_->{id}}++ for @insts; NPC::EVENT_ITEM();
  return { handin => join(';', @HANDIN), summoned => join(';', @SUMMONED), said => join(' | ', @SAID) } }
sub I { QuestItem->new(@_) }

my $r = trade(I(id => 1001001));
ok("one item: only that item is handed in and its base comes back", $r->{handin} eq '1001001=1' && $r->{summoned} eq '1001(att=0)');
$r = trade(I(id => 1001001), I(id => 1001001));
ok("two identical items are refused", $r->{handin} eq '' && $r->{said} =~ /One item at a time/);
$r = trade(I(id => 1001001), I(id => 1006000));
ok("two different items are refused", $r->{handin} eq '' && $r->{summoned} eq '');
%INVSLOT = (5 => 5000);
ok("a lore base item already carried blocks the exchange", trade(I(id => 2005000))->{handin} eq '');
%INVSLOT = (5 => 1234); %AUG = ("5:2" => 5000);
ok("a lore base item in an augment socket blocks the exchange", trade(I(id => 2005000))->{handin} eq '');
%INVSLOT = (2500 => 5000); %AUG = ();
ok("the shared bank does not count (lore is per character)", trade(I(id => 2005000))->{summoned} eq '5000(att=0)');
%INVSLOT = (300 => 6001);
ok("another member of the same lore group blocks the exchange", trade(I(id => 1006000))->{handin} eq '');
%INVSLOT = ();
$r = trade(I(id => 1001001, aug => 1));
ok("an augmented item is refused so its augments are not lost", $r->{handin} eq '' && $r->{said} =~ /augments/);
ok("an attuned item comes back attuned", trade(I(id => 1001001, att => 1))->{summoned} eq '1001(att=1)');
ok("a stack of three is refused", trade(I(id => 13755, charges => 3))->{handin} eq '');
$r = trade(I(id => 2176017));
ok("an item whose base form does not exist is refused and kept", $r->{handin} eq '' && $r->{summoned} eq '' && $r->{said} =~ /cannot find the original form/);
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

#!/usr/bin/perl
# F139: the Void loremasters teach a character the Rank III lore of their own
# classes only, train the combat abilities instead of scribing them, and strike
# what the first version of "reclaim" put in the book by mistake.
#   perl test_loremaster.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
(my $PLUGINS = $QUESTS) =~ s{Release-NMS-Quests/*$}{Release-NMS-Plugins};
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }

# Spell id => [is a combat ability, class index => level]
our %SPELL;
package Spell; sub GetClasses { my $l = $main::SPELL{$_[0]{id}}[1]{$_[1]}; defined $l ? $l : 255 }
package quest;
sub getspell { exists $main::SPELL{$_[0]} ? bless({ id => $_[0] }, 'Spell') : undef }
sub IsDiscipline { $main::SPELL{$_[0]}[0] }
package Client;
sub new { my ($c, %a) = @_; bless { bits => $a{bits}, book => { %{$a{book} || {}} }, disc => { map { $_ => 1 } @{$a{disc} || []} },
  pages => $a{pages} // 1440, room => $a{room} // 100, flags => { map { $_ => 1 } @{$a{flags} || []} }, said => [] }, $c }
sub GetClassesBitmask { $_[0]{bits} }
sub GetClass { die "GetClass is only the base class\n" }
sub Message { push @{$_[0]{said}}, $_[2] }
sub slot { my ($s, $id) = @_; for my $k (sort { $a <=> $b } keys %{$s->{book}}) { return $k if $s->{book}{$k} == $id } -1 }
sub HasSpellScribed { $_[0]->slot($_[1]) >= 0 ? 1 : 0 }
sub GetSpellBookSlotBySpellID { $_[0]->slot($_[1]) }
sub GetFreeSpellBookSlot { my $s = shift; for my $i (0 .. $s->{pages} - 1) { return $i unless exists $s->{book}{$i} } -1 }
sub ScribeSpell { my ($s, $id, $slot) = @_; die "slot $slot in use\n" if exists $s->{book}{$slot}; $s->{book}{$slot} = $id }
sub UnscribeSpell { delete $_[0]{book}{$_[1]} }
sub HasDisciplineLearned { $_[0]{disc}{$_[1]} ? 1 : 0 }
sub GetFreeDisciplineSlot { my $n = keys %{$_[0]{disc}}; $n < $_[0]{room} ? $n : -1 }
sub TrainDiscBySpellID { $_[0]{disc}{$_[1]} = 1 }
package main;

{ package plugin; no strict; no warnings; do "$PLUGINS/NMS_sod_rk3_data.pl"; die $@ if $@;
  do "$PLUGINS/NMS_sod_utils.pl"; die $@ if $@;
  *plugin::_sod_subflag = sub { $_[0]{flags}{$_[1]} }; }
ok("the real data file holds 768 spells in six tiers",
   keys(%plugin::SOD_RK3_TIERS) == 6 && 768 == eval { my $n = 0; $n += @$_ for values %plugin::SOD_RK3_TIERS; $n });

{ my %n; $n{$_}++ for map { plugin::_sod_rk3_spells($_) } 1 .. 6;
  ok("25 spells the generated lists miss are added, each taught once", keys(%n) == 793 && !grep { $_ > 1 } values %n);
  my %t; for my $tier (1 .. 6) { $t{$_} = $tier for plugin::_sod_rk3_spells($tier) }
  ok("the Bard's Seeds songs sit in the tiers of their levels", $t{18002} == 3 && $t{18011} == 4 && $t{18023} == 5 && $t{18074} == 6); }

# Class indexes: Warrior 0, Cleric 1, Wizard 11.
%plugin::SOD_RK3_TIERS = (1 => [101, 102, 103, 104, 105], 2 => [201, 202]);
%SPELL = (
  101 => [0, { 1 => 76 }],            # Cleric spell
  102 => [0, { 11 => 77 }],           # Wizard spell
  103 => [1, { 0 => 76 }],            # Warrior combat ability
  104 => [0, { 1 => 254, 5 => 77 }],  # Druid spell; 254 bars the Cleric
  105 => [0, { 1 => 77, 11 => 76 }],  # Cleric and Wizard
  201 => [0, { 1 => 78 }],
  202 => [1, { 0 => 78 }],
);
my $book = sub { join ',', map { $_[0]{book}{$_} } sort { $a <=> $b } keys %{$_[0]{book}} };
my $disc = sub { join ',', sort keys %{$_[0]{disc}} };
my $say = sub { my ($c, $text) = @_; $c->{said} = []; plugin::SodLoremaster($c, 478751, $text); join "\n", @{$c->{said}} };

my $c = Client->new(bits => 1 << 1, flags => ['oceangreen-raid']);
$say->($c, 'reclaim');
ok("a Cleric is only taught Cleric lore from the unlocked tier", $book->($c) eq '101,105' && $disc->($c) eq '');
$c = Client->new(bits => (1 << 0) | (1 << 1) | (1 << 11), flags => ['oceangreen-raid']);
$say->($c, 'reclaim');
ok("a Warrior/Cleric/Wizard gets every class's spells, and the Warrior ability is trained", $book->($c) eq '101,102,105' && $disc->($c) eq '103');
my $t = $say->($c, 'reclaim');
ok("asking again teaches nothing twice", $book->($c) eq '101,102,105' && $disc->($c) eq '103' && $t =~ /already hold every/);
$c = Client->new(bits => 1 << 1);
$say->($c, 'reclaim');
ok("a sealed tier teaches nothing", $book->($c) eq '');

$c = Client->new(bits => 1 << 1, flags => ['oceangreen-raid'], book => { 0 => 9, 1 => 101, 2 => 102, 3 => 103, 4 => 104, 5 => 105 });
$t = $say->($c, 'hail');
ok("hail counts only the character's own spells", $t =~ /tier 1: unlocked. You hold 2 of the 2 spells/ && $t =~ /tier 2: sealed. You hold 0 of the 1 spells/);
ok("hail mentions what does not belong and changes nothing", $t =~ /also holds 3 entries/ && $book->($c) eq '9,101,102,103,104,105');
$t = $say->($c, 'reclaim');
ok("reclaim strikes other classes' lore and scribed abilities, and nothing else", $book->($c) eq '9,101,105' && $t =~ /strikes 3 entries/);
$c = Client->new(bits => 1 << 0, flags => ['oceangreen-raid'], book => { 0 => 103 });
$say->($c, 'reclaim');
ok("a Warrior ability stuck in the book moves to the combat abilities", $book->($c) eq '' && $disc->($c) eq '103');

$c = Client->new(bits => 1 << 1, flags => ['oceangreen-raid'], pages => 3, book => { 0 => 9, 1 => 102, 2 => 104 });
$t = $say->($c, 'reclaim');
ok("a book the old command filled is cleared before scribing", $book->($c) eq '9,101,105' && $t !~ /full/);
$c = Client->new(bits => 3, flags => ['oceangreen-raid', 'kithicor-raid'], pages => 1, room => 1);
$t = $say->($c, 'reclaim');
ok("full books are reported, and abilities are still taught", $book->($c) eq '101' && $disc->($c) eq '103'
   && $t =~ /spell book is full; 2 Rank III/ && $t =~ /combat abilities; 1 Rank III/);
ok("other NPCs and other words are ignored", !plugin::SodLoremaster($c, 478749, 'hail') && !plugin::SodLoremaster($c, 478751, 'hello there'));
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

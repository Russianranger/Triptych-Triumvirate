#!/usr/bin/perl
# F148, F149: Kalim`Kar the Gold reads one Glowing Obsidian Rune per Rank III spell of
# levels 71 to 75, for any of the character's classes, and keeps no rune he cannot
# repay; Holdegar Bairdun turns each Trade-In Gem, stacks included, into its Rank II scroll.
#   perl test_spell_trades.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
our (%SPELL, @SAID);
package Spell; sub GetClasses { my $l = $main::SPELL{$_[0]{id}}[1]{$_[1]}; defined $l ? $l : 255 }
package quest;
sub getspell { exists $main::SPELL{$_[0]} ? bless({ id => $_[0] }, 'Spell') : undef }
sub IsDiscipline { $main::SPELL{$_[0]}[0] }
sub getspellname { "spell $_[0]" }
sub saylink { "[$_[0]]" }
sub say { push @main::SAID, $_[0] }
sub whisper { push @main::SAID, $_[0] }
package plugin;
sub check_handin { my ($h, %req) = @_; for my $id (keys %req) { return 0 unless ($h->{$id} || 0) >= $req{$id} } for my $id (keys %req) { $h->{$id} -= $req{$id}; delete $h->{$id} unless $h->{$id} } return 1 }
sub return_items {}
package Client;
sub new { my ($c, %a) = @_; bless { bits => $a{bits}, known => { map { $_ => 1 } @{$a{known} || []} }, bag => {}, vars => {}, got => [] }, $c }
sub GetClassesBitmask { $_[0]{bits} }
sub HasSpellScribed { $_[0]{known}{$_[1]} && !$main::SPELL{$_[1]}[0] ? 1 : 0 }
sub HasDisciplineLearned { $_[0]{known}{$_[1]} && $main::SPELL{$_[1]}[0] ? 1 : 0 }
sub CountItem { $_[0]{bag}{$_[1]} || 0 }
sub SummonItem { my ($s, $i) = @_; $s->{bag}{$i}++; push @{$s->{got}}, $i }
sub SetEntityVariable { $_[0]{vars}{$_[1]} = $_[2] }
sub GetEntityVariable { my $v = $_[0]{vars}{$_[1]}; defined $v ? $v : '' }
package main;
sub load { my ($rel, $pkg, $fix) = @_;
  my $src = do { local $/; open my $f, '<', "$QUESTS/$rel" or die "$rel: $!"; <$f> };
  $fix->($src) if $fix; no warnings;
  eval "package $pkg; no strict; our (\$text,\$client,\%itemcount,\$name);\n$src\n1;" or die "$rel: $@"; $src }
sub hand { my ($pkg, $client, %items) = @_; @SAID = (); $client->{got} = []; no strict 'refs';
  %{"${pkg}::itemcount"} = %items; ${"${pkg}::client"} = $client; ${"${pkg}::name"} = 'Tester'; &{"${pkg}::EVENT_ITEM"}();
  my %left = %{"${pkg}::itemcount"}; return (join(',', @{$client->{got}}), join(',', map { "${_}x$left{$_}" } sort keys %left)) }
sub talk { my ($pkg, $client, $text) = @_; @SAID = (); no strict 'refs'; ${"${pkg}::client"} = $client; ${"${pkg}::text"} = $text; ${"${pkg}::name"} = 'Tester'; &{"${pkg}::EVENT_SAY"}(); join "\n", @SAID }

# The real list first: every entry is a pair, no item or spell twice.
my $src = load('ashengate/406000.pl', 'Kalim');
my @pairs = $src =~ /\[(\d{5}), (\d{4,5})\]/g; my (%i, %s);
while (my ($i, $s) = splice @pairs, 0, 2) { $i{$i}++; $s{$s}++ }
ok("Kalim`Kar's list has 151 scrolls and 151 spells, none twice", keys(%i) == 151 && keys(%s) == 151);

# Then his rules, on four small entries: Cleric 1, Warrior 0, Druid 5.
load('ashengate/406000.pl', 'Kalim2', sub { $_[0] =~ s/my \@LORE = \(.*?\n\);/my \@LORE = ([501, 1], [502, 2], [503, 3], [504, 4]);/s });
%SPELL = (1 => [0, { 1 => 73 }], 2 => [0, { 1 => 71, 5 => 75 }], 3 => [1, { 0 => 72 }], 4 => [0, { 5 => 254 }]);
my $c = Client->new(bits => 1 << 1);
my ($got, $left) = hand('Kalim2', $c, 52676 => 1);
ok("one rune gives a Cleric the lowest-level Cleric spell", $got eq '502' && $left eq '');
($got, $left) = hand('Kalim2', $c, 52676 => 1);
ok("the next rune gives the next spell while the first scroll is still unread", $got eq '501' && $left eq '');
($got, $left) = hand('Kalim2', $c, 52676 => 1);
ok("with nothing left to teach he keeps no rune", $got eq '' && $left eq '52676x1' && "@SAID" =~ /no spell left/);
$c = Client->new(bits => 1 << 1);
($got, $left) = hand('Kalim2', $c, 52676 => 3, 1001 => 1);
ok("three runes at once give the two spells he has and one rune back", $got eq '502,501' && $left eq '1001x1,52676x1');
$c = Client->new(bits => (1 << 0) | (1 << 1));
ok("a Warrior/Cleric is offered both classes", talk('Kalim2', $c, 'Hail') =~ /\[Warrior\] \(1\), \[Cleric\] \(2\)/);
talk('Kalim2', $c, 'cleric');
($got) = hand('Kalim2', $c, 52676 => 1);
ok("the class the player names is taught first", $got eq '502');
($got) = hand('Kalim2', $c, 52676 => 2);
ok("then the other class once the first has nothing left", $got eq '501,503');
$c = Client->new(bits => 1 << 0, known => [3]);
($got, $left) = hand('Kalim2', $c, 52676 => 1);
ok("a combat ability already learned is not sold again", $got eq '' && $left eq '52676x1');
$c = Client->new(bits => 1 << 5);
talk('Kalim2', $c, 'Cleric');
($got) = hand('Kalim2', $c, 52676 => 1);
ok("a class the character does not have cannot be chosen, and level 254 bars a spell", $got eq '502' && !keys %{$c->{vars}});

$src = load('brellsrest/480104.pl', 'Holdegar');
my @gems = $src =~ /\b(113\d{3})\b/g; my %g = map { $_ => 1 } @gems;
ok("Holdegar knows 57 gems", keys(%g) == 57);
$c = Client->new(bits => 1);
($got, $left) = hand('Holdegar', $c, 113468 => 3, 113734 => 1, 5 => 1);
ok("each gem, stacked or not, becomes its scroll, and other items come back", $got eq '119468,119468,119468,119734' && $left eq '5x1');
($got) = hand('Holdegar', $c, 113469 => 1);
ok("an item that is not one of the gems gives nothing", $got eq '' && !@SAID);
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

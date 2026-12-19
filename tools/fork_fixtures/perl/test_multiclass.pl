#!/usr/bin/perl
# F125: class checks accept any of a multiclass character's classes.
# Crescent Reach's Tenish and Kimem Saydel craft the piece for the primary class
# when the armor type comes in it, otherwise for another of the character's
# classes, and keep the components when none fits; the guild-summons trainers
# and the Elder Priest of Discord take any of the character's classes.
#   perl test_multiclass.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (@SAID, @GIVEN, @CONSUMED);
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
package Client;
sub new { my ($c, $primary, @others) = @_; bless { primary => $primary, has => { map { $_ => 1 } $primary, @others } }, $c }
sub GetClass { $_[0]{primary} }
sub HasClassID { $_[0]{has}{$_[1]} ? 1 : 0 }
sub GetGM { 0 }
package quest;
sub say { push @main::SAID, $_[0] }
sub summonitem { push @main::GIVEN, $_[0] }
sub faction {} sub ding {} sub emote {}
package plugin;
sub check_handin { my ($h, %req) = @_; for my $id (keys %req) { return 0 unless defined $id && $id ne '' && ($h->{$id} || 0) >= $req{$id} } for my $id (keys %req) { $h->{$id} -= $req{$id}; delete $h->{$id} if $h->{$id} <= 0; push @main::CONSUMED, ($id) x $req{$id} } return 1 }
sub return_items {}
sub is_stage_complete { 1 }
package main;
my $n = 0;
sub load { my $rel = shift; my $pkg = "NPC" . (++$n);
  my $src = do { local $/; open my $f, '<', "$QUESTS/$rel" or die "$rel: $!"; <$f> };
  eval "package $pkg; no strict; our (\$text,\$client,\%itemcount,\$name);\n$src\n1;" or die "$rel: $@";
  return $pkg }
sub trade { my ($pkg, $client, %items) = @_; @SAID = (); @GIVEN = (); @CONSUMED = ();
  no strict 'refs';
  %{"${pkg}::itemcount"} = %items; ${"${pkg}::client"} = $client; ${"${pkg}::name"} = 'Tester';
  &{"${pkg}::EVENT_ITEM"}();
  my %left = %{"${pkg}::itemcount"};
  return { given => join(',', @GIVEN), took => join(',', sort @CONSUMED), back => join(',', map { "${_}x$left{$_}" } sort keys %left) } }

my $tenish = load("crescent/Tenish.pl");
my $r = trade($tenish, Client->new(12, 1), 32815 => 4, 32825 => 1);
ok("Tenish: a Wizard with Warrior as a second class gets the Warrior plate breastplate", $r->{given} eq '53776' && $r->{back} eq '');
$r = trade($tenish, Client->new(1), 32815 => 4, 32825 => 1);
ok("Tenish: a Warrior still gets the Warrior breastplate", $r->{given} eq '53776');
$r = trade($tenish, Client->new(3, 1), 32815 => 4, 32825 => 1);
ok("Tenish: the primary class wins when both classes wear plate", $r->{given} eq '53790');
$r = trade($tenish, Client->new(12, 13), 32815 => 4, 32825 => 1);
ok("Tenish: a caster with no plate class keeps the plate components", $r->{given} eq '' && $r->{took} eq '' && $r->{back} eq '32815x4,32825x1');
$r = trade($tenish, Client->new(12, 1), 32847 => 1, 53776 => 1);
ok("Tenish: the Wizard/Warrior can empower the Warrior breastplate", $r->{given} eq '53246' && $r->{back} eq '');
$r = trade($tenish, Client->new(12), 32847 => 1, 53776 => 1);
ok("Tenish: a pure Wizard cannot empower a Warrior piece and keeps both", $r->{given} eq '' && $r->{took} eq '');

my $kimem = load("crescent/Kimem_Saydel.pl");
$r = trade($kimem, Client->new(7, 12), 64105 => 4, 64115 => 1);
ok("Kimem: a Monk/Wizard handing plate components keeps them", $r->{given} eq '' && $r->{took} eq '');
$r = trade($kimem, Client->new(12, 1), 64105 => 4, 64115 => 1);
ok("Kimem: a Wizard/Warrior gets the Warrior plate breastplate", $r->{given} eq '53006');

my $menaulus = load("crescent/Commander_Menaulus.pl");
$r = trade($menaulus, Client->new(12, 1), 58647 => 1);
ok("Commander Menaulus takes the summons from a character with Warrior as a second class", $r->{given} eq '58751' && $r->{took} eq '58647');
$r = trade($menaulus, Client->new(12), 58647 => 1);
ok("Commander Menaulus hands a pure Wizard's summons back", $r->{given} eq '' && $r->{took} eq '');

my $priest = load("draniksscar/Elder_Priest_of_Discord.pl");
$r = trade($priest, Client->new(1, 12, 6), 77767 => 3, 77768 => 1);
ok("Elder Priest: a Warrior/Wizard/Druid gets both the Wizard and the Druid spells",
   $r->{given} eq '77654,77655,77656,77657,77658');
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

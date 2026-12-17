#!/usr/bin/perl
# F70/F124 (second pass): the Nights of the Dead quests, followed from
# acceptance to reward with mocked quest APIs.
#  - Terror of Illis Taberish (620015): shards are only taken once the delivery
#    step is open; stacks are counted by charges, as the native hand-in does.
#  - Out With the Old (620017): the puppet, wave mobs and commander signal the
#    controller with quest::signalwith (quest::signal's second argument is a
#    delay, so the old calls delivered signal 0); the controller's signals arrive
#    with no player, so it credits the players the puppet recorded; it goes back
#    to idle after the commander, and a timeout clears a standing commander.
#  - Under Your Skin (620016): Longshadow credits step 2, and the Elder is not
#    spawned a second time.
# Steps in these tasks run in order (one open at a time), and the server ignores
# an update to a step that is not open.
#   perl test_halloween.pl <Release-NMS-Quests>
use strict; use warnings; no warnings 'once';
my $QUESTS = shift or die "usage: $0 <Release-NMS-Quests>\n";
our (@SAID, %TASKS, @ENTITIES, @SIGNALS, %TIMERS, %GLOBALS, $CUR, $NEXT_ID);
$NEXT_ID = 1;
my $fails = 0;
sub ok { my ($name, $cond) = @_; print(($cond ? "ok   " : "FAIL ") . "$name\n"); $fails++ unless $cond }
my %GOALS = (620015 => [4, 1], 620016 => [1, 1, 1], 620017 => [1, 1, 1, 1]);

sub tstate { my ($c, $t) = @_; $TASKS{$c->{id}}{$t} }
sub t_open { my ($c, $t) = @_; my $s = tstate($c, $t) or return -1; return -1 if $s->{complete};
  for my $a (0 .. $#{$GOALS{$t}}) { return $a if ($s->{done}[$a] || 0) < $GOALS{$t}[$a] } return -1 }
sub t_update { my ($c, $t, $a, $n) = @_; return if t_open($c, $t) != $a; my $s = tstate($c, $t);
  $s->{done}[$a] = ($s->{done}[$a] || 0) + ($n || 1); $s->{done}[$a] = $GOALS{$t}[$a] if $s->{done}[$a] > $GOALS{$t}[$a];
  $s->{complete} = 1 if t_open($c, $t) == -1 }

package Group; sub new { my ($c, @m) = @_; bless { m => [@m] }, $c } sub GetMember { $_[0]{m}[$_[1]] }
package Client;
sub new { my ($c, $id) = @_; bless { id => $id }, $c } sub CharacterID { $_[0]{id} } sub IsClient { 1 } sub CastToClient { $_[0] }
sub GetGroup { $_[0]{group} } sub IsTaskActive { main::tstate($_[0], $_[1]) && !main::tstate($_[0], $_[1])->{complete} ? 1 : 0 }
sub IsTaskActivityActive { main::t_open($_[0], $_[1]) == $_[2] ? 1 : 0 } sub UpdateTaskActivity { main::t_update(@_) }
package NPCo;
sub new { my ($c, $type) = @_; my $n = bless { type => $type, vars => {}, id => $main::NEXT_ID++ }, $c; push @main::ENTITIES, $n; $n }
sub GetNPCTypeID { $_[0]{type} } sub IsClient { 0 } sub Depop { my $s = shift; @main::ENTITIES = grep { $_ != $s } @main::ENTITIES }
sub GetEntityVariable { $_[0]{vars}{$_[1]} // "" } sub SetEntityVariable { $_[0]{vars}{$_[1]} = "$_[2]" }
package EntityList; sub new { bless {}, shift }
sub GetNPCByNPCTypeID { my $t = $_[1]; for (@main::ENTITIES) { return $_ if $_->{type} == $t } return undef }
sub GetClientByCharID { my $id = $_[1]; for (@main::CLIENTS) { return $_ if $_->{id} == $id && $_->{in_zone} } return undef }
package quest;
sub say { push @main::SAID, $_[0] } sub ze { push @main::SAID, "[ze] $_[1]" } sub is_content_flag_enabled { 1 }
sub istaskactive { $main::CUR->IsTaskActive($_[0]) } sub istaskactivityactive { $main::CUR->IsTaskActivityActive(@_) }
sub updatetaskactivity { return unless ref $main::CUR; main::t_update($main::CUR, @_) }
sub assigntask { $main::TASKS{$main::CUR->{id}}{$_[0]} = { done => [] } }
sub settimer { $main::TIMERS{$_[0]} = $_[1] } sub stoptimer { delete $main::TIMERS{$_[0]} }
sub spawn2 { NPCo->new($_[0]) } sub setglobal { $main::GLOBALS{$_[0]} = $_[1] }
sub signalwith { push @main::SIGNALS, [$_[0], $_[1]] }
sub signal { push @main::SIGNALS, [$_[0], 0] }   # the second argument is a delay
package plugin;
# the native hand-in: stack charges count; exactly the required amount is taken
sub check_handin { my ($h, %req) = @_; my $insts = $main::INSTS;
  for my $id (keys %req) { my $have = 0; $have += $_->[1] for grep { $_->[0] == $id } @$insts; return 0 if $have < $req{$id} }
  for my $id (keys %req) { my $need = $req{$id}; for my $i (grep { $_->[0] == $id } @$insts) { my $take = $i->[1] < $need ? $i->[1] : $need; $i->[1] -= $take; $need -= $take } }
  @$insts = grep { $_->[1] > 0 } @$insts; return 1 }
sub return_items {}
package main;
our (@CLIENTS, $INSTS);
my %PKG;
sub load { my ($pkg, $file) = @_; my $src = do { local $/; open my $f, '<', "$QUESTS/$file" or die "$file: $!"; <$f> };
  eval "package $pkg; no strict; our (\$npc,\$client,\$entity_list,\$text,\$signal,\$timer,\%itemcount,\%qglobals);\n$src\n1;" or die "$file: $@";
  $PKG{$file} = $pkg }
sub with { my ($pkg, $npc, $client) = @_; no strict 'refs'; ${"${pkg}::npc"} = $npc; ${"${pkg}::client"} = $client // "";
  ${"${pkg}::entity_list"} = EntityList->new; $CUR = $client }
sub hail { my ($pkg, $npc, $c, $text) = @_; @SAID = (); with($pkg, $npc, $c); no strict 'refs'; ${"${pkg}::text"} = $text; &{"${pkg}::EVENT_SAY"}(); join(' | ', @SAID) }
sub give { my ($pkg, $npc, $c, @items) = @_; @SAID = (); with($pkg, $npc, $c); $INSTS = [map { [@$_] } @items];
  no strict 'refs'; %{"${pkg}::itemcount"} = (); ${"${pkg}::itemcount"}{$_->[0]}++ for @items; &{"${pkg}::EVENT_ITEM"}();
  my $back = 0; $back += $_->[1] for @$INSTS; return { back => $back, said => join(' | ', @SAID) } }
sub deliver_signals { while (my $s = shift @SIGNALS) { my $n = EntityList->new->GetNPCByNPCTypeID($s->[0]) or next;
  with('Controller', $n, undef); no strict 'refs'; $Controller::signal = $s->[1]; &{"Controller::EVENT_SIGNAL"}() } }
sub die_mob { my ($pkg, $type) = @_; my $n = EntityList->new->GetNPCByNPCTypeID($type) or die "no $type up";
  with($pkg, $n, undef); no strict 'refs'; &{"${pkg}::EVENT_DEATH"}(); $n->Depop(); deliver_signals() }
sub count_type { my $t = shift; scalar grep { $_->{type} == $t } @ENTITIES }

# ---- Terror of Illis Taberish (620015)
load('Illis', 'poknowledge/Illis_Taberish.pl');
my $illis = NPCo->new(1500200090);
my $ann = Client->new(1); $ann->{in_zone} = 1; push @CLIENTS, $ann;
hail('Illis', $illis, $ann, 'bring');
my $r = give('Illis', $illis, $ann, [3001011, 4]);
ok("620015: four shards before the kills are handed back, step 1 not open", $r->{back} == 4 && !tstate($ann, 620015)->{done}[1] && $r->{said} =~ /Slay four/);
t_update($ann, 620015, 0, 4);   # four valid kills (the fork SQL makes step 0 a Kill step)
ok("620015: after four kills the delivery step is open", t_open($ann, 620015) == 1);
$r = give('Illis', $illis, $ann, [3001011, 3]);
ok("620015: a stack of three is handed back", $r->{back} == 3 && !tstate($ann, 620015)->{complete});
$r = give('Illis', $illis, $ann, [3001011, 6]);
ok("620015: a stack of six: four taken, two handed back, task done", $r->{back} == 2 && tstate($ann, 620015)->{complete});
my $bea = Client->new(2); push @CLIENTS, $bea; hail('Illis', $illis, $bea, 'bring'); t_update($bea, 620015, 0, 4);
$r = give('Illis', $illis, $bea, [3001011, 4]);
ok("620015: a stack of four finishes it", $r->{back} == 0 && tstate($bea, 620015)->{complete});

# ---- Out With the Old (620017)
load('Puppet', 'kithicor/A_Silly_Puppet.pl'); load('Controller', 'kithicor/#Void_Defense_Controller.pl');
load('Legionnaire', 'kithicor/a_void_legionnaire.pl'); load('Bloodmage', 'kithicor/a_void_bloodmage.pl');
load('Ravager', 'kithicor/a_void_ravager.pl'); load('Commander', 'kithicor/The_Legion_Commander_of_the_Void.pl');
load('Cathil', 'kithicor/Cathil.pl');
my $puppet = NPCo->new(1500200085); my $cathil = NPCo->new(1500200086);
my $ctl = NPCo->new(1500200084); with('Controller', $ctl, undef); Controller::EVENT_SPAWN();
my $kip = Client->new(10); $kip->{in_zone} = 1; my $lux = Client->new(11); $lux->{in_zone} = 1; my $mo = Client->new(12); $mo->{in_zone} = 1;
push @CLIENTS, $kip, $lux, $mo;
$TASKS{11}{620017} = { done => [] };   # Lux handed a ticket on an earlier night and still has the task
$kip->{group} = Group->new($kip, $lux, $mo);
$r = give('Puppet', $puppet, $kip, [85062, 1]);
deliver_signals();
ok("620017: one ticket starts a defense (the controller gets signal 1, wave 1 spawns)", $r->{back} == 0 && count_type(1500200081) == 4 && $ctl->GetEntityVariable("state") eq "1");
ok("620017: the puppet records the ticket giver and the grouped player on the task", $ctl->GetEntityVariable("participants") eq "10,11");
$r = give('Puppet', $puppet, $mo, [85062, 1]);
ok("620017: a second ticket while the Legion is afoot is handed back", $r->{back} == 1 && $r->{said} =~ /already afoot/);
die_mob('Legionnaire', 1500200081) for 1 .. 4;
ok("620017: wave 1 credits both recorded players and wave 2 spawns",
   tstate($kip, 620017)->{done}[0] && tstate($lux, 620017)->{done}[0] && count_type(1500200082) == 2 && count_type(1500200083) == 1);
ok("620017: a group member without the task gets nothing", !tstate($mo, 620017));
$lux->{in_zone} = 0;   # Lux zones out during wave 2
die_mob('Legionnaire', 1500200081) for 1 .. 2; die_mob('Bloodmage', 1500200082) for 1 .. 2; die_mob('Ravager', 1500200083);
ok("620017: wave 2 credits the player still in the zone", tstate($kip, 620017)->{done}[1] && !tstate($lux, 620017)->{done}[1] && count_type(1500200080) == 1);
die_mob('Commander', 1500200080);
ok("620017: the commander's death credits step 2 and the controller goes back to idle",
   tstate($kip, 620017)->{done}[2] && $ctl->GetEntityVariable("state") eq "0" && count_type(1500200083) == 0 && !exists $TIMERS{notd_wave});
hail('Cathil', $cathil, $kip, 'hail');
ok("620017: hailing Cathil does not finish the task", !tstate($kip, 620017)->{complete});
$r = give('Cathil', $cathil, $kip, [3001014, 1]);
ok("620017: one Void Artifact to Cathil finishes it", $r->{back} == 0 && tstate($kip, 620017)->{complete});
$r = give('Puppet', $puppet, $mo, [85062, 1]); deliver_signals();
ok("620017: a second player starts another defense without a zone restart", $r->{back} == 0 && $ctl->GetEntityVariable("state") eq "1" && $ctl->GetEntityVariable("participants") eq "12");
die_mob('Legionnaire', 1500200081) for 1 .. 4; die_mob('Legionnaire', 1500200081) for 1 .. 2; die_mob('Bloodmage', 1500200082) for 1 .. 2; die_mob('Ravager', 1500200083);
with('Controller', $ctl, undef); $Controller::timer = "notd_wave"; Controller::EVENT_TIMER();
ok("620017: a timeout clears the standing commander and his ravagers and resets the controller",
   count_type(1500200080) == 0 && count_type(1500200083) == 0 && $ctl->GetEntityVariable("state") eq "0");
$r = give('Puppet', $puppet, $mo, [85062, 1]); deliver_signals();
ok("620017: after a timeout the same player can start again with the task still open", $r->{back} == 0 && $ctl->GetEntityVariable("state") eq "1");

# ---- Under Your Skin (620016)
load('Longshadow', 'gfaydark/Elder_Ritualist_Longshadow.pl'); load('Walker76', 'gfaydark/1500200076.pl');
@ENTITIES = (); my $elder = NPCo->new(1500200079);   # the database's own Elder
my $zed = Client->new(20); push @CLIENTS, $zed; $TASKS{20}{620016} = { done => [1] };
my $true = NPCo->new(1500200076);
with('Walker76', $true, $zed); $Walker76::qglobals{notd_uys_true} = 1; Walker76::EVENT_DEATH();
ok("620016: the true Skinwalker's death credits step 1 and does not spawn a second Elder", t_open($zed, 620016) == 2 && count_type(1500200079) == 1);
hail('Longshadow', $elder, $zed, 'hail');
ok("620016: hailing Longshadow then finishes the task", tstate($zed, 620016)->{complete});
print $fails ? "$fails FAILED\n" : "all passed\n";
exit($fails ? 1 : 0);

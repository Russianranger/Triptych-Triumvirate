# The server looks this NPC up with ` turned into - (fork fix F122): this heritage script was #Draton`ra,_Master_of_the_Void.pl,
# which never loaded, while ProjectEQ's eight-line stub under this name did.
# Draton`ra - Crescent Reach (Dragon's Grove)
# The Serpent's Spine :: Breath of Draton`ra, ranks 1-15.
# Ranks 1-13 are earned by quest: the shared "Strengthening the Blood" tasks
# 600500-600512, offered here at level 5*N while the character holds rank N-1.
# The rank is granted on [receive] after the kill task completes.
#   600262 Breath of Draton`ra XIV - Skull of Velosk (64103), Vergalid Mines
#   600263 Breath of Draton`ra XV  - Head of Kellet (64104), Valdeholm
# AA: 591 (first rank id 20013). Heritage: 1 (Draton`ra/Black).

# Shared proving targets per rank: [creature display, count].
my @rank_proving = (
    ['moss vipers', 8],
    ['giant bog rats', 8],
    ['slashclaws', 10],
    ['Nokk dead', 10],
    ['Mucktail gnolls', 10],
    ['Stone Hive bixies', 12],
    ['rotwood treants', 12],
    ['ghostpack wolves', 12],
    ['moorwalkers', 12],
    ['sporali', 14],
    ['gnarl thorns', 14],
    ['hedge devils', 16],
    ['blightfire wanderers', 16],
);

# Trophies for the last two ranks: item => [task, rank, level, name, message]
my %TROPHY = (
  64103 => [600262, 14, 70, "Skull of Velosk", "You have improved Breath of Draton`ra 14 at a cost of 0 ability points. You receive the ability Breath of Draton`ra (level 14)."],
  64104 => [600263, 15, 75, "Head of Kellet", "You have improved Breath of Draton`ra 15 at a cost of 0 ability points. You receive the ability Breath of Draton`ra (level 15). The void keeps what it loves, my child. Go."],
);
my %TROPHY_TASK  = map { $TROPHY{$_}[1] => $TROPHY{$_}[0] } keys %TROPHY;
my %TROPHY_LEVEL = map { $TROPHY{$_}[1] => $TROPHY{$_}[2] } keys %TROPHY;

sub EVENT_SAY {
  my $aa = $client->GetAA(20013);
  my $next = $aa + 1;
  if ($text=~/hail/i) {
    if ($client->GetDrakkinHeritage() != 1) {
      quest::say("The void keeps its own counsel, little one. You are not of my blood. Begone.");
    }
    elsif ($aa >= 13) {
      if (quest::istaskactive(600262) || quest::istaskactive(600263)
        || quest::istaskcompleted(600263)) {
        quest::say("The black in your blood burns brighter each day, my child. Bring what I have asked, or fly.");
      }
      elsif ($client->GetLevel() >= 75 && $aa >= 14) {
        quest::say("One last trial remains to [complete] your calling. Kellet, Royal Guard Captain, hides behind the walls of Valdeholm. Bring me his head.");
      }
      elsif ($client->GetLevel() >= 70) {
        quest::say("You have fed the black well, my child. Is it your wish to [strengthen] your calling as one of the blood of Draton`ra?");
      }
      else {
        quest::say("The void watches through your eyes, my child.");
      }
    }
    elsif (quest::istaskactive(600499 + $next)) {
      quest::say("The shadows grow impatient, my child. Finish the proving.");
    }
    elsif (quest::istaskcompleted(600499 + $next) && $aa == $next - 1) {
      quest::say("The proving is done and the blood remembers. [Receive] the breath of Draton`ra, my child." );
    }
    elsif ($client->GetLevel() < 5 * $next) {
      quest::say("Your shadow is not yet long enough, little one. Return when the void has ripened in you.");
    }
    else {
      quest::say("You are wise to address me formally, my child of shadow. Do you wish to [prove] the blood of the void?");
    }
  }
  if ($text=~/prove/i) {
    my $aa = $client->GetAA(20013);
    my $next = $aa + 1;
    if ($next <= 13 && $client->GetLevel() >= 5 * $next && !quest::istaskactive(600499 + $next) && !quest::istaskcompleted(600499 + $next)) {
      quest::say("Slay " . $rank_proving[$next - 1][1] . " " . $rank_proving[$next - 1][0] . " for your ancestor, and your breath of draton`ra will deepen. Return to me when the proving is done.");
      quest::assigntask(600499 + $next);
    }
  }
  if ($text=~/receive/i && $client->GetDrakkinHeritage() == 1) {
    my $aa = $client->GetAA(20013);
    my $next = $aa + 1;
    # Ranks 1-13 come from the proving tasks. Ranks 14 and 15 come from the
    # trophy tasks; when a trophy's delivery completed the task but the rank did
    # not take, it is granted here (F122, second pass).
    my $task = $next <= 13 ? 600499 + $next : $TROPHY_TASK{$next};
    if ($task && quest::istaskcompleted($task) && $client->GetLevel() >= ($TROPHY_LEVEL{$next} || 5 * $next)) {
      if (grant_rank($next)) {
        quest::ding();
        quest::say("You have improved Breath of Draton`ra to rank $next at a cost of 0 ability points. The shadows deepen around you, my child. You have improved Breath of Draton`ra to rank $next. The void keeps what it loves.");
      } else {
        quest::say("The breath will not settle in you yet, my child. Ask me to [receive] it again later.");
      }
    }
  }
  if ($text=~/strengthen/i && $client->GetDrakkinHeritage() == 1) {
    my $aa = $client->GetAA(20013);
    if ($aa == 13 && $client->GetLevel() >= 70) {
      quest::say("In the Vergalid Mines, one called Velosk stitches dead bone into mockeries of life. Such craft trespasses on the void's own domain. Destroy him. Bring me his skull, and your breath will drink the light.");
      quest::assigntask(600262); # Breath of Draton`ra XIV
    }
  }
  if (($text=~/complete/i or $text=~/head/i) && $client->GetDrakkinHeritage() == 1) {
    my $aa = $client->GetAA(20013);
    if ($aa == 14 && $client->GetLevel() >= 75) {
      quest::say("Kellet, Royal Guard Captain of Valdeholm, has earned my displeasure. Bring me his head and no black in the world will stand against yours.");
      quest::assigntask(600263); # Breath of Draton`ra XV
    }
  }
}

# Grants exactly the next rank and reports whether the character now holds it.
sub grant_rank {
  my $rank = shift;
  return 0 unless $client->GetAA(20013) == $rank - 1;
  $client->GrantAlternateAdvancementAbility(591, $rank, 1);
  return $client->GetAA(20013) >= $rank ? 1 : 0;
}

sub EVENT_ITEM {
  # F122, second pass: a trophy is taken only from a character of this blood, at
  # its level, holding exactly the rank before it, whose task's delivery step
  # credited it in this trade (the server credits it, and completes the task,
  # before EVENT_ITEM). The rank is confirmed after the grant; if it did not
  # take, the completed task lets [receive] grant it later. Anything else goes
  # back.
  my %delivered;
  foreach my $inst ($item1_inst, $item2_inst, $item3_inst, $item4_inst) {
    next unless $inst && $TROPHY{$inst->GetID()};
    $delivered{$inst->GetID()} += $inst->GetTaskDeliveredCount();
  }
  foreach my $trophy (sort keys %TROPHY) {
    next unless $itemcount{$trophy};
    my ($task, $rank, $level, $what, $message) = @{$TROPHY{$trophy}};
    my $aa = $client->GetAA(20013);
    if ($client->GetDrakkinHeritage() != 1) {
      quest::say("You are not of my blood, little one. Keep your $what.");
    }
    elsif ($aa >= $rank) {
      quest::say("That breath is already yours, my child. Keep your $what.");
    }
    elsif ($aa != $rank - 1 || $client->GetLevel() < $level) {
      quest::say("You are not yet ready for the $what, my child.");
    }
    elsif (!$delivered{$trophy}) {
      quest::say("Ask me for this trial first, my child, then bring me the $what.");
    }
    elsif (plugin::check_handin(\%itemcount, $trophy => 1)) {
      if (grant_rank($rank)) {
        quest::ding();
        quest::say($message);
      } else {
        quest::say("The breath will not settle in you yet, my child. Ask me to [receive] it when it will.");
      }
    }
  }
  plugin::return_items(\%itemcount);
}

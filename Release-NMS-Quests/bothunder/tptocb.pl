
# $instanceid is set by the server for every event (the old quest::GetInstanceID() call had no arguments and died at load)

sub EVENT_SPAWN {
	quest::set_proximity($x - 40, $x + 40, $y - 40, $y + 40, $z - 40, $z + 40);
}

sub EVENT_ENTER {
	quest::MovePCInstance(209, $instanceid, 265, 525, -1420, 128);
}

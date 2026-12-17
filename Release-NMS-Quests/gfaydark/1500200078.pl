# a_revealed_skinwalker (variant 3) - "Under Your Skin" encounter.
# Named by NPC id: the three look-alikes share one name, so the old
# a_revealed_skinwalker3.pl never loaded. Halloween ids are 1500200xxx
# (the old 600200xx ids were one higher and no longer exist).
sub EVENT_DEATH {
	my $true = $qglobals{notd_uys_true} || 0;
	if ($true == 3) {
		quest::updatetaskactivity(620016, 1, 1);
		quest::ze(15, "The true Skinwalker collapses, screaming, as its stolen skin sloughs away!");
		# The database already places the Elder here: spawn one only if none is up.
		quest::spawn2(1500200079, 0, 0, 4455, 1890, 5, 0) unless $entity_list->GetNPCByNPCTypeID(1500200079);
	} else {
		quest::ze(15, "The skinwalker was a fake - it bursts into mist!");
		my $fakes = $qglobals{notd_uys_fakes} || 0;
		if ($fakes < 4) {
			quest::setglobal('notd_uys_fakes', $fakes + 1, 7, 'H2');
			quest::spawn2(1500200076, 0, 0, 4415, 1865, 5, 0);
			quest::spawn2(1500200077, 0, 0, 4445, 1835, 5, 0);
		}
	}
}

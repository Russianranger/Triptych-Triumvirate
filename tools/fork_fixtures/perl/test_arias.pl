use strict;
use warnings;
no warnings 'once';
our $xp;
package quest;
sub say {}
sub exp { $main::xp += $_[0] }
package plugin;
sub check_handin {
    my ($items, $id, $n) = @_;
    return 0 unless ($items->{$id} || 0) >= $n;
    $items->{$id} -= $n;
    return 1;
}
sub return_items {}
package Key;
sub GetID { $_[0]->[0] }
sub GetTaskDeliveredCount { $_[0]->[1] }

package main;
my $root = shift;
my $source = do { local $/; open my $file, '<', "$root/tutoriala/#Arias.pl" or die $!; <$file> };
eval "package NPC; no strict; $source\n1;" or die $@;
for my $id (52303, 1052303, 2052303) {
    for my $credit (0, 1) {
        $xp = 0;
        %NPC::itemcount = ($id => 2, 12 => 1);
        $NPC::item1_inst = bless [12, 0], 'Key';
        $NPC::item2_inst = bless [$id, $credit], 'Key';
        $NPC::item3_inst = bless [$id, 0], 'Key';
        NPC::EVENT_ITEM();
        die "bad hand-in $id" unless $xp == 1000 * $credit &&
            $NPC::itemcount{$id} == 2 - $credit && $NPC::itemcount{12} == 1;
        print "ok   Jail Break key $id, delivery count $credit\n";
    }
}

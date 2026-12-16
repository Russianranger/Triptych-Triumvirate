// F38, F79, F70: NPC::CheckHandin from zone/npc.cpp with stand-in types.
// A failed check must leave the whole hand-in for return (F38), wrong coin and
// extra items are handed back (F79), and stacks count by charges (F70).
#include "handin_stubs.h"
#include "checkhandin_body.inc"

static int fails = 0;
static void check(const char *name, bool cond) { printf("%s %s\n", cond ? "ok  " : "FAIL", name); fails += !cond; }
static uint32 left(NPC &npc, const char *id) { uint32 n = 0; for (auto &e : npc.m_hand_in.items) if (e.item_id == id) n += e.count; return n; }

int main() {
  g_items[13755] = {13755, "High Quality Wolf Skin", true};
  g_items[1001] = {1001, "Cloth Cap", false};
  g_items[3001011] = {3001011, "Skinwalker's Soul Shard", true};

  // F38: 21 gold and one skin from a stack of three
  for (uint32 gold : {0u, 20u, 21u, 22u}) {
    NPC npc; Client c; EQ::ItemInstance skins{&g_items[13755], 3}; std::vector<EQ::ItemInstance *> items = {&skins};
    npc.CheckHandin(&c, {{"gold", gold}, {"13755", 3}}, {}, items);
    bool ok = npc.CheckHandin(&c, {}, {{"gold", 21}, {"13755", 1}}, items);
    char name[96];
    snprintf(name, sizeof name, "F38: %u gold -> %s, skins kept for return %u", gold, ok ? "accepted" : "refused", left(npc, "13755"));
    check(name, gold == 21 ? (ok && left(npc, "13755") == 2) : (!ok && left(npc, "13755") == 3));
  }
  {
    NPC npc; Client c; EQ::ItemInstance skins{&g_items[13755], 3}; std::vector<EQ::ItemInstance *> items = {&skins};
    npc.CheckHandin(&c, {{"gold", 20}, {"13755", 3}}, {}, items);
    bool first = npc.CheckHandin(&c, {}, {{"gold", 21}, {"13755", 1}}, items);
    bool second = npc.CheckHandin(&c, {}, {{"gold", 20}, {"13755", 3}}, items);
    check("F38: a failed check leaves all three skins for the next check", !first && second);
  }
  {
    NPC npc; npc.m_multiquest = true; Client c; EQ::ItemInstance skins{&g_items[13755], 3}; std::vector<EQ::ItemInstance *> items = {&skins};
    npc.CheckHandin(&c, {{"gold", 21}, {"13755", 3}}, {}, items);
    bool ok = npc.CheckHandin(&c, {}, {{"gold", 21}, {"13755", 1}}, items);
    bool flagged = false; for (auto &e : npc.m_hand_in.items) flagged |= e.is_multiquest_item;
    check("F38: a multi-quest NPC still banks what it accepts", ok && flagged);
  }

  // F79: wrong coin, extra items, extra coin
  {
    NPC npc; Client c; EQ::ItemInstance skins{&g_items[13755], 3}; std::vector<EQ::ItemInstance *> items = {&skins};
    npc.CheckHandin(&c, {{"platinum", 21}, {"13755", 1}}, {}, items);
    bool ok = npc.CheckHandin(&c, {}, {{"gold", 21}, {"13755", 1}}, items);
    check("F79: 21 platinum instead of 21 gold is refused; coin and skins kept", !ok && npc.m_hand_in.money.platinum == 21 && left(npc, "13755") == 3);
  }
  {
    NPC npc; Client c; EQ::ItemInstance skins{&g_items[13755], 3}, cap{&g_items[1001], 1}; std::vector<EQ::ItemInstance *> items = {&skins, &cap};
    npc.CheckHandin(&c, {{"gold", 21}, {"13755", 1}}, {}, items);
    bool ok = npc.CheckHandin(&c, {}, {{"gold", 21}, {"13755", 1}}, items);
    check("F79: an extra item is left for return", ok && left(npc, "1001") == 1 && left(npc, "13755") == 2);
  }
  {
    NPC npc; Client c; EQ::ItemInstance skins{&g_items[13755], 3}; std::vector<EQ::ItemInstance *> items = {&skins};
    npc.CheckHandin(&c, {{"gold", 21}, {"platinum", 1}, {"13755", 1}}, {}, items);
    bool ok = npc.CheckHandin(&c, {}, {{"gold", 21}, {"13755", 1}}, items);
    check("F79: 21 gold plus 1 platinum is refused (money must match exactly)", !ok && left(npc, "13755") == 3);
  }

  // F70: four soul shards, however they are stacked
  struct { const char *name; std::vector<int> stacks; bool want; uint32 back; } shard_cases[] = {
    {"F70: one stack of 4 shards is accepted", {4}, true, 0},
    {"F70: one stack of 3 shards is refused", {3}, false, 3},
    {"F70: four single shards are accepted", {1, 1, 1, 1}, true, 0},
    {"F70: stacks of 2 + 2 are accepted", {2, 2}, true, 0},
    {"F70: a stack of 6 is accepted and 2 are left for return", {6}, true, 2},
  };
  for (auto &cs : shard_cases) {
    NPC npc; Client c; std::vector<EQ::ItemInstance> insts; insts.reserve(4);
    for (int n : cs.stacks) insts.push_back(EQ::ItemInstance{&g_items[3001011], (int16) n});
    std::vector<EQ::ItemInstance *> items; for (auto &i : insts) items.push_back(&i);
    // Perl's %itemcount counts one per occupied slot
    bool ok = npc.CheckHandin(&c, {{"3001011", (uint32) cs.stacks.size()}}, {{"3001011", 4}}, items);
    check(cs.name, ok == cs.want && left(npc, "3001011") == cs.back);
  }

  printf(fails ? "%d FAILED\n" : "all passed\n", fails);
  return fails != 0;
}

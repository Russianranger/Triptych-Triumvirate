// F131: EQ::ItemInstance::Initialize, ScaleItem and GetItem from
// common/item_instance.cpp, compiled with a stand-in ItemData (run_fixtures.py
// writes every field those functions use into item_fields.inc). A scaling item
// (charm file id set) starts at full scale, so one with no charm script keeps
// the stats listed on the item; a charm script's scale still applies after.
#include <cstdint>
#include <cstdio>
#include <cstring>
typedef int8_t int8; typedef int16_t int16; typedef int32_t int32;
typedef uint8_t uint8; typedef uint16_t uint16; typedef uint32_t uint32;
struct SharedDatabase {};
namespace EQ {
struct ItemData {
#include "item_fields.inc"
};
class ItemInstance {
public:
	const ItemData *m_item = nullptr;
	ItemData *m_scaledItem = nullptr;
	bool m_scaling = false;
	uint32 m_exp = 0;
	uint32 GetExp() const { return m_exp; }
	void SetExp(uint32 exp) { m_exp = exp; }
	bool IsScaling() const { return m_scaling; }
	void Initialize(SharedDatabase *db);
	void ScaleItem();
	const ItemData *GetItem() const;
	~ItemInstance() { delete m_scaledItem; }
};
}
#include "item_instance_scaling.inc"

static int fails = 0;
static void check(const char *n, bool c) { printf("%s %s\n", c ? "ok  " : "FAIL", n); fails += !c; }

int main() {
	SharedDatabase db;
	// Tinmyn's Oil Can (100085): charm file id 40393, no CHRMWealth3Squared script
	EQ::ItemData can{};
	can.CharmFileID = 40393; can.AStr = 20; can.HP = 455; can.Mana = 455; can.AC = 30;
	EQ::ItemInstance oil;
	oil.m_item = &can;
	oil.Initialize(&db);
	check("a charm starts at full scale (10000)", oil.IsScaling() && oil.GetExp() == 10000);
	check("with no charm script the server sees its listed stats (20 STR, 455 HP and mana, 30 AC)",
		oil.GetItem()->AStr == 20 && oil.GetItem()->HP == 455 && oil.GetItem()->Mana == 455 && oil.GetItem()->AC == 30);
	oil.SetExp(0);
	oil.ScaleItem();
	check("a charm script that sets scale 0 still takes the stats away", oil.GetItem()->HP == 0 && oil.GetItem()->AStr == 0);
	oil.SetExp(5000);
	oil.ScaleItem();
	check("and half scale gives half", oil.GetItem()->HP == 227 && oil.GetItem()->AC == 15);

	EQ::ItemInstance preset;
	preset.m_item = &can;
	preset.SetExp(2500);
	preset.Initialize(&db);
	check("a scale set before Initialize is kept", preset.GetExp() == 2500 && preset.GetItem()->HP == 113);

	EQ::ItemData plain{};
	plain.HP = 50;
	EQ::ItemInstance sword;
	sword.m_item = &plain;
	sword.Initialize(&db);
	check("an item with no charm file id is not scaled", !sword.IsScaling() && sword.GetExp() == 0 && sword.GetItem() == &plain);

	EQ::ItemData evolving{};
	evolving.LoreGroup = 1200;
	EQ::ItemInstance evo;
	evo.m_item = &evolving;
	evo.Initialize(&db);
	check("an evolving item (lore group 1000+) is left alone", !evo.IsScaling() && evo.GetExp() == 0);

	EQ::ItemInstance empty;
	empty.Initialize(&db);
	check("an instance with no item does nothing", !empty.IsScaling() && empty.GetItem() == nullptr);
	printf(fails ? "%d FAILED\n" : "all passed\n", fails);
	return fails != 0;
}

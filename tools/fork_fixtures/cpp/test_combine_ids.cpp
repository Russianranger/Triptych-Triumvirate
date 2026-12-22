// F152: GetCombineItemID from zone/tradeskills.cpp with stand-in types.
// run_fixtures.py copies the function into combine_item_id.inc.
#include <cstdint>
#include <cstdio>
typedef uint8_t uint8; typedef uint32_t uint32;
namespace EQ {
  struct ItemData { uint32 ID; uint8 BagSlots; };
  struct ItemInstance { const ItemData *item; const ItemData *GetItem() const { return item; } };
}
#include "combine_item_id.inc"

static int fails = 0;
static void expect(const char *name, uint32 got, uint32 want) {
  fails += got != want;
  printf("%s %s (got %u)\n", got == want ? "ok  " : "FAIL", name, got);
}

int main() {
  EQ::ItemData kit8 {17995, 8}, kit10 {17770, 10}, clay {47574, 0}, enchanted {1047574, 0}, legendary {2049891, 0}, import {9011049, 0}, low {3000001, 0};
  EQ::ItemInstance station {nullptr}, small {&kit8}, large {&kit10};
  auto id = [](const EQ::ItemInstance &box, const EQ::ItemData &item) { EQ::ItemInstance i {&item}; return GetCombineItemID(&box, &i); };
  expect("a base item at a station", id(station, clay), 47574);
  expect("an Enchanted one counts as the base item", id(station, enchanted), 47574);
  expect("a Legendary one too, in a small kit", id(small, legendary), 49891);
  expect("a large kit sees the tier, as before", id(large, legendary), 2049891);
  expect("an imported item at a station is itself, not item 11049", id(station, import), 9011049);
  expect("and in a small kit", id(small, import), 9011049);
  expect("and in a large one", id(large, import), 9011049);
  expect("the first id past the tiers is itself", id(small, low), 3000001);
  printf(fails ? "%d FAILED\n" : "all passed\n", fails);
  return fails != 0;
}

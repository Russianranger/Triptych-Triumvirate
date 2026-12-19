// F19: CheckAugmentSocket from zone/client_packet.cpp with stand-in types.
// run_fixtures.py copies the helper into augment_check.inc.
#include <cstdint>
#include <cstdio>
#include <map>
typedef uint8_t uint8; typedef uint32_t uint32; typedef int16_t int16;
namespace EQ {
  namespace invaug { const int16 SOCKET_COUNT = 6; }
  struct ItemData {
    bool common = true;
    uint8 AugSlotType[6] {};
    uint8 AugSlotVisible[6] {};
    uint32 AugType {};
    bool IsClassCommon() const { return common; }
  };
  struct ItemInstance {
    const ItemData *m_item = nullptr;
    std::map<uint8, ItemInstance *> augs;
    const ItemData *GetItem() const { return m_item; }
    int GetAugmentType() const { return m_item ? m_item->AugType : 0; }
    ItemInstance *GetAugment(uint8 s) const { auto it = augs.find(s); return it == augs.end() ? nullptr : it->second; }
  };
}
enum AugmentActions : int { Insert, Remove, Swap, Destroy };
#include "augment_check.inc"

static int fails = 0;
static const char *N[] = {"Fits", "NoSocket", "WrongType", "Hidden", "Occupied", "Empty"};
static void expect(const char *name, AugmentSocketCheck got, AugmentSocketCheck want) {
  bool ok = got == want; fails += !ok;
  printf("%s %s (got %s)\n", ok ? "ok  " : "FAIL", name, N[(int) got]);
}

int main() {
  using C = AugmentSocketCheck;
  EQ::ItemData sword;
  sword.AugSlotType[0] = 4;   sword.AugSlotVisible[0] = 1; // visible weapon socket
  sword.AugSlotType[1] = 2;   sword.AugSlotVisible[1] = 0; // hidden type-2 socket
  sword.AugSlotType[2] = 0;                                 // no socket
  sword.AugSlotType[3] = 200; sword.AugSlotVisible[3] = 1; // corrupt type
  sword.AugSlotType[4] = 32;  sword.AugSlotVisible[4] = 1; // highest valid type
  EQ::ItemInstance target; target.m_item = &sword;
  EQ::ItemData weapon_aug; weapon_aug.AugType = 1u << 3;
  EQ::ItemData stat_aug;   stat_aug.AugType = 1u << 0;
  EQ::ItemData type2_aug;  type2_aug.AugType = 1u << 1;
  EQ::ItemData uni_aug;    uni_aug.AugType = 0xFFFFFFFFu; // -1, universal
  EQ::ItemData t32_aug;    t32_aug.AugType = 1u << 31;
  EQ::ItemInstance wa, sa, t2, ua, ta, old;
  wa.m_item = &weapon_aug; sa.m_item = &stat_aug; t2.m_item = &type2_aug; ua.m_item = &uni_aug; ta.m_item = &t32_aug; old.m_item = &weapon_aug;

  expect("insert a matching augment into an empty visible socket", CheckAugmentSocket(&target, &wa, 0, Insert, false), C::Fits);
  expect("insert the wrong type", CheckAugmentSocket(&target, &sa, 0, Insert, false), C::WrongType);
  expect("hidden socket with the rule off", CheckAugmentSocket(&target, &t2, 1, Insert, false), C::Hidden);
  expect("hidden socket with the rule on", CheckAugmentSocket(&target, &t2, 1, Insert, true), C::Fits);
  expect("universal augment where the item has no socket", CheckAugmentSocket(&target, &ua, 2, Insert, true), C::NoSocket);
  expect("universal augment into a real visible socket", CheckAugmentSocket(&target, &ua, 0, Insert, false), C::Fits);
  expect("universal augment into a hidden socket, rule off", CheckAugmentSocket(&target, &ua, 1, Insert, false), C::Hidden);
  expect("socket type 200 is rejected before any shift", CheckAugmentSocket(&target, &ua, 3, Insert, true), C::NoSocket);
  expect("type-32 socket takes a type-32 augment", CheckAugmentSocket(&target, &ta, 4, Insert, false), C::Fits);
  expect("type-32 socket refuses a type-4 augment", CheckAugmentSocket(&target, &wa, 4, Insert, false), C::WrongType);
  expect("socket index 6 is out of range", CheckAugmentSocket(&target, &wa, 6, Insert, true), C::NoSocket);
  expect("socket index 0xFFFFFFFF is out of range", CheckAugmentSocket(&target, &wa, 0xFFFFFFFFu, Insert, true), C::NoSocket);
  expect("swap into an empty socket", CheckAugmentSocket(&target, &wa, 0, Swap, false), C::Empty);
  target.augs[0] = &old;
  expect("insert into a filled socket (would skip the distiller)", CheckAugmentSocket(&target, &wa, 0, Insert, false), C::Occupied);
  expect("swap a matching augment into a filled socket", CheckAugmentSocket(&target, &wa, 0, Swap, false), C::Fits);
  expect("swap the wrong type into a filled socket", CheckAugmentSocket(&target, &sa, 0, Swap, false), C::WrongType);
  EQ::ItemData bag = sword; bag.common = false; EQ::ItemInstance bagi; bagi.m_item = &bag;
  expect("a non-common item has no sockets", CheckAugmentSocket(&bagi, &wa, 0, Insert, true), C::NoSocket);
  expect("no target item", CheckAugmentSocket(nullptr, &wa, 0, Insert, true), C::NoSocket);
  expect("no augment", CheckAugmentSocket(&target, nullptr, 0, Insert, true), C::NoSocket);
  printf(fails ? "%d FAILED\n" : "all passed\n", fails);
  return fails != 0;
}

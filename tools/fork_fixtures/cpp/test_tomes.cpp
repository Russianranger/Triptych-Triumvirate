// F140: Client::TrainDiscipline from zone/effects.cpp with stand-in types.
// run_fixtures.py copies the function into train_discipline.inc.
#include <cstdint>
#include <cstdio>
#include <map>
#include <string>
#include <vector>
typedef uint8_t uint8; typedef uint32_t uint32; typedef int32_t int32;
namespace Class { enum : uint8 { Warrior = 1, Cleric = 2, Necromancer = 11, Wizard = 12, Magician = 13, Enchanter = 14 }; }
namespace Chat { enum { White, Red }; }
namespace EQ { namespace item { enum { ItemTypeSpell = 20, ItemTypeArmor = 10 }; }
  struct ItemData { std::string Name; int ItemType; uint32 Classes; struct { int Effect; } Scroll; bool common = true; bool IsClassCommon() const { return common; } }; }
struct SPDat { uint8 classes[16]; };
static std::map<uint32, SPDat> table;
struct { const SPDat &operator[](uint32 i) const { return table.at(i); } } spells;
static bool IsValidSpell(uint32 id) { return table.count(id) > 0; }
namespace Strings { static bool BeginsWith(const std::string &s, const std::string &p) { return s.rfind(p, 0) == 0; } }
namespace fmt { template <typename... A> std::string format(const char *f, A...) { return f; } }
#define LogError(...)
static bool multiclass = true;
#define RuleB(category, rule) multiclass
static const int MAX_PP_DISCIPLINES = 4;
static struct {
  std::map<uint32, EQ::ItemData> items;
  const EQ::ItemData *GetItem(uint32 i) { auto it = items.find(i); return it == items.end() ? nullptr : &it->second; }
  void SaveCharacterDiscipline(uint32, int, uint32) {}
} database;
struct Client {
  uint8 base; uint32 bits;
  struct { struct { uint32 values[MAX_PP_DISCIPLINES] {}; } disciplines; } m_pp;
  std::vector<uint32> back; std::string said;
  uint8 GetClass() const { return base; }
  uint32 GetClassesBits() const { return bits; }
  uint32 CharacterID() const { return 1; }
  int GetLevel() const { return 85; }
  void Message(int, const char *m) { said = m; }
  void SummonItem(uint32 i) { back.push_back(i); }
  void SendDisciplineUpdate() {}
  bool TrainDiscipline(uint32 itemid);
};
#include "train_discipline.inc"

static int fails = 0;
static void ok(const char *name, bool cond) { fails += !cond; printf("%s %s\n", cond ? "ok  " : "FAIL", name); }
static uint32 bit(int c) { return 1u << (c - 1); }

int main() {
  SPDat warrior; for (auto &l : warrior.classes) l = 255;
  warrior.classes[Class::Warrior - 1] = 85;
  table[500] = warrior;
  database.items[1] = {"Tome of Bracing Defense", EQ::item::ItemTypeSpell, bit(Class::Warrior), {500}};
  database.items[2] = {"Spell: Protective Confession", EQ::item::ItemTypeSpell, bit(Class::Warrior), {500}};

  for (uint8 base : {Class::Wizard, Class::Enchanter, Class::Magician, Class::Necromancer}) {
    Client c {base, bit(base) | bit(Class::Warrior)};
    ok("a caster with Warrior as another class learns a Warrior tome", c.TrainDiscipline(1) && c.m_pp.disciplines.values[0] == 500 && c.back.empty());
  }
  Client wizard {Class::Wizard, bit(Class::Wizard) | bit(Class::Cleric)};
  ok("a Wizard/Cleric gets the tome back", !wizard.TrainDiscipline(1) && wizard.back == std::vector<uint32> {1});
  Client war {Class::Warrior, bit(Class::Warrior)};
  ok("a Warrior learns it once", war.TrainDiscipline(1) && !war.TrainDiscipline(1) && war.back == std::vector<uint32> {1});
  Client scroll {Class::Wizard, bit(Class::Wizard) | bit(Class::Warrior)};
  ok("a scroll is still no tome", !scroll.TrainDiscipline(2) && scroll.said == "This item is not a tome.");
  multiclass = false;
  Client single {Class::Wizard, bit(Class::Wizard)};
  ok("with multiclassing off a Wizard is refused as before", !single.TrainDiscipline(1) && single.back == std::vector<uint32> {1});
  printf(fails ? "%d FAILED\n" : "all passed\n", fails);
  return fails != 0;
}

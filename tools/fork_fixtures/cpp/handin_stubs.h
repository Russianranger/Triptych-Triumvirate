// Stand-in types so NPC::CheckHandin (zone/npc.cpp) compiles on its own.
// run_fixtures.py copies the real function body into checkhandin_body.inc.
#include <string>
#include <vector>
#include <map>
#include <algorithm>
#include <cstdint>
#include <cstdio>
typedef uint32_t uint32; typedef uint16_t uint16; typedef int16_t int16;
namespace EQ {
  struct ItemData { uint32 ID; const char *Name; bool stackable; };
  struct ItemInstance {
    const ItemData *d; int16 charges;
    const ItemData *GetItem() const { return d; }
    bool IsStackable() const { return d->stackable; }
    int16 GetCharges() const { return charges; }
    ItemInstance *Clone() const { return new ItemInstance(*this); }
    uint32 GetID() const { return d->ID; }
  };
}
std::map<uint32, EQ::ItemData> g_items;
struct DB { const EQ::ItemData *GetItem(uint32 id) { auto it = g_items.find(id); return it == g_items.end() ? nullptr : &it->second; } } database;
namespace Strings {
  inline bool IsNumber(const std::string &s) { return !s.empty() && std::all_of(s.begin(), s.end(), ::isdigit); }
  inline int ToInt(const std::string &s) { try { return std::stoi(s); } catch (...) { return 0; } }
  inline uint32 ToUnsignedInt(const std::string &s) { return (uint32) std::stoul(s); }
}
#define LogNpcHandin(...) do {} while (0)
#define LogNpcHandinDetail(...) do {} while (0)
#define LogDebug(...) do {} while (0)
namespace fmt { template<typename... A> std::string format(const char *, A...) { return ""; } }
struct Client { const char *GetCleanName() { return "player"; } uint32 CharacterID() { return 1; } void TrainDiscipline(uint32) {} };
bool IsDisciplineTome(const EQ::ItemData *) { return false; }
struct NPC {
  struct HandinEntry { std::string item_id = "0"; uint32 count = 0; EQ::ItemInstance *item = nullptr; bool is_multiquest_item = false; uint32 handed_in_by = 0; };
  struct HandinMoney { uint32 platinum = 0, gold = 0, silver = 0, copper = 0; };
  struct Handin { std::vector<HandinEntry> original_items, items; HandinMoney original_money, money; };
  Handin m_hand_in; bool m_handin_started = false; bool m_multiquest = false;
  bool IsMultiQuestEnabled() { return m_multiquest; }
  bool IsGuildmaster() { return false; }
  bool IsGuildmasterForClient(Client *) { return false; }
  void Say(const char *) {}
  const char *GetCleanName() { return "npc"; }
  void ResetMultiQuest() {}
  bool CheckHandin(Client *c, std::map<std::string, uint32> handin, std::map<std::string, uint32> required, std::vector<EQ::ItemInstance *> items);
};

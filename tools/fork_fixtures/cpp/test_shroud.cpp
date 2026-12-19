// F44: SpiritShroud::SelectionAbilities (common/shroud/aa_preview.h) with a
// synthetic rank. A malformed entry rejects the whole preview.
#include "aa_preview.h"
#include <cstdio>
#include <cstring>
struct Ability;
struct Rank { int id; const Ability *base_ability; int current_value; int level_req; int cost; const Rank *prev; const Rank *next; int title_sid; };
struct Ability { uint32_t id; int category; uint32_t classes; const Rank *first; bool grant_only; };
static int fails = 0;
static void check(const char *n, bool c) { printf("%s %s\n", c ? "ok  " : "FAIL", n); fails += !c; }
int main() {
  SpiritShroud::Template form{};
  form.class_id = 1; form.level = 60;
  Ability ab{100, 3, 1u << 1, nullptr, false};
  Rank r1{5001, &ab, 1, 1, 0, nullptr, nullptr, 77};
  ab.first = &r1;
  form.abilities = {5001};
  auto get = [&](uint32_t id) -> const Rank * { return id == 5001 ? &r1 : nullptr; };
  auto v = SpiritShroud::SelectionAbilities(form, get);
  check("a valid first rank gives one preview entry", v.size() == 1 && v[0].rank_id == 5001 && v[0].title_sid == 77);
  ab.first = nullptr;
  try { SpiritShroud::SelectionAbilities(form, get); check("an ability with no ranks rejects the preview", false); }
  catch (const std::invalid_argument &) { check("an ability with no ranks rejects the preview", true); }
  ab.first = &r1;
  auto none = [&](uint32_t) -> const Rank * { return nullptr; };
  try { SpiritShroud::SelectionAbilities(form, none); check("an unknown rank rejects the preview", false); }
  catch (const std::invalid_argument &) { check("an unknown rank rejects the preview", true); }
  printf(fails ? "%d FAILED\n" : "all passed\n", fails);
  return fails != 0;
}

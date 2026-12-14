#!/usr/bin/env python3
"""Check that this fork's own bug fixes survived an upstream merge.

Run from anywhere after merging saltamontes5k/Triptych-Triumvirate:

    python3 tools/check_fork_fixes.py                # status of every fix
    python3 tools/check_fork_fixes.py --since HEAD~1 # also list fixed files the merge touched
    python3 tools/check_fork_fixes.py --syntax       # also parse changed Lua/Perl if luac/perl exist

Each fix in FORK_FIXES.md has an entry below. Status meanings:

  OK          the fix is in place
  REGRESSED   the bug pattern is back (or a deleted file returned): reapply the fix
  CHANGED     the bug is gone but our edit is not there: upstream probably fixed it
              its own way, so keep theirs and drop our entry (avoid a duplicate fix)
  REVIEW      something around the fix changed upstream; read the note
  FILE GONE   upstream removed the file; check whether the fix is still needed

Exit status is 1 if anything REGRESSED, else 0. Standard library only.
"""

import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = "Release-NMS-Quests/"
P = "Release-NMS-Plugins/"
S = "Release-NMS-Server/"


def absent(paths, pattern):
    """The bug pattern must not appear in any matching file."""
    return ("absent", paths, pattern)


def absent_raw(paths, pattern):
    """Like absent, but matches comments too (for bugs identified by a comment)."""
    return ("absent_raw", paths, pattern)


def present(paths, pattern):
    """Our fix must appear in every matching file (else CHANGED)."""
    return ("present", paths, pattern)


def missing(path):
    """A file we deleted or renamed must stay gone."""
    return ("missing", path, None)


def exists(path):
    """A file we added must still exist."""
    return ("exists", path, None)


def count(path, pattern, n):
    """Pattern must occur exactly n times."""
    return ("count", path, (pattern, n))


def review_if_missing(path, note):
    """Print a note when upstream removes this file."""
    return ("review_if_missing", path, note)


def review_if_unused(module, users_glob, note):
    """Print a note when nothing requires this Lua module any more."""
    return ("review_if_unused", users_glob, (module, note))


ALL_LUA = Q + "**/*.lua"
ALL_PERL = [Q + "**/*.pl", P + "*.pl"]

SOD_CONTROLLERS = [Q + p for p in (
    "bertoxtemple/478730.lua", "discord/478734.lua", "discord/478735.lua",
    "discord/478736.lua", "discordtower/478737.lua", "korascian/478739.lua",
    "oceangreenhills/478738.lua", "oldkithicor/478731.lua", "rathechamber/478733.lua")]
MAGI = [Q + p for p in (
    "abysmal/Magus_Pellen.lua", "butcher/Magus_Tira.lua", "ecommons/Magus_Zeir.lua",
    "everfrost/Magus_Delin.lua", "natimbi/Magus_Releua.lua", "nro/Magus_Arindri.lua",
    "sro/Magus_Jerira.lua")]
BATS = ["build_server.bat", "rebuild_server.bat", "Release-NMS-Client/build_eqgame_dll.bat"]

FIXES = [
    ("F01", "SoD raid controllers: stray comment lines broke the Lua", [
        absent(SOD_CONTROLLERS, r"(?m)^\s*(follow the expedition name's|run as separate lockouts)"),
        present(SOD_CONTROLLERS, r"-- follow the expedition name's"),
    ]),
    ("F02", "Vergalid access module: return must end its block", [
        absent_raw(Q + "lua_modules/rof2_tss_vergalid_access.lua", r"(?m)^\s*return true -- EQS low-pop adaptation of the fork"),
        present(Q + "lua_modules/rof2_tss_vergalid_access.lua", r"do return true end"),
    ]),
    ("F03", "Butcherblock translocators: shipped the missing translocators module", [
        exists(Q + "lua_modules/translocators.lua"),
        review_if_unused("translocators", Q + "**/*.lua",
                         "no script requires 'translocators' now; upstream fixed it another way, so delete our module"),
    ]),
    ("F04", "Katta portal keys: quest::taskcomplete -> quest::completetask", [
        absent(ALL_PERL, r"quest::taskcomplete\("),
        present(Q + "katta/Archarcanist_Kirstmycl.pl", r"quest::completetask\(60022[123]\)"),
    ]),
    ("F05", "Librarian Hemfar: removed the ID script that shadowed #Librarian_Hemfar.pl", [
        missing(Q + "crescent/394227.pl"),
        exists(Q + "crescent/#Librarian_Hemfar.pl"),
    ]),
    ("F06", "SoD loremaster reclaim: GetFreeSpellBookSlot", [
        absent(ALL_PERL, r"->GetNextAvailableSpellBookSlot\("),
        present(P + "NMS_sod_utils.pl", r"->GetFreeSpellBookSlot\("),
    ]),
    ("F07", "Frostcrypt/Ashengate: SetSpecialAttacks -> NPCSpecialAttacks", [
        absent(ALL_PERL, r"->SetSpecialAttacks\("),
        absent(ALL_PERL, r"->SetNextHPEvent\("),
    ]),
    ("F08", "GoD arena leash checks: parenthesize the bounds after IsClient()", [
        absent(ALL_LUA, r"IsClient\(\) and ent:Get[XY]\(\) [<>] -?[\d.]+ or "),
    ]),
    ("F09", "Pixtt Master Hviqu: one event_spawn (40% enrage)", [
        count(Q + "riwwi/#Pixtt_Master_Hviqu.lua", r"(?m)^function event_spawn\(", 1),
        present(Q + "riwwi/#Pixtt_Master_Hviqu.lua", r"eq\.set_next_hp_event\(40\)"),
    ]),
    ("F10", "GetMobByNpcTypeId -> GetMobByNpcTypeID", [
        absent([ALL_LUA] + ALL_PERL, r"GetMobByNpcTypeId\("),
    ]),
    ("F11", "Guild Hall player.pl (dormant): Iceclad z, guild check, AA guard", [
        absent(Q + "guildhall/player.pl", r"5321,-664"),
        absent(Q + "guildhall/player.pl", r"\$uguild_id == 0"),
        present(Q + "guildhall/player.pl", r"return; # superseded by plugin::GrantClassesAA"),
        review_if_missing(Q + "guildhall/player.lua",
                          "guildhall/player.lua is gone, so player.pl now runs: keep its AA early return "
                          "(plugin::GrantClassesAA already grants those AAs)"),
    ]),
    ("F12", "Dreadlands Fabled Gorenaire gate: player.pl renamed to player_v2.pl", [
        exists(Q + "dreadlands/player_v2.pl"),
        missing(Q + "dreadlands/player.pl"),
        review_if_missing(Q + "dreadlands/player.lua",
                          "dreadlands/player.lua is gone; player_v2.pl still works but could move back to player.pl"),
    ]),
    ("F13", "Wayfarer magi: GoD gate on Nedaria/Natimbi; seasonal-aware Lua progression", [
        present(MAGI, r'prog\.gate_travel\(e\.other, "GoD"\)'),
        present(Q + "lua_modules/nms_progression.lua", r"function M\.gate_travel"),
        present(Q + "lua_modules/nms_progression.lua", r"local function raw_progress"),
    ]),
    ("F14", "Lua API names (eq.* functions and methods the server does not bind)", [
        absent(ALL_LUA, r"(?m)eq\.RandomNumber\(|:summonItem\(|eq\.get_globals\(|eq\.start_timer\("
                        r"|:WipeHate\(\)|:RemoveFromHateList\(|:SetATK\(|:ZoneEmote\(|eq\.del_global\("
                        r"|eq\.depop_withtimer\(|:RaceName\(|:GetBeardType\(|IsMobSpawnedByEntityID\("
                        r"|:DeathNotification\(|^function event_leave\("),
        present(Q + "lua_modules/steppes_encounter_native.lua", r"eq\.shared_task_member_count==nil"),
    ]),
    ("F15", "Perl API names (quest:: functions and methods the server does not export)", [
        absent(ALL_PERL, r"quest::pathto\(|quest::giveexp\(|quest::gainexp\(|quest::plugin_returnitems\("
                         r"|quest::zone_emote\(|->CheckLoreConflict\(|\$client->message\(|\$entitylist\s*->"
                         r"|(?<![:\w])quest:(say|emote)\s*\(|->SendPosition\("),
    ]),
    ("F16", "Lua arcade modules parse again", [
        absent(Q + "lua_modules/arcade.lua", r"(?m)^\s*obj\[field\] = from,"),
        absent(Q + "lua_modules/arcade_games/*.lua", r"escape = function\(g\) g\.you and|:GetClassID\("),
    ]),
    ("F17", "attack.cpp: Speed of the Knight rank lookup", [
        absent(S + "zone/attack.cpp", r"sotk_rank_base1_map\[i\]\[2\]"),
        absent(S + "zone/attack.cpp", r"GetAlternateAdvancementAbility\(203\)->GetMaxLevel\(this\)"),
    ]),
    ("F18", "effects.cpp: PBAE cap used the function name IsDetrimentalSpell", [
        absent(S + "zone/effects.cpp", r"(?m)^\s*IsDetrimentalSpell &&\s*$"),
    ]),
    ("F19", "client_packet.cpp: augment type check compared a bool with -1", [
        absent(S + "zone/client_packet.cpp", r"IsAugmentSlotAvailable\([^;]*\)\) != -1"),
    ]),
    ("F20", "bot pickpocket: skill and chance were bool", [
        absent(S + "zone/bot_commands/pickpocket.cpp", r"bool\s+steal_(skill|chance)"),
    ]),
    ("F21", "Windows build scripts find CMake/MSBuild", [
        absent(BATS, r'(?m)^"C:\\Program Files\\Microsoft Visual Studio\\18\\'),
    ]),
]


def expand(paths):
    if isinstance(paths, str):
        paths = [paths]
    out = []
    for p in paths:
        full = os.path.join(ROOT, p)
        if any(ch in p for ch in "*?["):
            out.extend(sorted(glob.glob(full, recursive=True)))
        else:
            out.append(full)
    return out


_cache = {}
_code_cache = {}


def code_only(path):
    """File text with comments removed (approximately), so a fix's own comment
    that quotes the old call does not count as the bug coming back."""
    if path not in _code_cache:
        text = read(path)
        if text is not None:
            if path.endswith(".lua"):
                text = re.sub(r"--\[(=*)\[.*?\]\1\]", "", text, flags=re.S)
                text = re.sub(r"--[^\n]*", "", text)
            elif path.endswith((".pl", ".pm")):
                text = re.sub(r"(?m)(^|[ \t;])#[^\n]*", r"\1", text)
            elif path.endswith((".cpp", ".h", ".c")):
                text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
                text = re.sub(r"//[^\n]*", "", text)
            elif path.endswith(".bat"):
                text = re.sub(r"(?im)^\s*rem\b[^\n]*", "", text)
        _code_cache[path] = text
    return _code_cache[path]


def read(path):
    if path not in _cache:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                _cache[path] = fh.read()
        except OSError:
            _cache[path] = None
    return _cache[path]


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def run_check(check):
    """Return (state, detail). state: ok | regressed | changed | gone | review."""
    kind, target, arg = check
    if kind in ("absent", "absent_raw"):
        hits = []
        for f in expand(target):
            text = code_only(f) if kind == "absent" else read(f)
            if text is not None and re.search(arg, text):
                hits.append(rel(f))
        return ("regressed", "bug pattern found in: " + ", ".join(hits[:8])) if hits else ("ok", "")
    if kind == "present":
        files = expand(target)
        gone = [rel(f) for f in files if read(f) is None]
        if gone:
            return ("gone", "missing file(s): " + ", ".join(gone))
        lacking = [rel(f) for f in files if not re.search(arg, read(f))]
        return ("changed", "our edit is not in: " + ", ".join(lacking[:8])) if lacking else ("ok", "")
    if kind == "missing":
        f = expand(target)[0]
        return ("regressed", rel(f) + " is back") if os.path.exists(f) else ("ok", "")
    if kind == "exists":
        f = expand(target)[0]
        return ("ok", "") if os.path.exists(f) else ("gone", rel(f) + " was removed")
    if kind == "count":
        f = expand(target)[0]
        text = read(f)
        if text is None:
            return ("gone", rel(f) + " was removed")
        pattern, n = arg
        found = len(re.findall(pattern, text))
        return ("ok", "") if found == n else ("regressed", f"{rel(f)}: expected {n} match(es), found {found}")
    if kind == "review_if_missing":
        f = expand(target)[0]
        return ("ok", "") if os.path.exists(f) else ("review", arg)
    if kind == "review_if_unused":
        module, note = arg
        pat = re.compile(r"require\s*\(?\s*[\"']" + re.escape(module) + r"[\"']")
        used = any(pat.search(read(f) or "") for f in expand(target))
        return ("ok", "") if used else ("review", note)
    raise ValueError(kind)


RANK = {"ok": 0, "review": 1, "changed": 2, "gone": 3, "regressed": 4}
LABEL = {"ok": "OK", "review": "REVIEW", "changed": "CHANGED", "gone": "FILE GONE", "regressed": "REGRESSED"}


def fix_files(checks):
    """Explicit (non-recursive) paths named by a fix's checks."""
    files = set()
    for kind, target, _ in checks:
        if kind == "review_if_unused":
            continue
        targets = [target] if isinstance(target, str) else target
        for t in targets:
            if "**" in t:
                continue
            for f in expand(t):
                files.add(rel(f))
    return files


def files_by_fix():
    """Map file -> fix ids from this fork's fix commits (trailer "Fork-Fix: Fnn")."""
    try:
        out = subprocess.run(
            ["git", "-C", ROOT, "log", "--grep=^Fork-Fix: ", "--name-only", "--format=@@%B@@"],
            capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    mapping = {}
    parts = out.split("@@")
    # parts: ["", body1, files1, body2, files2, ...]
    for i in range(1, len(parts) - 1, 2):
        ids = re.findall(r"(?m)^Fork-Fix:\s*(.+)$", parts[i])
        ids = [x for line in ids for x in line.split()]
        for f in parts[i + 1].split("\n"):
            f = f.strip()
            if f:
                mapping.setdefault(f, set()).update(ids)
    return mapping


def changed_since(rev):
    try:
        # compare REV with the working tree, so this also works mid-merge
        out = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", rev],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"could not diff against {rev}: {exc}", file=sys.stderr)
        return None
    return set(line.strip() for line in out.splitlines() if line.strip())


def syntax_check(files):
    luac = next((shutil.which(n) for n in ("luac5.1", "luac", "luajit") if shutil.which(n)), None)
    perl = shutil.which("perl")
    problems = []
    for f in sorted(files):
        full = os.path.join(ROOT, f)
        if not os.path.exists(full):
            continue
        if f.endswith(".lua") and luac:
            cmd = [luac, "-bl", full] if luac.endswith("luajit") else [luac, "-p", full]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                problems.append(f"{f}: {(r.stderr or r.stdout).strip()[:200]}")
        elif f.endswith(".pl") and perl:
            r = subprocess.run([perl, "-c", full], capture_output=True, text=True, cwd=os.path.dirname(full))
            if "syntax OK" not in r.stderr and "Can't locate" not in r.stderr:
                problems.append(f"{f}: {r.stderr.strip()[:200]}")
    tools = ", ".join(t for t in (luac and os.path.basename(luac), perl and "perl") if t) or "none found"
    return problems, tools


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", metavar="REV", help="list fixed files changed since REV (working tree included)")
    ap.add_argument("--syntax", action="store_true", help="parse fixed Lua/Perl files with luac/perl if installed")
    args = ap.parse_args()

    worst = "ok"
    all_files = set()
    print(f"Checking fork fixes in {ROOT}\n")
    for fid, title, checks in FIXES:
        results = [run_check(c) for c in checks]
        state = max((r[0] for r in results), key=RANK.get)
        worst = max(worst, state, key=RANK.get)
        print(f"{LABEL[state]:10} {fid}  {title}")
        for st, detail in results:
            if st != "ok" and detail:
                print(f"{'':14}- {detail}")
        all_files |= fix_files(checks)

    if args.since:
        touched = changed_since(args.since)
        if touched is not None:
            by_fix = files_by_fix()
            known = set(by_fix) | all_files
            hit = sorted(known & touched)
            print(f"\nFixed files changed since {args.since}: {len(hit)}"
                  + ("" if by_fix else " (no Fork-Fix commits found; using paths named in the checks)"))
            for f in hit:
                tags = " ".join(sorted(by_fix.get(f, [])))
                print(f"  {f}" + (f"  [{tags}]" if tags else ""))

    if args.syntax:
        problems, tools = syntax_check(all_files)
        print(f"\nSyntax check ({tools}): {'no problems' if not problems else str(len(problems)) + ' problem(s)'}")
        for p in problems:
            print(f"  {p}")
        if problems:
            worst = "regressed"

    print("\nSee FORK_FIXES.md for what each fix does and how to resolve a non-OK status.")
    return 1 if worst == "regressed" else 0


if __name__ == "__main__":
    sys.exit(main())

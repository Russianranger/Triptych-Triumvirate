#!/usr/bin/env python3
"""Embed this fork's guarded data fixes (utils/sql/fork/*.sql) and the bot tables
(utils/sql/bot_tables_bootstrap.sql) in the server.

Writes two files from the fork's SQL files, in name order:

  common/database/fork_data_fixes.inc
      kForkDataFixes, which DatabaseUpdate::CheckDbUpdates applies after the
      core, custom and bot migrations on every update check (world boot with
      auto_database_updates, and `world database:updates`). See FORK_FIXES.md,
      "Database changes".
  utils/sql/fork_verify.sql
      every file's read-only check in one script, to run by hand against a
      database (it changes nothing).

and one from the bot table script:

  common/database/fork_bot_tables.inc
      kForkBotTables, which DatabaseUpdate::CreateBotTables uses to set up bots
      without the internet (F156). The script's DROPs stay out: the server only
      ever removes the tables of a setup that was interrupted.

Each fork SQL file holds guarded statements that change only rows still in their
release state, then one line starting "-- VERIFY (read-only):" and a single SELECT
that lists the rows the fix left as found (a local change, or a conflict to
settle by hand). An empty result means the fix is in place.

    python3 utils/scripts/generate_fork_data_fixes.py          # write the files
    python3 utils/scripts/generate_fork_data_fixes.py --check  # exit 1 if one is stale

tools/check_fork_fixes.py runs the --check form. Standard library only.
"""
import argparse
import os
import re
import sys

SERVER = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FORK_DIR = os.path.join(SERVER, "utils", "sql", "fork")
INCLUDE = os.path.join(SERVER, "common", "database", "fork_data_fixes.inc")
VERIFY = os.path.join(SERVER, "utils", "sql", "fork_verify.sql")
BOT_SQL = os.path.join(SERVER, "utils", "sql", "bot_tables_bootstrap.sql")
BOT_INCLUDE = os.path.join(SERVER, "common", "database", "fork_bot_tables.inc")
# What a mysqldump file holds besides its tables and rows. None of it is embedded.
BOT_SKIP = re.compile(r"/\*!|SET FOREIGN_KEY_CHECKS\b|DROP TABLE IF EXISTS `bot_\w+`$|LOCK TABLES `bot_\w+` WRITE$|UNLOCK TABLES$")
MARKER = re.compile(r"^-- VERIFY \(read-only\):.*$", re.M)
DELIM = "FORKSQL"
CHUNK = 12000  # MSVC refuses a single string literal over 16380 bytes


def statements(sql):
    """Split SQL on semicolons outside quotes and comments. Returns the
    statements with comment-only and blank ones dropped."""
    out, buf, i, n = [], [], 0, len(sql)
    quote = None
    while i < n:
        c = sql[i]
        if quote:
            buf.append(c)
            if c == "\\" and i + 1 < n:
                buf.append(sql[i + 1])
                i += 2
                continue
            if c == quote:
                if i + 1 < n and sql[i + 1] == quote:
                    buf.append(sql[i + 1])
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if c in "'\"`":
            quote = c
            buf.append(c)
        elif sql.startswith("--", i):
            j = sql.find("\n", i)
            j = n if j < 0 else j
            if ";" in sql[i:j]:
                raise ValueError("semicolon in a comment: " + sql[i:j].strip())
            buf.append(sql[i:j])
            i = j
            continue
        elif c == ";":
            out.append("".join(buf))
            buf = []
        else:
            buf.append(c)
        i += 1
    out.append("".join(buf))
    code = [s for s in out if re.sub(r"--[^\n]*", "", s).strip()]
    return code


def split_fix(text):
    """(apply SQL, verify SELECT) for one fork SQL file. Raises ValueError when
    the file does not follow the layout described above."""
    marks = list(MARKER.finditer(text))
    if len(marks) != 1:
        raise ValueError("expected exactly one '-- VERIFY (read-only):' line, found %d" % len(marks))
    apply_sql = text[:marks[0].start()].rstrip() + "\n"
    verify_sql = text[marks[0].start():].strip() + "\n"
    applied = statements(apply_sql)
    if not applied:
        raise ValueError("no statements before the VERIFY line")
    for s in applied:
        verb = re.sub(r"--[^\n]*", "", s).strip().split(None, 1)[0].upper()
        if verb not in ("UPDATE", "INSERT", "DELETE"):
            raise ValueError("only UPDATE, INSERT and DELETE belong before the VERIFY line, found " + verb)
    checks = statements(verify_sql)
    if len(checks) != 1 or not re.sub(r"--[^\n]*", "", checks[0]).strip().upper().startswith("SELECT"):
        raise ValueError("the VERIFY line must be followed by exactly one SELECT")
    return apply_sql, verify_sql


def fork_files():
    return sorted(f for f in os.listdir(FORK_DIR) if f.endswith(".sql"))


def literal(text):
    if ")" + DELIM + '"' in text:
        raise ValueError("text contains the raw-string delimiter")
    parts = [text[i:i + CHUNK] for i in range(0, len(text), CHUNK)] or [""]
    return "std::string(R\"%s(%s)%s\")" % (DELIM, parts[0], DELIM) + "".join(
        " +\n\t\tR\"%s(%s)%s\"" % (DELIM, p, DELIM) for p in parts[1:])


def render():
    inc = [
        "// Generated by utils/scripts/generate_fork_data_fixes.py from utils/sql/fork/*.sql.",
        "// Do not edit: change the SQL file, then run the generator. FORK_FIXES.md,",
        "// \"Database changes\", describes when the server applies these.",
        "#pragma once",
        "#include <string>",
        "#include <vector>",
        "",
        "struct ForkDataFix {",
        "\tstd::string file;   // utils/sql/fork/<file>",
        "\tstd::vector<std::string> statements;",
        "\tstd::string tables; // quoted list for the engine check",
        "\tbool coupled;       // all rows must verify together after a change",
        "\tstd::string verify; // read-only: the rows the fix left as found",
        "};",
        "",
        "static const std::vector<ForkDataFix> kForkDataFixes = {",
    ]
    ver = [
        "-- Generated by utils/scripts/generate_fork_data_fixes.py from utils/sql/fork/*.sql.",
        "-- Read-only: every fork data fix's check, in the order the server applies them.",
        "-- Each SELECT lists the rows a fix left as found (a local change, or a conflict",
        "-- to settle by hand). No rows means the fix is in place.",
        "--",
        "--   mariadb -u <user> -p <database> < fork_verify.sql",
        "",
    ]
    for name in fork_files():
        with open(os.path.join(FORK_DIR, name), encoding="utf-8", newline="") as fh:
            text = fh.read().replace("\r\n", "\n")
        try:
            text.encode("ascii")
            apply_sql, verify_sql = split_fix(text)
        except (UnicodeEncodeError, ValueError) as err:
            raise SystemExit("%s: %s" % (name, err))
        inc.append("\t{")
        inc.append("\t\t\"%s\"," % name)
        # Execute one statement at a time so strict transactions never reconnect
        # between writes. This splitter understands quoted zone-list delimiters.
        writes = [re.sub(r"(?m)^[ \t]*--.*$", "", x).strip() for x in statements(apply_sql)]
        tables = set()
        for stmt in writes:
            m = re.match(r"(?:UPDATE|DELETE\s+FROM|INSERT\s+INTO)\s+`?(\w+)", stmt, re.I)
            if not m:
                raise ValueError("unrecognized fork statement in " + name)
            tables.add(m[1])
        inc.append("\t\t{" + ",\n\t\t ".join(map(literal, writes)) + "},")
        inc.append("\t\t\"" + ",".join("'%s'" % t for t in sorted(tables)) + "\",")
        inc.append("\t\t" + ("true" if "charm_of_lore" in name or "loping_vrald" in name or "utenka_trial" in name else "false") + ",")
        inc.append("\t\t" + literal(verify_sql) + ",")
        inc.append("\t},")
        ver.append("-- " + name)
        ver.append(verify_sql.rstrip())
        ver.append("")
    inc.append("};")
    return "\n".join(inc) + "\n", "\n".join(ver)


def bot_tables(text):
    """[(table, CREATE TABLE, [INSERT, ...]), ...] in file order. Raises ValueError
    on a statement of any other kind, so a changed script gets a look first."""
    tables, rows = [], {}
    for stmt in statements(text):
        stmt = re.sub(r"(?m)^[ \t]*--.*$", "", stmt).strip()
        m = re.match(r"(CREATE TABLE|INSERT INTO) `(bot_\w+)`", stmt)
        if not m:
            if BOT_SKIP.match(stmt):
                continue
            raise ValueError("unrecognized statement: " + stmt[:80])
        if m[1] == "CREATE TABLE":
            if m[2] in rows or "ENGINE=InnoDB" not in stmt:
                raise ValueError("table created twice or not InnoDB: " + m[2])
            rows[m[2]] = []
            tables.append((m[2], stmt, rows[m[2]]))
        elif m[2] in rows:
            rows[m[2]].append(stmt)
        else:
            raise ValueError("rows before their table: " + m[2])
    if "bot_data" not in rows:
        raise ValueError("no bot_data table")
    return tables


def render_bot_tables():
    with open(BOT_SQL, encoding="ascii", newline="") as fh:
        text = fh.read().replace("\r\n", "\n")
    try:
        tables = bot_tables(text)
    except ValueError as err:
        raise SystemExit("%s: %s" % (os.path.basename(BOT_SQL), err))
    inc = [
        "// Generated by utils/scripts/generate_fork_data_fixes.py from",
        "// utils/sql/bot_tables_bootstrap.sql. Do not edit: change the SQL file, then run",
        "// the generator. See F156 in FORK_FIXES.md.",
        "#pragma once",
        "#include <string>",
        "#include <vector>",
        "",
        "struct ForkBotTable {",
        "\tstd::string name;",
        "\tstd::string create;",
        "\tstd::vector<std::string> rows; // its INSERT statements",
        "};",
        "",
        "static const std::vector<ForkBotTable> kForkBotTables = {",
    ]
    for name, create, rows in tables:
        inc.append("\t{")
        inc.append("\t\t\"%s\"," % name)
        inc.append("\t\t" + literal(create) + ",")
        inc.append("\t\t{" + ",\n\t\t ".join(map(literal, rows)) + "},")
        inc.append("\t},")
    inc.append("};")
    return "\n".join(inc) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="report stale output instead of writing it")
    args = parser.parse_args()
    inc, ver = render()
    stale = []
    for path, text in ((INCLUDE, inc), (VERIFY, ver), (BOT_INCLUDE, render_bot_tables())):
        try:
            with open(path, encoding="utf-8", newline="") as fh:
                current = fh.read()
        except FileNotFoundError:
            current = None
        if current != text:
            stale.append(os.path.relpath(path, SERVER))
            if not args.check:
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
    if args.check:
        if stale:
            print("stale (run utils/scripts/generate_fork_data_fixes.py): " + ", ".join(stale))
            return 1
        print("fork data fixes: %d files, embedded copies up to date" % len(fork_files()))
        return 0
    print("wrote " + (", ".join(stale) if stale else "nothing (up to date)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

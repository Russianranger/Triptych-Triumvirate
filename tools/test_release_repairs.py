#!/usr/bin/env python3
"""Run the eight fork files against an isolated December 2026 release snapshot.

Pass the trusted, uncompressed release-peq.sql and a MariaDB 11.8+ server
binary. Starts only bootstrap processes, never connects to an existing server.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SERVER = Path(__file__).resolve().parents[1] / "Release-NMS-Server"
sys.path.insert(0, str(SERVER / "utils/scripts"))
from generate_fork_data_fixes import split_fix, statements

TABLES = {"items", "npc_types", "tasks", "task_activities", "data_buckets",
          "doors", "spawn2", "spawnentry", "zone", "db_version"}


def extract(source, out):
    """Bootstrap has a smaller statement buffer than the normal import client."""
    out.write(b"CREATE DATABASE seed;\nUSE seed;\nSET NAMES utf8mb4;\n"
              b"SET SQL_MODE='NO_AUTO_VALUE_ON_ZERO';\nSET FOREIGN_KEY_CHECKS=0;\n")
    active = False
    prefix = None
    for line in source:
        if line.startswith((b"CREATE TABLE `", b"INSERT INTO `")):
            active = line.split(b"`")[1].decode() in TABLES
        if not active:
            continue
        last = line.rstrip().endswith(b";")
        if line.startswith(b"INSERT INTO"):
            prefix, batch, size = line, [], 0
        elif prefix:
            batch.append(line)
            size += len(line)
            if size >= 32000 or last:
                out.write(prefix + b"".join(batch).rstrip().rstrip(b",;") + b";\n")
                batch, size = [], 0
        else:
            out.write(line)
        if last:
            active, prefix = False, None
    out.seek(0)


def clean(sql):
    return re.sub(r"(?m)^\s*--.*$", "", sql).strip().rstrip(";")


def exercise(args, tmp):
    cmd = [args.mariadbd, "--no-defaults", "--bootstrap", "--skip-networking",
           "--datadir=" + str(tmp), "--innodb-buffer-pool-size=128M",
           "--innodb-flush-log-at-trx-commit=2", "--max-allowed-packet=128M"]
    if args.basedir:
        cmd.append("--basedir=" + str(args.basedir.resolve()))

    def boot(stream, expect_error=None):
        opts = {"input": stream.encode()} if isinstance(stream, str) else {"stdin": stream}
        run = subprocess.run(cmd, cwd=tmp, capture_output=True, **opts)
        error = run.stderr.decode(errors="replace")
        if expect_error:
            if run.returncode and expect_error in error:
                return
            raise RuntimeError("Expected injected database failure\n" + error[-800:])
        if run.returncode:
            raise RuntimeError(error[-900:])

    def session(queries):
        with tempfile.TemporaryDirectory(dir=tmp) as directory:
            files, sql = [], ["USE seed"]
            for q in queries:
                if q.startswith("SELECT"):
                    path = Path(directory) / str(len(files))
                    files.append(path)
                    sql.append("SELECT * INTO OUTFILE '{}' FROM ({}) result".format(
                        str(path).replace("'", "''"), q))
                else:
                    sql.append(q)
            boot(";\n".join(sql) + ";\n")
            return [p.read_text(errors="replace").rstrip("\n") for p in files]

    with args.dump.open("rb") as source, tempfile.TemporaryFile() as stream:
        extract(source, stream)
        boot(stream)

    files = {}
    for path in sorted((SERVER / "utils/sql/fork").glob("*.sql")):
        writes, verify = split_fix(path.read_text())
        files[path.name] = ([clean(q) for q in statements(writes)], clean(verify))

    def repair():
        yield "SET @changed=0"
        for writes, verify in files.values():
            for write in writes:
                yield write
                yield "SET @changed=@changed+ROW_COUNT()"
            yield verify
        yield "SELECT @changed AS changed"

    def require(value, expected, name):
        if value != expected:
            raise RuntimeError(f"{name} expected {expected!r}, found {str(value)[:400]}")

    dimensions = ("SELECT taskid,COUNT(*) AS n,SUM(goalcount) AS total,MAX(activityid) AS last_id "
                  "FROM task_activities WHERE taskid IN (3666,302000) GROUP BY taskid ORDER BY taskid")
    original = session([dimensions])
    for charset in ("latin1", "utf8mb4 COLLATE utf8mb4_general_ci", "utf8mb4 COLLATE utf8mb4_uca1400_ai_ci"):
        results = session(["SET NAMES " + charset, "START TRANSACTION", *repair(), dimensions,
                           *repair(), "ROLLBACK", dimensions])
        n = len(files)
        require(results[:n], [""] * n, "first verification")
        require(results[n+1].splitlines()[0], "3666\t20\t37\t19", "Hemfar")
        require(results[n+1].splitlines()[1].split("\t")[1::2], ["20", "19"], "Vrald")
        require(results[n+2:-1], [""] * n + ["0"], "repeat verification and writes")
        require(results[-1:], original, "rollback")
        print(f"{charset} changed {results[n]} rows, repeat changed 0, restore passed", flush=True)

    changed = session([
        "START TRANSACTION",
        "UPDATE task_activities SET description_override='local' WHERE taskid IN (3666,302000) AND activityid=19",
        "UPDATE task_activities SET goalcount=3 WHERE taskid=302000 AND activityid=20",
        "UPDATE items SET scriptfileid=12345 WHERE id=88283",
        "DELETE FROM task_activities WHERE taskid=620015 AND activityid=0",
        "DELETE FROM spawnentry WHERE spawngroupID=1520009212",
        "DELETE FROM spawn2 WHERE spawngroupID=1520009212",
        *repair(),
        "SELECT COUNT(*) AS preserved FROM task_activities WHERE taskid IN (3666,302000) AND description_override='local'",
        "SELECT goalcount FROM task_activities WHERE taskid=302000 AND activityid=20",
        "SELECT scriptfileid FROM items WHERE id=88283",
        "ROLLBACK",
    ])
    require(changed[-3:], ["2", "3", "12345"], "customized rows")
    for label in ("F05", "F115", "F133", "F70", "F27"):
        if label not in "\n".join(changed):
            raise RuntimeError(f"missing conflict report for {label}")
    print("custom rows preserved and missing rows reported")

    first = next(writes[0] for name, (writes, _) in files.items() if "loping_vrald" in name)
    tail = "SELECT * FROM task_activities WHERE taskid=302000 AND activityid>=19 ORDER BY activityid"
    before = session([tail])
    if session(["START TRANSACTION", first, tail, "ROLLBACK"]) == before:
        raise RuntimeError("wrong fixture, first Vrald write made no change")
    boot("USE seed;\nSTART TRANSACTION;\n" + first +
         ";\nINSERT INTO task_activities SELECT * FROM task_activities WHERE taskid=302000 AND activityid=0;\n",
         "Duplicate entry")
    require(session([tail]), before, "interrupted two-write repair")
    print("injected second-write failure rolled back the first write")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path)
    parser.add_argument("--mariadbd", default=shutil.which("mariadbd"))
    parser.add_argument("--basedir", type=Path)
    args = parser.parse_args()
    if not args.mariadbd:
        parser.error("supply --mariadbd or add mariadbd to PATH")
    args.mariadbd = os.path.abspath(args.mariadbd)
    with tempfile.TemporaryDirectory() as tmp:
        exercise(args, Path(tmp))

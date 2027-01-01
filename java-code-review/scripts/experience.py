"""Private append-only Java review records. Python 3.9+, standard library only."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path.home() / ".java-review"
STORE = ROOT / "experience"
ENTRIES = STORE / "entries"
INDEX = STORE / "index.md"
EVALS = ROOT / "evals" / "personal-evals.json"
SKILL = Path(__file__).resolve().parents[1]


def entry_path(key):
    if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", key) or len(key) > 80:
        raise ValueError("invalid id")
    return ENTRIES / ("rule-" + key + ".json")


def valid_text(value):
    return isinstance(value, str) and value.strip()


def validate(item):
    if not isinstance(item, dict) or set(item) != {"id", "title", "signals", "body", "cases"}:
        raise ValueError("expected id, title, signals, body, cases")
    entry_path(item["id"])
    for field in ("title", "signals", "body"):
        if not valid_text(item[field]):
            raise ValueError("empty " + field)
    cases = item["cases"]
    if not isinstance(cases, dict) or set(cases) != {"defect", "safe", "unknown"}:
        raise ValueError("expected defect, safe, unknown")
    for case in cases.values():
        if not isinstance(case, dict) or set(case) != {"prompt", "expected"} or not all(map(valid_text, case.values())):
            raise ValueError("each case needs prompt and expected")
    return item


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def read(path):
    if path.is_symlink() or path.resolve().parent != ENTRIES.resolve():
        raise ValueError("unexpected record path")
    item = validate(json.loads(path.read_text(encoding="utf-8")))
    if entry_path(item["id"]) != path:
        raise ValueError("record filename mismatch")
    return item


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(text.encode("utf-8"))
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def writer():
    ROOT.mkdir(mode=0o700, exist_ok=True)
    # OS locks release on exit even if the agent is interrupted.
    with (ROOT / ".lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        for folder in (STORE, ENTRIES, EVALS.parent):
            folder.mkdir(mode=0o700, exist_ok=True)
        yield


def refresh(new):
    with writer():
        if INDEX.exists() and not INDEX.read_text(encoding="utf-8").startswith("# Personal Java review notes\n"):
            raise ValueError("unmanaged index; back up and migrate before writing")
        if EVALS.exists():
            previous = json.loads(EVALS.read_text(encoding="utf-8"))
            if not isinstance(previous, dict) or previous.get("store") != "private-v1":
                raise ValueError("unmanaged evals; back up and migrate before writing")
        records = [read(path) for path in sorted(ENTRIES.glob("rule-*.json"))]
        if new:
            path = entry_path(new["id"])
            if os.path.lexists(path):
                raise ValueError("id already exists; choose a new id for a supplement")
            atomic_write(path, dump(new))
            records.append(new)
        lines = ["# Personal Java review notes", ""]
        cases = []
        for item in sorted(records, key=lambda x: x["id"]):
            key = item["id"]
            label = " ".join((item["title"] + " — " + item["signals"]).split())
            lines.append(f"- [{key}](entries/{entry_path(key).name}) {label}")
            for kind, case in item["cases"].items():
                cases.append({"id": key + "/" + kind, "prompt": case["prompt"],
                              "expected_output": case["expected"], "files": []})
        atomic_write(INDEX, "\n".join(lines) + "\n")
        atomic_write(EVALS, dump({"store": "private-v1", "skill_name": "java-code-review", "evals": cases}))
        print(entry_path(new["id"]) if new else INDEX)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list")
    commands.add_parser("show").add_argument("id")
    commands.add_parser("save").add_argument("--confirmed", action="store_true", required=True)
    commands.add_parser("rebuild")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for path in (ROOT, STORE, ENTRIES, INDEX, EVALS.parent, EVALS, ROOT / ".lock"):
        if path.resolve() != Path.home().resolve() / path.relative_to(Path.home()) or path.is_symlink():
            raise ValueError("unexpected link in personal storage")
    if ROOT.resolve() in (SKILL, *SKILL.parents) or SKILL in ROOT.resolve().parents:
        raise ValueError("personal storage overlaps installation")
    if args.action == "list":
        print(INDEX.read_text(encoding="utf-8") if INDEX.exists() else "No personal index")
    elif args.action == "show":
        print(dump(read(entry_path(args.id))), end="")
    elif args.action == "save":
        refresh(validate(json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))))
    else:
        refresh(None)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))

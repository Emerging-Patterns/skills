#!/usr/bin/env python3
"""readme_versions_check.py <repo dir> <hub name>: does a release keep this README's versions right?

Runs release-please's generic updater (x-release-please-* markers, the first
version-looking text of each marked line) over README.md with a made-up next
version, then checks that
  1. the release config lists README.md as an extra file;
  2. every `<hub name>@X.Y.Z.0` names the manifest's version today and the next one after;
  3. nothing else changed: no address such as 127.0.0.1, no dependency's version;
  4. every other `<name>@<version>` is the one ez.toml or the sources name.
Prints one line per problem; exit status is their number."""
import json, pathlib, re, subprocess, sys

VERSION = re.compile(r"\d+\.\d+\.\d+(-[\w.]+)?(\+[-\w.]+)?")
INLINE = re.compile(r"x-release-please-(major|minor|patch|version-date|version|date)")
START = re.compile(r"x-release-please-start-(major|minor|patch|version-date|version|date)")
END = re.compile(r"x-release-please-end")
NEXT = "987.654.321"


def released(text):
    out, block = [], False
    for line in text.split("\n"):
        if INLINE.search(line):
            line = VERSION.sub(NEXT, line, count=1)
        elif block:
            line = VERSION.sub(NEXT, line, count=1)
            block = not END.search(line)
        elif START.search(line):
            block = True
        out.append(line)
    return out, block


def main():
    root, name = pathlib.Path(sys.argv[1]), sys.argv[2]
    text = (root / "README.md").read_text()
    cfg = json.loads((root / ".github/release-please-config.json").read_text())
    now = json.loads((root / ".github/release-please-manifest.json").read_text())["."]
    bad = []
    if "README.md" not in [e["path"] for e in cfg["packages"]["."].get("extra-files", [])]:
        bad.append("release-please-config.json does not list README.md")
    after, still_open = released(text)
    if still_open:
        bad.append("a block is never closed with x-release-please-end")
    own = re.compile(r"(?<![\w-])" + re.escape(name) + r"@([0-9][0-9.]*[0-9])")
    count = 0
    for n, (old, new) in enumerate(zip(text.split("\n"), after), 1):
        for v in own.findall(old):
            count += 1
            if v != now + ".0":
                bad.append(f"{n}: {name}@{v}, but the release is {now}")
        for v in own.findall(new):
            if v != NEXT + ".0":
                bad.append(f"{n}: not tracked: {old.strip()}")
        if old != new and old.replace(now, NEXT, 1) != new:
            bad.append(f"{n}: a release would rewrite something else: {new.strip()}")
    src = subprocess.run(["git", "grep", "-hoE", r"[a-z][a-z0-9-]*@[0-9][0-9.]*[0-9]", "--", "ez.toml", "*.bend"],
                         cwd=root, capture_output=True, text=True).stdout.split()
    for dep in sorted(set(re.findall(r"(?<![\w-])([a-z][a-z0-9-]*@[0-9]+(?:\.[0-9]+){3})", text))):
        if not dep.startswith(name + "@") and dep not in src:
            bad.append(f"{dep}: not what the sources use ({', '.join(sorted({s for s in src if s.split('@')[0] == dep.split('@')[0]})) or 'nothing'})")
    print(f"{root.name}: {name} {now}, {count} mentions, {len(bad)} problems")
    for b in bad:
        print("  " + b)
    return len(bad)


sys.exit(min(main(), 99))

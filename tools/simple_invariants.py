"""Check that a plain-language rewrite kept everything that must not change.

For each file in src-simple/ (or the files given), compare it with the file at
the same path in src/ and fail if any of these differ:

  * the YAML frontmatter               (exact)
  * the heading lines and their order  (exact)
  * fenced blocks: code, output, mermaid (exact, in order)
  * display maths $$...$$               (exact, in order)
  * inline maths $...$                  (same multiset; order may move)
  * {{macro}} references                (every original one still present)

Usage:
    python tools/simple_invariants.py                 # every file in src-simple/
    python tools/simple_invariants.py src-simple/part-01-mathematics/ch003-vectors.md
"""
import collections
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
SIMPLE = ROOT / "src-simple"

FM = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.S)
FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.S | re.M)
DISPLAY = re.compile(r"\$\$.*?\$\$[^\n]*", re.S)  # includes a trailing (eq:label)
INLINE = re.compile(r"(?<![\\$])\$(?!\$)(?:\\.|[^$\\\n]|\n(?!\s*\n))+?\$")
MACRO = re.compile(r"\{\{[^{}]+\}\}")
HEADING = re.compile(r"^#{1,6} .*$", re.M)
PAREN = re.compile(r"\\\(.*?\\\)|\\\[.*?\\\]", re.S)  # \( \) and \[ \] maths
ANCHOR = re.compile(r"\{#[^}]+\}|\(eq:[^)\s]+\)")  # {#tbl:..} captions, (eq:..) labels


def parts(text):
    fm = FM.match(text)
    front = fm.group(0) if fm else ""
    body = text[len(front):]
    fences = [m.group(0) for m in FENCE.finditer(body)]
    body = FENCE.sub("", body)
    display = DISPLAY.findall(body)
    body = DISPLAY.sub("", body)
    return {
        "frontmatter": front,
        "headings": HEADING.findall(body),
        "fences": fences,
        "display": display,
        "inline": collections.Counter(INLINE.findall(body)),
        "macros": collections.Counter(MACRO.findall(body)),
        "anchors": collections.Counter(ANCHOR.findall(body)),
        "paren_math": collections.Counter(PAREN.findall(body)),
    }


def compare(orig_path, new_path):
    a = parts(orig_path.read_text(encoding="utf-8"))
    b = parts(new_path.read_text(encoding="utf-8"))
    problems = []
    for key in ("frontmatter", "headings", "fences", "display"):
        if a[key] != b[key]:
            if isinstance(a[key], list):
                for i, (x, y) in enumerate(zip(a[key], b[key])):
                    if x != y:
                        problems.append(f"{key}[{i}] differs:\n    was: {x[:120]!r}\n    now: {y[:120]!r}")
                        break
                else:
                    problems.append(f"{key}: count {len(a[key])} -> {len(b[key])}")
            else:
                problems.append(f"{key} differs")
    if a["inline"] != b["inline"]:
        lost = a["inline"] - b["inline"]
        added = b["inline"] - a["inline"]
        if lost:
            problems.append(f"inline maths lost: {list(lost.elements())[:8]}")
        if added:
            problems.append(f"inline maths added/changed: {list(added.elements())[:8]}")
    if a["paren_math"] != b["paren_math"]:
        problems.append("\\( \\) / \\[ \\] maths differs")
    if a["anchors"] != b["anchors"]:
        problems.append(f"labels/anchors differ: lost {list((a['anchors'] - b['anchors']).elements())[:8]}, "
                        f"added {list((b['anchors'] - a['anchors']).elements())[:8]}")
    lost = a["macros"] - b["macros"]
    if lost:
        problems.append(f"macros dropped: {list(lost.elements())[:8]}")
    return problems


def main(argv):
    files = [pathlib.Path(p).resolve() for p in argv] or sorted(
        p for p in SIMPLE.rglob("*.md") if p.name != "STYLE.md")
    failed = 0
    for new in files:
        rel = new.relative_to(SIMPLE)
        orig = SRC / rel
        if not orig.is_file():
            print(f"  {rel}: no original at src/{rel}")
            failed += 1
            continue
        problems = compare(orig, new)
        status = "ok" if not problems else "FAILED"
        print(f"  {rel}: {status}")
        for p in problems:
            print("     " + p)
        failed += bool(problems)
    print(f"\nsimple_invariants: {len(files) - failed}/{len(files)} file(s) intact")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

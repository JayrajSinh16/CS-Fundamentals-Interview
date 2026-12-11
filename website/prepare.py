"""Copy the repository's Markdown into website/docs so MkDocs can build it.

MkDocs cannot use the repository root as its docs directory, so the
subject folders are copied into website/docs (git-ignored) before each
build. Run from anywhere: python website/prepare.py

The pages are written for GitHub, whose Markdown (CommonMark) accepts
2-space nested lists and lists that start right after a line of text.
Python-Markdown, which MkDocs uses, needs 4-space nesting and a blank line
before a list. normalize_lists() rewrites only the copies in website/docs
so the site renders lists the same way GitHub does; the source files are
never changed.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "website" / "docs"
FOLDERS = ["CN", "DBMS", "OOPS", "OS_COA", "REST_API", "System_Design"]
FILES = ["README.md", "CONTRIBUTING.md", "LICENSE"]

ITEM = re.compile(r"^( *)([-*+]|\d{1,9}[.)])( +|$)(.*)$")
FENCE = re.compile(r"^( *)(`{3,}|~{3,})")
INTERRUPT = re.compile(r"^(#{1,6}\s|\||>|<|`{3,}|~{3,}|(-{3,}|\*{3,}|_{3,})\s*$)")


def normalize_lists(text):
    out = []
    stack = []      # one entry per open list item: (source content column, depth)
    fence = None    # (marker, source indent, output indent) while inside a code fence
    prev = "blank"  # kind of the previous line: blank, item or text
    kinds = {}      # list type (ol/ul) last used at each depth
    for line in text.split("\n"):
        body = line.lstrip(" ")
        ind = len(line) - len(body)

        if fence:
            marker, src, dst = fence
            out.append(" " * dst + line[src:] if line[:src].strip() == "" else line)
            if body.startswith(marker) and body.strip() == body.strip()[0] * len(body.strip()):
                fence = None
            prev = "text"
            continue

        if not body:
            out.append("")
            prev = "blank"
            continue
        if not stack and not ITEM.match(line):
            kinds = {}

        item = ITEM.match(line)
        if item and not (stack == [] and ind >= 4):
            while stack and ind < stack[-1][0]:
                stack.pop()
            depth = len(stack)
            marker, gap, rest = item.group(2), item.group(3), item.group(4)
            kind = "ol" if marker[0].isdigit() else "ul"
            if prev == "text" or (prev == "item" and kinds.get(depth, kind) != kind):
                out.append("")  # Python-Markdown needs a blank line before a list, or between two lists
            kinds[depth] = kind
            content_col = ind + len(marker) + (len(gap) if 0 < len(gap) <= 4 else 1)
            marker = marker.replace(")", ".")  # Python-Markdown only understands "1." numbering
            out.append(" " * (4 * depth) + marker + " " + rest)
            stack.append((content_col, depth))
            prev = "item"
            continue

        if stack and ind < stack[-1][0] and INTERRUPT.match(body):
            stack = []  # a heading, table, rule, quote, HTML or fence outside the item ends the list
        if stack:
            if prev == "blank":
                while stack and ind < stack[-1][0]:
                    stack.pop()
            if stack:
                dst = 4 * (stack[-1][1] + 1)
                opening = FENCE.match(line)
                if opening:
                    fence = (opening.group(2), ind, dst)
                out.append(" " * dst + body)
                prev = "text"
                continue

        opening = FENCE.match(line)
        if opening:
            fence = (opening.group(2), ind, ind)
        if body.startswith("|") and prev == "text" and not out[-1].lstrip().startswith("|"):
            out.append("")  # Python-Markdown needs a blank line before a table
        out.append(line)
        prev = "text"
    return "\n".join(out)


def main():
    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir(parents=True)

    for name in FOLDERS:
        shutil.copytree(ROOT / name, DOCS / name)
    for name in FILES:
        shutil.copy2(ROOT / name, DOCS / name)
    shutil.copytree(ROOT / "website" / "static", DOCS, dirs_exist_ok=True)

    pages = list(DOCS.rglob("*.md"))
    for page in pages:
        page.write_text(normalize_lists(page.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Prepared {len(pages)} Markdown pages in {DOCS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

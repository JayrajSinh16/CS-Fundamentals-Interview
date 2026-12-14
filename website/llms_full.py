"""MkDocs hooks that publish the pages as plain Markdown for AI tools.

- Writes a Markdown copy of every page next to its HTML, at
  <page URL>index.html.md (the llms.txt convention for URLs ending in "/").
- Writes llms-full.txt: every page in one file, in llms.txt order.
- Adds a "Full text" section to llms.txt that points to both.

Relative links are rewritten to absolute page URLs, so the Markdown makes
sense on its own. Code blocks are left exactly as they are.
"""
import json
import posixpath
import re
from pathlib import Path

from hooks import ORDER, SECTIONS

LINK = re.compile(r"\]\((?![a-zA-Z][a-zA-Z0-9+.-]*:|#|/)([^)\s#]+)(#[^)\s]*)?(\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_pages = {}


def _absolute(markdown, page, files, site):
    """Rewrite relative links outside code blocks to absolute site URLs."""
    def repl(m):
        target, anchor, title = m.group(1), m.group(2) or "", m.group(3) or ""
        path = posixpath.normpath(posixpath.join(posixpath.dirname(page.file.src_uri), target))
        if path.startswith(".."):
            return m.group(0)
        linked = files.get_file_from_path(path) if path.endswith(".md") else None
        if linked and linked.page:
            url = linked.page.canonical_url
        elif path == ".":
            url = site
        else:
            url = site + path + ("/" if target.endswith("/") else "")
        return f"]({url}{anchor}{title})"

    out, fence = [], None
    for line in markdown.splitlines():
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
        elif m:
            fence = m.group(1)
        else:
            line = LINK.sub(repl, line)
        out.append(line)
    return "\n".join(out).strip() + "\n"


def on_page_markdown(markdown, page, config, files):
    _pages[page.file.src_uri] = (page, _absolute(markdown, page, files, config["site_url"]))
    return markdown


def _document(page, markdown):
    header = "\n".join([
        "---",
        f"title: {json.dumps(page.title, ensure_ascii=False)}",
        f"description: {json.dumps(page.meta.get('description', ''), ensure_ascii=False)}",
        f"source: {page.canonical_url}",
        "---",
        "",
    ])
    return header + markdown


def _section(src_uri):
    top = src_uri.split("/")[0]
    return top if top in SECTIONS else None


def on_post_build(config):
    site_dir = Path(config["site_dir"])
    site = config["site_url"]
    order = {folder: i for i, folder in enumerate(ORDER + [None])}
    pages = sorted(_pages.items(), key=lambda kv: (order[_section(kv[0])], kv[0]))

    full = [
        f"# {config['site_name']}: full text",
        "",
        f"> {config['site_description'].strip()}",
        "",
        f"Every page of {site} as Markdown, in the order of {site}llms.txt. "
        "Each page starts with its title, description and source URL.",
        "",
    ]
    for _, (page, markdown) in pages:
        doc = _document(page, markdown)
        target = site_dir / page.url / "index.html.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc, encoding="utf-8")
        full += [doc]
    (site_dir / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")

    llms = site_dir / "llms.txt"
    if llms.exists():
        size = (site_dir / "llms-full.txt").stat().st_size / 1_000_000
        llms.write_text(llms.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + "\n".join([
            "## Full text",
            "",
            f"- [All pages in one file]({site}llms-full.txt): every page as Markdown (about {size:.0f} MB)",
            f"- [Home page as Markdown]({site}index.html.md): every page has a Markdown version "
            f"at its URL plus `index.html.md`, for example {site}DBMS/acid-properties/index.html.md",
            "",
        ]), encoding="utf-8")
    _pages.clear()

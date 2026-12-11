"""MkDocs hooks that add search-engine and AI-friendly metadata.

- Gives each subject section a readable name and a sensible order.
- Sets a meta description for every page from its opening summary.
- Sets an SEO page title such as "TCP vs UDP - Computer Networks Interview Questions".
- Writes llms.txt (an index of every page for AI tools) into the built site.
"""
import re
from pathlib import Path

SECTIONS = {
    # folder: (navigation title, title used in <title> tags)
    "CN": ("Computer Networks", "Computer Networks"),
    "OS_COA": ("Operating Systems", "Operating Systems"),
    "DBMS": ("DBMS", "DBMS"),
    "OOPS": ("OOP & Java", "OOP & Java"),
    "System_Design": ("System Design", "System Design"),
    "REST_API": ("REST API", "REST API"),
}
ORDER = list(SECTIONS)
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍]")
_pages = []


def _clean(text):
    return re.sub(r"\s+", " ", EMOJI.sub("", text)).strip(" -:")


def _plain(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[*_`]", "", text)
    text = re.sub(r"^Brief:\s*", "", text.strip())
    return _clean(text)


def _summary(markdown):
    """First prose paragraph after the title, ignoring headings, lists, tables and code."""
    para, fence = [], False
    for line in markdown.splitlines():
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            if para:
                break
            continue
        if fence:
            continue
        if not s:
            if para:
                break
            continue
        if s.startswith("#") or s.startswith("|") or s.startswith("---") or s.startswith("[!["):
            if para:
                break
            continue
        if re.match(r"([-*+]|\d+\.)\s", s):
            if para:
                break
            continue
        para.append(s.lstrip("> ").strip())
    text = _plain(" ".join(para))
    if len(text) > 160:
        text = text[:157].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return text


def _section(page):
    top = page.file.src_uri.split("/")[0]
    return top if top in SECTIONS else None


def on_nav(nav, config, files):
    sections = {}
    others = []
    for item in nav.items:
        if item.is_section:
            for folder, (title, _) in SECTIONS.items():
                if item.title.replace(" ", "_").lower() == folder.lower():
                    item.title = title
                    sections[folder] = item
                    break
            else:
                others.append(item)
        else:
            others.append(item)
    home = [i for i in others if getattr(i, "is_homepage", False)]
    rest = [i for i in others if i not in home]
    nav.items = home + [sections[f] for f in ORDER if f in sections] + rest
    return nav


def on_page_markdown(markdown, page, config, files):
    if not page.meta.get("description"):
        summary = _summary(markdown)
        if summary:
            page.meta["description"] = summary
    return markdown


def on_page_content(html, page, config, files):
    title = _clean(page.title or "")
    folder = _section(page)
    if page.is_homepage:
        seo = "CS Fundamentals Interview Questions & Answers - Networks, OS, DBMS, OOP, System Design"
        title = "Home"
    elif folder and page.file.src_uri.count("/") == 1 and page.file.name in ("README", "index"):
        seo = f"{SECTIONS[folder][1]} Interview Questions & Notes"
        title = SECTIONS[folder][0]
    elif folder:
        seo = f"{title} - {SECTIONS[folder][1]} Interview Questions"
    else:
        seo = f"{title} - {config['site_name']}"
    page.meta["seo_title"] = seo
    page.title = title  # navigation label without emojis
    if not page.meta.get("description"):
        page.meta["description"] = f"{title}: concepts and examples for technical interviews."
    _pages.append((folder, page.file.src_uri, title, page.canonical_url, page.meta["description"]))
    return html


def on_post_build(config):
    lines = [
        f"# {config['site_name']}",
        "",
        f"> {config['site_description'].strip()}",
        "",
        "Each page explains one topic. Computer Networks, Operating Systems, DBMS, OOP and System Design pages "
        "include interview questions with model answers.",
        "",
    ]
    for folder in ORDER + [None]:
        entries = sorted(p for p in _pages if p[0] == folder)
        if not entries:
            continue
        lines += [f"## {SECTIONS[folder][0] if folder else 'About'}", ""]
        lines += [f"- [{t}]({url}): {desc}" for _, _, t, url, desc in entries]
        lines.append("")
    Path(config["site_dir"], "llms.txt").write_text("\n".join(lines), encoding="utf-8")
    _pages.clear()

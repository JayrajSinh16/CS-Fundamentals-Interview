# Website

The repository's Markdown is published as a searchable website at
<https://jayrajsinh16.github.io/CS-Fundamentals-Interview/>, built with
[MkDocs Material](https://squidfunk.github.io/mkdocs-material/) and deployed by
`.github/workflows/website.yml` on every push to `main`. Pull requests run the
same build (with `--strict`, so broken links and `#anchors` between pages fail the check) without deploying.

Topic pages are edited in their subject folders as usual; nothing in this
folder needs to change when you add or edit a page.

| File | Purpose |
|------|---------|
| `mkdocs.yml` | Site configuration: theme, navigation features, Markdown extensions |
| `checks/mermaid.mjs` | Parses every Mermaid diagram with the Mermaid version the site uses; run by `.github/workflows/content-checks.yml`, which also checks links to other websites weekly |
| `prepare.py` | Copies the subject folders into `website/docs/` and adjusts list and table spacing so pages render as they do on GitHub (the source files are not changed) |
| `hooks.py` | Section names and order, per-page SEO titles and meta descriptions, last-updated dates from git (shown on each page and used in `sitemap.xml`), structured data (breadcrumbs, article dates, site name), and `llms.txt` |
| `overrides/main.html` | `<title>`, Open Graph / Twitter card tags and the JSON-LD structured data |
| `static/` | Files copied into the site as-is: the social preview image and the IndexNow key file |
| `indexnow.py` | After each deploy, tells Bing and other IndexNow search engines which pages changed |
| `llms_full.py` | Publishes the pages as Markdown for AI tools: a copy of each page at `<page URL>index.html.md`, all pages in `llms-full.txt`, and links to both in `llms.txt` |

## Preview locally

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r website/requirements.txt
python website/prepare.py
mkdocs serve -f website/mkdocs.yml   # http://127.0.0.1:8000/CS-Fundamentals-Interview/
```

Run `python website/prepare.py` again after editing pages; `website/docs/` and
`website/site/` are generated and git-ignored.

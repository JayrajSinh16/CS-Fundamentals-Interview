"""Tell search engines which pages changed, using IndexNow.

IndexNow is supported by Bing (whose index also feeds Copilot and other AI
search tools), Yandex, Seznam and Naver. Google does not use it; for Google,
submit sitemap.xml in Search Console.

    python website/indexnow.py CN/arp.md README.md   # pages for these source files
    python website/indexnow.py --all                 # every page

The key is the name of the one 32-character .txt file in website/static/. The
site publishes it at SITE_URL/<key>.txt, and search engines fetch it to check
that a request comes from the site's owner. A key that lives under the
/CS-Fundamentals-Interview/ path can only vouch for URLs under that path, so
every request names the key file's location explicitly.

Failures are reported as warnings and never fail the workflow: notifying
search engines is a courtesy, not part of publishing the site.
"""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://jayrajsinh16.github.io/CS-Fundamentals-Interview/"
HOST = "jayrajsinh16.github.io"
ENDPOINT = "https://api.indexnow.org/indexnow"
FOLDERS = ["CN", "DBMS", "OOPS", "OS_COA", "REST_API", "System_Design"]


def find_key():
    keys = [p.stem for p in (ROOT / "website" / "static").glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1:
        sys.exit(f"expected exactly one IndexNow key file in website/static/, found {len(keys)}")
    return keys[0]


def page_url(path):
    """Return the site URL for a source Markdown file, or None if it isn't a page."""
    parts = Path(path).parts
    if not path.endswith(".md"):
        return None
    if parts == ("README.md",):
        return SITE_URL
    if parts == ("CONTRIBUTING.md",):
        return SITE_URL + "CONTRIBUTING/"
    if len(parts) != 2 or parts[0] not in FOLDERS:
        return None
    if parts[1] == "README.md":
        return f"{SITE_URL}{parts[0]}/"
    return f"{SITE_URL}{parts[0]}/{Path(parts[1]).stem}/"


def all_pages():
    files = ["README.md", "CONTRIBUTING.md"]
    for folder in FOLDERS:
        files += [f"{folder}/{p.name}" for p in sorted((ROOT / folder).glob("*.md"))]
    return files


def main(args):
    files = all_pages() if args == ["--all"] else args
    urls = sorted({u for u in map(page_url, files) if u})
    if not urls:
        print("No site pages changed; nothing to submit.")
        return
    key = find_key()
    body = json.dumps({"host": HOST, "key": key, "keyLocation": f"{SITE_URL}{key}.txt", "urlList": urls}).encode()
    request = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            print(f"IndexNow accepted {len(urls)} URL(s): HTTP {response.status}")
    except urllib.error.HTTPError as error:
        print(f"::warning::IndexNow rejected {len(urls)} URL(s): HTTP {error.code} {error.reason}")
    except urllib.error.URLError as error:
        print(f"::warning::Could not reach IndexNow: {error.reason}")
    for url in urls[:20]:
        print(f"  {url}")
    if len(urls) > 20:
        print(f"  ... and {len(urls) - 20} more")


if __name__ == "__main__":
    main(sys.argv[1:])

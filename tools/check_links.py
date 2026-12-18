"""Check every link on the built page: each web address answers 200 (after redirects), and each #anchor names an
element on the page. The canonical address is left out (it answers once the page is live), and LinkedIn, which
answers scripts with 999, is listed apart.

    python3 tools/check_links.py            # reads docs/index.html
    python3 tools/check_links.py other.html

Exits 1 if any link fails. Fetches each address once, with a GET (some hosts refuse HEAD).
"""
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "link" and a.get("rel") == "canonical":
            return  # the page's own address, which answers once the page is live
        for k in ("href", "src"):
            if a.get(k) and tag in ("a", "link", "script", "img"):
                self.hrefs.append(a[k])


def status(url):
    req = urllib.request.Request(url, headers={"User-Agent": "check-links/1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # noqa: BLE001 - report any failure as the link's result
        return f"error: {e}"


def main():
    page = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "docs" / "index.html")
    p = Links()
    p.feed(page.read_text())
    bad = 0
    web = sorted({h for h in p.hrefs if h.startswith(("http://", "https://"))})
    anchors = sorted({h for h in p.hrefs if h.startswith("#")})
    local = sorted({h.split("?")[0] for h in p.hrefs if not h.startswith(("http://", "https://", "#", "mailto:"))})
    walled = 0
    with ThreadPoolExecutor(8) as ex:
        for url, s in zip(web, ex.map(status, web)):
            if s == 999 and "linkedin.com/" in url:
                # LinkedIn answers scripts and signed-out browsers with 999 and a sign-in wall
                print(f"{s}  {url}  (LinkedIn's sign-in wall; open it in a signed-in browser)")
                walled += 1
                continue
            print(f"{s}  {url}")
            bad += s != 200
    for h in anchors:
        ok = h[1:] in p.ids
        print(f"{'ok ' if ok else 'MISSING'}  {h}")
        bad += not ok
    for h in local:
        ok = (page.parent / h).exists()
        print(f"{'ok ' if ok else 'MISSING'}  {h}")
        bad += not ok
    print(f"{len(web)} addresses, {len(anchors)} anchors, {len(local)} files: "
          f"{'all answer' if not bad else f'{bad} failed'}"
          f"{f', {walled} behind LinkedIn' + chr(39) + 's sign-in wall' if walled else ''}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

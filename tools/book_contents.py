"""Print a book's studies, read from its title page, as TOML for shelf.toml.

    python3 tools/book_contents.py https://ryanjosephkamp.github.io/deep-learning-studies/

Reads the book's contents list (each study's numeral, title, subtitle, summary, and page) and its thumb
index (each study's day and night ink), and prints one [[books.studies]] block per study, ready to paste
under the book's [[books]] entry. Works on books whose title page lists its studies in a section.contents, as
the course books do; for any other book, write the studies by hand or leave them out. Fetches only the page named;
writes nothing.
"""
import sys
import urllib.request
from html.parser import HTMLParser


class Contents(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.studies, self.inks, self.title = [], {}, ""
        self.in_contents = self.in_title = False
        self.field = None  # "no", "name", or "sum" while inside that span
        self.in_em = False
        self.depth = 0  # nesting inside section.contents

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if tag == "title":
            self.in_title = True
        if tag == "section" and "contents" in cls:
            self.in_contents, self.depth = True, 0
        if self.in_contents and tag == "section":
            self.depth += 1
        # the thumb index: each chapter tab carries its inks inline
        if tag == "a" and a.get("data-flag") and "sec" not in cls and a.get("href", "").endswith("index.html"):
            style = dict(
                p.split(":", 1) for p in (a.get("style") or "").replace(" ", "").split(";") if ":" in p
            )
            if "--c" in style and style["--c"].startswith("#"):
                self.inks[a["href"]] = (style["--c"], style.get("--c-night", style["--c"]))
        if not self.in_contents:
            return
        if tag == "a" and a.get("href"):
            self.studies.append({"href": a["href"], "no": "", "em": "", "name": "", "sum": ""})
        elif tag == "span" and self.studies and cls and cls[0] in ("no", "name", "sum"):
            self.field = cls[0]
        elif tag == "em" and self.field == "name":
            self.in_em = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if self.in_contents and tag == "section":
            self.depth -= 1
            if self.depth == 0:
                self.in_contents = False
        if tag == "span":
            self.field = None
        if tag == "em":
            self.in_em = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.field and self.studies:
            s = self.studies[-1]
            s[self.field] += data
            if self.in_em:
                s["em"] += data


def q(s):
    return '"' + " ".join(s.split()).replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    url = sys.argv[1].rstrip("/") + "/"
    req = urllib.request.Request(url, headers={"User-Agent": "book-contents/1"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    p = Contents()
    p.feed(page)
    if not p.studies:
        sys.exit(f"No contents list (section.contents) found at {url}")
    print(f"# {len(p.studies)} studies read from {url} ({' '.join(p.title.split())})")
    for s in p.studies:
        name = " ".join(s["name"].split())
        title = " ".join(s["em"].split()) or name
        sub = name[len(title):].lstrip(" :").strip() if name.startswith(title) else ""
        day, night = p.inks.get(s["href"], ("", ""))
        path = s["href"][: -len("index.html")] if s["href"].endswith("index.html") else s["href"]
        print()
        print("  [[books.studies]]")
        print(f"  numeral = {q(s['no'].rstrip('.'))}")
        print(f"  title = {q(title)}")
        if sub:
            print(f"  subtitle = {q(sub)}")
        print(f"  summary = {q(s['sum'])}")
        print(f"  path = {q(path)}")
        if day:
            print(f"  ink = {q(day)}")
            print(f"  ink_night = {q(night)}")


if __name__ == "__main__":
    main()

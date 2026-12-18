"""Build the course books' front door from courses.toml.

    python3 build.py                  # writes docs/ (what GitHub Pages serves)
    python3 build.py --out /tmp/hub   # writes somewhere else
    python3 build.py --books-base http://localhost:8790/
                                      # points every book link at another host, to try the page turn locally

One page: a title page with the books standing on a shelf, then one entry per course with its book and its
studies, then the footer and the credit row. The build checks the course file before it writes anything:
every field it needs, ids, colors, seasons, and each ink's contrast on the page's paper.
"""
import argparse
import hashlib
import html
import re
import shutil
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = lambda s: html.escape(str(s), quote=True)
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
SEASONS = {"winter": 0, "spring": 1, "summer": 2, "fall": 3}
FACES = {"science-book", "monograph", "specimen", "plain"}
# the page's paper by day and by night (assets/hub.css, :root), for the contrast checks
PAPER = {"day": "#f2ebdc", "night": "#121417"}
RUBRIC = {"day": "#b8321a", "night": "#ff7a52"}
WORDS = "no one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
        "seventeen eighteen nineteen twenty".split()
SPINE_HEIGHTS = ["100%", "92%", "96%", "89%", "98%"]  # a shelf of books isn't one height
UNIT0 = 8  # a spine's thickness: eight units, and one more for each study


def fail(msg):
    sys.exit(f"courses.toml: {msg}")


def words(n):
    return WORDS[n] if n < len(WORDS) else f"{n:,}"


def luminance(hex_):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def season_key(c):
    m = re.fullmatch(r"(Winter|Spring|Summer|Fall) (\d{4})", c["season"])
    if not m:
        fail(f'{c["id"]}: season "{c["season"]}" should read like "Fall 2025"')
    return (int(m[2]), SEASONS[m[1].lower()])


def check(data):
    for k in ("title", "subtitle", "school", "author", "description", "how_to", "site_url", "preview"):
        if k not in data:
            fail(f"missing {k}")
    courses = data.get("courses") or fail("no [[courses]]")
    seen = set()
    for c in courses:
        for k in ("id", "code", "name", "season", "covered", "book", "book_url", "ink", "ink_night", "spine", "studies"):
            if not c.get(k):
                fail(f'{c.get("id", c.get("name", "a course"))}: missing {k}')
        if not re.fullmatch(r"[a-z0-9-]+", c["id"]) or c["id"] in seen or c["id"] in ("top", "courses", "main"):
            fail(f'{c["id"]}: an id is lowercase letters, digits, and hyphens, used once')
        seen.add(c["id"])
        if not c["book_url"].endswith("/"):
            fail(f'{c["id"]}: book_url should end in /')
        season_key(c)
        sp = c["spine"]
        if sp.get("face", "plain") not in FACES:
            fail(f'{c["id"]}: spine face is one of {", ".join(sorted(FACES))}')
        for k in ("paper", "paper_night", "ink", "ink_night", "title", "title_night"):
            if not HEX.match(sp.get(k, "")):
                fail(f'{c["id"]}: spine {k} should be a color like #1b1714')
        # the spine's title is text on the spine's paper: at least 4.5:1 in both printings
        for p, t in (("paper", "title"), ("paper_night", "title_night")):
            if contrast(sp[p], sp[t]) < 4.5:
                fail(f'{c["id"]}: spine {t} on {p} is {contrast(sp[p], sp[t]):.2f}:1, below 4.5:1')
        # the course's tab in the thumb index: at least 3:1 on the page's paper
        for k, side in (("ink", "day"), ("ink_night", "night")):
            if not HEX.match(c[k]):
                fail(f'{c["id"]}: {k} should be a color like #c0532e')
            if contrast(c[k], PAPER[side]) < 3:
                fail(f'{c["id"]}: {k} is {contrast(c[k], PAPER[side]):.2f}:1 on the {side} paper, below 3:1')
        for s in c["studies"]:
            for k in ("numeral", "title", "summary", "path"):
                if not s.get(k):
                    fail(f'{c["id"]}: a study is missing {k}')
    return sorted(courses, key=season_key)


def stamp(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def ink_or_rubric(s, side, notes):
    """A study's numeral in its own ink where that ink reads on the page's paper (3:1), else in the rubric."""
    ink = s.get("ink" if side == "day" else "ink_night") or s.get("ink")
    if ink and HEX.match(ink) and contrast(ink, PAPER[side]) >= 3:
        return ink
    if ink:
        notes.append(f'{s["title"]}: {side} ink {ink} reads {contrast(ink, PAPER[side]):.2f}:1, set in the rubric')
    return RUBRIC[side]


def bands(c):
    """The spine's headband: one stripe per study, in the inks its book gives the study's thumb-index tab."""
    def grad(side):
        inks = [s.get("ink" if side == "day" else "ink_night") or s.get("ink") or c["ink"] for s in c["studies"]]
        n = len(inks)
        stops = ", ".join(f"{k} {i * 100 / n:.3f}% {(i + 1) * 100 / n:.3f}%" for i, k in enumerate(inks))
        return f"linear-gradient(90deg, {stops})"
    return grad("day"), grad("night")


def build(data, out, books_base=None):
    courses = check(data)
    notes = []

    def book_href(c, rest=""):
        url = c["book_url"] + rest
        if books_base:
            url = re.sub(r"^https://ryanjosephkamp\.github\.io/", books_base, url)
        return url

    # assets, each with a content stamp on its address
    if out.exists():
        shutil.rmtree(out)
    (out / "assets" / "fonts").mkdir(parents=True)
    for f in sorted((HERE / "assets" / "fonts").iterdir()):
        shutil.copy2(f, out / "assets" / "fonts" / f.name)
    v = {}
    for name in ("hub.css", "hub.js", "thumb-index.css", "thumb-index.js"):
        shutil.copy2(HERE / "assets" / name, out / "assets" / name)
        v[name] = stamp(HERE / "assets" / name)
    credit = (HERE / "assets" / "credit.html").read_text().strip()

    n_studies = sum(len(c["studies"]) for c in courses)
    first, last = courses[0]["season"].lower(), courses[-1]["season"].lower()
    span = f"in {first}" if first == last else f"from {first} to {last}"
    tally = (f"{words(len(courses)).capitalize()} course{'s' * (len(courses) != 1)}, "
             f"{words(n_studies)} stud{'ies' if n_studies != 1 else 'y'}, {span}.")
    units = sum(UNIT0 + len(c["studies"]) for c in courses)

    # the shelf
    spines = []
    for i, c in enumerate(courses):
        sp, n = c["spine"], len(c["studies"])
        day, night = bands(c)
        height = sp.get("height") or SPINE_HEIGHTS[i % len(SPINE_HEIGHTS)]
        style = (f'--sp-paper:{sp["paper"]};--sp-paper-n:{sp["paper_night"]};'
                 f'--sp-ink:{sp["ink"]};--sp-ink-n:{sp["ink_night"]};--sp-title:{sp["title"]};'
                 f'--sp-title-n:{sp["title_night"]};--sp-band:{day};--sp-band-n:{night}')
        label = (f'{c["book"]}: {c["code"]} {c["name"]}, {c["season"].lower()}, '
                 f'{words(n)} stud{"ies" if n != 1 else "y"}. Go to the course.')
        spines.append(
            f'<li style="--u:{UNIT0 + n};--h:{height}"><a class="spine face-{sp.get("face", "plain")}" href="#{c["id"]}" style="{E(style)}" '
            f'aria-label="{E(label)}"><span class="sp-band"></span><span class="sp-title"><span class="sp-t">{E(sp.get("words") or c["name"])}</span></span>'
            f'<span class="sp-foot">{E(c["code"])}</span></a></li>')

    # the courses
    blocks = []
    for c in courses:
        sp, n = c["spine"], len(c["studies"])
        day, night = bands(c)
        rows = []
        for s in c["studies"]:
            ink_d, ink_n = ink_or_rubric(s, "day", notes), ink_or_rubric(s, "night", notes)
            sub = f': {E(s["subtitle"])}' if s.get("subtitle") else ""
            rows.append(
                f'<li><a href="{E(book_href(c, s["path"]))}" style="--n:{ink_d};--n-night:{ink_n}">'
                f'<span class="no">{E(s["numeral"])}.</span>'
                f'<span class="name"><em>{E(s["title"])}</em>{sub}</span>'
                f'<span class="sum">{E(s["summary"])}</span></a></li>')
        more = []
        if c.get("repo_url"):
            more.append(f'<a href="{E(c["repo_url"])}">The code on GitHub</a>')
        if c.get("post_url"):
            more.append(f'<a href="{E(c["post_url"])}">The short version on the blog</a>')
        style = (f'--sp-paper:{sp["paper"]};--sp-paper-n:{sp["paper_night"]};--sp-title:{sp["title"]};'
                 f'--sp-title-n:{sp["title_night"]};--sp-band:{day};--sp-band-n:{night}')
        blocks.append(f'''<section class="course" id="{c["id"]}" aria-labelledby="{c["id"]}-h">
<div class="c-head">
<p class="kicker">{E(c["code"])} · {E(c["season"])}</p>
<h3 id="{c["id"]}-h">{E(c["name"])}</h3>
<p class="covered">{E(c["covered"])}</p>
<a class="book face-{sp.get("face", "plain")}" href="{E(book_href(c))}" style="{E(style)}"><span class="b-spine" aria-hidden="true"></span><span class="b-text"><span class="b-title">{E(c["book"])}</span><span class="b-open">Open the book · {words(n)} stud{"ies" if n != 1 else "y"}</span></span></a>
{('<p class="more">' + "".join(more) + "</p>") if more else ""}
</div>
<ol class="studies" aria-label="Studies in {E(c["book"])}">
{chr(10).join(rows)}
</ol>
</section>''')

    tabs = ['<a href="#top" style="--c:var(--ink-2)" aria-label="The shelf" data-flag="The shelf"></a>']
    for c in courses:
        tabs.append(f'<a href="#{c["id"]}" data-sec="{c["id"]}" style="--c:{c["ink"]};--c-night:{c["ink_night"]}" '
                    f'aria-label="{E(c["name"])}, {E(c["code"])}" data-flag="{E(c["code"])} · {E(c["name"])}"></a>')

    robots = '<meta name="robots" content="noindex, nofollow">\n' if data["preview"] else ""
    foot_nav = ['<a href="#courses">The courses</a>']
    if data.get("repo_url"):
        foot_nav.append(f'<a href="{E(data["repo_url"])}">The repository on GitHub</a>')
    page = f'''<!DOCTYPE html>
<html lang="en" data-leaf="-1">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{robots}<title>{E(data["title"])}</title>
<meta name="description" content="{E(data["description"])}">
<link rel="canonical" href="{E(data["site_url"])}">
<meta property="og:type" content="website">
<meta property="og:title" content="{E(data["title"])}">
<meta property="og:description" content="{E(data["description"])}">
<meta property="og:url" content="{E(data["site_url"])}">
<meta name="color-scheme" content="light dark">
<meta name="books" content="{E(" ".join(re.sub(r"^https?://[^/]+", "", book_href(c)) for c in courses))}">
<link rel="preload" href="assets/fonts/gravitas-one.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/old-standard-400.woff2" as="font" type="font/woff2" crossorigin>
<script src="assets/hub.js?v={v["hub.js"]}"></script>
<link rel="stylesheet" href="assets/hub.css?v={v["hub.css"]}">
<link rel="stylesheet" href="assets/thumb-index.css?v={v["thumb-index.css"]}">
<script src="assets/thumb-index.js?v={v["thumb-index.js"]}" defer></script>
</head>
<body>
<a class="skip" href="#courses">Skip to the courses</a>
<header class="head"><a class="brand" href="#top">{E(data["title"])}</a>
<nav aria-label="Page"><a href="#courses">Courses</a><button class="mode" type="button">◐</button></nav></header>
<nav class="thumb-index" aria-label="Thumb index">{"".join(tabs)}</nav>
<main id="top">
<section class="title-page" aria-labelledby="title">
<div class="tp-text">
<p class="kicker">{E(data["school"])}</p>
<h1 class="t" id="title">{E(data["title"])}</h1>
<p class="sub">{E(data["subtitle"])}</p>
<p class="by">by {E(data["author"])}</p>
<div class="rule" aria-hidden="true"></div>
</div>
<div class="shelf-wrap">
<ul class="shelf" aria-label="The course books" style="--units:{units}">
{chr(10).join(spines)}
</ul>
<div class="plank" aria-hidden="true"></div>
</div>
<div class="tp-foot">
<p class="tally">{E(tally)}</p>
<p class="pencil how">{E(data["how_to"])}</p>
</div>
</section>
<section class="courses" id="courses" aria-labelledby="courses-h">
<h2 id="courses-h">The courses</h2>
{chr(10).join(blocks)}
</section>
</main>
<footer class="foot"><div class="foot-inner">
<p class="foot-title">{E(data["title"])}</p>
<nav aria-label="This page">{"".join(foot_nav)}</nav>
<p class="fine">Each course book is its own site and repository; its footer gives its license, and each study credits its data.</p>
{credit}
</div></footer>
</body>
</html>
'''
    (out / "index.html").write_text(page)
    (out / ".nojekyll").write_text("")
    return courses, n_studies, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--courses", default=HERE / "courses.toml", type=Path)
    ap.add_argument("--out", default=HERE / "docs", type=Path)
    ap.add_argument("--books-base", help="replace https://ryanjosephkamp.github.io/ in book links (local tries only)")
    a = ap.parse_args()
    data = tomllib.loads(a.courses.read_text())
    courses, n, notes = build(data, a.out.resolve(), a.books_base)
    for note in notes:
        print("note:", note)
    print(f"Wrote {a.out}/index.html: {len(courses)} courses, {n} studies"
          f"{' (preview: noindex)' if data['preview'] else ''}.")


if __name__ == "__main__":
    main()

"""Build a bookshelf page from shelf.toml.

    python3 build.py                          # writes docs/ (what GitHub Pages serves)
    python3 build.py --out /tmp/shelf         # writes somewhere else
    python3 build.py --config other.toml      # builds another shelf with the same kit
    python3 build.py --palette bookcloth      # tries another palette (palettes.toml) without editing shelf.toml
    python3 build.py --palettes all           # a preview page with a switch between palettes (never indexed)
    python3 build.py --books-base http://localhost:8790/
                                              # points every book link at another host, to try the page turn

One page: a title page with the books standing on a shelf, then one entry per book with its studies, then the
footer and the credit row. The build checks the shelf and its palette before it writes anything: every field it
needs, ids, dates, colors, and each color's contrast where it is read.
"""
import argparse
import hashlib
import html
import json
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
# the page's paper, red, and second ink by day and by night (assets/hub.css, :root), for the contrast checks
PAPER = {"day": "#f2ebdc", "night": "#121417"}
RUBRIC = {"day": "#b8321a", "night": "#ff7a52"}
INK2 = {"day": "#594f43", "night": "#b3ab9b"}
LETTERING_ELSE = ("#1b1714", "#f4efe4")  # a spine's lettering where the palette's doesn't read on a book's own color
WORDS = "no one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
        "seventeen eighteen nineteen twenty".split()
SPINE_HEIGHTS = ["100%", "92%", "96%", "89%", "98%"]  # a shelf of books isn't one height
UNIT0 = 8  # a spine's thickness: eight units, and one more for each study
NAME = "shelf.toml"


def fail(msg):
    sys.exit(f"{NAME}: {msg}")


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


def mix(a, b, t):
    """a moved toward b by t (0 to 1)."""
    ca, cb = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def legible(color, side, target):
    """The color, darkened by day or lightened by night until it reads at the target contrast on that paper."""
    toward = "#000000" if side == "day" else "#ffffff"
    for k in range(21):
        c = mix(color, toward, k * 0.05)
        if contrast(c, PAPER[side]) >= target:
            return c
    return c


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def season_key(b):
    s = b.get("season", "")
    if not s:
        return None
    m = re.fullmatch(r"(?:(Winter|Spring|Summer|Fall) )?(\d{4})", s)
    if not m:
        fail(f'{b["id"]}: season "{s}" should read like "Fall 2025" or "2025"')
    return (int(m[2]), SEASONS[m[1].lower()] if m[1] else -1)


def vocabulary(data):
    """What the page calls the books on its shelf and what's in them: courses and studies unless [words] says."""
    w = {"one": "course", "many": "courses", "study": "study", "studies": "studies"} | (data.get("words") or {})
    for k, v in w.items():
        if not isinstance(v, str) or not re.fullmatch(r"[a-z][a-z -]*", v):
            fail(f"words.{k} is a lowercase word, like course")
    w["anchor"] = slug(w["many"])
    w["of"] = lambda n: w["study"] if n == 1 else w["studies"]
    return w


def unfilled(x, where=""):
    """The first value a starter file marks FILL and nobody has filled in yet."""
    if isinstance(x, str):
        return where if x.startswith("FILL") else None
    items = x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()
    for k, v in items:
        hit = unfilled(v, f"{where}.{k}" if where else str(k))
        if hit:
            return hit
    return None


def check(data, w):
    hole = unfilled(data)
    if hole:
        fail(f"{hole} still says FILL")
    for k in ("title", "author", "description", "site_url"):
        if not data.get(k):
            fail(f"missing {k}")
    if not isinstance(data.get("preview", False), bool):
        fail("preview is true or false")
    books = data.get("books") or fail("no [[books]] entries")
    seen = set()
    for b in books:
        if not b.get("title"):
            fail("a book is missing its title")
        b.setdefault("id", slug(b["title"]))
        if not b.get("link"):
            fail(f'{b["id"]}: missing link (the book\'s address)')
        if not re.fullmatch(r"[a-z0-9-]+", b["id"]) or b["id"] in seen or b["id"] in ("top", "main", w["anchor"]):
            fail(f'{b["id"]}: an id is lowercase letters, digits, and hyphens, used once')
        seen.add(b["id"])
        if not b["link"].endswith("/"):
            fail(f'{b["id"]}: link should end in /')
        season_key(b)
        if b.get("face", "science-book") not in FACES:
            fail(f'{b["id"]}: face is one of {", ".join(sorted(FACES))}')
        if "color" in b and not HEX.match(b["color"]):
            fail(f'{b["id"]}: color should be like #5a2a27')
        for s in b.get("studies", []):
            for k in ("numeral", "title", "summary", "path"):
                if not s.get(k):
                    fail(f'{b["id"]}: a {w["study"]} is missing {k}')
    if data.get("order", "season") not in ("season", "file"):
        fail('order is "season" (oldest first, undated last) or "file"')
    if data.get("order", "season") == "file":
        return list(books)
    dated = sorted((b for b in books if season_key(b)), key=season_key)
    return dated + [b for b in books if not season_key(b)]


def stamp(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def band(*colors):
    """The spine's headband: a run of stripes, one per color."""
    n = len(colors)
    return "linear-gradient(90deg, " + ", ".join(
        f"{k} {i * 100 / n:.3f}% {(i + 1) * 100 / n:.3f}%" for i, k in enumerate(colors)) + ")"


def printings(b, notes):
    """Each book in its own printing ([books.printing]), its band and numerals in its studies' inks."""
    p = b.get("printing") or fail(f'{b["id"]}: the printings palette needs a [books.printing] table')
    for k in ("paper", "paper_night", "ink", "ink_night", "title", "title_night", "tab", "tab_night"):
        if not HEX.match(p.get(k, "")):
            fail(f'{b["id"]}: printing {k} should be a color like #1b1714')
    for pk, tk in (("paper", "title"), ("paper_night", "title_night")):
        if contrast(p[pk], p[tk]) < 4.5:
            fail(f'{b["id"]}: printing {tk} on {pk} is {contrast(p[pk], p[tk]):.2f}:1, below 4.5:1')
    for k, side in (("tab", "day"), ("tab_night", "night")):
        if contrast(p[k], PAPER[side]) < 3:
            fail(f'{b["id"]}: printing {k} is {contrast(p[k], PAPER[side]):.2f}:1 on the {side} paper, below 3:1')

    def ink(s, side):
        k = s.get("ink" if side == "day" else "ink_night") or s.get("ink")
        if k and HEX.match(k) and contrast(k, PAPER[side]) >= 3:
            return k
        if k:
            notes.append(f'{s["title"]}: {side} ink {k} reads {contrast(k, PAPER[side]):.2f}:1, set in the red')
        return RUBRIC[side]

    studies = b.get("studies", [])
    inks = lambda side: [s.get("ink" if side == "day" else "ink_night") or s.get("ink") or p["tab"] for s in studies]
    return {"paper": p["paper"], "paper_n": p["paper_night"], "ink": p["ink"], "ink_n": p["ink_night"],
            "title": p["title"], "title_n": p["title_night"],
            "band": band(*(inks("day") or [p["tab"]])), "band_n": band(*(inks("night") or [p["tab_night"]])),
            "tab": p["tab"], "tab_n": p["tab_night"], "nums": [(ink(s, "day"), ink(s, "night")) for s in studies]}


def dyed(b, i, pal, notes):
    """A book in one of the palette's colors (or its own), lettered and banded as the palette says."""
    day = b.get("color") or pal["spines"][i % len(pal["spines"])]
    night_list = pal.get("spines_night") or pal["spines"]
    night = b.get("color") or night_list[i % len(night_list)]

    def lettering(spine, want):
        for c in (want, *LETTERING_ELSE):
            if contrast(c, spine) >= 4.5:
                if c != want:
                    notes.append(f'{b["id"]}: lettering {want} reads {contrast(want, spine):.2f}:1 on {spine}, set in {c}')
                return c
        fail(f'{b["id"]}: no lettering reads at 4.5:1 on {spine}')
    l_day = lettering(day, pal["lettering"])
    l_night = lettering(night, pal.get("lettering_night", pal["lettering"]))
    hb = {"shade": (mix(day, "#000000", 0.3), mix(night, "#000000", 0.3)), "rubric": (RUBRIC["day"], RUBRIC["day"])}  # the band is a block, not text: the deeper red both times
    b_day, b_night = hb.get(pal["band"], (pal["band"], pal["band"]))
    tabs = {"spine": (legible(day, "day", 3), legible(night, "night", 3)), "ink": (INK2["day"], INK2["night"])}
    nums = {"spine": (legible(day, "day", 4.5), legible(night, "night", 4.5)), "rubric": (RUBRIC["day"], RUBRIC["night"])}
    tab, tab_n = tabs[pal["tabs"]]
    num = nums[pal["numerals"]]
    return {"paper": day, "paper_n": night, "ink": l_day, "ink_n": l_night, "title": l_day, "title_n": l_night,
            "band": band(b_day), "band_n": band(b_night), "tab": tab, "tab_n": tab_n,
            "nums": [num for _ in b.get("studies", [])]}


def load_palettes(path):
    pals = tomllib.loads(path.read_text())
    for name, pal in pals.items():
        if name == "printings":
            continue
        where = f"palettes.toml [{name}]"
        for k in ("name", "about", "spines", "lettering", "band", "tabs", "numerals"):
            if k not in pal:
                sys.exit(f"{where}: missing {k}")
        for c in pal["spines"] + pal.get("spines_night", []) + [pal["lettering"], pal.get("lettering_night", "#000000")]:
            if not HEX.match(c):
                sys.exit(f"{where}: {c} should be a color like #25344f")
        if pal["band"] not in ("shade", "rubric") and not HEX.match(pal["band"]):
            sys.exit(f'{where}: band is "shade", "rubric", or a color')
        if pal["tabs"] not in ("spine", "ink") or pal["numerals"] not in ("spine", "rubric"):
            sys.exit(f'{where}: tabs is "spine" or "ink"; numerals is "spine" or "rubric"')
        if pal.get("texture", "") not in ("", "cloth"):
            sys.exit(f'{where}: texture is "cloth" or left out')
    return pals


def colors(books, pals, name, notes):
    if name not in pals:
        fail(f'palette "{name}" is not in palettes.toml (it has {", ".join(pals)})')
    if name == "printings":
        return [printings(b, notes) for b in books]
    return [dyed(b, i, pals[name], notes) for i, b in enumerate(books)]


# what each part of the page takes from the palette, as CSS custom properties
def spine_vars(c):
    return (f'--sp-paper:{c["paper"]};--sp-paper-n:{c["paper_n"]};--sp-ink:{c["ink"]};--sp-ink-n:{c["ink_n"]};'
            f'--sp-title:{c["title"]};--sp-title-n:{c["title_n"]};--sp-band:{c["band"]};--sp-band-n:{c["band_n"]}')


def card_vars(c):
    return (f'--sp-paper:{c["paper"]};--sp-paper-n:{c["paper_n"]};--sp-title:{c["title"]};'
            f'--sp-title-n:{c["title_n"]};--sp-band:{c["band"]};--sp-band-n:{c["band_n"]}')


def tab_vars(c):
    return f'--c:{c["tab"]};--c-night:{c["tab_n"]}'


def num_vars(d, n):
    return f'--n:{d};--n-night:{n}'


PICKER_CSS = """
body { padding-bottom: 140px; }
.pv { position: fixed; z-index: 80; left: 50%; bottom: 10px; transform: translateX(-50%); width: min(34rem, calc(100vw - 24px - var(--ti-pad, 0px))); margin-left: calc(var(--ti-pad, 0px) / -2); padding: 8px 10px 6px; background: var(--paper-2); color: var(--ink); border: 1px solid var(--rule-2); border-radius: 10px; box-shadow: 0 10px 30px -12px rgba(var(--shade), 0.6); font-size: 0.95rem; }
.pv-h { margin: 0 0 5px; font-size: 0.68rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-2); }
.pv-b { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 5px; }
.pv button { all: unset; box-sizing: border-box; cursor: pointer; text-align: center; min-height: 40px; padding: 4px 5px; border: 1px solid var(--rule-2); border-radius: 7px; font: italic 400 0.88rem/1.1 var(--serif); }
.pv button[aria-pressed="true"] { background: var(--ink); color: var(--paper); border-color: var(--ink); font-style: normal; }
.pv button:focus-visible { outline: 2px solid var(--rubric); outline-offset: 2px; }
.pv-about { margin: 5px 0 0; color: var(--ink-2); font-size: 0.82rem; line-height: 1.3; min-height: 2.6em; }
"""

PICKER_JS = """
(function () {
  var root = document.documentElement, P = %s;
  document.addEventListener("DOMContentLoaded", function () {
    var buttons = document.querySelectorAll(".pv [data-p]"), about = document.querySelector(".pv-about");
    function set(p) {
      root.setAttribute("data-palette", p);
      if (P[p].texture) root.setAttribute("data-texture", P[p].texture); else root.removeAttribute("data-texture");
      for (var i = 0; i < buttons.length; i++) buttons[i].setAttribute("aria-pressed", String(buttons[i].getAttribute("data-p") === p));
      about.textContent = P[p].about;
    }
    for (var i = 0; i < buttons.length; i++) buttons[i].addEventListener("click", function () { set(this.getAttribute("data-p")); });
    set(root.getAttribute("data-palette"));
  });
})();
"""


def build(data, out, pals, palette, preview_palettes=None, books_base=None):
    w = vocabulary(data)
    books = check(data, w)
    notes = []
    shown = preview_palettes or [palette]
    per = {name: colors(books, pals, name, notes) for name in shown}
    cur = per[palette] if palette in per else colors(books, pals, palette, notes)
    texture = {name: pals[name].get("texture", "") for name in shown}
    preview = bool(preview_palettes)

    def book_href(b, rest=""):
        url = b["link"] + rest
        if books_base:
            url = re.sub(r"^https?://[^/]+/", books_base, url)
        return url

    def look(kind, key, vars_, escape=True):
        """An element's colors: written on it, or in preview, a hook the palette switch's rules find."""
        if preview:
            return f' data-pv="{kind}-{key}"'
        return f' style="{E(vars_) if escape else vars_}"'

    # assets, each with a content stamp on its address
    if out.exists():
        shutil.rmtree(out)
    (out / "assets" / "fonts").mkdir(parents=True)
    for f in sorted((HERE / "assets" / "fonts").iterdir()):
        shutil.copy2(f, out / "assets" / "fonts" / f.name)
    assets = ["hub.css", "hub.js", "thumb-index.css", "thumb-index.js"]
    if preview or pals[palette].get("texture"):
        assets.append("palettes.css")
    v = {}
    for name in assets:
        shutil.copy2(HERE / "assets" / name, out / "assets" / name)
        v[name] = stamp(HERE / "assets" / name)
    credit = (HERE / "assets" / "credit.html").read_text().strip()

    one, many, of = w["one"], w["many"], w["of"]
    n_studies = sum(len(b.get("studies", [])) for b in books)
    seasons = [b.get("season", "") for b in books]
    tally = f"{words(len(books)).capitalize()} {one if len(books) == 1 else many}"
    tally += f", {words(n_studies)} {of(n_studies)}" if n_studies else ""
    if all(seasons):
        first, last = seasons[0].lower(), seasons[-1].lower()
        tally += f", in {first}" if first == last else f", from {first} to {last}"
    tally += "."
    units = sum(UNIT0 + len(b.get("studies", [])) for b in books)

    # the shelf
    spines = []
    for i, b in enumerate(books):
        n, c = len(b.get("studies", [])), cur[i]
        height = b.get("height") or SPINE_HEIGHTS[i % len(SPINE_HEIGHTS)]
        who = f'{b["code"]} {b["title"]}' if b.get("code") else b["title"]
        bits = [who] + ([b["season"].lower()] if b.get("season") else []) + ([f"{words(n)} {of(n)}"] if n else [])
        label = f'{b.get("book") or b["title"]}: {", ".join(bits)}. Go to the {one}.'
        foot = b.get("code") or b.get("season") or ""
        spines.append(
            f'<li style="--u:{UNIT0 + n};--h:{height}"><a class="spine face-{b.get("face", "science-book")}" href="#{b["id"]}"'
            f'{look("sp", b["id"], spine_vars(c))} '
            f'aria-label="{E(label)}"><span class="sp-band"></span><span class="sp-title"><span class="sp-t">{E(b.get("words") or b["title"])}</span></span>'
            + (f'<span class="sp-foot">{E(foot)}</span>' if foot else "") + '</a></li>')

    # one entry per book
    blocks = []
    for i, b in enumerate(books):
        studies, c = b.get("studies", []), cur[i]
        n = len(studies)
        rows = []
        for k, s in enumerate(studies):
            sub = f': {E(s["subtitle"])}' if s.get("subtitle") else ""
            key = f'{b["id"]}-{k}'
            rows.append(
                f'<li><a href="{E(book_href(b, s["path"]))}"{look("n", key, num_vars(*c["nums"][k]), False)}>'
                f'<span class="no">{E(s["numeral"])}.</span>'
                f'<span class="name"><em>{E(s["title"])}</em>{sub}</span>'
                f'<span class="sum">{E(s["summary"])}</span></a></li>')
        more = []
        if b.get("repo_url"):
            more.append(f'<a href="{E(b["repo_url"])}">The code on GitHub</a>')
        if b.get("post_url"):
            more.append(f'<a href="{E(b["post_url"])}">The short version on the blog</a>')
        kicker = " · ".join(x for x in (b.get("code"), b.get("season")) if x)
        bk = b.get("book") or b["title"]
        opens = f'Open the book · {words(n)} {of(n)}' if n else "Open the book"
        block = (f'<section class="course" id="{b["id"]}" aria-labelledby="{b["id"]}-h">\n<div class="c-head">\n'
                 + (f'<p class="kicker">{E(kicker)}</p>\n' if kicker else "")
                 + f'<h3 id="{b["id"]}-h">{E(b["title"])}</h3>\n'
                 + (f'<p class="covered">{E(b["about"])}</p>\n' if b.get("about") else "")
                 + f'<a class="book face-{b.get("face", "science-book")}" href="{E(book_href(b))}"{look("bk", b["id"], card_vars(c))}>'
                 f'<span class="b-spine" aria-hidden="true"></span><span class="b-text"><span class="b-title">{E(bk)}</span>'
                 f'<span class="b-open">{opens}</span></span></a>\n'
                 + (('<p class="more">' + "".join(more) + "</p>") if more else "") + "\n</div>\n")
        if rows:
            block += f'<ol class="studies" aria-label="{E(w["studies"].capitalize())} in {E(bk)}">\n{chr(10).join(rows)}\n</ol>\n'
        blocks.append(block + "</section>")

    tabs = ['<a href="#top" style="--c:var(--ink-2)" aria-label="The shelf" data-flag="The shelf"></a>']
    for i, b in enumerate(books):
        name = f'{E(b["title"])}, {E(b["code"])}' if b.get("code") else E(b["title"])
        flag = f'{E(b["code"])} · {E(b["title"])}' if b.get("code") else E(b["title"])
        tabs.append(f'<a href="#{b["id"]}" data-sec="{b["id"]}"{look("tb", b["id"], tab_vars(cur[i]), False)} '
                    f'aria-label="{name}" data-flag="{flag}"></a>')

    # the preview's palette switch: every palette's colors as rules on the page, and a switch to choose among them
    switch, rules = "", []
    if preview:
        for name in shown:
            sel = f'html[data-palette="{name}"]'
            for i, b in enumerate(books):
                c = per[name][i]
                rules.append(f'{sel} [data-pv="sp-{b["id"]}"]{{{spine_vars(c)}}}')
                rules.append(f'{sel} [data-pv="bk-{b["id"]}"]{{{card_vars(c)}}}')
                rules.append(f'{sel} [data-pv="tb-{b["id"]}"]{{{tab_vars(c)}}}')
                for k, (d, n) in enumerate(c["nums"]):
                    rules.append(f'{sel} [data-pv="n-{b["id"]}-{k}"]{{{num_vars(d, n)}}}')
        info = {name: {"about": pals[name]["about"] + (" (This shelf's palette now.)" if name == palette else ""),
                       "texture": texture[name]} for name in shown}
        buttons = "".join(f'<button type="button" data-p="{E(name)}" aria-pressed="{str(name == palette).lower()}">'
                          f'{E(pals[name].get("short", pals[name]["name"]))}</button>' for name in shown)
        switch = (f'<div class="pv" role="group" aria-label="Spine colors">\n<p class="pv-h">Spine colors</p>\n'
                  f'<div class="pv-b">{buttons}</div>\n<p class="pv-about" aria-live="polite"></p>\n</div>\n')

    robots = '<meta name="robots" content="noindex, nofollow">\n' if data.get("preview") or preview else ""
    anchor = w["anchor"]
    foot_nav = [f'<a href="#{anchor}">The {many}</a>']
    if data.get("repo_url"):
        foot_nav.append(f'<a href="{E(data["repo_url"])}">The repository on GitHub</a>')
    html_attrs = ' lang="en" data-leaf="-1"'
    if preview:
        html_attrs += f' data-palette="{E(palette)}"'
    if texture.get(palette, pals[palette].get("texture", "")):
        html_attrs += f' data-texture="{E(pals[palette]["texture"])}"'
    extra_css = f'<link rel="stylesheet" href="assets/palettes.css?v={v["palettes.css"]}">\n' if "palettes.css" in v else ""
    if preview:
        extra_css += (f'<style>{PICKER_CSS}{chr(10).join(rules)}\n</style>\n'
                      f'<script>{PICKER_JS % json.dumps(info)}</script>\n')
    fine = data.get("fine") or (f"Each {one} book is its own site and repository; its footer gives its license, and "
                                f"each {w['study']} credits its data.")
    how_to = data.get("how_to") or (f"Tap a spine to find its {one}. The tabs on the right go from {one} to {one}, and "
                                    f"each book opens on its own contents.")
    page = f'''<!DOCTYPE html>
<html{html_attrs}>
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
<meta name="books" content="{E(" ".join(re.sub(r"^https?://[^/]+", "", book_href(b)) for b in books))}">
<link rel="preload" href="assets/fonts/gravitas-one.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/old-standard-400.woff2" as="font" type="font/woff2" crossorigin>
<script src="assets/hub.js?v={v["hub.js"]}"></script>
<link rel="stylesheet" href="assets/hub.css?v={v["hub.css"]}">
<link rel="stylesheet" href="assets/thumb-index.css?v={v["thumb-index.css"]}">
{extra_css}<script src="assets/thumb-index.js?v={v["thumb-index.js"]}" defer></script>
</head>
<body>
<a class="skip" href="#{anchor}">Skip to the {many}</a>
<header class="head"><a class="brand" href="#top">{E(data["title"])}</a>
<nav aria-label="Page"><a href="#{anchor}">{E(many.capitalize())}</a><button class="mode" type="button">◐</button></nav></header>
<nav class="thumb-index" aria-label="Thumb index">{"".join(tabs)}</nav>
{switch}<main id="top">
<section class="title-page" aria-labelledby="title">
<div class="tp-text">
{f'<p class="kicker">{E(data["institution"])}</p>{chr(10)}' if data.get("institution") else ""}<h1 class="t" id="title">{E(data["title"])}</h1>
{f'<p class="sub">{E(data["subtitle"])}</p>{chr(10)}' if data.get("subtitle") else ""}<p class="by">by {E(data["author"])}</p>
<div class="rule" aria-hidden="true"></div>
</div>
<div class="shelf-wrap">
<ul class="shelf" aria-label="The {E(one)} books" style="--units:{units}">
{chr(10).join(spines)}
</ul>
<div class="plank" aria-hidden="true"></div>
</div>
<div class="tp-foot">
<p class="tally">{E(tally)}</p>
<p class="pencil how">{E(how_to)}</p>
</div>
</section>
<section class="courses" id="{anchor}" aria-labelledby="{anchor}-h">
<h2 id="{anchor}-h">The {E(many)}</h2>
{chr(10).join(blocks)}
</section>
</main>
<footer class="foot"><div class="foot-inner">
<p class="foot-title">{E(data["title"])}</p>
<nav aria-label="This page">{"".join(foot_nav)}</nav>
<p class="fine">{E(fine)}</p>
{credit}
</div></footer>
</body>
</html>
'''
    (out / "index.html").write_text(page)
    (out / ".nojekyll").write_text("")
    return books, n_studies, notes


def main():
    global NAME
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=HERE / "shelf.toml", type=Path)
    ap.add_argument("--palettes-file", default=HERE / "palettes.toml", type=Path)
    ap.add_argument("--out", default=HERE / "docs", type=Path)
    ap.add_argument("--palette", help="the palette to build with, in place of the one shelf.toml names")
    ap.add_argument("--palettes", help='a preview with a switch: "all", or names joined by commas')
    ap.add_argument("--books-base", help="replace the scheme and host of every book link (local tries only)")
    a = ap.parse_args()
    NAME = a.config.name
    data = tomllib.loads(a.config.read_text())
    pals = load_palettes(a.palettes_file)
    palette = a.palette or data.get("palette", "bookcloth")
    if palette not in pals:
        fail(f'palette "{palette}" is not in palettes.toml (it has {", ".join(pals)})')
    shown = None
    if a.palettes:
        # "all" leaves out printings when a book has no printing of its own to show
        own = all(b.get("printing") for b in data.get("books", []))
        shown = [p for p in pals if p != "printings" or own] if a.palettes == "all" else a.palettes.split(",")
        for name in shown:
            if name not in pals:
                fail(f'palette "{name}" is not in palettes.toml (it has {", ".join(pals)})')
        if palette not in shown:
            shown.insert(0, palette)
    books, n, notes = build(data, a.out.resolve(), pals, palette, shown, a.books_base)
    for note in notes:
        print("note:", note)
    print(f"Wrote {a.out}/index.html: {len(books)} books, {n} studies, palette {palette}"
          f"{' (preview: noindex)' if data.get('preview') or shown else ''}.")


if __name__ == "__main__":
    main()

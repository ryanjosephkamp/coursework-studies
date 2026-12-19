# Coursework Studies: design

## The idea

The page is the shelf the course books stand on. It is printed as the Deep Learning book is printed, an old science
book in one ink and a red second ink, so it reads as one of the family; what makes it a front door is the shelf on its
title page, where every book stands with its spine out in its own printing. A reader sees at once how many books there
are, which is which, and how much each holds, then takes one down.

Everything the page says comes from `shelf.toml`, and the build checks it, so a new course is one entry. The same
kit builds other shelves (`GUIDE.md`): another school's course books, or independent study.

## Where the look comes from

From the Deep Learning book's generator (`assets/book.css` and `assets/book.js` in its course site): the paper and
inks, the fibers, the type roles, the running head, the ◐ printing control, the title page, the contents rows, the
footer, the credit row's styling, and the page turn's keyframes. The thumb index is the shared piece the three books
use (`assets/thumb-index.*`), set with the Deep Learning book's flags. The other two books lend only their title faces
and colors, for their own spines and cards.

## Tokens

| Token | Day | Night | Role |
|---|---|---|---|
| `--paper` | `#f2ebdc` | `#121417` | Page |
| `--paper-2` | `#e8dfcc` | `#1c1f24` | Book cards |
| `--ink` | `#1b1714` | `#ece5d6` | Text and rules; thumb-index flags |
| `--ink-2` | `#594f43` | `#b3ab9b` | Summaries, kickers, the shelf tab |
| `--rubric` | `#b8321a` | `#ff7a52` | The title, focus outlines, hover, the fallback numeral ink |
| `--pencil` | `#5d5d66` | `#b0b0b8` | The pencil note |
| `--plank` | `#6b5a45` | `#3a342c` | The shelf's board |
| `--rule`, `--rule-2` | ink at 22% and 50% | ink at 20% and 45% | Rules and borders |

The printing follows the system until the reader presses ◐, which cycles follows-the-system, day, and night. The
choice is stored under `course-book-theme`, the same name the three books use, so on one site a choice made in a
book holds here and the other way round.

## Type

Old Standard TT for text (italic for the subtitle, links, and flags), Gravitas One for the title, course names, and
the "Coursework Studies" brand, Reenie Beanie for the pencil note. Body 1.0625rem at 1.55; root 112% from 1024 px and
118% from 1440 px, as in the book. Kickers are 0.8rem capitals at 0.12em with lining numerals. The two other title
faces load only for their spines and cards: CMU Serif Extra (`cm-extra.woff2`, the Advanced ML book's display face,
unmodified) and Bricolage Grotesque (the Generative AI book's display face, cut to Basic Latin, 19 KB).

## The shelf

`build.py` writes one `li > a.spine` per book, oldest first; `hub.css` "The shelf" sets them.

- **Color:** from the shelf's palette (next section), as CSS custom properties the build writes on each spine:
  `--sp-paper`, `--sp-ink` (rules and the course number), `--sp-title`, and `--sp-band`, each with a night twin.
- **Face:** the title's lettering, from the book's `face`: `science-book` (Gravitas One), `monograph` (CMU Serif Extra), `specimen`
  (Bricolage Grotesque 800), or `plain` (Old Standard bold) for a book with a face of its own not yet loaded here.
- **Thickness:** eight units and one more per study (`--u` on the `li`, a flex grow), so the Generative AI book with
  twelve studies is the thickest. The shelf's width grows with the total (`--units`) up to its column.
- **Height:** a repeating set (100, 92, 96, 89, 98%) so the books don't stand in a line; `height` in
  the book's entry overrides one.
- **Headband:** a band at the head between two thin rules, in the palette's band color (in `printings`, one stripe
  per study in the ink its own book gives that study).
- **Words:** the course's name, or `words` in the book's entry. `hub.js` `fitSpines()` sets the largest size that
  fits the spine (up to `--sp-max` for its face) after the fonts load and on resize, so a longer title fits without
  a change. Without the script the title sits at 0.9rem.
- **Foot:** the course number under a rule.
- **Motion:** a spine rises 10 px on hover or focus, as a book does when it's pulled; none under reduced motion.
- A spine goes to its course's entry; each is a link named with the book, course, season, and number of studies.

On a phone the shelf stands under the title, 250 to 330 px tall; from 960 px the title stands left and the shelf right.

## Palettes

`palettes.toml` holds them; `shelf.toml` names one, and `build.py --palette <name>` tries another. Each calm palette
gives the spines their colors (one per book in shelf order, starting over after the last; a book's own `color` takes
its place), the lettering, the band, and where the thumb-index tabs and study numerals take their color. The build
moves a tab or numeral color darker by day or lighter by night until it reads on the page (3:1 for tabs, 4.5:1 for
numerals), and sets a spine's lettering in ink or paper where the palette's lettering falls below 4.5:1 on a book's
own color.

| Palette | Spines | Lettering | Band | Tabs | Numerals |
|---|---|---|---|---|---|
| `printings` | each book's own printing (`[books.printing]`) | the book's title color | its studies' inks | the book's tab ink | each study's ink |
| `bookcloth` | oxblood, bottle green, navy, ochre, plum, slate cloth | gilt `#e0c27a` | the cloth, 30% darker | the cloth | the cloth |
| `matched-set` | one navy cloth `#1f2b3d` | gilt `#e0c27a` | the cloth, 30% darker | the cloth | the rubric |
| `paper-and-ink` | three paper tones; dark paper by night | ink; paper ink by night | the rubric `#b8321a` | `--ink-2` | the rubric |

The cloth palettes link `assets/palettes.css`: a fine weave under the spine's round, darker joints, and lettering
pressed into the cloth. `build.py --palettes all` writes a preview with a switch between palettes; it puts every
palette's colors in a style block keyed by `html[data-palette]` and is never indexed.

## A course

`section.course#<id>`: the course number and season as a kicker, the course name in Gravitas One, the `about` line,
then the book's card (a small spine with the book's headband, the book's title in its own face, and "Open the book ·
four studies"), the code and blog links, and the studies. Each study row is the books' contents row: its numeral in
the palette's numeral color (in `printings`, the study's own ink, or the rubric where that ink falls below 3:1 on
this paper, which the build reports), the title in italic with its subtitle, and the summary. From 960 px the heading and card sit left (sticky)
and the studies right.

## Thumb index

One tab for the shelf (in `--ink-2`) and one per course in the palette's tab color, each marked as the current
location while its course is on screen (`data-sec`). Flags in Old Standard italic, the course number in red. Touch
scrub, flags, Escape, and the 56 by 48 px touch targets are the shared piece's.

## The page turn

The hub stands before every book: its `<html>` has `data-leaf="-1"`, and leaving it stores that leaf under
`course-book-leaf`. Each book reacts by its own rule. Measured on one origin with the books' current builds:

| Going | Deep Learning | Advanced ML | Generative AI |
|---|---|---|---|
| Hub into the book | turns forward | turns forward (its default) | cuts (it turns only within itself) |
| Book back to the hub | turns back | turns back | turns back |

The hub turns back only when it comes from one of its books (`<meta name="books">` lists their paths); from anywhere
else it cuts. Reduced motion cuts every turn. The turn needs both pages on one origin, so it shows only on
`ryanjosephkamp.github.io`.

## Footer

The title, a link to the courses (and to the repository once `repo_url` is set), one line of fine print, and the
credit row in the book's inks.

## Accessibility

A skip link to the courses; headings in order (h1 title, h2 "The courses", h3 per course); spines named in full; the
◐ button named "Printing: follows the system. Change it."; the thumb index's tabs named "Deep Learning, CS 6073"; a
2 px rubric focus outline everywhere; inks checked at build time.

## Reusing it for another shelf

`GUIDE.md`: `tools/new_shelf.py` copies the kit with a starter `shelf.toml`, coursework or independent study. The page
knows nothing about coursework beyond `shelf.toml`'s words: `[words]` renames what the books are and what's in them,
`institution`, `code`, `season`, `about`, and the studies are all optional, and books without a season go last. A
book with its own face adds a `face` value: one `@font-face` and two rules in `hub.css` ("each book's face"), and the
name in `FACES` in `build.py`.

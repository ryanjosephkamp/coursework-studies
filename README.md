# Coursework Studies

The front door to my course books: one page that lists each graduate course I've taken at the University of
Cincinnati, with its book, its studies, and a line on what the course covered. Each book is its own site and
repository; this page links them.

| Course | Season | Book |
|---|---|---|
| CS 6073 Deep Learning | Fall 2025 | [Deep Learning Studies](https://ryanjosephkamp.github.io/deep-learning-studies/) |
| CS 7063 Advanced Machine Learning | Spring 2026 | [Advanced Machine Learning Studies](https://ryanjosephkamp.github.io/advanced-ml-studies/) |
| CS 6078 Generative AI | Spring 2026 | [Generative AI Studies](https://ryanjosephkamp.github.io/generative-ai-studies/) |

## Build

Python 3.11 or newer, with nothing to install.

```sh
python3 build.py                              # writes docs/, which GitHub Pages serves
python3 tools/check_links.py docs/index.html  # every link on the page answers
python3 -m http.server -d docs 8862
```

`build.py` checks `shelf.toml` before it writes anything: the fields each book needs, its id, its season, its colors,
and the contrast of each color where it is read (tabs at 3:1, spine lettering and study numerals at 4.5:1).

## Add a course

One entry in `shelf.toml`:

1. Copy a `[[books]]` block and fill in the course: `title`, `code`, `season` ("Fall 2026"), `about`, `book` (the
   book's own title), `link`, `repo_url`, `post_url`, and `face` (`science-book`, `monograph`, `specimen`, or
   `plain`).
2. For the `printings` palette, give the book's own colors under `[books.printing]`: its spine's `paper`, `ink`, and
   `title`, and its `tab`, each by day and by night (`*_night`).
3. Print the studies from the book's contents page and paste them under the entry:

   ```sh
   python3 tools/book_contents.py https://ryanjosephkamp.github.io/<book>/
   ```

4. Run `python3 build.py`. Courses are listed by season, wherever their entry sits in the file, and the shelf, the
   thumb index, and the count under the shelf follow.

## Another shelf

The same kit makes a shelf for another school's course books or for independent study: `tools/new_shelf.py` copies
it into a new folder with a starter `shelf.toml`. `GUIDE.md` walks through it, and `palettes.toml` holds the spine
palettes (`build.py --palettes all` builds a copy with a switch between them).

## What's where

| File | What it does |
|---|---|
| `shelf.toml` | Everything this page says: the title page's words, the palette, and one entry per course |
| `palettes.toml` | The spine palettes a shelf can pick |
| `build.py` | Checks `shelf.toml` and its palette and writes `docs/index.html` with its assets |
| `assets/hub.css` | The look: tokens, type, the shelf, the entries, the footer, the page turn |
| `assets/palettes.css` | The cloth texture, for palettes that use it |
| `assets/hub.js` | The day and night printing, the page turn into and out of a book, and fitting each spine's title |
| `assets/thumb-index.css`, `assets/thumb-index.js` | The thumb index down the right edge, one tab per course |
| `assets/credit.html` | The footer's credit row |
| `assets/fonts/` | Old Standard TT, Gravitas One, Reenie Beanie, CMU Serif Extra, and Bricolage Grotesque (a Latin subset), each with its license |
| `starter/` | The starting `shelf.toml` for a new shelf, one per kind |
| `tools/new_shelf.py` | Starts a new shelf from the kit |
| `tools/book_contents.py` | Prints a book's studies as `shelf.toml` entries |
| `tools/check_links.py` | Checks every link on the built page |
| `GUIDE.md` | Starting a new shelf, step by step |
| `DESIGN.md` | The design: what each part is and why |

## License

The code is under the MIT License (`LICENSE`). The fonts are under the SIL Open Font License 1.1
(`assets/fonts/OFL-*.txt`).

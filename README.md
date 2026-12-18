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
python3 build.py                 # writes docs/, which GitHub Pages serves
python3 tools/check_links.py     # every link on the page answers
python3 -m http.server -d docs 8862
```

`build.py` checks `courses.toml` before it writes anything: the fields each course needs, its id, its season, its
colors, and the contrast of each ink on the page's paper (tabs at 3:1, spine titles at 4.5:1).

## Add a course

One entry in `courses.toml`:

1. Copy a `[[courses]]` block and fill in the course: `id` (the page anchor), `code`, `name`, `season` ("Fall 2026"),
   `covered`, `book`, `book_url`, `repo_url`, `post_url`, and the tab's `ink` and `ink_night`.
2. Set the spine under `[courses.spine]`: `face` (`science-book`, `monograph`, `specimen`, or `plain`) and the
   book's own `paper`, `ink`, and `title` colors, by day and by night (`*_night`).
3. Print the studies from the book's contents page and paste them under the entry:

   ```sh
   python3 tools/book_contents.py https://ryanjosephkamp.github.io/<book>/
   ```

4. Run `python3 build.py`. Courses are listed by season, wherever their entry sits in the file, and the shelf, the
   thumb index, and the count under the shelf follow.

## What's where

| File | What it does |
|---|---|
| `courses.toml` | Everything the page says: the title page's words and one entry per course |
| `build.py` | Checks `courses.toml` and writes `docs/index.html` with its assets |
| `assets/hub.css` | The look: tokens, type, the shelf, the course entries, the footer, the page turn |
| `assets/hub.js` | The day and night printing, the page turn into and out of a book, and fitting each spine's title |
| `assets/thumb-index.css`, `assets/thumb-index.js` | The thumb index down the right edge, one tab per course |
| `assets/credit.html` | The footer's credit row |
| `assets/fonts/` | Old Standard TT, Gravitas One, Reenie Beanie, CMU Serif Extra, and Bricolage Grotesque (a Latin subset), each with its license |
| `tools/book_contents.py` | Prints a book's studies as `courses.toml` entries |
| `tools/check_links.py` | Checks every link on the built page |
| `DESIGN.md` | The design: what each part is and why, and how to reuse it |

## License

The code is under the MIT License (`LICENSE`). The fonts are under the SIL Open Font License 1.1
(`assets/fonts/OFL-*.txt`).

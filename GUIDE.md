# Start a new shelf

This repository is one shelf (my courses at the University of Cincinnati) and the kit for making others: a shelf
for the course books from another school, or a shelf of independent study books. A shelf is one config file,
`shelf.toml`; the kit turns it into the page.

## 1. Copy the kit

```sh
python3 tools/new_shelf.py ~/Projects/<new-repo-name>                           # a school's course books
python3 tools/new_shelf.py ~/Projects/<new-repo-name> --kind independent-study  # study books outside a course
```

The new folder gets the kit and a `shelf.toml` started from `starter/coursework.toml` or
`starter/independent-study.toml`. Name the folder as the repository will be named; the books use names like
`deep-learning-studies`, so a shelf might be `<school>-coursework-studies` or `independent-studies`.

## 2. Fill in `shelf.toml`

- **The shelf:** `title`, `subtitle`, `institution` (the line over the title; leave it out for independent study),
  `author`, `description`, and `site_url` (where GitHub Pages will serve it).
- **The books:** one `[[books]]` entry each, with `title`, `code`, `season`, `link`, and `about`. Only `title` and
  `link` are required. `season` reads "Fall 2027" or "2027"; books are listed oldest first.
- **A book's studies** (optional): for a course book, `python3 tools/book_contents.py <the book's address>` prints
  them from its contents page, ready to paste under its entry. Each study makes its spine thicker.
- **The palette:** `palette = "bookcloth"`, `"matched-set"`, `"paper-and-ink"`, or `"printings"` (each book in its
  own printing; that one needs a `[books.printing]` table per book, as this repository's `shelf.toml` has). One book
  can take its own color with `color = "#5a2a27"`.
- **The words:** an independent-study shelf calls its books subjects (`[words]`); change them to anything, and the
  title page's count, headings, and labels follow.

Every value the starter marks `FILL` has to be replaced or removed; the build stops and names the first one left.

## 3. Build and look

```sh
python3 build.py                                    # writes docs/
python3 -m http.server -d docs 8862                 # then open http://localhost:8862/
python3 build.py --palettes all --out /tmp/shelf    # a copy with a switch between every palette
python3 tools/check_links.py docs/index.html        # every link answers
```

The build checks everything before it writes: the fields, ids, dates, and that every color reads (spine lettering at
4.5:1 on its spine, tabs at 3:1 on the page, study numerals at 4.5:1). A failure names the book and the field.

## 4. Go live

1. `git init`, commit, and create the repository:
   `gh repo create ryanjosephkamp/<name> --public --source . --push`.
2. Turn on Pages from `main`, folder `/docs`:
   `gh api -X POST repos/ryanjosephkamp/<name>/pages -f "source[branch]=main" -f "source[path]=/docs"`.
3. Set `repo_url`, set `preview = false`, build, commit, and push.
4. Link it from the website.

## Adding a palette

Add a table to `palettes.toml`: spine colors (by day, and by night if they change), the lettering, the band, where
the tabs and numerals take their color, and an optional cloth texture. Its comments explain each field, and
`build.py --palettes all` shows the new one beside the rest.

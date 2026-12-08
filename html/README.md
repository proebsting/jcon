# jcon/html — Jcon documentation directory

The documentation is written in Markdown, one page to a file, and can be
read as it is.  [index.md](index.md) is the starting point; it lists the
pages.

Type `make` to write the pages as HTML too.  That needs a Markdown
converter: `pandoc`, `cmark-gfm`, or the `markdown` module of Python,
whichever is found first.  Without one, make reports that and does
nothing.  With one it writes

| File | Contents |
|------|----------|
| *x*`.htm` | each page *x*`.md` |
| `ipd286.htm` | all the pages together, in the order of `index.md` |

To add a page, write it with a first line `# Title` and add it to the
list in `index.md`.  Link to another page as `[text](page.md)`;
`mkhtml.sh` turns those into links between the HTML pages.

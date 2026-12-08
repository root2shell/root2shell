# root2shell

> ⚠️ **This entire site is satire.** "CVE-2026-200000", "YOLOColo", and every
> exploit, advisory, and pricing tier on these pages are fiction. Nothing
> here is a real vulnerability, a real product, or a real company. Do not
> file reports about it.

A static GitHub Pages site (no build step, no framework — just HTML, CSS,
and a little vanilla JavaScript) consisting of two interlinked parody
pages:

| Page | File | What it is |
| --- | --- | --- |
| Root2Shell™ advisory | `index.html` | The "vulnerability" announcement: timeline, proof of concept, FAQ. |
| Enterprise page | `enterprise.html` | The fictional "Enterprise" tier, exploit lab, and pricing — all invented. |

Live site: <https://root2shell.com> (see `CNAME`).

## Working locally

No dependencies required. Any static file server works:

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000>. Because everything is plain HTML, you
can also just open the files directly from disk.

## Project layout

```
.
├── index.html              # main advisory page
├── enterprise.html         # enterprise parody page
├── CNAME                   # custom domain for GitHub Pages
├── README.md
├── assets/
│   └── style.css           # shared stylesheet (both pages link it)
├── favicon.svg             # site icon
├── robots.txt              # points at the sitemap
├── sitemap.xml             # both pages, for search engines
├── scripts/
│   └── check.py            # dependency-free site checks (used by CI)
└── .github/workflows/
    ├── static.yml          # deploy workflow, disabled (Pages serves from main)
    └── check.yml           # runs scripts/check.py on push/PR
```

Each page keeps a small inline `<style>` block for its own palette and
page-specific tweaks; all shared rules live in `assets/style.css`. Keep
the load order: stylesheet first, then the page's inline styles.

## Checks

Run the same checks CI runs, locally:

```sh
python3 scripts/check.py
```

It verifies (with no third-party dependencies):

- every HTML file parses and tags are balanced;
- every local `href`/`src` resolves to a real file;
- both pages link `assets/style.css` and `favicon.svg`;
- `sitemap.xml` covers exactly the pages that exist;
- `robots.txt` references the sitemap.

The exit code is non-zero on failure, so it also works as a pre-push gate.

## Deployment

There is no active deploy workflow. GitHub Pages serves this repository
directly from the `main` branch (root path), so pushing to `main`
publishes the site automatically. `.github/workflows/static.yml` is
kept in the repo but disabled — its push trigger is commented out —
so it never runs on its own. The only active workflow is
`.github/workflows/check.yml`, which runs the sanity checks on every
push and pull request.

## Formatting

The pages are formatted with [Prettier](https://prettier.io) using
single quotes. If you reformat, use:

```sh
npx prettier@3 --single-quote --write index.html enterprise.html
```

(Prettier may add a newline after `<pre>` tags; this is harmless — HTML
parsers ignore a leading newline inside `<pre>`.)

## A note on tone

Both pages carry satire notices by design, and the "vulnerability" and
"company" are invented. Keep it that way: this repo is a joke, not a
security tool, and the humor should never be mistaken for a real
advisory.
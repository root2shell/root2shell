#!/usr/bin/env python3
"""Lightweight static-site checks for CI. Runs with plain python3, no deps.

Checks performed:
  1. every HTML file parses and its tags are balanced;
  2. every local href/src reference resolves to an existing file;
  3. both pages link the shared stylesheet (assets/style.css) and favicon;
  4. sitemap.xml lists exactly the top-level HTML pages that exist;
  5. robots.txt exists and points at the sitemap.

Exit code is non-zero when any check fails, so it can gate a workflow.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Elements that never have a closing tag in HTML.
VOID = {
    'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
    'link', 'meta', 'param', 'source', 'track', 'wbr',
}

# URL schemes / prefixes that are not local files.
EXTERNAL = ('http://', 'https://', 'mailto:', 'data:', 'javascript:')

failures = []


def fail(msg):
    failures.append(msg)
    print(f'[FAIL] {msg}')


def ok(msg):
    print(f'[OK] {msg}')


class BalanceChecker(HTMLParser):
    """Parses HTML and reports unbalanced or mis-nested tags."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        pass  # self-closing: balanced by definition

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f'line {self.getpos()[0]}: </{tag}> with no '
                               'matching open tag')
            return
        open_tag, pos = self.stack.pop()
        if open_tag != tag:
            self.errors.append(
                f'line {self.getpos()[0]}: </{tag}> closes <{open_tag}> '
                f'opened at line {pos[0]}'
            )


def check_html(path):
    rel = os.path.relpath(path, ROOT)
    with open(path, encoding='utf-8') as fh:
        source = fh.read()

    checker = BalanceChecker()
    try:
        checker.feed(source)
        checker.close()
    except Exception as exc:  # noqa: BLE001 - report any parse blowup
        fail(f'{rel}: HTML parse error: {exc}')
        return []

    for open_tag, pos in checker.stack:
        checker.errors.append(
            f'<{open_tag}> opened at line {pos[0]} is never closed')
    if checker.errors:
        for err in checker.errors:
            fail(f'{rel}: unbalanced tag ({err})')
    else:
        ok(f'{rel}: tags balanced')

    # Collect local references for the link check.
    refs = []
    ref_re = re.compile(r'(?:href|src)="([^"]+)"', re.I)
    for value in ref_re.findall(source):
        if value.startswith(EXTERNAL) or value.startswith('#'):
            continue
        refs.append(value.split('#', 1)[0])
    return refs


def check_links(rel, ref):
    base = os.path.join(ROOT, os.path.dirname(rel))
    target = os.path.normpath(os.path.join(base, ref))
    if os.path.isfile(target):
        ok(f'{rel}: link "{ref}" resolves')
    else:
        fail(f'{rel}: link "{ref}" does not resolve to a file')


def check_shared_assets():
    for page in ('index.html', 'enterprise.html'):
        with open(os.path.join(ROOT, page), encoding='utf-8') as fh:
            source = fh.read()
        if 'href="assets/style.css"' in source:
            ok(f'{page}: links assets/style.css')
        else:
            fail(f'{page}: does not link assets/style.css')
        if 'href="favicon.svg"' in source:
            ok(f'{page}: links favicon.svg')
        else:
            fail(f'{page}: does not link favicon.svg')


def check_sitemap():
    sitemap_path = os.path.join(ROOT, 'sitemap.xml')
    if not os.path.isfile(sitemap_path):
        fail('sitemap.xml is missing')
        return
    tree = ET.parse(sitemap_path)
    ns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    locs = [el.text.strip() for el in tree.getroot().findall('sm:url/sm:loc', ns)]
    if not locs:
        fail('sitemap.xml contains no <loc> entries')
        return

    listed = set()
    for loc in locs:
        parsed = urlparse(loc)
        path = parsed.path.lstrip('/') or 'index.html'
        listed.add(path)
        if os.path.isfile(os.path.join(ROOT, path)):
            ok(f'sitemap.xml: {loc} -> {path} exists')
        else:
            fail(f'sitemap.xml: {loc} -> {path} does not exist')

    pages = {f for f in os.listdir(ROOT) if f.endswith('.html')}
    missing = pages - listed
    extra = listed - pages
    if missing:
        fail(f'sitemap.xml is missing pages: {sorted(missing)}')
    if extra:
        fail(f'sitemap.xml lists non-existent pages: {sorted(extra)}')
    if not missing and not extra:
        ok(f'sitemap.xml covers all {len(pages)} HTML page(s)')


def check_robots():
    robots_path = os.path.join(ROOT, 'robots.txt')
    if not os.path.isfile(robots_path):
        fail('robots.txt is missing')
        return
    with open(robots_path, encoding='utf-8') as fh:
        content = fh.read()
    if 'Sitemap:' in content:
        ok('robots.txt references the sitemap')
    else:
        fail('robots.txt has no Sitemap: line')


def main():
    html_files = sorted(
        os.path.join(ROOT, f)
        for f in os.listdir(ROOT)
        if f.endswith('.html')
    )
    if not html_files:
        fail('no HTML pages found in the repository root')

    all_refs = {}
    for path in html_files:
        all_refs[os.path.relpath(path, ROOT)] = check_html(path)

    for rel, refs in all_refs.items():
        for ref in refs:
            check_links(rel, ref)

    check_shared_assets()
    check_sitemap()
    check_robots()

    print()
    if failures:
        print(f'{len(failures)} check(s) failed.')
        sys.exit(1)
    print('All checks passed.')


if __name__ == '__main__':
    main()
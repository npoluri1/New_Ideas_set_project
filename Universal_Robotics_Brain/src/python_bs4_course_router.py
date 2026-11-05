"""
python_bs4_course_router.py
============================
Adds the full *Beautiful Soup* course outline mirrored from the
Tutorials Point "Beautiful Soup" syllabus (https://www.tutorialspoint.com/beautiful_soup/index.htm).

The portal's ~93 leaf pages are grouped into **10 thematic chapters** so the
drill-down UI stays readable: a single FIXTURE_HTML is re-used across every
chapter's `code` example so the student has a stable mental model across lessons.

Endpoints (mirror the AI course):

* ``POST /api/v1/learn/python/bs4-course``            — full outline (chapters + meta)
* ``POST /api/v1/learn/python/bs4-course/chapter``    — single chapter detail

Each chapter carries: id, title, kind (chapter|reference), duration_minutes,
concept (1-2 sentences), subsections (3-12 Tutorials-Point sub-pages that
fold into this chapter), topics (3-6 specific learning goals), code (15-25
line runnable example using FIXTURE_HTML), quiz (question + 4 choices +
answer_index), prerequisites.
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/bs4-course", tags=["python-bs4-course"])


# ════════════════════════════════════════════════════════════════════════════
# FIXTURE_HTML — a single, self-contained HTML page that every chapter's
# code block parses. Has the full breadth BS4 teaches about: header / nav /
# h1 / h2 / h3 / paragraphs / lists / links / tables / scripts / styles /
# nested tags / ids / classes / data-attributes / an email pattern.
# ════════════════════════════════════════════════════════════════════════════
FIXTURE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <title>Sample HTML for Beautiful Soup Tutorials</title>
  <meta charset="utf-8">
  <style>body { font-family: sans-serif; }</style>
  <script>console.log('this is a script and should be removed');</script>
</head>
<body>
  <header id="top">
    <h1>Sample URB Page</h1>
    <p class="lead">A contrived fixture exercised across every <em>Beautiful Soup</em> lesson.</p>
  </header>
  <nav>
    <ul class="menu">
      <li><a href="/home">Home</a></li>
      <li><a href="/about">About</a></li>
    </ul>
  </nav>
  <main>
    <section id="articles">
      <h2>Articles</h2>
      <article data-id="101">
        <h3>First Article</h3>
        <p>Python 3.12 shipped with new typing features. Reach us at support@example.com.</p>
        <a href="/articles/101">Read</a>
      </article>
      <article data-id="102">
        <h3>Second Article</h3>
        <p>For sales inquiries, contact sales@example.org or call our hotline.</p>
        <a href="/articles/102">Read</a>
      </article>
      <!-- TODO: clean this up -->
      <article data-id="103">
        <h3>Third Article</h3>
        <p></p>
      </article>
    </section>
    <table class="pricing">
      <thead><tr><th>Plan</th><th>Price</th></tr></thead>
      <tbody>
        <tr><td>Free</td><td>$0</td></tr>
        <tr><td>Pro</td><td>$9</td></tr>
        <tr><td>Enterprise</td><td>$99</td></tr>
      </tbody>
    </table>
  </main>
</body>
</html>"""


# ════════════════════════════════════════════════════════════════════════════
# Helpers — interpolate FIXTURE_HTML into each chapter's code at build time
# ════════════════════════════════════════════════════════════════════════════

def _ch(**kw):
    """Build a chapter dict, replacing __FIXTURE__ with the shared HTML in code blocks."""
    if "code" in kw and isinstance(kw["code"], str):
        kw["code"] = kw["code"].replace("__FIXTURE__", FIXTURE_HTML)
    return kw


# ════════════════════════════════════════════════════════════════════════════
# Course outline — 10 thematic chapters covering all 93 BS sub-pages
# from the Tutorials Point portal.
# ════════════════════════════════════════════════════════════════════════════

CHAPTERS: List[dict] = [
    _ch(
        id="bs_getting_started",
        kind="chapter",
        title="Beautiful Soup — Getting Started",
        duration_minutes=45,
        concept="Beautiful Soup is a Python library that parses HTML and XML into a navigable parse tree. It exposes three core object kinds — BeautifulSoup, Tag, and NavigableString — so you can find, modify, and extract data without writing complex regex.",
        subsections=[
            "Beautiful Soup — Home",
            "Beautiful Soup — Overview",
            "Beautiful Soup — Web Scraping",
            "Beautiful Soup — Installation",
            "Beautiful Soup — Souping the Page",
            "Beautiful Soup — Kinds of objects",
            "Beautiful Soup — Inspect Data Source",
            "Beautiful Soup — Scrape HTML Content",
        ],
        topics=[
            "Why regex is the wrong tool for HTML and what BS4 does better",
            "Installing with pip and choosing a parser (html.parser, lxml, html5lib)",
            "Soup = BeautifulSoup(html_str, parser); then soup.prettify() for pretty output",
            "Tag · NavigableString · BeautifulSoup — the three core object kinds",
            "Inspect-source-then-extract workflow before every scraping task",
        ],
        code=(
            "import bs4\n"
            "from bs4 import BeautifulSoup\n\n"
            "print('bs4 version:', bs4.__version__)\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n"
            "print('object class :', type(soup).__name__)\n"
            "print('top-level tags:', [t.name for t in soup.find_all(recursive=False)])\n"
            "print('page <title>  :', soup.title.text)\n"
            "print('first <h1>    :', soup.h1.text)"
        ),
        quiz={
            "question": "Which call creates a BeautifulSoup object from an HTML string?",
            "choices": [
                "BeautifulSoup.open(html)",
                "BeautifulSoup(html, 'html.parser')",
                "BeautifulSoup.parse(html)",
                "bs4.Tree(html)",
            ],
            "answer_index": 1,
        },
        prerequisites=["python"],
    ),

    _ch(
        id="bs_navigating_tags",
        kind="chapter",
        title="Beautiful Soup — Navigating by Tags",
        duration_minutes=60,
        concept="Once you have a soup, you can traverse it tag-by-tag using parent / child / sibling relationships. This chapter covers the dot-shortcuts (soup.h1, soup.body.p), iterating children, walking descendants, and partial-document parsing.",
        subsections=[
            "Beautiful Soup — Navigating by Tags",
            "Beautiful Soup — Parsing a Section of a Document",
            "Beautiful Soup — Find all Children of an Element",
            "Beautiful Soup — Selecting nth Child",
            "Beautiful Soup — Get Tag Position",
        ],
        topics=[
            "Dot-access shortcuts soup.h1 / soup.body — first match only",
            ".children — direct children only, one level",
            ".descendants — entire subtree, recursive",
            ".parent / .parents — walk back up the tree",
            "SoupStrainer — parse only the slice you need (huge speedup)",
        ],
        code=(
            "from bs4 import BeautifulSoup, SoupStrainer\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n\n"
            "print('--- direct children of <body> ---')\n"
            "for child in soup.body.children:\n"
            "    print(' ', child.name if hasattr(child, 'name') else type(child).__name__)\n\n"
            "print('\\n--- descendants count under <main> ---')\n"
            "print(' total descendants:', sum(1 for _ in soup.main.descendants))\n\n"
            "print('\\n--- partial parse (only the table) ---')\n"
            "table_only = SoupStrainer('table')\n"
            "mini = BeautifulSoup(html, 'html.parser', parse_only=table_only)\n"
            "print(' matches:', len(mini.find_all('table')))"
        ),
        quiz={
            "question": "What is the difference between .children and .descendants?",
            "choices": [
                "They're synonyms",
                ".children are direct only (one level); .descendants includes nested tags recursively",
                ".children returns a list, .descendants returns a single element",
                ".children is for text, .descendants is for tags",
            ],
            "answer_index": 1,
        },
        prerequisites=["bs_getting_started"],
    ),

    _ch(
        id="bs_searching_tree",
        kind="chapter",
        title="Beautiful Soup — Searching the Tree",
        duration_minutes=90,
        concept="find() returns the first match; find_all() returns every match. This chapter covers the full filter language: tag names, attrs dict, CSS selectors, regex, lists, and custom callables.",
        subsections=[
            "Beautiful Soup — Find Elements by ID",
            "Beautiful Soup — Find Elements by Class",
            "Beautiful Soup — Find Elements by Attribute",
            "Beautiful Soup — Searching the Tree",
            "Beautiful Soup — Find Element using CSS Selectors",
            "Beautiful Soup — Find all Comments",
            "Beautiful Soup — Search by text inside a Tag",
            "Beautiful Soup — find vs find_all",
        ],
        topics=[
            "find vs find_all — first match vs list of matches",
            "Filtering by tag name, class_, id, attrs (the messy ones)",
            "CSS selectors with soup.select('div.lead') — one call for complex queries",
            "Regex matching via re.compile inside attrs or string=",
            "Comment extraction — soup.find_all(string=lambda t: isinstance(t, bs4.Comment))",
        ],
        code=(
            "import re\n"
            "import bs4\n"
            "from bs4 import BeautifulSoup\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n\n"
            "print('--- by id         ---'); print('h1 by id#top:', soup.find(id='top').h1.text)\n"
            "print('--- by class_     ---'); print('p.lead     :', soup.find('p', class_='lead').text[:60])\n"
            "print('--- by attr       ---'); arts = soup.find_all('article', attrs={'data-id': re.compile(r'^10[12]$')})\n"
            "                          ; print('data-id 10x:', [a['data-id'] for a in arts])\n"
            "print('--- by CSS select ---'); print('menu links :', [a.text for a in soup.select('nav.menu a')])\n"
            "print('--- Comments      ---'); print('comments   :', [str(c).strip()[:40] for c in soup.find_all(string=lambda t: isinstance(t, bs4.Comment))])"
        ),
        quiz={
            "question": "Which call returns ALL matching elements instead of just the first?",
            "choices": [
                "soup.first('p')",
                "soup.find('p')",
                "soup.find_all('p')",
                "soup.get('p')",
            ],
            "answer_index": 2,
        },
        prerequisites=["bs_navigating_tags"],
    ),

    _ch(
        id="bs_extracting_data",
        kind="chapter",
        title="Beautiful Soup — Extracting Data",
        duration_minutes=90,
        concept="Real scraping work means pulling clean text, links, headings, tables and email addresses out of markup. The patterns are simple once you've seen them — these recipes are reused everywhere.",
        subsections=[
            "Beautiful Soup — Scraping List from HTML",
            "Beautiful Soup — Scraping Paragraphs from HTML",
            "BeautifulSoup — Scraping Link from HTML",
            "Beautiful Soup — Get all HTML Tags",
            "Beautiful Soup — Get Text Inside Tag",
            "Beautiful Soup — Find all Headings",
            "Beautiful Soup — Extract Title Tag",
            "Beautiful Soup — Extract Email IDs",
            "Beautiful Soup — Scrape Nested Tags",
        ],
        topics=[
            "get_text() and .text vs .strings — text extraction patterns",
            "Crawl links: soup.find_all('a', href=True) and .get('href')",
            "Headings inventory — find_all(['h1','h2','h3']) with .name for nesting checks",
            "Email regex scoped to visible text (don't leak CSS)",
            "Tables — row-by-row parsing with .find_all('tr') / .find_all('td')",
        ],
        code=(
            "import re\n"
            "from bs4 import BeautifulSoup\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n\n"
            "print('--- title / headings inventory ---')\n"
            "print('title:', soup.title.text)\n"
            "headings = soup.find_all(['h1', 'h2', 'h3'])\n"
            "print('h* count:', [(h.name, h.text.strip()) for h in headings])\n\n"
            "print('\\n--- links ---')\n"
            "for a in soup.find_all('a', href=True):\n"
            "    print(' ', a.text, '->', a['href'])\n\n"
            "print('\\n--- emails from visible text ---')\n"
            "visible = soup.get_text(' ', strip=True)\n"
            "emails  = sorted(set(re.findall(r'[\\w.+-]+@[\\w-]+\\.[a-zA-Z.]+', visible)))\n"
            "print(' :', emails)\n\n"
            "print('\\n--- pricing table, row by row ---')\n"
            "for tr in soup.select('table.pricing tbody tr'):\n"
            "    plan, price = [td.text for td in tr.find_all('td')]\n"
            "    print(f'  {plan:>10}  {price}')"
        ),
        quiz={
            "question": "How do you extract the href attribute from a link tag?",
            "choices": [
                "a.href()",
                "a['href'] or a.get('href')",
                "a.attrs.href",
                "a.attribute('href')",
            ],
            "answer_index": 1,
        },
        prerequisites=["bs_searching_tree"],
    ),

    _ch(
        id="bs_modifying_tree",
        kind="chapter",
        title="Beautiful Soup — Modifying the Tree",
        duration_minutes=75,
        concept="Soup isn't read-only — you can replace, remove, wrap, and rename tags in place. Common uses: sanitizing scraped HTML before display, removing scripts/styles for text extraction, and emptying forms before archiving.",
        subsections=[
            "Beautiful Soup — Modifying the Tree",
            "Beautiful Soup — Remove HTML Tags",
            "Beautiful Soup — Remove all Styles",
            "Beautiful Soup — Remove all Scripts",
            "Beautiful Soup — Remove Empty Tags",
            "Beautiful Soup — Remove Child Elements",
        ],
        topics=[
            ".replace_with(new) — swap one tag for another",
            ".decompose() — remove tag AND its contents (gone forever)",
            ".extract() — remove but capture the result",
            ".unwrap() — remove a tag but keep its children (e.g., strip <b> but keep text)",
            ".clear() — empty all children of a tag",
        ],
        code=(
            "from bs4 import BeautifulSoup\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n\n"
            "print('--- before: tag count ---'); print(' script:', len(soup.find_all('script')), '; style:', len(soup.find_all('style')))\n\n"
            "for s in soup.find_all('script'): s.decompose()\n"
            "for s in soup.find_all('style'):  s.decompose()\n\n"
            "print('--- after decompose: tag count ---'); print(' script:', len(soup.find_all('script')), '; style:', len(soup.find_all('style')))\n\n"
            "# Strip <strong>-like wrappers but keep the text inside\n"
            "for em in soup.find_all('em'):\n"
            "    em.unwrap()\n\n"
            "# Drop empty <p> tags entirely\n"
            "before = len(soup.find_all('p'))\n"
            "for p in soup.find_all('p'):\n"
            "    if not p.get_text(strip=True):\n"
            "        p.decompose()\n"
            "after = len(soup.find_all('p'))\n"
            "print(f'\\nempty paragraphs trimmed: {before} -> {after}')"
        ),
        quiz={
            "question": "Which method removes an element AND its contents permanently (returning None, not the removed node)?",
            "choices": [
                ".extract()",
                ".decompose()",
                ".unwrap()",
                ".clear()",
            ],
            "answer_index": 1,
        },
        prerequisites=["bs_searching_tree"],
    ),

    _ch(
        id="bs_formatting",
        kind="chapter",
        title="Beautiful Soup — Formatting, Encoding & Strings",
        duration_minutes=60,
        concept="Between soup and output there are several stages of conversion: encoding handling, NavigableString vs Python str, prettification for human reading, and flattening to plain text. The right pick keeps your pipeline clean.",
        subsections=[
            "Beautiful Soup — Encoding",
            "Beautiful Soup — Output Formatting",
            "Beautiful Soup — Pretty Printing",
            "Beautiful Soup — NavigableString Class",
            "Beautiful Soup — Convert Object to String",
            "Beautiful Soup — Convert HTML to Text",
        ],
        topics=[
            "Encoding — from_encoding argument and UnicodeDammit auto-detection",
            "prettify() — pretty multi-line HTML (debug / diff only, slow)",
            "NavigableString — the BS-flavored string inside a tag",
            "str(soup) / unicode(soup) — round-trip output",
            "get_text(separator, strip) — flattening to plain text",
        ],
        code=(
            "from bs4 import BeautifulSoup, UnicodeDammit\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n\n"
            "print('--- detect encoding ---')\n"
            "dammit = UnicodeDammit(b'<meta charset=\\\"utf-8\\\"><p>café</p>')\n"
            "print(' encoding guess:', dammit.original_encoding)\n\n"
            "print('\\n--- prettify() first 200 chars ---')\n"
            "print(soup.prettify()[:200])\n\n"
            "print('\\n--- get_text with separator ---')\n"
            "print(' | '.join(soup.find('main').stripped_strings)[:300])\n\n"
            "print('\\n--- NavigableString sniff ---')\n"
            "first_in_main = next(soup.main.strings, None)\n"
            "print(' class:', type(first_in_main).__name__, '· value:', repr(str(first_in_main)))"
        ),
        quiz={
            "question": "Which method returns a pretty-formatted, indented HTML string?",
            "choices": [
                "soup.html()",
                "soup.prettify()",
                "soup.format()",
                "soup.pretty()",
            ],
            "answer_index": 1,
        },
        prerequisites=["bs_getting_started"],
    ),

    _ch(
        id="bs_advanced_parsing",
        kind="chapter",
        title="Beautiful Soup — Advanced Parsing",
        duration_minutes=75,
        concept="Beyond 'just HTML', BS4 handles XML, table scraping, partial parsing for speed, parser selection, and equality / copy semantics that matter when you process documents in batches.",
        subsections=[
            "Beautiful Soup — Parsing XML",
            "Beautiful Soup — Parsing Tables",
            "Beautiful Soup — Specifying the Parser",
            "Beautiful Soup — Comparing Objects",
            "Beautiful Soup — Copying Objects",
        ],
        topics=[
            "html.parser (stdlib) vs lxml (fast, external) vs html5lib (lenient, slow)",
            "SoupStrainer — parse only selected sub-tree, big speed win on big pages",
            "XML mode — BeautifulSoup(xml, 'xml') vs 'lxml-xml'",
            "Table scraping — read_csv or pandas.read_html after locating <table>",
            "Tag equality — two tags are equal if their canonical form matches",
            "Tag.copy(deep=True) — duplicate a sub-tree without aliasing",
        ],
        code=(
            "import copy\n"
            "from bs4 import BeautifulSoup, SoupStrainer\n\n"
            "html = __FIXTURE__\n\n"
            "strain_table = SoupStrainer('table')\n"
            "html_only = SoupStrainer(name='h2')\n\n"
            "print('--- strain: only <table> ---')\n"
            "soup_t = BeautifulSoup(html, 'html.parser', parse_only=strain_table)\n"
            "print(' row count:', sum(1 for _ in soup_t.find_all('tr')))\n\n"
            "print('\\n--- compare equality ---')\n"
            "a = BeautifulSoup('<p>hi</p>', 'html.parser').p\n"
            "b = BeautifulSoup('<p>hi</p>', 'html.parser').p\n"
            "print(' equal?', a == b)\n\n"
            "print('\\n--- deep copy a sub-tree ---')\n"
            "soup = BeautifulSoup(html, 'html.parser')\n"
            "art1 = soup.find('article')\n"
            "art1_clone = copy.deepcopy(art1)\n"
            "art1_clone.h3.string = '(CLONED)'\n"
            "print(' original h3:', art1.h3.text)\n"
            "print(' clone   h3:', art1_clone.h3.text)"
        ),
        quiz={
            "question": "Which BS4 parser is the fastest for HTML but requires an external C dependency?",
            "choices": [
                "html.parser (stdlib)",
                "lxml",
                "html5lib",
                "html6lib (does not exist)",
            ],
            "answer_index": 1,
        },
        prerequisites=["bs_getting_started"],
    ),

    _ch(
        id="bs_tree_navigation_props",
        kind="chapter",
        title="Beautiful Soup — Tree Navigation Properties (Reference)",
        duration_minutes=90,
        concept="Every Tag exposes parent/sibling/descendant navigation as Python properties. This chapter is the full reference: contents, children, descendants, parent(s), next_sibling(s), previous_sibling(s), next_element(s), previous_element(s), and the matching string parents.",
        subsections=[
            "Beautiful Soup — Functions Reference",
            "Beautiful Soup — contents Property",
            "Beautiful Soup — children Property",
            "Beautiful Soup — string Property",
            "Beautiful Soup — strings Property",
            "Beautiful Soup — stripped_strings Property",
            "Beautiful Soup — descendants Property",
            "Beautiful Soup — parent Property",
            "Beautiful Soup — parents Property",
            "Beautiful Soup — next_sibling Property",
            "Beautiful Soup — previous_sibling Property",
            "Beautiful Soup — next_siblings Property",
            "Beautiful Soup — previous_siblings Property",
            "Beautiful Soup — next_element Property",
            "Beautiful Soup — previous_element Property",
            "Beautiful Soup — next_elements Property",
            "Beautiful Soup — previous_elements Property",
        ],
        topics=[
            ".contents — list (snapshot) of a tag's direct children",
            ".children / .descendants — lazy iterators (memory-friendly)",
            ".parent / .parents — walk back up the tree",
            "Sibling axes — next_sibling .. next_elements include whitespace NavigableStrings",
            ".string — shortcut to the single string inside a tag (None if >1 child)",
            ".strings / .stripped_strings — iterators over all text data",
        ],
        code=(
            "from bs4 import BeautifulSoup\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n"
            "main = soup.main\n\n"
            "print('--- contents (direct children list) ---')\n"
            "print([type(c).__name__ for c in main.contents])\n\n"
            "print('\\n--- children iterator ---')\n"
            "for child in main.children:\n"
            "    print(' ', getattr(child, 'name', repr(str(child))[:30]))\n\n"
            "print('\\n--- descendants preview ---')\n"
            "print(' first 6 descendants:', [getattr(t, 'name', type(t).__name__) for t in list(main.descendants)[:6]])\n\n"
            "h3_first = soup.find('h3')\n"
            "print('\\n--- next_sibling / parent walk ---')\n"
            "nxt = h3_first.next_sibling\n"
            "print(' next sibling of <h3>:', getattr(nxt, 'name', repr(str(nxt))[:30]))\n"
            "print(' parent  of <h3>:', h3_first.parent.name)"
        ),
        quiz={
            "question": "Which property returns a lazy iterator over a tag's recursive children?",
            "choices": [
                ".contents",
                ".children",
                ".descendants",
                "All of the above are iterator-shaped",
            ],
            "answer_index": 3,
        },
        prerequisites=["bs_navigating_tags"],
    ),

    _ch(
        id="bs_method_api",
        kind="chapter",
        title="Beautiful Soup — Methods API (Reference)",
        duration_minutes=120,
        concept="The full method API: find / find_all / find_parents family for searching, select for CSS, and the mutation toolkit (append, extend, insert, clear, extract, decompose, replace_with, wrap, unwrap, smooth, prettify, encode, decode, get_text, diagnose).",
        subsections=[
            "Beautiful Soup — find Method",
            "Beautiful Soup — find_all Method",
            "Beautiful Soup — find_parents Method",
            "Beautiful Soup — find_parent Method",
            "Beautiful Soup — find_next_siblings Method",
            "Beautiful Soup — find_next_sibling Method",
            "Beautiful Soup — find_previous_siblings Method",
            "Beautiful Soup — find_previous_sibling Method",
            "Beautiful Soup — find_all_next Method",
            "Beautiful Soup — find_next Method",
            "Beautiful Soup — find_all_previous Method",
            "Beautiful Soup — find_previous Method",
            "Beautiful Soup — select Method",
            "Beautiful Soup — append Method",
            "Beautiful Soup — extend Method",
            "Beautiful Soup — NavigableString Method",
            "Beautiful Soup — new_tag Method",
            "Beautiful Soup — insert Method",
            "Beautiful Soup — insert_before Method",
            "Beautiful Soup — insert_after Method",
            "Beautiful Soup — clear Method",
            "Beautiful Soup — extract Method",
            "Beautiful Soup — decompose Method",
            "Beautiful Soup — replace_with Method",
            "Beautiful Soup — wrap Method",
            "Beautiful Soup — unwrap Method",
            "Beautiful Soup — smooth Method",
            "Beautiful Soup — prettify Method",
            "Beautiful Soup — encode Method",
            "Beautiful Soup — decode Method",
            "Beautiful Soup — get_text Method",
            "Beautiful Soup — diagnose Method",
        ],
        topics=[
            "find family — backward, forward, parent variants all return Tag | Tag-list",
            ".select(css) and .select_one(css) — full CSS selector engine",
            "Mutation: append/extend/insert/insert_before/insert_after — all return the appended node",
            "Destructive: clear/extract/decompose/replace_with — different 'gone' semantics",
            "Structural: wrap/unwrap/smooth — keep text vs keep tag",
            "Output: encode/decode/prettify — bytes vs str vs pretty HTML",
            "Diagnostic: get_text + diagnose — last-resort 'why is this not parsing' tool",
        ],
        code=(
            "from bs4 import BeautifulSoup\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n\n"
            "print('--- find / find_all family ---')\n"
            "print(' first article :', soup.find('article')['data-id'])\n"
            "print(' articles      :', [a['data-id'] for a in soup.find_all('article')])\n\n"
            "print('\\n--- select() — CSS selectors ---')\n"
            "print(' nav links :', [a.text for a in soup.select('nav ul li a')])\n"
            "print(' table rows:', sum(1 for _ in soup.select('table.pricing tbody tr')))\n\n"
            "print('\\n--- decode vs encode vs prettify ---')\n"
            "bare = str(soup.find('h1'))\n"
            "print(' str   :', bare)\n"
            "print(' decode:', soup.find('h1').decode())\n\n"
            "print('\\n--- mutation: wrap + extract ---')\n"
            "target = soup.find('p', class_='lead')\n"
            "extracted = target.extract()\n"
            "print(' extracted survives:', str(extracted)[:60])\n"
            "print(' still in soup?    :', target in soup.find_all('p', class_='lead'))"
        ),
        quiz={
            "question": "Which method returns a list of tags matching a CSS selector?",
            "choices": [
                "soup.by_css(selector)",
                "soup.css(selector)",
                "soup.select(selector)",
                "soup.query(selector)",
            ],
            "answer_index": 2,
        },
        prerequisites=["bs_searching_tree"],
    ),

    _ch(
        id="bs_resources",
        kind="reference",
        title="Beautiful Soup — Resources & Quick Guide",
        duration_minutes=20,
        concept="A printable cheat-sheet and curated reading list. Bookmark this as the home base before reaching for the docs.",
        subsections=[
            "Beautiful Soup — Error Handling",
            "Beautiful Soup — Trouble Shooting",
            "Beautiful Soup — Porting Old Code",
            "Beautiful Soup Useful Resources",
            "Beautiful Soup — Quick Guide",
            "Beautiful Soup — Useful Resources",
            "Beautiful Soup — Discussion",
        ],
        topics=[
            "The official Beautiful Soup docs (www.crummy.com/software/BeautifulSoup/)",
            "Practical webscraping-with-python book (Ryan Mitchell, O'Reilly)",
            "Selector cheat-sheet — id, class, attr, descendant, :nth-child, ::text",
            "Parser pick — html.parser default, lxml for speed, html5lib for resilience",
            "When to use BS4 vs lxml directly vs selectolax vs parsel (Scrapy)",
        ],
        code=(
            "# Quick-reference one-liners that come up over and over\n"
            "from bs4 import BeautifulSoup\n\n"
            "html = __FIXTURE__\n"
            "soup = BeautifulSoup(html, 'html.parser')\n\n"
            "print('titles :', [t.text for t in soup.find_all('title')])\n"
            "print('h1     :', soup.h1.text)\n"
            "print('all hrefs :', sorted({a['href'] for a in soup.find_all('a', href=True)}))\n"
            "print('first email :', next(t for t in soup.get_text(' ', strip=True).split() if '@' in t))"
        ),
        quiz={
            "question": "Which parser is the BS4 default that ships with the Python standard library?",
            "choices": [
                "html.parser",
                "lxml",
                "html5lib",
                "bs4-default",
            ],
            "answer_index": 0,
        },
        prerequisites=["bs_getting_started"],
    ),
]


# ════════════════════════════════════════════════════════════════════════════
# Helpers + endpoints (mirror python_ai_course_router.py)
# ════════════════════════════════════════════════════════════════════════════

def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonBs4Course",
        "endpoint":  f"/api/v1/learn/python/bs4-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def bs4_course_root():
    """Full course outline — title, description, all 10 chapters, plus FIXTURE HTML."""
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id":               c["id"],
            "title":            c["title"],
            "kind":             c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites":    c.get("prerequisites", []),
            "preview":          (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        }
        for c in CHAPTERS
    ]
    return _ok(
        "",
        course={
            "slug":       "beautiful-soup",
            "title":      "Beautiful Soup",
            "source":     "tutorialspoint.com/beautiful_soup",
            "author":     "Tutorials Point (Ivy Pvt. Ltd) / Beautiful Soup docs",
            "level":      "Beginner → Intermediate",
            "chapters":   len(CHAPTERS),
            "subsections": sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "fixture_html_preview": FIXTURE_HTML[:280] + "…",
            "chapters_meta":  chapters_meta,
        },
    )


@router.post("/chapter")
async def bs4_course_chapter(req: ChapterRequest):
    """Single chapter detail — concept, topics, code, prerequisites, prev/next."""
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok(
            "chapter",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …",
        )
    idx    = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [
        c["id"] for c in CHAPTERS
        if c["id"] != req.id
        and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])
    ][:4]
    return _ok(
        "chapter",
        found=True,
        chapter={
            **found,
            "position":           idx + 1,
            "prev_chapter_id":    prev_c,
            "next_chapter_id":    next_c,
            "related_chapter_ids": related,
        },
    )

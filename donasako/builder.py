import datetime
import re
import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from .errors import ContentError
from .loader import load_content
from .models import Article, Content

IMAGE = re.compile(r'<img[^>]*? src="([^"]+)"')
# A category with fewer articles only repeats them, so search engines skip it
MIN_INDEXED_ARTICLES = 2


@dataclass(frozen=True)
class Page:
    path: str
    template: str
    context: dict[str, Any] = field(default_factory=dict)
    indexed: bool = True
    modified: datetime.date | None = None


def _pages(content: Content) -> Iterator[Page]:
    yield Page('/', 'index.html')
    yield Page('/404.html', '404.html')
    yield Page('/robots.txt', 'robots.txt')
    yield Page('/whoami/', 'whoami.html')
    if content.cves:
        yield Page('/cves/', 'cves.html')
    if content.certs:
        yield Page('/certs/', 'certs.html')
    if content.talks:
        yield Page('/talks/', 'talks.html')
    if content.articles:
        yield Page('/articles/', 'articles.html', {'category': None, 'articles': content.articles})
        yield Page('/feed.xml', 'feed.xml')
    for category in content.categories:
        articles = [article for article in content.articles if article.category == category]
        yield Page(
            category.path,
            'articles.html',
            {'category': category, 'articles': articles},
            indexed=len(articles) >= MIN_INDEXED_ARTICLES,
        )
    for article in content.articles:
        yield Page(article.path, 'article.html', {'article': article}, modified=article.modified)


def _render(content: Content, templates: Path) -> dict[str, str]:
    environment = Environment(
        loader=FileSystemLoader(templates),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    environment.globals['content'] = content
    pages = list(_pages(content))
    listed = [page for page in pages if page.path.endswith('/') and page.indexed]
    rendered: dict[str, str] = {}
    for page in [*pages, Page('/sitemap.xml', 'sitemap.xml', {'pages': listed})]:
        if page.path in rendered:
            raise ContentError(f'{page.path}: two pages have the same address')
        rendered[page.path] = environment.get_template(page.template).render(
            page.context, path=page.path, indexed=page.indexed
        )
    return rendered


def _check_images(article: Article, root: Path) -> None:
    for source in IMAGE.findall(article.html):
        if source.startswith(('https://', 'http://', 'data:')):
            continue
        folder = root / 'static' if source.startswith('/') else article.folder
        if not (folder / unquote(unescape(source)).lstrip('/')).is_file():
            raise ContentError(f'{article.slug}: image not found: {source}')


def _check_files(content: Content, root: Path) -> None:
    if content.whoami.pgp and not (root / 'static' / 'pgp.asc').exists():
        raise ContentError('whoami.json: pgp is set but static/pgp.asc is missing')
    for article in content.articles:
        _check_images(article, root)


def _copy_files(content: Content, root: Path) -> None:
    output = root / 'dist'
    shutil.rmtree(output, ignore_errors=True)
    shutil.copytree(root / 'static', output, ignore=shutil.ignore_patterns('.*'))
    for article in content.articles:
        shutil.copytree(
            article.folder,
            output / article.path.strip('/'),
            ignore=shutil.ignore_patterns('.*', '*.md'),
        )


def _write_pages(pages: dict[str, str], output: Path) -> None:
    for path, html in pages.items():
        file = output / path.strip('/')
        if path.endswith('/'):
            file /= 'index.html'
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(html, 'utf-8')


def build(root: Path) -> None:
    content = load_content(root / 'content')
    _check_files(content, root)
    pages = _render(content, root / 'templates')
    _copy_files(content, root)
    _write_pages(pages, root / 'dist')

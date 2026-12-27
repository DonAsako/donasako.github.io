import json
from pathlib import Path

import frontmatter
from math_core import LatexError
from pydantic import TypeAdapter
from yaml import YAMLError

from .errors import ContentError
from .markdown import render, render_toc
from .models import Article, Cert, Content, Cve, SiteConfig, Talk, Whoami
from .utils import reading_minutes


def _load_json[T](path: Path, kind: type[T]) -> T:
    try:
        return TypeAdapter(kind).validate_python(json.loads(path.read_text('utf-8')))
    except (OSError, ValueError) as error:
        raise ContentError(f'{path.name}: {error}') from error


def load_cves(folder: Path) -> tuple[Cve, ...]:
    return _load_json(folder / 'cves.json', tuple[Cve, ...])


def load_site(folder: Path) -> SiteConfig:
    return _load_json(folder / 'site.json', SiteConfig)


def load_certs(folder: Path) -> tuple[Cert, ...]:
    return _load_json(folder / 'certs.json', tuple[Cert, ...])


def load_talks(folder: Path) -> tuple[Talk, ...]:
    return _load_json(folder / 'talks.json', tuple[Talk, ...])


def load_whoami(folder: Path) -> Whoami:
    return _load_json(folder / 'whoami.json', Whoami)


def load_article(path: Path) -> Article:
    slug = path.parent.name
    try:
        post = frontmatter.loads(path.read_text('utf-8'))
        return Article.model_validate(
            {
                'minutes': reading_minutes(post.content),
                **post.metadata,
                'category': {'name': post.get('category')},
                'folder': path.parent,
                'slug': slug,
                'html': render(post.content),
                'toc': render_toc(post.content),
            }
        )
    except (ValueError, YAMLError, LatexError) as error:
        raise ContentError(f'{slug}: {error}') from error


def load_articles(folder: Path) -> tuple[Article, ...]:
    articles = (load_article(path) for path in (folder / 'articles').glob('*/article.md'))
    published = (article for article in articles if not article.draft)
    return tuple(sorted(published, key=lambda article: article.date, reverse=True))


def load_content(folder: Path) -> Content:
    return Content(
        site=load_site(folder),
        certs=load_certs(folder),
        cves=load_cves(folder),
        articles=load_articles(folder),
        talks=load_talks(folder),
        whoami=load_whoami(folder),
    )

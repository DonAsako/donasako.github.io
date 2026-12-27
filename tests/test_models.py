import datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from donasako.models import Article, Category, Cve, Link


def test_article_path_comes_from_slug() -> None:
    article = Article(
        folder=Path('wieners-attack'),
        slug='wieners-attack',
        title='A new title',
        category=Category(name='Cryptanalysis'),
        summary='Summary',
        date=datetime.date(2026, 1, 1),
        minutes=12,
        html='',
        toc=(),
    )
    assert article.path == '/articles/wieners-attack/'
    assert article.category.path == '/articles/category/cryptanalysis/'


def test_unknown_field_is_rejected() -> None:
    with pytest.raises(ValidationError, match='txt'):
        Link.model_validate({'url': 'https://example.org', 'label': 'Example', 'txt': 'typo'})


@pytest.mark.parametrize(('field', 'value'), [('id', 'CVE-26-1'), ('score', 10.1)])
def test_invalid_cve_is_rejected(field: str, value: object) -> None:
    data = {'id': 'CVE-2026-0001', 'score': 7.7, 'product': 'Product', 'date': '2026-01-01'}
    with pytest.raises(ValidationError, match=field):
        Cve.model_validate(data | {field: value})


@pytest.mark.parametrize(
    ('score', 'rating'),
    [
        (0, 'none'),
        (0.1, 'low'),
        (3.9, 'low'),
        (4, 'medium'),
        (6.9, 'medium'),
        (7, 'high'),
        (8.9, 'high'),
        (9, 'critical'),
    ],
)
def test_cve_rating(score: float, rating: str) -> None:
    cve = Cve(id='CVE-2026-0001', score=score, product='Product', date=datetime.date(2026, 1, 1))
    assert cve.rating == rating


@pytest.mark.parametrize('url', ['http://example.org', 'mailto:test@example.org', 'example.org'])
def test_link_must_be_https(url: str) -> None:
    with pytest.raises(ValidationError, match='url'):
        Link.model_validate({'url': url, 'label': 'Example', 'text': 'Example'})

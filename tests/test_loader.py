import pytest

from donasako.errors import ContentError
from donasako.loader import load_article, load_content
from tests.conftest import Site


def test_article_fields(site: Site) -> None:
    folder = site.write_article('my-article', body='word ' * 1830, category='Red Team')
    article = load_article(folder / 'article.md')
    assert article.slug == 'my-article'
    assert article.category.path == '/articles/category/red-team/'
    assert article.minutes == 10


def test_minutes_can_be_set(site: Site) -> None:
    folder = site.write_article('one', minutes=42)
    assert load_article(folder / 'article.md').minutes == 42


@pytest.mark.parametrize(
    ('body', 'fields'),
    [
        ('$\\foo$', {}),
        ('Text', {'date': 'yesterday'}),
        ('Text', {'sumary': 'typo'}),
    ],
)
def test_article_error_names_the_article(site: Site, body: str, fields: dict[str, object]) -> None:
    folder = site.write_article('broken', body=body, **fields)
    with pytest.raises(ContentError, match=r'^broken: '):
        load_article(folder / 'article.md')


def test_invalid_yaml_names_the_article(site: Site) -> None:
    file = site.write_article('broken') / 'article.md'
    file.write_text('---\nsummary: RSA: intro\n---\nText\n', 'utf-8')
    with pytest.raises(ContentError, match=r'^broken: '):
        load_article(file)


@pytest.mark.parametrize('text', ['{oops', '[{"id": "CVE-1"}]'])
def test_json_error_names_the_file(site: Site, text: str) -> None:
    (site.root / 'content' / 'cves.json').write_text(text, 'utf-8')
    with pytest.raises(ContentError, match=r'^cves\.json: '):
        load_content(site.root / 'content')


@pytest.mark.parametrize('name', ['site', 'whoami', 'cves', 'certs', 'talks'])
def test_missing_json_names_the_file(site: Site, name: str) -> None:
    (site.root / 'content' / f'{name}.json').unlink()
    with pytest.raises(ContentError, match=rf'^{name}\.json: '):
        load_content(site.root / 'content')


def test_json_with_wrong_encoding_names_the_file(site: Site) -> None:
    (site.root / 'content' / 'cves.json').write_bytes('é'.encode('latin-1'))
    with pytest.raises(ContentError, match=r'^cves\.json: '):
        load_content(site.root / 'content')

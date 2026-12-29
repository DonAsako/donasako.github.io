import json
import re
import shutil
from pathlib import Path

import pytest

from donasako.builder import build
from donasako.errors import ContentError
from tests.conftest import PROJECT, Site

CVE = {'id': 'CVE-2026-0001', 'score': 7.0, 'product': 'Product', 'date': '2026-01-01'}
CERT = {'acronym': 'ABC', 'name': 'Cert', 'issuer': 'Issuer', 'year': 2026, 'url': 'https://example.org'}
TALK = {'title': 'Talk', 'date': '2026-01-01', 'conference': 'Conf'}
FINGERPRINT = '0123456789ABCDEF0123456789ABCDEF01234567'


def test_real_site_has_no_dead_link(tmp_path: Path) -> None:
    for folder in ('content', 'static', 'templates'):
        shutil.copytree(PROJECT / folder, tmp_path / folder)
    build(tmp_path)
    output = tmp_path / 'dist'
    pages = list(output.rglob('*.html'))
    links = {link for page in pages for link in re.findall(r'(?:href|src)="/([^"#]*)', page.read_text('utf-8'))}
    assert links
    external = [
        link for page in pages for link in re.findall(r'<a [^>]*href="https?://[^>]*>', page.read_text('utf-8'))
    ]
    assert external
    assert [link for link in external if 'target="_blank" rel="noopener"' not in link] == []
    assert (output / 'social.png').is_file()
    assert [
        link for link in links if not (output / link).is_file() and not (output / link / 'index.html').is_file()
    ] == []


@pytest.mark.parametrize(('name', 'item'), [('cves', CVE), ('certs', CERT), ('talks', TALK)])
def test_section_appears_only_with_content(site: Site, name: str, item: object) -> None:
    site.build()
    assert not site.has(name)
    assert f'href="/{name}/"' not in site.read('')

    site.write_json(name, [item])
    site.build()
    assert site.has(name)
    assert f'href="/{name}/"' in site.read('')


def test_site_without_articles(site: Site) -> None:
    site.build()
    assert not site.has('articles')
    assert 'href="/articles/"' not in site.read('')


def test_articles_are_newest_first(site: Site) -> None:
    site.write_article('middle', date='2025-01-01')
    site.write_article('newest', date='2026-01-01')
    site.write_article('oldest', date='2024-01-01')
    site.build()
    assert re.findall(r'<a href="/articles/(\w+)/">', site.read('articles')) == ['newest', 'middle', 'oldest']


def test_articles_are_grouped_by_year(site: Site) -> None:
    for slug, date in (('a', '2024-05-01'), ('b', '2026-03-14'), ('c', '2026-01-22')):
        site.write_article(slug, date=date)
    site.build()
    page = site.read('articles')
    assert re.findall(r'<h2>(\d+)</h2>|<a href="/articles/(\w)/">', page) == [
        ('2026', ''),
        ('', 'b'),
        ('', 'c'),
        ('2024', ''),
        ('', 'a'),
    ]


def test_filter_appears_only_with_several_categories(site: Site) -> None:
    site.write_article('one', category='Web')
    site.build()
    assert 'class="filter"' not in site.read('articles')

    site.write_article('two', category='Crypto')
    site.build()
    assert 'class="filter"' in site.read('articles')


def test_draft_is_not_published(site: Site) -> None:
    folder = site.write_article('secret', draft=True)
    (folder / 'image.png').touch()
    site.write_article('public')
    site.build()
    assert not site.has('articles/secret')
    assert 'secret' not in site.read('') + site.read('articles')


def test_category_page_lists_only_its_articles(site: Site) -> None:
    site.write_article('one', category='Web')
    site.write_article('two', category='Crypto')
    site.build()
    page = site.read('articles/category/web')
    assert '/articles/one/' in page
    assert '/articles/two/' not in page


def test_two_pages_with_the_same_address(site: Site) -> None:
    site.write_article('one', category='Web')
    site.write_article('two', category='web')
    with pytest.raises(ContentError, match='/articles/category/web/'):
        site.build()


def test_failed_build_keeps_the_previous_site(site: Site) -> None:
    site.build()
    before = site.read('')
    site.write_article('broken', body='$\\foo$')
    with pytest.raises(ContentError):
        site.build()
    assert site.read('') == before


def test_build_removes_old_pages(site: Site) -> None:
    folder = site.write_article('old')
    site.build()
    shutil.rmtree(folder)
    site.build()
    assert not site.has('articles/old')


def test_files_next_to_an_article_are_published(site: Site) -> None:
    folder = site.write_article('one')
    for name in ('image.png', '.hidden', 'notes.md'):
        (folder / name).touch()
    site.build()
    assert site.has('articles/one/image.png')
    assert not site.has('articles/one/.hidden')
    assert not site.has('articles/one/notes.md')
    assert not site.has('articles/one/article.md')


def test_titles_are_escaped(site: Site) -> None:
    site.write_article('one', title='<script>alert(1)</script>')
    site.build()
    assert '<script>' not in site.read('') + site.read('articles') + site.read('articles/one')


def test_pgp_key(site: Site) -> None:
    whoami = {'bio': [], 'email': 'test@example.org', 'profiles': [], 'pgp': FINGERPRINT}
    site.write_json('whoami', whoami)
    with pytest.raises(ContentError, match=r'pgp\.asc'):
        site.build()

    (site.root / 'static' / 'pgp.asc').touch()
    site.build()
    assert '0123 4567 89AB CDEF 0123 4567 89AB CDEF 0123 4567' in site.read('whoami')
    assert site.has('pgp.asc')


def test_feed_lists_articles(site: Site) -> None:
    site.write_article('one', title='A <b> title', date='2026-01-02')
    site.build()
    feed = (site.root / 'dist' / 'feed.xml').read_text('utf-8')
    assert '<link href="https://example.org/articles/one/"/>' in feed
    assert '<title>A &lt;b&gt; title</title>' in feed
    assert '<updated>2026-01-02T00:00:00Z</updated>' in feed
    assert 'href="/feed.xml"' in site.read('')


def test_no_feed_without_articles(site: Site) -> None:
    site.build()
    assert not site.has('feed.xml')
    assert 'feed.xml' not in site.read('')


def test_toc_appears_only_with_sections(site: Site) -> None:
    site.write_article('short')
    site.write_article('long', body='## Section')
    site.build()
    assert 'class="toc"' not in site.read('articles/short')
    assert '<a href="#section">Section</a>' in site.read('articles/long')


def test_pages_describe_themselves_when_shared(site: Site) -> None:
    site.write_article('one', title='A "quoted" title', summary='About RSA')
    site.build()
    page = site.read('articles/one')
    assert '<link rel="canonical" href="https://example.org/articles/one/">' in page
    assert '<meta property="og:url" content="https://example.org/articles/one/">' in page
    assert '<meta property="og:title" content="A &#34;quoted&#34; title | Test">' in page
    assert '<meta property="og:description" content="About RSA">' in page
    assert '<link rel="canonical" href="https://example.org/">' in site.read('')


def test_sitemap_lists_every_page(site: Site) -> None:
    site.write_article('one', category='Web')
    site.build()
    sitemap = (site.root / 'dist' / 'sitemap.xml').read_text('utf-8')
    assert re.findall(r'<loc>https://example\.org(.*?)</loc>', sitemap) == [
        '/',
        '/whoami/',
        '/articles/',
        '/articles/one/',
    ]


def test_category_is_indexed_only_with_several_articles(site: Site) -> None:
    site.write_article('one', category='Web')
    site.build()
    noindex = '<meta name="robots" content="noindex">'
    assert noindex in site.read('articles/category/web')
    assert noindex not in site.read('articles')

    site.write_article('two', category='Web')
    site.build()
    assert noindex not in site.read('articles/category/web')
    assert '/articles/category/web/' in (site.root / 'dist' / 'sitemap.xml').read_text('utf-8')


def test_every_page_has_its_own_title_and_description(site: Site) -> None:
    for name, item in (('cves', CVE), ('certs', CERT), ('talks', TALK)):
        site.write_json(name, [item])
    site.write_article('one')
    site.build()
    pages = [path.read_text('utf-8') for path in (site.root / 'dist').rglob('index.html')]
    for pattern in (r'<title>(.*?)</title>', r'<meta name="description" content="(.+?)">'):
        values = [value for page in pages for value in re.findall(pattern, page)]
        assert len(values) == len(set(values)) == len(pages)


def test_updated_article(site: Site) -> None:
    site.write_article('one', date='2026-01-02', updated='2026-02-03')
    site.write_article('two', date='2026-01-03')
    site.build()
    data = json_ld(site.read('articles/one'))
    assert (data['datePublished'], data['dateModified']) == ('2026-01-02', '2026-02-03')
    assert json_ld(site.read('articles/two'))['dateModified'] == '2026-01-03'
    sitemap = (site.root / 'dist' / 'sitemap.xml').read_text('utf-8')
    assert '/articles/one/</loc><lastmod>2026-02-03</lastmod>' in sitemap
    feed = (site.root / 'dist' / 'feed.xml').read_text('utf-8')
    assert re.findall(r'<updated>(.{10})', feed) == ['2026-02-03', '2026-01-03', '2026-02-03']


def test_article_updated_before_its_date(site: Site) -> None:
    site.write_article('one', date='2026-01-02', updated='2026-01-01')
    with pytest.raises(ContentError, match='updated is before date'):
        site.build()


def json_ld(page: str) -> dict[str, object]:
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', page)
    assert match
    data = json.loads(match[1])
    assert isinstance(data, dict)
    return data


def test_article_schema(site: Site) -> None:
    site.write_article('one', title='</script> & "quotes"', date='2026-01-02')
    site.build()
    data = json_ld(site.read('articles/one'))
    assert data['headline'] == '</script> & "quotes"'
    assert data['datePublished'] == '2026-01-02'
    assert data['url'] == 'https://example.org/articles/one/'
    assert data['author'] == {'@type': 'Person', 'name': 'Test', 'url': 'https://example.org/'}


def test_home_schema_lists_profiles(site: Site) -> None:
    profile = {'label': 'GitHub', 'text': 'github.com/test', 'url': 'https://github.com/test'}
    site.write_json('whoami', {'bio': [], 'email': 'test@example.org', 'profiles': [profile]})
    site.build()
    data = json_ld(site.read(''))
    assert data['name'] == 'Test'
    assert data['sameAs'] == ['https://github.com/test']


def test_robots_gives_the_sitemap_address(site: Site) -> None:
    site.build()
    robots = (site.root / 'dist' / 'robots.txt').read_text('utf-8')
    assert 'Sitemap: https://example.org/sitemap.xml' in robots

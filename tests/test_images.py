import pytest

from donasako.errors import ContentError
from tests.conftest import Site


@pytest.mark.parametrize('source', ['a.png', '/a.png'])
def test_missing_image_stops_the_build(site: Site, source: str) -> None:
    site.write_article('one', body=f'![Alt]({source})')
    with pytest.raises(ContentError, match=f'one: image not found: {source}'):
        site.build()


def test_existing_and_external_images(site: Site) -> None:
    body = '![](<my image.png>)\n\n![](/logo.png)\n\n![](https://example.org/a.png)\n\n`<img src="code.png">`'
    folder = site.write_article('one', body=body)
    (folder / 'my image.png').touch()
    (site.root / 'static' / 'logo.png').touch()
    site.build()
    assert site.has('articles/one/my image.png')

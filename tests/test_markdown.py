import pytest

from donasako.markdown import render, render_toc


def test_image_title_becomes_a_caption() -> None:
    html = render('![Alt](a.png "A <b> caption")')
    assert html == '<figure><img src="a.png" alt="Alt" /><figcaption>A &lt;b&gt; caption</figcaption></figure>\n'


@pytest.mark.parametrize(
    'body',
    ['![Alt](a.png)', 'Before ![Alt](a.png "Title")', '![Alt](a.png "Title") after', '- ![Alt](a.png "Title")'],
)
def test_other_images_have_no_caption(body: str) -> None:
    html = render(body)
    assert '<img src="a.png"' in html
    assert 'figure' not in html
    assert 'figcaption' not in html


def test_math_becomes_mathml() -> None:
    assert '<math>' in render('So $d < N$.')
    assert '<math display="block">' in render('$$\nx^2\n$$')


@pytest.mark.parametrize('text', ['From $5 to $10.', 'About $5-$10.', 'A $5 or $x price.'])
def test_prices_are_not_math(text: str) -> None:
    assert render(text) == f'<p>{text}</p>\n'


def test_code_is_highlighted() -> None:
    assert '<span class="k">def</span>' in render('```python\ndef f(): ...\n```')


@pytest.mark.parametrize('language', ['', 'unknown'])
def test_code_without_known_language_is_plain_text(language: str) -> None:
    assert '>a &lt; b\n</code>' in render(f'```{language}\na < b\n```')


def test_sections_have_a_link() -> None:
    assert render('## RSA Basics') == (
        '<h2 id="rsa-basics">RSA Basics <a class="header-anchor" href="#rsa-basics">#</a></h2>\n'
    )


@pytest.mark.parametrize('url', ['https://example.org', 'http://example.org', '//example.org'])
def test_external_links_open_in_a_new_tab(url: str) -> None:
    assert render(f'[Link]({url})') == f'<p><a href="{url}" target="_blank" rel="noopener">Link</a></p>\n'


@pytest.mark.parametrize('url', ['/whoami/', '#section', 'file.txt', 'mailto:test@example.org'])
def test_other_links_open_in_the_same_tab(url: str) -> None:
    assert render(f'[Link]({url})') == f'<p><a href="{url}">Link</a></p>\n'


def test_toc_lists_the_sections() -> None:
    source = '## Same\n\n### Detail\n\n## Same\n\n## The $d$ *case*'
    toc = render_toc(source)
    assert [heading.id for heading in toc] == ['same', 'same-1', 'the-case']
    assert toc[2].html == 'The <span class="math inline"><math><mi>d</mi></math></span> <em>case</em>'
    assert all(f'<h2 id="{heading.id}">' in render(source) for heading in toc)

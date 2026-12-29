from itertools import pairwise

from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from math_core import LatexToMathML
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.dollarmath import dollarmath_plugin
from pygments import highlight
from pygments.formatters.html import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

from .models import Heading
from .utils import slugify

EXTERNAL = ('https://', 'http://', '//')
LATEX = LatexToMathML(fancy_error=False)


def _render_math(latex: str, options: dict[str, bool]) -> str:
    return LATEX.convert_with_local_state(latex, displaystyle=options['display_mode'])


def _render_code(code: str, language: str, _attrs: str) -> str:
    try:
        lexer = get_lexer_by_name(language)
    except ClassNotFound:
        lexer = get_lexer_by_name('text')
    return highlight(code, lexer, HtmlFormatter(nowrap=True))


def _add_captions(state: StateCore) -> None:
    for opening, inline, closing in zip(state.tokens, state.tokens[1:], state.tokens[2:], strict=False):
        if opening.type != 'paragraph_open' or opening.hidden or not inline.children:
            continue
        image = inline.children[0]
        if len(inline.children) == 1 and image.type == 'image' and 'title' in image.attrs:
            opening.tag = closing.tag = 'figure'
            inline.children += [
                Token('figcaption_open', 'figcaption', 1),
                Token('text', '', 0, content=str(image.attrs.pop('title'))),
                Token('figcaption_close', 'figcaption', -1),
            ]


def _open_external_links_in_new_tab(state: StateCore) -> None:
    for token in state.tokens:
        for child in token.children or ():
            if child.type == 'link_open' and str(child.attrs['href']).lower().startswith(EXTERNAL):
                child.attrs |= {'target': '_blank', 'rel': 'noopener'}


PARSER = (
    MarkdownIt('commonmark', {'highlight': _render_code})
    .enable('table')
    .use(dollarmath_plugin, renderer=_render_math, allow_space=False, allow_digits=False)
    .use(anchors_plugin, min_level=2, max_level=3, slug_func=slugify, permalink=True, permalinkSymbol='#')
)
PARSER.core.ruler.push('captions', _add_captions)
PARSER.core.ruler.push('external_links', _open_external_links_in_new_tab)


def render(source: str) -> str:
    return str(PARSER.render(source))


def render_toc(source: str) -> tuple[Heading, ...]:
    tokens = PARSER.parse(source)
    return tuple(
        Heading(id=str(opening.attrs['id']), html=str(PARSER.renderInline(title.content)))
        for opening, title in pairwise(tokens)
        if opening.type == 'heading_open' and opening.tag == 'h2' and 'id' in opening.attrs
    )

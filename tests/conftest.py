import json
import shutil
from pathlib import Path

import pytest

from donasako.builder import build

PROJECT = Path(__file__).parent.parent


class Site:
    def __init__(self, root: Path) -> None:
        self.root = root
        shutil.copytree(PROJECT / 'templates', root / 'templates')
        (root / 'static').mkdir()
        (root / 'content' / 'articles').mkdir(parents=True)
        self.write_json('site', {'name': 'Test', 'lead': 'A test site', 'base_url': 'https://example.org'})
        self.write_json('whoami', {'bio': ['Hello'], 'email': 'test@example.org', 'profiles': []})
        for name in ('cves', 'certs', 'talks'):
            self.write_json(name, [])

    def write_json(self, name: str, data: object) -> None:
        (self.root / 'content' / f'{name}.json').write_text(json.dumps(data), 'utf-8')

    def write_article(self, slug: str, body: str = 'Text', **fields: object) -> Path:
        meta = {'title': slug, 'date': '2026-01-01', 'category': 'Web', 'summary': 'Summary'} | fields
        header = ''.join(f'{key}: {json.dumps(value)}\n' for key, value in meta.items())
        folder = self.root / 'content' / 'articles' / slug
        folder.mkdir()
        (folder / 'article.md').write_text(f'---\n{header}---\n{body}\n', 'utf-8')
        return folder

    def build(self) -> None:
        build(self.root)

    def read(self, page: str) -> str:
        return (self.root / 'dist' / page / 'index.html').read_text('utf-8')

    def has(self, file: str) -> bool:
        return (self.root / 'dist' / file).exists()


@pytest.fixture
def site(tmp_path: Path) -> Site:
    return Site(tmp_path)

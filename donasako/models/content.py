import datetime
from typing import Annotated

from pydantic import Field

from .articles import Article, Category
from .base import Model
from .site import SiteConfig, Whoami
from .types import HttpsUrl

RATINGS = ((9.0, 'critical'), (7.0, 'high'), (4.0, 'medium'), (0.1, 'low'))


class Cve(Model):
    id: Annotated[str, Field(pattern=r'^CVE-\d{4}-\d{4,}$')]
    score: Annotated[float, Field(ge=0, le=10)]
    product: str
    date: datetime.date

    @property
    def rating(self) -> str:
        return next((rating for lowest, rating in RATINGS if self.score >= lowest), 'none')

    @property
    def url(self) -> str:
        return f'https://www.cve.org/CVERecord?id={self.id}'


class Cert(Model):
    acronym: str
    name: str
    issuer: str
    year: int
    url: HttpsUrl


class Talk(Model):
    title: str
    date: datetime.date
    conference: str


class Content(Model):
    site: SiteConfig
    certs: tuple[Cert, ...]
    cves: tuple[Cve, ...]
    articles: tuple[Article, ...]
    talks: tuple[Talk, ...]
    whoami: Whoami

    @property
    def categories(self) -> tuple[Category, ...]:
        return tuple(sorted({article.category for article in self.articles}, key=lambda category: category.name))

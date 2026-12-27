import datetime
from pathlib import Path
from typing import Annotated

from pydantic import Field, PositiveInt

from ..utils import slugify
from .base import Model


class Category(Model):
    name: str

    @property
    def path(self) -> str:
        return f'/articles/category/{slugify(self.name)}/'


class Heading(Model):
    id: str
    html: str


class Article(Model):
    folder: Path
    slug: Annotated[str, Field(pattern=r'^[a-z0-9]+(-[a-z0-9]+)*$')]
    title: str
    category: Category
    summary: str
    date: datetime.date
    draft: bool = False
    minutes: PositiveInt
    html: str
    toc: tuple[Heading, ...]

    @property
    def path(self) -> str:
        return f'/articles/{self.slug}/'

import datetime
from pathlib import Path
from typing import Annotated, Self

from pydantic import Field, PositiveInt, model_validator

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
    updated: datetime.date | None = None
    draft: bool = False
    minutes: PositiveInt
    html: str
    toc: tuple[Heading, ...]

    @model_validator(mode='after')
    def _check_updated(self) -> Self:
        if self.updated and self.updated < self.date:
            raise ValueError('updated is before date')
        return self

    @property
    def modified(self) -> datetime.date:
        return self.updated or self.date

    @property
    def path(self) -> str:
        return f'/articles/{self.slug}/'

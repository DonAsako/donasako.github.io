from typing import Annotated

from pydantic import EmailStr, Field

from .base import Model
from .types import HttpsUrl


class Link(Model):
    url: HttpsUrl
    label: str
    text: str


class SiteConfig(Model):
    name: str
    lead: str
    base_url: HttpsUrl


class Whoami(Model):
    bio: tuple[str, ...]
    email: EmailStr
    pgp: Annotated[str, Field(pattern=r'^[0-9A-F]{40}$')] | None = None
    contacts: tuple[Link, ...] = ()
    profiles: tuple[Link, ...]

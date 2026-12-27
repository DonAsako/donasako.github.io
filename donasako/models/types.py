from typing import Annotated

from pydantic import HttpUrl, UrlConstraints

HttpsUrl = Annotated[HttpUrl, UrlConstraints(allowed_schemes=['https'])]

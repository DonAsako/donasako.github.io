import pytest

from donasako.utils import reading_minutes, slugify


@pytest.mark.parametrize(
    ('text', 'slug'),
    [("Wiener's Attack", 'wieners-attack'), ('Élévation de privilèges', 'elevation-de-privileges')],
)
def test_slugify(text: str, slug: str) -> None:
    assert slugify(text) == slug


def test_reading_minutes_is_at_least_one() -> None:
    assert reading_minutes('short') == 1

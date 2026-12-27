import sys
from pathlib import Path

from .builder import build
from .errors import ContentError

if __name__ == '__main__':
    try:
        build(Path())
    except ContentError as error:
        sys.exit(f'Build failed: {error}')

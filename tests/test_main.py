import runpy

import pytest

from tests.conftest import Site


def test_command_builds_the_site(site: Site, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(site.root)
    runpy.run_module('donasako', run_name='__main__')
    assert site.has('index.html')


def test_command_stops_with_a_short_message(site: Site, monkeypatch: pytest.MonkeyPatch) -> None:
    site.write_json('cves', [{}])
    monkeypatch.chdir(site.root)
    with pytest.raises(SystemExit, match=r'^Build failed: cves\.json: '):
        runpy.run_module('donasako', run_name='__main__')

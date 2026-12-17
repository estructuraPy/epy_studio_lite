"""``epy_studio._api``: the one public module, and what it names."""

from __future__ import annotations

import pytest

from epy_studio import _api
from epy_studio._core import _catalog


def test_every_name_the_api_publishes_is_the_catalogs_own() -> None:
    # A facade that wrapped or copied would be a second implementation
    # of the catalog; each public name must BE the catalog's object.
    assert _api.__all__
    for name in _api.__all__:
        assert getattr(_api, name) is getattr(_catalog, name), name


@pytest.mark.parametrize(
    "name", ["App", "apps", "for_build", "entry_point", "installed_exe"]
)
def test_what_the_spec_and_the_build_ask_for_is_public(name: str) -> None:
    assert name in _api.__all__

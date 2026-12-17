"""The one-project package, reached through the epy_export door."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from epy_studio._core import _package


@pytest.fixture
def project(tmp_path: Path) -> tuple[Path, Path]:
    """A synthetic project: one section that lists one deliverable."""
    import epy_kepygit as kepygit

    assets = tmp_path / "deliverables"
    assets.mkdir()
    (assets / "report.pdf").write_bytes(b"%PDF synthetic report")
    kepy = tmp_path / "case.kepy"
    with kepygit.KepyGit(kepy) as git:
        git.commit(
            "studio.json", json.dumps({"deliverables": ["report.pdf"]})
        )
    return kepy, assets


def test_a_project_is_sealed_read_and_restored(
    project: tuple[Path, Path], tmp_path: Path
) -> None:
    kepy, assets = project
    zepy = _package.package(kepy, tmp_path / "case.zepy", assets)
    content = _package.read(zepy)
    assert content["app"] == "epy_studio_lite"
    assert content["title"] == "case"
    assert [a["path"] for a in content["assets"]] == ["report.pdf"]
    restored = _package.restore(
        zepy, tmp_path / "new" / "back.kepy", tmp_path / "back"
    )
    assert restored.name == "back.kepy"
    assert (tmp_path / "back" / "report.pdf").read_bytes() == (
        b"%PDF synthetic report"
    )


def test_a_project_that_was_not_chosen_is_refused(tmp_path: Path) -> None:
    with pytest.raises(_package.PackageError, match="no project"):
        _package.package(None, tmp_path / "x.zepy", tmp_path)


def test_a_restore_never_overwrites_a_project(
    project: tuple[Path, Path], tmp_path: Path
) -> None:
    kepy, assets = project
    zepy = _package.package(kepy, tmp_path / "case.zepy", assets)
    with pytest.raises(_package.PackageError, match="already exists"):
        _package.restore(zepy, kepy, tmp_path / "again")

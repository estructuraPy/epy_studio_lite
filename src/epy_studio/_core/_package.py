"""Seal and reopen one whole project: ONE ``.kepy`` and ONE ``.zepy``.

Studio does not write the archive itself. The project file and its
deliverables folder are sealed, read and restored by the epy_export door,
the single owner of the ``.zepy`` format; this module only reaches that
door and refuses, by name, a path the person did not declare.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from epy_export.epy_suite_connect import (
    PackageError,
    package_project,
    read_project_package,
    restore_project_package,
)

__all__ = ["PackageError", "package", "read", "restore"]

_APP = "epy_studio_lite"


def package(
    kepy_path: str | Path | None,
    zepy_path: str | Path | None,
    deliverables: str | Path | None,
) -> Path:
    """Seal a project ``.kepy`` and its deliverables into one ``.zepy``.

    Args:
        kepy_path: The project file the person chose.
        zepy_path: The archive to write; never defaulted.
        deliverables: The folder the deliverable paths of the project are
            relative to; never defaulted.

    Returns:
        The archive path.

    Raises:
        PackageError: A path was not declared or the door refuses the
            project.
    """
    if not kepy_path:
        raise PackageError("no project .kepy was chosen.")
    return Path(
        package_project(
            kepy_path,
            zepy_path,
            assets_root=deliverables,
            title=Path(kepy_path).stem,
            app=_APP,
        )
    )


def read(zepy_path: str | Path | None) -> dict[str, Any]:
    """Read a project ``.zepy``: its sections and its deliverables.

    Args:
        zepy_path: The package to read; never defaulted.

    Returns:
        What the door's ``read_project_package`` returns.

    Raises:
        PackageError: The package cannot be read.
    """
    return read_project_package(zepy_path)


def restore(
    zepy_path: str | Path | None,
    kepy_path: str | Path | None,
    deliverables: str | Path | None,
) -> Path:
    """Rebuild a working project from a ``.zepy``.

    Args:
        zepy_path: The package to restore.
        kepy_path: The new project ``.kepy``; it must not exist.
        deliverables: The folder the deliverables are extracted into.

    Returns:
        The new ``.kepy`` path.

    Raises:
        PackageError: A path was not declared, the target exists or the
            package is not a readable project package.
    """
    return Path(restore_project_package(zepy_path, kepy_path, deliverables))

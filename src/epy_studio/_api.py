"""The public API of ePy Studio Lite: the application catalog.

Studio is an application, not a calculation library, so what other code
(the PyInstaller spec, the build script, a test) may ask of it is the
catalog: which applications the bundle carries, how each is entered and
where each is installed. The window and the launcher are reached only
through the ``epy_studio`` script.
"""

from __future__ import annotations

from ._core._catalog import (
    App,
    apps,
    entry_point,
    for_build,
    installed_exe,
)

__all__ = ["App", "apps", "entry_point", "for_build", "installed_exe"]

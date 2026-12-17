"""Tests for the ``epy_studio`` package root."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import epy_studio


def test_the_author_is_the_owner() -> None:
    assert epy_studio.__author__ == "Ing. Angel Navarro-Mora M.Sc."


def test_the_root_exports_exactly_its_metadata() -> None:
    assert sorted(epy_studio.__all__) == ["__author__", "__version__"]


def test_the_version_is_a_release_number() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", epy_studio.__version__)


# ----------------------------------------------------------------------
# Merged from test_version_is_one_number.py (tests mirror src one to one).
# ----------------------------------------------------------------------
# The release's version is one number, in three files that must agree.
#
# ``pyproject.toml`` carries a static version, ``__init__`` carries
# ``__version__``, and the Inno Setup script carries its own
# ``#define AppVersion`` -- which also NAMES the installer that is built,
# so a stale one publishes an artifact whose filename is a claim about
# contents it does not have.
#
# ``build.py`` refuses on a mismatch, and that refusal runs only in a
# build. Measured in epy_reports on 2026-09-08: the release gate was
# green -- ruff, the whole suite, housekeeper and pyright -- the tag was
# pushed, and the installer pipeline was the first thing to say the
# number had been bumped in one file out of two. A check the local gate
# cannot run is a check that reports after the release.
#
# The .iss is read here as ``utf-8-sig``: it carries a BOM on purpose,
# because Inno reads a UTF-8 file without one in the machine's ANSI
# codepage and the accented strings in it come out wrong.


ROOT = Path(__file__).resolve().parents[1]


def _match(rel: str, pattern: str, encoding: str = "utf-8") -> str:
    path = ROOT / rel
    found = re.search(pattern, path.read_text(encoding=encoding), re.M)
    assert found, f"{rel} declares no version"
    return found.group(1)


def test_every_file_that_declares_the_version_agrees() -> None:
    declared = {
        "__init__.py": epy_studio.__version__,
        "pyproject.toml": _match(
            "pyproject.toml", r'^version\s*=\s*"([^"]+)"'
        ),
        "epy_studio.iss": _match(
            "windows/epy_studio.iss",
            r'^#define\s+AppVersion\s+"([^"]+)"',
            encoding="utf-8-sig",
        ),
    }
    assert len(set(declared.values())) == 1, declared


def test_it_is_a_release_number() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", epy_studio.__version__)


def test_the_changelog_has_a_heading_for_it() -> None:
    # A tag whose changelog says "Unreleased" is a release nobody can
    # read the notes for.
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{epy_studio.__version__}]" in changelog


# ----------------------------------------------------------------------
# Merged from test_dead_imports.py (tests mirror src one to one).
# ----------------------------------------------------------------------
# Canonical dead-import gate, synced into every application repository.
#
# THE REASON THIS EXISTS. When the PDF stamping moved to epy_export, two
# call sites in epy_reports' window export kept importing the local
# `_core._pdf_footer` that had gone with it. Both sit INSIDE the export
# function, so the package still imported cleanly and nothing failed at
# start-up; and the export tests patch `export_pdf` without running its
# body, so no test reached them. `after_pass1` is on the main path, so
# every PDF export from that window raised ModuleNotFoundError -- in a
# build that had already shipped, and for six days.
#
# An import that names nothing is invisible to review and to a green test
# run. It is not invisible to a parser, and this costs milliseconds.
#
# BOTH spellings are checked, because they fail differently:
#
#     import pkg.gone            -> the module does not exist
#     from pkg.mod import gone   -> pkg.mod exists and does not define it
#
# A check that only resolved modules would pass the second, which is
# exactly the one that shipped.
#
# SYNCED from _packaging/_tooling/dead_import_block.py -- edit it THERE
# and re-copy. A local edit here is overwritten by the next sync.


SRC = Path(__file__).resolve().parents[1] / "src"
PACKAGE = next(
    p for p in SRC.iterdir() if p.is_dir() and p.name.startswith("epy_")
)


def _own_imports(path: Path, tree: ast.AST, package: str) -> list[str]:
    """Dotted names a file imports from its OWN package.

    Absolute and RELATIVE both. Some packages here are written
    almost entirely in relative imports, and a dead one breaks in
    exactly the same way -- skipping them would leave the scan
    reaching nothing in the repositories that need it most.
    """
    # The file's own PACKAGE, which is what a relative import counts
    # from: drop the module name, and for a package __init__ that
    # name is "__init__" -- the same one step either way.
    here = path.relative_to(SRC).with_suffix("").parts[:-1]
    dotted: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            dotted += [
                alias.name
                for alias in node.names
                if alias.name.split(".")[0] == package
            ]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = here[: len(here) - node.level + 1]
                if not base:
                    continue
                stem = ".".join([*base, node.module or ""]).rstrip(".")
            elif node.module and node.module.split(".")[0] == package:
                stem = node.module
            else:
                continue
            dotted += [f"{stem}.{a.name}" for a in node.names]
    return dotted


def _resolves(dotted: str) -> bool:
    """Whether ``dotted`` is a module, a package, or a name inside one."""
    target = SRC.joinpath(*dotted.split("."))
    if target.with_suffix(".py").is_file() or target.is_dir():
        return True
    parent = SRC.joinpath(*dotted.split(".")[:-1])
    leaf = dotted.rsplit(".", 1)[-1]
    for candidate in (parent.with_suffix(".py"), parent / "__init__.py"):
        if candidate.is_file():
            source = candidate.read_text(encoding="utf-8", errors="replace")
            return leaf in ast.dump(ast.parse(source))
    return False


def _source_files() -> list[Path]:
    return [
        path
        for path in sorted(PACKAGE.rglob("*.py"))
        if "__pycache__" not in path.parts
    ]


def test_no_source_file_imports_a_module_that_does_not_exist() -> None:
    # A lazy import inside a function is invisible until that line runs,
    # and the line that shipped broken was one nothing ran.
    dead: list[str] = []
    for path in _source_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for dotted in _own_imports(path, tree, PACKAGE.name):
            if not _resolves(dotted):
                dead.append(f"{path.relative_to(SRC)} imports {dotted}")
    assert not dead, "imports naming nothing on disk: " + "; ".join(dead)


def test_the_check_can_see_a_missing_module() -> None:
    # The control. A resolver that answered True for everything would
    # pass the test above over any amount of rot.
    package = PACKAGE.name
    probe = PACKAGE / "__init__.py"
    tree = ast.parse(f"from {package}._core import _gone_module")
    assert _own_imports(probe, tree, package) == [
        f"{package}._core._gone_module"
    ]
    assert not _resolves(f"{package}._core._gone_module")


def test_the_check_can_see_a_missing_name_in_a_real_module() -> None:
    # The second control, and the half that actually shipped: the module
    # exists, the name in it does not. A module-only resolver says yes.
    package = PACKAGE.name
    probe = PACKAGE / "__init__.py"
    tree = ast.parse(f"from {package} import _a_name_that_is_not_there")
    assert _own_imports(probe, tree, package) == [
        f"{package}._a_name_that_is_not_there"
    ]
    assert not _resolves(f"{package}._a_name_that_is_not_there")


def test_the_scan_reaches_the_files_it_is_meant_to_guard() -> None:
    # The third control: a green run over zero files is not a green run.
    seen = sum(
        len(
            _own_imports(
                p, ast.parse(p.read_text(encoding="utf-8")), PACKAGE.name
            )
        )
        for p in _source_files()
    )
    assert seen >= 10, f"only {seen} own-package import(s) seen"

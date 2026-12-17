"""The application catalog, and what it is allowed to say."""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

from epy_studio._core import _catalog

# What the PyInstaller spec carried IN CODE for each application before
# the lists moved into the catalog. Frozen here so the move can be shown
# to have changed nothing: a bundle built from the data must be the
# bundle that was built from the code.
SPEC_LISTS_BEFORE_THE_MOVE = {
    "epy_reports": (
        (
            "branding",
            "themes",
            "reference_docx",
            "mathjax",
            "csl",
            "mermaid",
            "nomnoml",
        ),
        (),
    ),
    "epy_slides": (
        (
            "branding",
            "themes",
            "reference_pptx",
            "mathjax",
            "revealjs",
            "mermaid",
            "nomnoml",
        ),
        (),
    ),
    "epy_papers": (
        ("branding", "themes", "mathjax", "csl", "mermaid", "nomnoml"),
        (),
    ),

}


def test_catalog_ids_are_unique_and_non_empty() -> None:
    """The catalog is the source of the list; it must not repeat an id."""
    ids = [app.app_id for app in _catalog.apps()]
    assert ids
    assert all(ids)
    assert len(ids) == len(set(ids))


def test_optional_apps_cover_every_non_studio_route() -> None:
    """An adopted or own-installer app may be absent from a bundle."""
    for app in _catalog.apps():
        if app.ships != _catalog.SHIPS_WITH_STUDIO:
            assert app.optional, app.app_id


def test_the_build_lists_match_what_the_spec_carried() -> None:
    # The lists moved from code to data. A dropped asset package is a
    # loader that raises on first use; a dropped hidden import is an
    # ImportError on the user's machine. Neither shows at build time.
    by_id = {app.app_id: app for app in _catalog.apps()}
    for app_id, (assets, hidden) in SPEC_LISTS_BEFORE_THE_MOVE.items():
        assert by_id[app_id].asset_packages == assets, app_id
        assert by_id[app_id].hidden_imports == hidden, app_id
        assert by_id[app_id].icon.endswith(f"{app_id}.ico")


def test_every_entry_is_complete() -> None:
    # A half-filled entry produces a row with a blank label rather than
    # an error, which is the kind of thing nobody notices in a picker.
    for app in _catalog.apps():
        assert app.app_id and app.display and app.description
        assert app.register in _catalog.REGISTER_MODES
        assert app.ships in _catalog.SHIPS_MODES
        if not app.built_here:
            # The build-time columns are empty ON PURPOSE for an application
            # Studio does not build: there is nothing to collect assets for,
            # nothing to hide imports from, and no icon to give an executable
            # this repository never produces. Asserting them would demand
            # invented values, which is worse than a blank label.
            assert not app.asset_packages
            assert not app.hidden_imports
            assert not app.icon
            if app.ships == _catalog.SHIPS_INSTALLED:
                # Studio's INSTALLER installs it, so it NEEDS a component (the
                # .iss [Components] entry that draws its checkbox) and its
                # provenance. It has no Inno AppId of its own -- our installer
                # is what writes the uninstall key.
                assert app.component, f"{app.app_id} installs nothing"
                assert app.upstream, f"adopted {app.app_id} names no source"
                assert not app.own_install_appid, app.app_id
            else:
                # It supplies its own installer: no component OUR .iss draws,
                # and the AppId its own installer records is how we find it.
                assert not app.component
                assert app.own_install_appid, f"{app.app_id} cannot be found"
            continue
        assert app.component
        assert app.asset_packages or app.icon, (
            f"{app.app_id} bundles neither assets nor an icon"
        )
        assert app.icon


def test_an_unknown_register_mode_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = json.loads(_catalog.catalog_path().read_text(encoding="utf-8"))
    data["apps"][0]["register"] = "sometimes"
    bad = tmp_path / "apps.epyson"
    bad.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(_catalog, "catalog_path", lambda: bad)
    with pytest.raises(ValueError, match="sometimes"):
        _catalog.apps()


def test_the_catalog_is_rule_13_shaped() -> None:
    data = json.loads(_catalog.catalog_path().read_text(encoding="utf-8"))
    assert data["config_id"] == _catalog.catalog_path().stem
    assert data["version"].count(".") == 2
    assert len(data["description"]) >= 20
    assert data["audit_status"]


def test_a_missing_catalog_is_loud(monkeypatch, tmp_path) -> None:
    # Raised rather than defaulted. A spec that walks _config too
    # narrowly has silently dropped catalogs before -- all five of one
    # application's, whose loader then raised on first use. An empty
    # selector looks like "nothing is installed", which sends the reader
    # to the installer instead of to the build.
    monkeypatch.setattr(
        _catalog, "catalog_path", lambda: tmp_path / "absent.epyson"
    )
    try:
        _catalog.apps()
    except FileNotFoundError as error:
        assert "catalog" in str(error)
    else:  # pragma: no cover - the assertion above is the point
        raise AssertionError("a missing catalog passed silently")


# --- what the build may carry ------------------------------------------


def _suite_with(tmp_path: Path, *present: str) -> Path:
    """Return a fake suite root holding an entry point for each name."""
    for app_id in present:
        script = tmp_path / app_id / "src" / app_id / "__main__.py"
        script.parent.mkdir(parents=True)
        script.write_text("", encoding="utf-8")
    return tmp_path


def _unbuilt_ids() -> set[str]:
    """Every application Studio never builds, by id.

    The own-installer one (epy_lab) and the adopted ArtCraft ones are
    different KINDS of omission but the same build decision, and a
    hard-coded count in a test is what breaks the day another is adopted.
    """
    return {app.app_id for app in _catalog.apps() if not app.built_here}


def test_an_absent_required_application_refuses_the_build(
    tmp_path: Path,
) -> None:
    # The behaviour there always was, now naming the application. A
    # PUBLIC editor is not the owner's to hand out: a bundle without it
    # is a broken build, not a smaller one.
    suite = _suite_with(tmp_path, "epy_reports", "epy_slides")
    with pytest.raises(SystemExit, match="epy_papers"):
        _catalog.for_build(suite)


def test_install_dir_is_the_launchers_own_folder_when_frozen(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Frozen, every tool shares the launcher executable's own folder --
    # the branch a source checkout (every other test in this file) never
    # takes, because building from source has no executables to share.
    import sys

    exe = tmp_path / "epy_studio.exe"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))
    assert _catalog.install_dir() == tmp_path


def test_the_public_editors_alone_are_a_buildable_bundle(
    tmp_path: Path,
) -> None:
    # What a stranger who clones the PUBLIC repository has. Before the
    # privacy rule this refused, because ePy Draft was required and its
    # repository is private.
    suite = _suite_with(tmp_path, "epy_reports", "epy_slides", "epy_papers")
    built, skipped = _catalog.for_build(suite)
    assert [app.app_id for app in built] == [
        "epy_reports",
        "epy_slides",
        "epy_papers",
    ]
    skipped_optional = {
        line.split()[3].rstrip(":")
        for line in skipped
        if line.startswith("SKIPPED")
    }
    expected_optional = {
        app.app_id
        for app in _catalog.apps()
        if app.optional
        and app.built_here
        and not _catalog.entry_point(app, suite).is_file()
    }
    assert skipped_optional == expected_optional
    assert len(skipped) == len(expected_optional) + len(_unbuilt_ids())
    assert sum("NOT BUILT HERE" in line for line in skipped) == len(
        _unbuilt_ids()
    )


# --- adopted (external) applications -----------------------------------


def _cadcraft() -> _catalog.App:
    return next(app for app in _catalog.apps() if app.app_id == "epy_cadcraft")


class TestTheAdoptedApplications:
    def test_the_three_non_osi_artcraft_projects_are_not_here(self) -> None:
        # artcraft (the flagship) and artcraft-services use a non-OSI
        # fair-source licence forbidding commercial resale and competing
        # products, and artcraftx carries no LICENSE file at all. Adapting
        # any of them into a redistributable bundle is the kind of claim
        # this repository refuses to ship.
        ids = {app.app_id for app in _catalog.apps()}
        assert "artcraft" not in ids
        assert "artcraft-services" not in ids
        assert "artcraftx" not in ids

    def test_an_adopted_entry_without_upstream_is_refused(
        self, monkeypatch, tmp_path
    ):
        data = json.loads(_catalog.catalog_path().read_text(encoding="utf-8"))
        entry = next(
            item for item in data["apps"] if item["id"] == "epy_cadcraft"
        )
        entry.pop("upstream")
        path = tmp_path / "apps.epyson"
        path.write_text(json.dumps(data), encoding="utf-8")
        monkeypatch.setattr(_catalog, "catalog_path", lambda: path)
        with pytest.raises(ValueError, match="needs upstream"):
            _catalog.apps()

    def test_an_adopted_entry_without_a_component_is_refused(
        self, monkeypatch, tmp_path
    ):
        """Sibling of the upstream refusal: Studio's installer is what puts an
        adopted application on the machine, so an entry that ships without
        naming its Inno component promises an install nothing performs."""
        data = json.loads(_catalog.catalog_path().read_text(encoding="utf-8"))
        entry = next(
            item for item in data["apps"] if item["id"] == "epy_cadcraft"
        )
        entry.pop("component")
        path = tmp_path / "apps.epyson"
        path.write_text(json.dumps(data), encoding="utf-8")
        monkeypatch.setattr(_catalog, "catalog_path", lambda: path)
        with pytest.raises(ValueError, match="needs component"):
            _catalog.apps()

    def test_every_adopted_entry_records_its_licence(self) -> None:
        adopted = [
            app
            for app in _catalog.apps()
            if app.ships == _catalog.SHIPS_INSTALLED
        ]
        assert adopted
        for app in adopted:
            assert app.upstream, app.app_id
            assert "MIT OR Apache-2.0" in app.upstream, app.app_id

    def test_the_env_var_name_is_the_documented_shape(self) -> None:
        assert _catalog.external_exe_env("cadcraft") == "EPY_CADCRAFT_EXE"


class TestFindingAnAdoptedApplication:
    @staticmethod
    def _no_env(monkeypatch) -> None:
        monkeypatch.delenv("EPY_CADCRAFT_EXE", raising=False)
        monkeypatch.setattr(_catalog.shutil, "which", lambda _name: None)

    def test_the_environment_variable_wins(self, monkeypatch, tmp_path):
        exe = tmp_path / "cadcraft.exe"
        exe.write_bytes(b"MZ")
        self._no_env(monkeypatch)
        monkeypatch.setenv("EPY_CADCRAFT_EXE", str(exe))
        assert _catalog.installed_exe(_cadcraft()) == exe

    def test_then_path(self, monkeypatch, tmp_path):
        exe = tmp_path / "cadcraft.exe"
        exe.write_bytes(b"MZ")
        self._no_env(monkeypatch)
        monkeypatch.setattr(
            _catalog.shutil,
            "which",
            lambda name: str(exe) if name == "cadcraft" else None,
        )
        assert _catalog.installed_exe(_cadcraft()) == exe

    def test_then_the_conventional_folder(self, monkeypatch, tmp_path):
        self._no_env(monkeypatch)
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        folder = tmp_path / "Programs" / "cadcraft"
        folder.mkdir(parents=True)
        exe = folder / "cadcraft.exe"
        exe.write_bytes(b"MZ")
        assert _catalog.installed_exe(_cadcraft()) == exe

    def test_then_the_launchers_own_crafts_folder(self, monkeypatch, tmp_path):
        """Third step of the lookup order, and the one the others did not
        reach: a bundled install keeps the craft beside the launcher."""
        self._no_env(monkeypatch)
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "empty"))
        launcher = tmp_path / "launcher"
        monkeypatch.setattr(_catalog, "install_dir", lambda: launcher)
        folder = launcher / "crafts" / "cadcraft"
        folder.mkdir(parents=True)
        exe = folder / "cadcraft.exe"
        exe.write_bytes(b"MZ")
        assert _catalog.installed_exe(_cadcraft()) == exe

    def test_an_absent_adopted_application_reads_as_not_installed(
        self, monkeypatch, tmp_path
    ):
        # Absence is the NORMAL answer -- most machines do not have it -- so
        # it comes back as None rather than raising.
        self._no_env(monkeypatch)
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        monkeypatch.delenv("PROGRAMFILES", raising=False)
        monkeypatch.delenv("PROGRAMFILES(X86)", raising=False)
        assert _catalog.installed_exe(_cadcraft()) is None

    def test_it_never_reads_the_registry(self, monkeypatch, tmp_path):
        # An adopted application was not installed by OUR installer, so there
        # is no Inno uninstall key to read -- reaching for one would ask the
        # registry a question it can never answer.
        self._no_env(monkeypatch)
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        monkeypatch.setattr(
            _catalog,
            "_own_install_dirs",
            lambda _app: pytest.fail("an adopted app read the registry"),
        )
        assert _catalog.installed_exe(_cadcraft()) is None


def _clear_cli_env(monkeypatch) -> None:
    """Unset every adopted CLI variable, so a machine's own state is inert."""
    for app in _catalog.apps():
        if app.ships == _catalog.SHIPS_INSTALLED:
            monkeypatch.delenv(
                _catalog.adopted_cli_env(app.exe_stem), raising=False
            )


class TestHandingTheCraftsToALaunchedApp:
    """The hint Studio passes to whatever it launches, so a drawing flow it
    starts can reach the adopted CLIs. A hint, never a dependency."""

    def test_the_cli_env_name_is_the_documented_shape(self) -> None:
        assert _catalog.adopted_cli_env("cadcraft") == "EPY_CADCRAFT_CLI"
        # A SEPARATE variable from the GUI executable's -- two executables.
        assert _catalog.adopted_cli_env(
            "cadcraft"
        ) != _catalog.external_exe_env("cadcraft")

    def test_nothing_installed_is_an_empty_hint(self, monkeypatch) -> None:
        _clear_cli_env(monkeypatch)
        monkeypatch.setattr(_catalog.shutil, "which", lambda _n: None)
        monkeypatch.setattr(_catalog, "installed_exe", lambda _app: None)
        assert _catalog.craft_env() == {}

    def test_the_named_cli_is_used(self, monkeypatch, tmp_path) -> None:
        cli = tmp_path / "cadcraft-cli.exe"
        cli.write_bytes(b"MZ")
        _clear_cli_env(monkeypatch)
        monkeypatch.setattr(_catalog.shutil, "which", lambda _n: None)
        monkeypatch.setattr(_catalog, "installed_exe", lambda _app: None)
        monkeypatch.setenv(_catalog.adopted_cli_env("cadcraft"), str(cli))
        assert _catalog.craft_env() == {"EPY_CADCRAFT_CLI": str(cli)}

    def test_the_cli_is_found_on_path(self, monkeypatch, tmp_path) -> None:
        cli = tmp_path / "cadcraft-cli"
        cli.write_bytes(b"MZ")
        _clear_cli_env(monkeypatch)
        monkeypatch.setattr(_catalog, "installed_exe", lambda _app: None)
        monkeypatch.setattr(
            _catalog.shutil,
            "which",
            lambda name: str(cli) if name == "cadcraft-cli" else None,
        )
        assert _catalog.craft_env() == {"EPY_CADCRAFT_CLI": str(cli)}

    def test_the_cli_is_found_beside_the_gui_executable(
        self, monkeypatch, tmp_path
    ) -> None:
        exe = tmp_path / "cadcraft.exe"
        exe.write_bytes(b"MZ")
        cli = tmp_path / "cadcraft-cli.exe"
        cli.write_bytes(b"MZ")
        _clear_cli_env(monkeypatch)
        monkeypatch.setattr(_catalog.shutil, "which", lambda _n: None)
        monkeypatch.setattr(
            _catalog,
            "installed_exe",
            lambda app: exe if app.app_id == "epy_cadcraft" else None,
        )
        assert _catalog.craft_env() == {"EPY_CADCRAFT_CLI": str(cli)}

    def test_only_adopted_apps_get_a_cli_variable(
        self, monkeypatch, tmp_path
    ) -> None:
        cli = tmp_path / "cadcraft-cli"
        cli.write_bytes(b"MZ")
        _clear_cli_env(monkeypatch)
        monkeypatch.setattr(_catalog, "installed_exe", lambda _app: None)
        monkeypatch.setattr(
            _catalog.shutil,
            "which",
            lambda name: str(cli) if name == "cadcraft-cli" else None,
        )
        # No ePy editor, no sibling library: only the adopted tools.
        assert set(_catalog.craft_env()) == {"EPY_CADCRAFT_CLI"}


# ------------------------------------------------ the adopted download page


def _adopted(**extra) -> _catalog.App:
    """One adopted catalog entry, with the required upstream filled in."""
    fields: dict[str, Any] = {
        "app_id": "cadcraft",
        "display": "ePy CAD",
        "description": "",
        "component": "",
        "register": "none",
        "ships": _catalog.SHIPS_INSTALLED,
        "upstream": "github.com/storytold/cadcraft — MIT OR Apache-2.0",
    }
    fields.update(extra)
    return _catalog.App(**fields)


def test_the_download_page_comes_from_the_upstream_repository() -> None:
    # Studio never ships an adopted application, so "install" means the
    # user fetches it from its own project. The page is derived from the
    # provenance the entry is REQUIRED to carry -- never invented.
    assert _catalog.download_page(_adopted()) == (
        "https://github.com/storytold/cadcraft/releases"
    )


def test_an_explicit_install_page_wins_over_the_derived_one() -> None:
    assert (
        _catalog.download_page(
            _adopted(install_page="https://getartcraft.com/cadcraft")
        )
        == "https://getartcraft.com/cadcraft"
    )


def test_an_upstream_with_no_github_repository_has_no_page() -> None:
    # Nothing to derive and nothing declared: no link, rather than a
    # guessed one.
    assert (
        _catalog.download_page(_adopted(upstream="example.org/x — MIT")) == ""
    )


# ----------------------------------------------------------------------
# Merged from test_build_manifest.py (tests mirror src one to one).
# ----------------------------------------------------------------------
# build.py refuses a bundle whose installer script would lie.
#
# The installer script cannot read the catalog, so it keeps its own copy
# and ``build.py`` checks the two agree. An OPTIONAL application adds a
# second thing to check: its lines must sit inside ``#ifexist`` blocks
# naming its executable, and nowhere else -- one unguarded line is enough
# for ISCC to refuse to compile the day the executable is not there,
# which is the whole case an optional application exists for.


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402 - the repository root, on sys.path above


def _tree(tmp_path: Path) -> Path:
    """Copy the files _verify_manifest reads into a scratch root."""
    for rel in (
        "src/epy_studio/_config/_settings/apps.epyson",
        "src/epy_studio/__init__.py",
        "windows/epy_studio.iss",
        "pyproject.toml",
    ):
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, target)
    return tmp_path


def test_the_real_installer_script_agrees_with_the_catalog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(build, "ROOT", _tree(tmp_path))
    build._verify_manifest()


def test_every_optional_application_is_guarded_and_no_required_one_is(
) -> None:
    # Stated structurally rather than by name, so it keeps holding as
    # applications are added in either direction. An optional
    # application's every line sits inside an #ifexist naming its own
    # executable; a required one's lines sit in the open, because a
    # build without it is a broken build and ISCC should say so.
    iss = (ROOT / "windows" / "epy_studio.iss").read_text(encoding="utf-8")
    guards = list(build._GUARD.finditer(iss))
    assert guards, "no #ifexist block at all"
    # An own-installer application is named NOWHERE -- it supplies its own
    # installer. Everything else the installer touches (optional, and the
    # `installed` ones Studio's own installer copies) is named inside an
    # #ifexist block, because its checkout or its binary may be absent.
    own = build._own_installer_ids()
    optional = build._optional_ids() - own
    exe_of = {
        str(app["id"]): f"{app.get('binary') or app['id']}.exe"
        for app in build._catalog_apps()
    }
    guarded_exes = {match.group("exe") for match in guards}
    assert guarded_exes == {exe_of[app_id] for app_id in optional}

    outside = build._GUARD.sub("", iss)
    for app in build._catalog_apps():
        app_id, component = str(app["id"]), str(app["component"])
        exe = exe_of[app_id]
        if app_id in own:
            assert exe not in iss, f"{exe} is not built and the .iss names it"
            continue
        if app_id in optional:
            assert exe not in outside, f"{exe} names itself outside a guard"
            assert f"Components: {component}" not in outside, component
            assert f'Name: "{component}"' not in outside, component
        else:
            assert exe in outside, f"{exe} is required but only guarded"


def test_a_guard_body_names_the_application_it_guards() -> None:
    # A guard that wraps the wrong lines would compile and install the
    # wrong thing. The [Components] block carries only the component
    # name; every other block carries the executable.
    iss = (ROOT / "windows" / "epy_studio.iss").read_text(encoding="utf-8")
    by_exe = {
        f"{app.get('binary') or app['id']}.exe": str(app["component"])
        for app in build._catalog_apps()
    }
    for match in build._GUARD.finditer(iss):
        exe = match.group("exe")
        body = match.group("body")
        component = by_exe[exe]
        assert exe in body or f'Name: "{component}"' in body, body


def test_a_required_application_missing_from_the_script_still_refuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The contract that was always there.
    root = _tree(tmp_path)
    iss = root / "windows" / "epy_studio.iss"
    text = iss.read_text(encoding="utf-8")
    text = text.replace("epy_papers.exe", "epy_nope.exe")
    iss.write_text(text, encoding="utf-8")
    monkeypatch.setattr(build, "ROOT", root)
    with pytest.raises(SystemExit, match="epy_papers"):
        build._verify_manifest()


def test_the_optional_ids_come_from_the_catalog() -> None:
    # The private applications, plus the adopted ArtCraft ones: both may be
    # absent from a bundle -- the first because its checkout may be missing,
    # the second because its binary may not be staged.
    adopted = frozenset(
        str(app["id"]) for app in build._catalog_apps()
        if app.get("ships") == "installed"
    )
    optional = frozenset(
        str(app["id"]) for app in build._catalog_apps()
        if app.get("optional")
    )
    own_installer = frozenset(
        str(app["id"]) for app in build._catalog_apps()
        if str(app.get("ships", "studio")) == "own_installer"
    )
    assert build._optional_ids() == optional
    # A separate axis: an own-installer app and the adopted apps are both
    # optional, but only the adopted ones are installed by Studio.
    assert build._own_installer_ids() == own_installer
    assert build._installed_ids() == adopted
    assert own_installer <= optional
    assert adopted <= optional


def test_the_installed_applications_are_named_in_the_installer() -> None:
    # `installed` means Studio's OWN installer installs it, so the .iss MUST
    # name the BINARY (cadcraft.exe), inside an #ifexist block (the binary may
    # be absent at build). The FAMILY id (epy_cadcraft.exe) is never a file.
    installed = [
        app for app in build._catalog_apps()
        if app.get("ships") == "installed"
    ]
    assert installed
    iss = (build.ROOT / "windows" / "epy_studio.iss").read_text(
        encoding="utf-8", errors="replace")
    for app in installed:
        binary = str(app.get("binary") or app["id"])
        assert f"{binary}.exe" in iss, binary
        assert f"{app['id']}.exe" not in iss, app["id"]
        assert f'Name: "{app["component"]}"' in iss, app["component"]


def test_the_real_manifest_still_agrees() -> None:
    # The catalog gained twelve adopted rows this session; the installer
    # contract must still hold. This runs the SAME refusal the build runs, so a
    # drift between the catalog and the .iss fails here and not at ship time.
    build._verify_manifest()


# ----------------------------------------------------------------------
# Merged from test_installer_components.py (tests mirror src one to one).
# ----------------------------------------------------------------------
# The page where a person chooses which tools to install.
#
# The installer offers every application as its own component, so a
# machine can take three of them and not the fourth. That choice is only
# real if three things hold, and each fails quietly on its own: every
# application in the catalogue has a component, every component's name is
# translated into both languages the installer speaks, and the file Inno
# reads is decoded the way it was written.


ROOT = Path(__file__).resolve().parents[2]
ISS = ROOT / "windows" / "epy_studio.iss"
CATALOG = ROOT / "src" / "epy_studio" / "_config" / "_settings" / "apps.epyson"

LANGUAGES = ("english", "spanish")


def _script() -> str:
    return ISS.read_text(encoding="utf-8-sig")


def _apps() -> list[dict[str, str]]:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    # ``ships`` is carried, not projected away. It was dropped here at
    # first and every filter written against it silently matched
    # everything -- a guard that reads a key the helper never returns
    # measures nothing and passes.
    return [
        {"id": str(app["id"]), "component": str(app["component"]),
         "ships": str(app.get("ships", "studio"))}
        for app in data["apps"]
    ]


def _messages() -> dict[str, set[str]]:
    """Return the custom message names defined for each language."""
    found: dict[str, set[str]] = {name: set() for name in LANGUAGES}
    block = _script().split("[CustomMessages]", 1)[1].split("\n[", 1)[0]
    for line in block.splitlines():
        match = re.match(r"(\w+)\.(\w+)=", line.strip())
        if match and match.group(1) in found:
            found[match.group(1)].add(match.group(2))
    return found


def test_every_application_is_its_own_component() -> None:
    # Otherwise two tools share one checkbox and nobody can take one
    # without the other.
    script = _script()
    components = set(re.findall(r'^Name: "(\w+)"; Description:', script, re.M))
    # Only what the installer installs. A component is an installer
    # concept, so an application that ships with its own installer
    # declares none -- and demanding one would promise a checkbox this
    # installer never draws.
    declared = {
        str(app["component"]) for app in _apps()
        if str(app.get("ships", "studio")) in ("studio", "installed")
    }
    assert declared <= components
    assert all(
        not str(app["component"]) for app in _apps()
        if str(app.get("ships", "studio")) not in ("studio", "installed")
    )


def test_the_installer_offers_a_choice_at_all() -> None:
    # A custom type is what turns the components page from a list into a
    # choice: without it the page shows what will be installed and the
    # boxes cannot be changed.
    script = _script()
    assert "[Types]" in script
    assert "Flags: iscustom" in script
    # And nothing may suppress the page a person chooses on.
    assert "DisableReadyPage" not in script
    assert "DisableWelcomePage" not in script


def test_every_name_on_that_page_is_translated() -> None:
    # The one page that must not be half translated. Inno translates its
    # own chrome from the .isl file; these strings are ours.
    script = _script()
    used = set(re.findall(r"\{cm:(\w+)\}", script))
    offered = {name for name in used if name.startswith(("Comp", "Type"))}
    assert offered, "the components page carries no translated name"
    defined = _messages()
    for language in LANGUAGES:
        missing = offered - defined[language]
        assert not missing, f"{language} is missing {sorted(missing)}"


def test_no_component_name_is_a_bare_literal() -> None:
    # A literal is a name that cannot be translated, and it reads as
    # English inside a Spanish window without anything saying so.
    for line in _script().splitlines():
        if line.startswith("Name: ") and "Description:" in line:
            assert "{cm:" in line, line


def test_the_script_says_how_to_decode_it() -> None:
    # It carries em dashes. Inno reads a file with no byte-order mark in
    # the machine's ANSI codepage, so without one the names on the
    # choosing page are decoded by luck -- correctly on the machine that
    # wrote them and as mojibake on somebody else's.
    raw = ISS.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "no UTF-8 byte-order mark"
    assert any(byte > 127 for byte in raw), "nothing that needs it"


def test_the_shared_runtime_is_never_optional() -> None:
    # Every component installs one executable; they all share one
    # _internal. A component that could switch the runtime off would
    # leave the others unable to start.
    for line in _script().splitlines():
        if line.startswith('Source: "{#DistDir}\\_internal'):
            assert "Components:" not in line, line


# ----------------------------------------------------------------------
# Merged from test_release_manifest.py (tests mirror src one to one).
# ----------------------------------------------------------------------
# A release cannot quietly ship fewer applications than it promised.
#
# The build is deliberately permissive: an OPTIONAL application is
# optional because its repository is private, so a checkout without it is
# a normal checkout and the build says so and carries on. The release is
# where that permissiveness becomes dangerous, because a short bundle is
# indistinguishable from a complete one once it is an installer.


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "windows" / "build_support"))
import verify_release  # noqa: E402 - build_support, on sys.path above


def _built(tmp_path: Path, *app_ids: str) -> Path:
    """Return a fake dist folder holding an executable for each name."""
    target = tmp_path / "epy_studio"
    target.mkdir()
    for app_id in app_ids:
        (target / f"{app_id}.exe").write_bytes(b"MZ")
    return target


def test_the_manifest_promises_what_the_catalog_can_carry() -> None:
    # A promise the catalog cannot honour is a typo, and a typo here
    # would promise nothing at all.
    ids = verify_release.promised()
    known = {
        str(app["id"])
        for app in json.loads(
            verify_release.CATALOG.read_text(encoding="utf-8")
        )["apps"]
    }
    assert ids, "the manifest promises nothing"
    assert set(ids) <= known


def test_the_current_promise_includes_the_public_apps() -> None:
    # The Lite bundle promises only the public applications; the private
    # ones ship with the complete ePy Studio.
    promised = set(verify_release.promised())
    assert {"epy_reports", "epy_slides", "epy_papers"} <= promised
    assert "epy_draft" not in promised


def test_a_complete_bundle_passes(tmp_path: Path, capsys) -> None:
    target = _built(tmp_path, *verify_release.promised())
    assert verify_release.main(["--target", str(target)]) == 0
    assert "promise kept" in capsys.readouterr().out


def test_a_bundle_short_of_a_promised_application_is_refused(
    tmp_path: Path, capsys
) -> None:
    # The defect this exists to catch: the sibling checkout was not
    # there that day, the build printed one SKIP line nobody read, and
    # the installer went out three applications short.
    promised = verify_release.promised()
    target = _built(tmp_path, *promised[:-1])
    assert verify_release.main(["--target", str(target)]) == 1
    out = capsys.readouterr().out
    assert f"{promised[-1]}.exe" in out
    assert "release.epyson" in out


def test_an_unbuilt_bundle_is_refused(tmp_path: Path) -> None:
    assert verify_release.main(["--target", str(tmp_path / "absent")]) == 1


def test_an_unknown_id_in_the_manifest_is_refused(tmp_path: Path) -> None:
    bad = tmp_path / "release.epyson"
    bad.write_text(
        json.dumps({"must_carry": ["epy_reports", "epy_nope"]}),
        encoding="utf-8",
    )
    with pytest.raises(SystemExit, match="epy_nope"):
        verify_release.promised(bad)


def test_a_missing_manifest_is_loud(tmp_path: Path) -> None:
    # Raised rather than defaulted to "promise nothing", which would
    # make the check pass on every bundle including an empty one.
    with pytest.raises(SystemExit, match="no release manifest"):
        verify_release.promised(tmp_path / "absent.epyson")


def test_the_manifest_is_rule_13_shaped() -> None:
    data = json.loads(verify_release.MANIFEST.read_text(encoding="utf-8"))
    assert data["config_id"] == verify_release.MANIFEST.stem
    assert data["version"].count(".") == 2
    assert len(data["description"]) >= 20
    assert data["audit_status"]


# ---------------------------------------------------------------------------
# An application that ships on its own installer, and the registry it leaves.
# ---------------------------------------------------------------------------


def _own(register: str = "none", appid: str = "{GUID}"):
    return _catalog.App(
        app_id="probe",
        display="Probe",
        description="d",
        component="",
        register=register,
        optional=True,
        ships=_catalog.SHIPS_OWN_INSTALLER,
        own_install_appid=appid,
    )


_GUID = "{3C1F6B2E-9A74-4E0D-8B5A-6F2D1C0E7A91}"
_KEY = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall" rf"\{_GUID}_is1"
)


class _FakeWinreg:
    """Just the names ``_uninstall_location`` uses, keyed by (hive, key)."""

    HKEY_CURRENT_USER = 0
    HKEY_LOCAL_MACHINE = 1

    def __init__(self, entries: dict[tuple[int, str], str]) -> None:
        self._entries = entries

    def OpenKey(self, root, key):  # noqa: N802 - winreg's own spelling
        if (root, key) not in self._entries:
            raise OSError(2, "no such key")
        return _FakeKey(self._entries[(root, key)])

    @staticmethod
    def QueryValueEx(handle, name):  # noqa: N802 - winreg's own spelling
        if name != "InstallLocation":
            raise OSError(2, "no such value")
        return handle.value, 1


class _FakeKey:
    def __init__(self, value: str) -> None:
        self.value = value

    def __enter__(self) -> _FakeKey:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False


def _catalog_with(monkeypatch, tmp_path, **changes) -> None:
    data = json.loads(_catalog.catalog_path().read_text(encoding="utf-8"))
    data["apps"][0].update(changes)
    path = tmp_path / "apps.epyson"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(_catalog, "catalog_path", lambda: path)


def test_only_a_default_registration_claims_the_default() -> None:
    assert _own(register="default").claims_default
    assert not _own(register="none").claims_default


def test_an_unknown_ships_mode_is_refused_rather_than_defaulted(
    monkeypatch, tmp_path
) -> None:
    _catalog_with(monkeypatch, tmp_path, ships="someday")
    with pytest.raises(ValueError, match="ships is 'someday'"):
        _catalog.apps()


def test_shipping_on_its_own_without_an_appid_is_refused(
    monkeypatch, tmp_path
) -> None:
    _catalog_with(
        monkeypatch,
        tmp_path,
        ships=_catalog.SHIPS_OWN_INSTALLER,
        own_install_appid="",
    )
    with pytest.raises(ValueError, match="needs own_install_appid"):
        _catalog.apps()


def test_the_declared_default_folder_is_the_second_route(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(_catalog, "_uninstall_location", lambda _a: None)
    app = _own()
    assert _catalog.installed_exe(app) is None
    folder = tmp_path / "Programs" / "probe"
    folder.mkdir(parents=True)
    (folder / "probe.exe").write_bytes(b"MZ")
    assert _catalog.installed_exe(app) == folder / "probe.exe"


def test_the_recorded_location_wins_and_a_stale_one_falls_through(
    monkeypatch, tmp_path
) -> None:
    chosen = tmp_path / "elsewhere"
    chosen.mkdir()
    (chosen / "probe.exe").write_bytes(b"MZ")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(_catalog, "_uninstall_location", lambda _a: chosen)
    assert _catalog.installed_exe(_own()) == chosen / "probe.exe"
    stale = tmp_path / "gone"
    stale.mkdir()
    monkeypatch.setattr(_catalog, "_uninstall_location", lambda _a: stale)
    assert _catalog.installed_exe(_own()) is None


def test_no_localappdata_is_not_a_crash(monkeypatch) -> None:
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(_catalog, "_uninstall_location", lambda _a: None)
    assert _catalog._own_install_dirs(_own()) == ()


def test_an_empty_appid_asks_the_registry_nothing() -> None:
    assert _catalog._uninstall_location("") is None


def test_a_recorded_location_is_read_back_from_either_hive(
    monkeypatch, tmp_path
) -> None:
    for hive in (0, 1):
        monkeypatch.setitem(
            sys.modules,
            "winreg",
            _FakeWinreg({(hive, _KEY): str(tmp_path)}),
        )
        assert _catalog._uninstall_location(_GUID) == tmp_path


def test_a_key_that_records_nothing_or_is_absent_reads_as_absent(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setitem(
        sys.modules, "winreg", _FakeWinreg({(0, _KEY): ""})
    )
    assert _catalog._uninstall_location(_GUID) is None
    wrong = _KEY.removesuffix("_is1")
    monkeypatch.setitem(
        sys.modules, "winreg", _FakeWinreg({(0, wrong): str(tmp_path)})
    )
    assert _catalog._uninstall_location(_GUID) is None


def test_a_platform_without_winreg_reads_as_absent(monkeypatch) -> None:
    import builtins

    real = builtins.__import__

    def refuse(name, *args, **kwargs):
        if name == "winreg":
            raise ImportError("no winreg here")
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", refuse)
    assert _catalog._uninstall_location(_GUID) is None

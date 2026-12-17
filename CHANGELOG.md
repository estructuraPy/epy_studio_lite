# Changelog

All notable changes to `epy_studio_lite` are documented here.
The format is based on Keep a Changelog and Semantic Versioning.

## [Unreleased]

### Added

- File > Package project (.zepy) and Open project package: one project is
  one `.kepy` and one `.zepy`, sealed and restored through the `epy_export`
  door.
- A step-by-step guide and the shared assistant, which knows the steps.

### Changed

- The package follows the standard four-folder layout (`_config`, `_core`,
  `_design`, `epy_suite_connect`) with one public module; `__main__.py` is
  gone and the launcher is entered through the script declared in
  `pyproject.toml`. The author address is the neutral one.
- `epy_export` and `epy_kepygit` are pinned to a commit instead of a
  version floor: `epy_export>=0.5.1` admitted the `v0.5.1` tag, which
  lacks `PackageError` and `provider_prefs`. CI installs the same commit.

### Fixed

- `ruff` passes again (two E501 lines in `build.py`), so the jobs that
  need the lint job run.
- The panel-availability test no longer needs `epy_agent` installed.

### Removed

- Absolute paths from the author's machine in the `_packaging` scripts and
  in `install_and_verify.ps1`; they read `EPY_SUITE_ROOT` and `EPY_PYTHON`.
- The contact address and profile link from the i18n allowlist
  (`test_i18n.py` and its synced block); no interface here renders them.

## [0.1.4] — 2026-12-08

### Changed

- The Lite ships the shared assistant (`epy_agent`) and no longer carries
  ePy Draft; the release pins epy_docs 1.3.5. Versions 0.1.1 to 0.1.3
  carried the `epy_suite_connect` migration, the installer's update and
  downgrade detection and the pyproject version guard.

## [0.1.0] — 2026-12-04

### Added

- First public build. Carries ePy Reports, ePy Slides, ePy Papers, ePy
  Books, ePy Project and the twelve adopted crafts.
- Its own installer identity (`AppId`,
  `epy_studio_lite-setup-<version>.exe`) and a filtered catalog. The
  private applications (ePy Draft, ePy Quoting, ePy Outreach, ePy Scena,
  ePy Files) are not part of this bundle.

### Notes

- The complete bundle remains in `epy_studio`.

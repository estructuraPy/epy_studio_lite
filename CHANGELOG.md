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

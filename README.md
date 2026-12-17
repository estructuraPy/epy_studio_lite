# ePy Studio Lite

Public entry point and installer for the ePy Suite's public applications:
[epy_reports](https://github.com/estructuraPy/epy_reports),
[epy_slides](https://github.com/estructuraPy/epy_slides),
[epy_papers](https://github.com/estructuraPy/epy_papers), ePy Books and
ePy Project, plus the twelve adopted crafts.

One `setup.exe`, component selection per application, ONE shared
PyInstaller runtime (a single real `_internal/` — no junctions), and a
selector window that forwards a double-clicked `.md` / `.markdown` /
`.qmd` to whichever editor fits the job.

The private applications (ePy Draft, ePy Quoting, ePy Outreach, ePy Scena,
ePy Files) ship only with the complete **ePy Studio**.

## Layout

```
src/epy_studio/
  _config/         catalog (_settings/apps.epyson), step-by-step flow
                   (_settings/workflow.epyson) and icons (_media/)
  _core/           catalog, backend detection, translations, HKCU
                   file-association helpers, project package (.zepy)
  _design/_ui/     selector window and the launcher (--register CLI and
                   the first-start offer a silent install never gets)
  epy_suite_connect/ the door to the sibling libraries
  _api.py          the one public module
epy_studio.spec    multi-exe PyInstaller spec (the catalog's apps + launcher, one COLLECT)
build.py           builds dist/epy_studio/ (installer input)
windows/           Inno Setup script
                   (components: reports/slides/papers/books/project/craft_*)
docs/              user manual (English + Spanish), shipped with the app
```

## Build

From this directory, with the public app repos as siblings (an optional
one may be absent) and `pip install -e` applied to each:

```
python build.py
ISCC.exe windows\epy_studio.iss
```

Output: `dist/epy_studio_lite-setup-<version>.exe`.

## Projects

One project is ONE `.kepy` and ONE `.zepy`. **File > Package project (.zepy)**
seals a project file and its deliverables folder into one package through the
`epy_export` door; **File > Open project package** restores it into a new
`.kepy` and deliverables folder. The step-by-step guide beside the application
cards walks the same flow, and the assistant knows its steps.

## Design notes

- The applications deduplicate through PyInstaller `COLLECT` (identical
  runtime files collapse to one copy) — never share a runtime through
  NTFS junctions: the Windows loader refuses DLLs behind reparse points.
- Windows 10/11 cannot be given a default app silently (`UserChoice` is
  HMAC-signed); the installer registers capabilities and the user
  confirms once in Settings → Default apps.

## License

MIT — Ing. Angel Navarro-Mora M.Sc., ANM Ingeniería.

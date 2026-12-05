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
launcher.py        selector window, the --register CLI, and the
                   first-start offer a silent install never gets
_core/winreg_assoc HKCU file-association helpers (Studio identity)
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

## Design notes

- The applications deduplicate through PyInstaller `COLLECT` (identical
  runtime files collapse to one copy) — never share a runtime through
  NTFS junctions: the Windows loader refuses DLLs behind reparse points.
- Windows 10/11 cannot be given a default app silently (`UserChoice` is
  HMAC-signed); the installer registers capabilities and the user
  confirms once in Settings → Default apps.

## License

MIT — Ing. Angel Navarro-Mora M.Sc., ANM Ingeniería.

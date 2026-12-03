# ZeroTier Message Wall - Windows installer/uninstaller

## Fixed installer behavior

- `install.ps1` now defines `param(...)` before using `$SourceExe`.
- `-SourceExe` is passed to the elevated process as an absolute path.
- Shortcut creation uses named parameters to avoid PowerShell argument binding ambiguities.
- The EXE and installer verify paths with `Test-Path -LiteralPath`.
- Startup is created in the current user's `shell:startup` folder.
- `uninstall.ps1` starts cleanup after its own process exits.

## Install

Run `build_exe.bat`, then `install.bat`.

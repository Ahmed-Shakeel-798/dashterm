# dashterm

A terminal dashboard for Windows, built with Python and Textual.

## Development

```
pip install -e .[dev]
dashterm
pytest
```

## Configuration

Settings are optional. Copy `config.example.toml` to
`%APPDATA%\dashterm\config.toml` on Windows (`~/.config/dashterm/config.toml`
elsewhere). Invalid values fall back to defaults and show a warning at startup.

## Building dashterm.exe

On Windows, from the repository root:

```
.\scripts\build.ps1
```

This produces a single `dist\dashterm.exe` that needs no Python install. Run it
from Windows Terminal. To use it everywhere, put the file in a folder on your
`PATH` and run `dashterm`.

Pushing to `main` also builds the exe on GitHub (Actions tab, artifact
`dashterm-windows`). Pushing a tag like `v0.1.0` attaches it to a release.

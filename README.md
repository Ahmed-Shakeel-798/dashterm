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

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

## Theme

dashterm starts in a synthwave theme (neon pink and cyan on deep indigo). Press
`Ctrl+P` and search "theme" to try others, then set `theme = "name"` at the top of the
config file to make your choice stick.

## Data and history

Your to-do list (`todos.json`) and a complete history (`history.jsonl`) are kept in
`%APPDATA%\dashterm`. The history records every task being created, completed,
reopened or deleted, with the exact time, one JSON object per line. Lines are only
ever added, so deleting a task never erases its history. Tasks completed on an earlier
day leave the sidebar but stay in the history.

To keep these files somewhere else (for example a OneDrive folder for backup), set
`data_dir` under `[storage]` in the config file.

## Alarms

The Clock panel holds your alarms. Press `Ctrl+R` to jump to its input and type:

| You type | Result |
|---|---|
| `7:30 wake up` | rings at the next 7:30 (today if it is still ahead, otherwise tomorrow) |
| `7pm gym` / `7:30pm` | 12-hour times work too |
| `7:30 daily gym` | rings every day |
| `in 20m tea` / `in 1h30m` | a timer from now |

When an alarm is due, a flashing alarm screen takes over the dashboard and beeps (on
Windows). Press `Enter` to dismiss it or `S` to snooze (5 minutes, or `snooze_minutes`
under `[alarm]`). Alarms only ring while dashterm is open: one that came due while it was
closed is reported as missed when you next start it.

Press `Down` to move into the list. `Space` switches an alarm off or on, `d` (or
`Delete`) removes it, `Esc` goes back to the input. Alarms are saved in `alarms.json`
next to your to-do list.

## Volume

On the Sound panel: `F3` turns the volume down, `F4` up, `F5` mutes or unmutes (you can
also click the three buttons). `Ctrl+Down` / `Ctrl+Up` do the same as `F3` / `F4` in
terminals that pass them through. Each press changes the volume by 5% (set `volume_step`
under `[sound]` to change it). Turning it up while muted unmutes.

## To-do list

The sidebar on the right keeps a to-do list, saved to `todos.json` next to the
config file, so it survives restarts.

| Key | Action |
|---|---|
| `Ctrl+T` | Jump to the to-do input |
| `Enter` | Add the typed item |
| `Down` | Move from the input into the list |
| `Up` / `Down` | Move through items |
| `Space` or `Enter` | Mark done (the task then leaves the list; see `F2`) |
| `d`, `Delete` or `Backspace` | Delete the item |
| `Esc` | Back to the input |
| `Ctrl+L` | Jump back to the launcher |
| `Ctrl+B` | Hide or show the sidebar (the panels use the space) |
| `F2` | Open the history, day by day (`Esc` closes it) |

Finished tasks leave the sidebar immediately and are kept in the history (`F2`). To
keep them in the list until the next day instead, set `hide_done = false` under `[todo]`.

To start with the sidebar hidden, set `start_hidden = true` under `[todo]` in the config file.

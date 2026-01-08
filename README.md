# Schedule Manager (TUI with dark theme)

Simple schedule manager with a Terminal UI (Textual) and a CLI fallback.

## Features
- Add / List / Edit / Delete / Search events
- Day / Week / Month listing
- Local JSON persistence: `schedule.json`
- Dark terminal theme (Textual app)

## Install

```bash
python -m pip install textual python-dateutil
```

## Run

- Start the TUI (recommended):

```bash
python Schedule.py
```

- Use the CLI fallback:

```bash
python Schedule.py --cli add --title "Meeting" --start "2026-01-08 09:00"
python Schedule.py --cli list --mode day --day 2026-01-08
```

## TUI Controls
- a: add event (enter: title ; start ; [end] ; [desc])
- e: edit selected event
- d: delete selected event
- /: search
- l: cycle list mode (all/day/week/month)
- q: quit
## Desktop GUI (PySimpleGUI)

A simple desktop GUI with a dark theme is available in `desktop_gui.py`.

Install:

```bash
pip install PySimpleGUI
```

Run:

```bash
python desktop_gui.py
```

Features: add / edit / delete / search / refresh. Events are stored in `schedule.json`.

## Web UI (Flask)

A web-based interface is available at http://localhost:5000 (dark theme).

Install:

```bash
pip install Flask
```

Run:

```bash
python web_gui.py
```

Open: http://127.0.0.1:5000

Features: add / edit / delete / search, JSON API at `/api/events`.
## Notes
- Date parsing uses `python-dateutil` so many natural date/time formats are accepted.
- Events are stored in `schedule.json` next to `Schedule.py`.

If you want, I can add recurring events, reminders, iCal export or Google Calendar sync next — tell me which you'd like. ✅
"""
Schedule manager — Terminal TUI (dark theme) with a CLI fallback.

Features (defaults):
- Add / List / Edit / Delete / Search events
- Day / Week / Month listing
- Local JSON persistence: `schedule.json`
- Dark theme (Textual TUI)

Usage:
- Install: pip install textual python-dateutil
- Run TUI: python Schedule.py
- Run CLI: python Schedule.py --cli add --title "Meeting" --start "2026-01-08 09:00"

Keybindings in TUI:
- a: add event (compact entry)
- e: edit selected event
- d: delete selected event
- /: search
- l: cycle list mode (all/day/week/month)
- q: quit

Author: GitHub Copilot (Raptor mini (Preview))
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional
import uuid

try:
    from dateutil import parser as dateparser
except Exception:
    print("Missing dependency: python-dateutil. Install with: pip install python-dateutil")
    raise

SCHEDULE_PATH = Path(__file__).with_name("schedule.json")


@dataclass
class Event:
    id: str
    title: str
    start: str  # ISO datetime
    end: Optional[str] = None
    description: Optional[str] = ""
    tz: Optional[str] = None
    repeat: Optional[str] = None
    created_at: str = datetime.utcnow().isoformat()

    def to_dict(self):
        return asdict(self)

    @property
    def start_dt(self) -> datetime:
        return dateparser.parse(self.start)

    @property
    def end_dt(self) -> Optional[datetime]:
        return dateparser.parse(self.end) if self.end else None


class Schedule:
    def __init__(self, path: Path = SCHEDULE_PATH):
        self.path = path
        self.events: List[Event] = []
        self.load()

    def load(self):
        if self.path.exists():
            try:
                items = json.loads(self.path.read_text())
                self.events = [Event(**it) for it in items]
            except Exception:
                self.events = []
        else:
            self.events = []

    def save(self):
        self.path.write_text(json.dumps([e.to_dict() for e in self.events], indent=2))

    def add_event(self, title: str, start: str, end: Optional[str] = None, description: Optional[str] = "", tz: Optional[str] = None, repeat: Optional[str] = None) -> Event:
        ev = Event(id=str(uuid.uuid4()), title=title, start=dateparser.parse(start).isoformat(), end=dateparser.parse(end).isoformat() if end else None, description=description, tz=tz, repeat=repeat)
        self.events.append(ev)
        self.events.sort(key=lambda e: e.start)
        self.save()
        return ev

    def delete_event(self, event_id: str) -> bool:
        orig = len(self.events)
        self.events = [e for e in self.events if e.id != event_id]
        changed = len(self.events) != orig
        if changed:
            self.save()
        return changed

    def edit_event(self, event_id: str, **kwargs) -> Optional[Event]:
        for e in self.events:
            if e.id == event_id:
                for k, v in kwargs.items():
                    if v is None:
                        continue
                    if k in ("start", "end") and v:
                        setattr(e, k, dateparser.parse(v).isoformat())
                    elif hasattr(e, k):
                        setattr(e, k, v)
                self.save()
                return e
        return None

    def find(self, query: str) -> List[Event]:
        q = query.lower()
        return [e for e in self.events if q in e.title.lower() or q in (e.description or "").lower()]

    def list_events(self, mode: str = "all", ref: Optional[datetime] = None) -> List[Event]:
        if ref is None:
            ref = datetime.now()
        if mode == "all":
            return list(self.events)
        if mode == "day":
            start = datetime(ref.year, ref.month, ref.day)
            end = start + timedelta(days=1)
        elif mode == "week":
            start = datetime(ref.year, ref.month, ref.day) - timedelta(days=ref.weekday())
            end = start + timedelta(days=7)
        elif mode == "month":
            start = datetime(ref.year, ref.month, 1)
            # next month start
            if ref.month == 12:
                end = datetime(ref.year + 1, 1, 1)
            else:
                end = datetime(ref.year, ref.month + 1, 1)
        else:
            return list(self.events)
        return [e for e in self.events if start <= e.start_dt < end]


# TUI using Textual. If not installed, provide a CLI fallback.
try:
    from textual.app import App, ComposeResult
    from textual.containers import Container
    from textual.widgets import Header, Footer, DataTable, Static, Input
    from textual.reactive import reactive
    from textual.events import Key
    HAS_TEXTUAL = True
except Exception:
    HAS_TEXTUAL = False


if HAS_TEXTUAL:
    class ScheduleApp(App):
        CSS = """
        Screen {
            background: #060607;
            color: #e6eef6;
        }
        Header {
            background: #060607;
            color: #ffd580;
            height: 3;
        }
        Footer {
            background: #060607;
            color: #9ecbff;
        }
        DataTable {
            background: #0b0b0d;
            color: #cbd6e8;
            border: tall $primary;
        }
        DataTable > .row.--highlight {
            background: #0e1720;
        }
        .title {
            color: #ffd580;
        }
        .muted {
            color: #8892a6;
        }
        
        .help {
            background: #071018;
            color: #9ecbff;
            padding: 1 2;
            border: round $primary;
        }
        """

        BINDINGS = [
            ("a", "add", "Add"),
            ("e", "edit", "Edit"),
            ("d", "delete", "Delete"),
            ("/", "search", "Search"),
            ("l", "cycle_list", "Cycle List Mode"),
            ("h", "help", "Help"),
            ("q", "quit", "Quit"),
        ]

        list_mode = reactive("all")

        def __init__(self, schedule: Schedule, **kwargs):
            super().__init__(**kwargs)
            self.schedule = schedule

        def compose(self) -> ComposeResult:
            yield Header(show_clock=True)
            with Container():
                yield Static("Press 'a' to add, 'e' to edit, 'd' to delete, '/' to search, 'l' to cycle view.", classes="muted")
                self.table = DataTable(id="events")
                yield self.table
                self.prompt = Input(placeholder="Command input...", id="prompt")
                yield self.prompt
            yield Footer()

        def on_mount(self):
            self.table.add_columns("ID", "Title", "Start", "End")
            self.refresh_table()
            self.prompt.display = False

        def refresh_table(self):
            self.table.clear()
            for ev in self.schedule.list_events(self.list_mode):
                self.table.add_row(ev.id[:8], ev.title, ev.start_dt.strftime("%Y-%m-%d %H:%M"), ev.end_dt.strftime("%Y-%m-%d %H:%M") if ev.end_dt else "")

        def action_add(self):
            # Show prompt for compact input: title ; start ; [end] ; [description]
            self.prompt.value = ""
            self.prompt.placeholder = "Add: title ; start ; [end] ; [description]"
            self.prompt.display = True
            self.set_focus(self.prompt)
            self._action = "add"

        def action_edit(self):
            if not self.table.cursor_row and self.table.row_count == 0:
                return
            row = self.table.cursor_row
            if row is None:
                return
            row_id = self.table.get_row(row)[0]
            # find full id
            ev = next((e for e in self.schedule.events if e.id.startswith(row_id)), None)
            if not ev:
                return
            self.prompt.value = ev.title + " ; " + ev.start + (" ; " + (ev.end or "")) + " ; " + (ev.description or "")
            self.prompt.placeholder = "Edit: title ; start ; [end] ; [description]"
            self.prompt.display = True
            self.set_focus(self.prompt)
            self._action = "edit:" + ev.id

        def action_delete(self):
            row = self.table.cursor_row
            if row is None:
                return
            row_id = self.table.get_row(row)[0]
            ev = next((e for e in self.schedule.events if e.id.startswith(row_id)), None)
            if ev:
                self.schedule.delete_event(ev.id)
                self.refresh_table()

        def action_search(self):
            self.prompt.value = ""
            self.prompt.placeholder = "Search: type text and press Enter"
            self.prompt.display = True
            self.set_focus(self.prompt)
            self._action = "search"

        def action_help(self):
            # show a small help banner
            self.sub_title = "Keys: a add | e edit | d delete | / search | l cycle | h help | q quit"
            self.query_one("Footer").update()
            # fade subtitle after a moment
            self.set_timer(3.0, lambda: setattr(self, 'sub_title', ''))

        def action_cycle_list(self):
            modes = ["all", "day", "week", "month"]
            idx = modes.index(self.list_mode)
            self.list_mode = modes[(idx + 1) % len(modes)]
            self.refresh_table()
            self.sub_title = f"View: {self.list_mode}"

        async def on_input_submitted(self, event: Input.Submitted):
            value = event.value.strip()
            act = getattr(self, "_action", None)
            self.prompt.display = False
            self.set_focus(self.table)
            if not act:
                return
            if act == "add":
                parts = [p.strip() for p in value.split(";")]
                if len(parts) < 2:
                    return
                title, start = parts[0], parts[1]
                end = parts[2] if len(parts) >= 3 and parts[2] else None
                desc = parts[3] if len(parts) >= 4 else ""
                self.schedule.add_event(title=title, start=start, end=end, description=desc)
                self.refresh_table()
            elif act.startswith("edit:"):
                eid = act.split(":", 1)[1]
                parts = [p.strip() for p in value.split(";")]
                kwargs = {}
                if len(parts) >= 1:
                    kwargs["title"] = parts[0]
                if len(parts) >= 2:
                    kwargs["start"] = parts[1]
                if len(parts) >= 3 and parts[2]:
                    kwargs["end"] = parts[2]
                if len(parts) >= 4:
                    kwargs["description"] = parts[3]
                self.schedule.edit_event(eid, **kwargs)
                self.refresh_table()
            elif act == "search":
                results = self.schedule.find(value)
                self.table.clear()
                for ev in results:
                    self.table.add_row(ev.id[:8], ev.title, ev.start_dt.strftime("%Y-%m-%d %H:%M"), ev.end_dt.strftime("%Y-%m-%d %H:%M") if ev.end_dt else "")

        def on_key(self, event: Key) -> None:  # simple mapping so keys work when focus in table
            if event.key == "q":
                self.exit()

        def action_quit(self):
            self.exit()

    def run_tui(schedule: Schedule):
        app = ScheduleApp(schedule)
        app.run()


# Simple CLI fallback
def run_cli(schedule: Schedule, argv: Optional[List[str]] = None):
    parser = argparse.ArgumentParser(prog="schedule", description="Simple Schedule Manager")
    sub = parser.add_subparsers(dest="cmd")

    addp = sub.add_parser("add")
    addp.add_argument("--title", required=True)
    addp.add_argument("--start", required=True)
    addp.add_argument("--end")
    addp.add_argument("--desc", default="")

    listp = sub.add_parser("list")
    listp.add_argument("--mode", choices=["all", "day", "week", "month"], default="all")
    listp.add_argument("--day")

    delp = sub.add_parser("delete")
    delp.add_argument("id", help="Event id (prefix allowed)")

    editp = sub.add_parser("edit")
    editp.add_argument("id", help="Event id (prefix allowed)")
    editp.add_argument("--title")
    editp.add_argument("--start")
    editp.add_argument("--end")
    editp.add_argument("--desc")

    searchp = sub.add_parser("search")
    searchp.add_argument("query")

    args = parser.parse_args(argv)
    if args.cmd == "add":
        ev = schedule.add_event(args.title, args.start, args.end, args.desc)
        print("Added:", ev.id, ev.title, ev.start)
    elif args.cmd == "list":
        ref = dateparser.parse(args.day) if args.day else None
        evs = schedule.list_events(mode=args.mode, ref=ref)
        for e in evs:
            print(f"{e.id[:8]}  {e.title}  {e.start_dt.strftime('%Y-%m-%d %H:%M')}  {e.end_dt.strftime('%Y-%m-%d %H:%M') if e.end_dt else ''}")
    elif args.cmd == "delete":
        found = next((e for e in schedule.events if e.id.startswith(args.id)), None)
        if found and schedule.delete_event(found.id):
            print("Deleted", found.id)
        else:
            print("Not found")
    elif args.cmd == "edit":
        found = next((e for e in schedule.events if e.id.startswith(args.id)), None)
        if not found:
            print("Not found")
        else:
            kwargs = {k: getattr(args, k) for k in ("title", "start", "end", "desc") if getattr(args, k) is not None}
            schedule.edit_event(found.id, **kwargs)
            print("Updated", found.id)
    elif args.cmd == "search":
        for e in schedule.find(args.query):
            print(f"{e.id[:8]}  {e.title}  {e.start_dt.strftime('%Y-%m-%d %H:%M')}")
    else:
        parser.print_help()


def main():
    schedule = Schedule()
    cli_flag = "--cli" in sys.argv
    if cli_flag:
        # pass everything after --cli
        try:
            i = sys.argv.index("--cli")
            run_cli(schedule, sys.argv[i + 1 :])
        except Exception:
            run_cli(schedule, sys.argv[1:])
    else:
        if HAS_TEXTUAL:
            run_tui(schedule)
        else:
            print("Textual not installed. Run with --cli or install textual: pip install textual")


if __name__ == "__main__":
    main()

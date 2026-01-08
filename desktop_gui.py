"""Desktop GUI (dark theme) for the Schedule manager using PySimpleGUI.

Run: pip install PySimpleGUI
Then: python desktop_gui.py
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import PySimpleGUI as sg
except Exception:
    print("Missing dependency: PySimpleGUI. Install with: pip install PySimpleGUI")
    raise

try:
    from Schedule import Schedule
    from dateutil import parser as dateparser
except Exception as e:
    print("Error importing Schedule or dateutil:", e)
    raise


def fmt_event(e):
    start = e.start_dt.strftime("%Y-%m-%d %H:%M") if e.start_dt else ""
    end = e.end_dt.strftime("%Y-%m-%d %H:%M") if e.end_dt else ""
    return f"{e.id[:8]} | {e.title} | {start} - {end}"


def build_window(schedule: Schedule):
    # Use modern dark setting if available
    try:
        sg.theme("DarkGrey13")
    except Exception:
        try:
            sg.ChangeLookAndFeel("Dark")
        except Exception:
            pass

    events = schedule.list_events("all")
    event_list = [fmt_event(e) for e in events]

    left_col = [
        [sg.Text("Events", font=("Inter", 14), text_color="#ffd580")],
        [sg.Input(key='-SEARCH-', size=(40,1), tooltip='Search events'), sg.Button('Search', key='-DOSEARCH-')],
        [sg.Listbox(event_list, size=(60, 18), key="-LIST-", enable_events=True)],
        [sg.Button("Refresh"), sg.Button("Open"), sg.Button("Quit")],
    ]

    right_col = [
        [sg.Text("Event Details", font=("Inter", 12))],
        [sg.Text("Title")],
        [sg.Input(key="-TITLE-", size=(30,1))],
        [sg.Text("Start (e.g. 2026-01-10 09:00)")],
        [sg.Input(key="-START-", size=(30,1))],
        [sg.Text("End (optional)")],
        [sg.Input(key="-END-", size=(30,1))],
        [sg.Text("Description")],
        [sg.Input(key="-DESC-", size=(30,1))],
        [sg.Button("Add", size=(8,1)), sg.Button("Edit", size=(8,1)), sg.Button("Delete", size=(8,1))],
    ]

    layout = [[sg.Column(left_col), sg.VerticalSeparator(), sg.Column(right_col)]]

    return sg.Window("Schedule Manager (Desktop GUI)", layout, finalize=True)


def refresh_list(window, schedule: Schedule):
    events = schedule.list_events("all")
    window["-LIST-"].update([fmt_event(e) for e in events])


def parse_selected(item_text: str):
    # item_text format: "<id> | title | yyyy-mm-dd hh:mm - yyyy-mm-dd hh:mm"
    if not item_text:
        return None
    try:
        return item_text.split("|")[0].strip()
    except Exception:
        return None


def main():
    schedule = Schedule()
    window = build_window(schedule)

    while True:
        event, values = window.read()
        if event in (sg.WINDOW_CLOSED, "Quit"):
            break
        if event == "Refresh":
            schedule.load()
            refresh_list(window, schedule)
        elif event == "Search":
            q = sg.popup_get_text("Search query:")
            if q:
                res = schedule.find(q)
                if res:
                    window["-LIST-"].update([fmt_event(e) for e in res])
                else:
                    sg.popup("No results")
        elif event == "Add":
            title = values["-TITLE-"]
            start = values["-START-"]
            end = values["-END-"]
            desc = values["-DESC-"]
            if not title or not start:
                sg.popup("Title and Start are required")
                continue
            try:
                schedule.add_event(title=title, start=start, end=end or None, description=desc)
                refresh_list(window, schedule)
                sg.popup("Added")
            except Exception as e:
                sg.popup("Error adding event:", str(e))
        elif event == "-LIST-":
            sel = values["-LIST-"]
            if sel:
                sid = parse_selected(sel[0])
                ev = next((e for e in schedule.events if e.id.startswith(sid)), None)
                if ev:
                    window["-TITLE-"].update(ev.title)
                    window["-START-"].update(ev.start)
                    window["-END-"].update(ev.end or "")
                    window["-DESC-"].update(ev.description or "")
        elif event == "Edit":
            sel = values["-LIST-"]
            if not sel:
                sg.popup("Select an event to edit")
                continue
            sid = parse_selected(sel[0])
            ev = next((e for e in schedule.events if e.id.startswith(sid)), None)
            if not ev:
                sg.popup("Event not found")
                continue
            title = values["-TITLE-"]
            start = values["-START-"]
            end = values["-END-"]
            desc = values["-DESC-"]
            try:
                schedule.edit_event(ev.id, title=title, start=start, end=end or None, description=desc)
                refresh_list(window, schedule)
                sg.popup("Updated")
            except Exception as e:
                sg.popup("Error updating event:", str(e))
        elif event == "Delete":
            sel = values["-LIST-"]
            if not sel:
                sg.popup("Select an event to delete")
                continue
            sid = parse_selected(sel[0])
            ev = next((e for e in schedule.events if e.id.startswith(sid)), None)
            if not ev:
                sg.popup("Event not found")
                continue
            if sg.popup_yes_no(f"Delete '{ev.title}'?") == "Yes":
                schedule.delete_event(ev.id)
                refresh_list(window, schedule)
                sg.popup("Deleted")

    window.close()


if __name__ == "__main__":
    main()

import sys
from pathlib import Path
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Schedule import Schedule
from dateutil import parser as dateparser


def test_add_and_list(tmp_path):
    p = tmp_path / "test_schedule.json"
    s = Schedule(path=p)
    s.add_event("Test", "2026-01-10 09:00", "2026-01-10 10:00", "desc")
    evs = s.list_events("all")
    assert len(evs) == 1
    assert evs[0].title == "Test"


def test_find_and_delete(tmp_path):
    p = tmp_path / "test_schedule.json"
    s = Schedule(path=p)
    s.add_event("Meet", "2026-01-11 09:00")
    s.add_event("Dentist", "2026-01-11 10:00")
    res = s.find("dent")
    assert len(res) == 1
    assert s.delete_event(res[0].id)
    assert len(s.events) == 1

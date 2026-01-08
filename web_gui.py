"""Simple Flask web UI for the Schedule manager (dark theme).

Run:
- pip install Flask
- python web_gui.py
- Open http://localhost:5000
"""
from __future__ import annotations

from flask import Flask, render_template, request, redirect, url_for, jsonify
from Schedule import Schedule

app = Flask(__name__, static_folder="static", template_folder="templates")
schedule = Schedule()


@app.route("/")
def index():
    schedule.load()
    events = schedule.list_events("all")
    return render_template("index.html", events=events)

# Simple JSON API for client-side refresh if needed
@app.route('/events.json')
def events_json():
    schedule.load()
    return jsonify([e.to_dict() for e in schedule.events])


@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title")
    start = request.form.get("start")
    end = request.form.get("end")
    desc = request.form.get("desc")
    if not title or not start:
        return redirect(url_for("index"))
    try:
        schedule.add_event(title=title, start=start, end=end or None, description=desc)
    except Exception:
        pass
    return redirect(url_for("index"))


@app.route("/edit/<id>", methods=["POST"])
def edit(id):
    title = request.form.get("title")
    start = request.form.get("start")
    end = request.form.get("end")
    desc = request.form.get("desc")
    schedule.edit_event(id, title=title, start=start, end=end or None, description=desc)
    return redirect(url_for("index"))


@app.route("/delete/<id>", methods=["POST"])
def delete(id):
    schedule.delete_event(id)
    return redirect(url_for("index"))


@app.route("/api/events")
def api_events():
    schedule.load()
    return jsonify([e.to_dict() for e in schedule.events])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
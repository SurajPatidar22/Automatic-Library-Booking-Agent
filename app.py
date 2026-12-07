"""Local web interface for the LPU Library Booking Agent.

Run with: python app.py
The interface uses Gemini to parse requests and Playwright to control a Chrome
session that the user has already logged into manually.
"""
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request as web_request, url_for
from playwright.sync_api import sync_playwright

from agent import GeminiAgent
from lpu_booking import BookingRequest, LPUBooking
from memory import get_vids_from_names, remember_people_from_plan

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "local-library-agent-change-me")
DB_PATH = BASE_DIR / "booking_agent.db"
# Single-user local app state. Keep the dev server single-threaded.
STATE = {"plan": None, "stage": "idle", "last_message": "Ready when you are."}


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS booking_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            booking_date TEXT,
            from_time TEXT,
            to_time TEXT,
            room TEXT,
            seat_count INTEGER,
            vids TEXT,
            status TEXT NOT NULL,
            details TEXT
        )""")


def save_history(plan, status, details=""):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO booking_history (created_at, booking_date, from_time, to_time, room, seat_count, vids, status, details) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (datetime.now().isoformat(timespec="seconds"), plan.get("date"), plan.get("from_time"),
             plan.get("to_time"), plan.get("room") or "4D3: Discussion Room 3",
             int(plan.get("seat_count") or 0), json.dumps(plan.get("vids", [])), status, details),
        )


def resolve_vids(plan):
    names = plan.get("names", []) or []
    vids = plan.get("vids", []) or []
    if isinstance(names, str): names = [names]
    if isinstance(vids, str): vids = [vids]
    names = [str(n).strip() for n in names if str(n).strip()]
    vids = [str(v).strip() for v in vids if str(v).strip()]
    remembered, missing = get_vids_from_names(names)
    # Preserve explicitly provided VIDs in order; use memory for missing entries.
    resolved = []
    memory_index = 0
    for i, name in enumerate(names):
        if i < len(vids):
            resolved.append(vids[i])
        elif memory_index < len(remembered):
            resolved.append(remembered[memory_index])
            memory_index += 1
    if not names and vids:
        resolved = vids
    plan["names"] = names
    plan["vids"] = resolved
    count = int(plan.get("seat_count") or 0)
    if missing and len(resolved) < count:
        plan["needs_clarification"] = True
        plan["clarification"] = "Add a VID for: " + ", ".join(missing)
    elif len(resolved) < count:
        plan["needs_clarification"] = True
        plan["clarification"] = f"Please provide {count - len(resolved)} more student VID(s)."
    return plan


def current_lpu_page(context):
    for page in context.pages:
        if "ums.lpu.in" in page.url.lower():
            return page
    return context.pages[-1] if context.pages else context.new_page()


def booking_request_from_plan(plan):
    return BookingRequest(
        date=plan["date"], from_time=plan["from_time"], to_time=plan["to_time"],
        seat_count=int(plan["seat_count"]), vids=plan["vids"][:int(plan["seat_count"])],
        room_type=plan.get("room_type") or "Discussion Room",
        location=plan.get("location") or "Central Library",
        room=plan.get("room") or "4D3: Discussion Room 3",
        seat_numbers=plan.get("seat_numbers") or [],
    )


@app.get("/")
def index():
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        history = conn.execute("SELECT * FROM booking_history ORDER BY id DESC LIMIT 8").fetchall()
    return render_template("index.html", state=STATE, history=history)


@app.post("/parse")
def parse_request():
    text = (web_request.form.get("booking_text") or "").strip()
    if not text:
        flash("Enter a booking request first.", "error")
        return redirect(url_for("index"))
    try:
        plan = GeminiAgent().parse(text)
        plan = resolve_vids(plan)
        required = ["date", "from_time", "to_time"]
        missing = [key for key in required if not plan.get(key)]
        if not plan.get("seat_count"):
            missing.append("seat_count")
        if missing:
            plan["needs_clarification"] = True
            plan["clarification"] = "Please include: " + ", ".join(missing)
        STATE.update(plan=plan, stage="parsed", last_message="Request analyzed. Review every detail below.")
        if plan.get("needs_clarification"):
            flash(plan.get("clarification") or "More details are needed.", "error")
        else:
            flash("Request analyzed. Check the details before preparing the booking.", "success")
    except Exception as exc:
        STATE.update(stage="error", last_message=str(exc))
        flash(f"Could not analyze request: {exc}", "error")
    return redirect(url_for("index"))


@app.post("/prepare")
def prepare_booking():
    plan = STATE.get("plan")
    if not plan or plan.get("needs_clarification"):
        flash("Analyze a complete request before preparing the booking.", "error")
        return redirect(url_for("index"))
    # Use the reviewed form values, not stale values from the AI parse.
    for key in ("date", "from_time", "to_time", "room", "location"):
        value = (web_request.form.get(key) or "").strip()
        if value:
            plan[key] = value
    try:
        plan["seat_count"] = int(web_request.form.get("seat_count", plan.get("seat_count", 0)))
        vids_text = web_request.form.get("vids", "").strip()
        if vids_text:
            plan["vids"] = [v.strip() for v in vids_text.replace("\n", ",").split(",") if v.strip()]
        if plan["seat_count"] <= 0 or len(plan.get("vids", [])) < plan["seat_count"]:
            raise ValueError("The number of student VIDs must match or exceed the seat count.")
        chrome_url = os.getenv("CHROME_CDP_URL", "http://127.0.0.1:9222")
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(chrome_url)
            if not browser.contexts:
                raise RuntimeError("Chrome is connected but no browser context is available.")
            page = current_lpu_page(browser.contexts[0])
            LPUBooking(page).prepare(booking_request_from_plan(plan))
        remember_people_from_plan(plan)
        STATE.update(plan=plan, stage="prepared", last_message="Form filled and preview opened in Chrome. Check Chrome and confirm the details there before final submission.")
        save_history(plan, "Prepared", "Form filled; awaiting final confirmation in the interface.")
        flash("Booking form prepared. Review the LPU preview in Chrome, then use Confirm booking below only if all details are correct.", "success")
    except Exception as exc:
        STATE.update(stage="error", last_message=str(exc))
        save_history(plan, "Error", str(exc))
        flash(f"Could not prepare booking: {exc}", "error")
    return redirect(url_for("index"))


@app.post("/confirm")
def confirm_booking():
    plan = STATE.get("plan")
    if not plan or STATE.get("stage") != "prepared":
        flash("Prepare a booking first. The final confirmation is only enabled after preparation.", "error")
        return redirect(url_for("index"))
    if web_request.form.get("confirm_check") != "yes":
        flash("Tick the confirmation checkbox after reviewing the LPU preview.", "error")
        return redirect(url_for("index"))
    try:
        chrome_url = os.getenv("CHROME_CDP_URL", "http://127.0.0.1:9222")
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(chrome_url)
            page = current_lpu_page(browser.contexts[0])
            result = LPUBooking(page).submit()
            # The existing automation clicks the button; this status is not proof the server accepted it.
        STATE.update(stage="submitted", last_message="Confirmation button clicked. Verify the final status/reference in LPU before relying on the booking.")
        save_history(plan, "Confirmation clicked — verify in LPU", str(result))
        flash("Confirmation button clicked. Please verify the booking confirmation or reference number on LPU.", "success")
    except Exception as exc:
        STATE.update(stage="error", last_message=str(exc))
        save_history(plan, "Error", str(exc))
        flash(f"Could not confirm booking: {exc}", "error")
    return redirect(url_for("index"))


@app.post("/reset")
def reset():
    STATE.update(plan=None, stage="idle", last_message="Ready when you are.")
    flash("Current booking plan cleared.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    print("Library Booking Agent UI: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=False)

#!/usr/bin/env python3
"""
Decide whether a scheduled task should do its work now. Both tasks wake every hour;
people choose on the control panel how often the work actually happens.

    python3 ops/due.py < state.json               # ingest: check the sources?
    python3 ops/due.py --task apply < state.json  # apply: write approved changes in?
    python3 ops/due.py --selftest

Prints "due: <why>" (exit 0) or "not due: <why>" (exit 1).

state.json: {"schedule": <config/settings.schedule>, "last_run": <meta/ingest.last_run or meta/apply.last_run, or null>}
schedule.ingest_every (for apply: schedule.apply_every) is one of:
    {"mode": "hours", "hours": 6}
    {"mode": "daily", "at": "03:00", "tz": "Asia/Kolkata"}
    {"mode": "daily", "at": "09:00", "tz": "Asia/Kolkata", "days": [1, 2, 3, 4, 5]}   (only on these days, 0 = Sunday)
    {"mode": "weekly", "day": 1, "at": "09:00", "tz": "Asia/Kolkata"}   (day 0 = Sunday)
    {"mode": "paused"}
schedule.run_now_requested_at (for apply: schedule.apply_now_requested_at) later than last_run
makes it due whatever the mode.
With no schedule.apply_every, apply is always due: approved changes are written at every wake.
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

SLACK = timedelta(minutes=10)  # the task wakes on the hour, give or take


def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None


def last_slot(every, now):
    """The most recent scheduled moment at or before now."""
    tz = ZoneInfo(every.get("tz") or "UTC")
    local = now.astimezone(tz)
    hh, mm = (int(x) for x in (every.get("at") or "03:00").split(":"))
    slot = local.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if every["mode"] == "daily":
        if slot > local + SLACK:
            slot -= timedelta(days=1)
        allowed = {int(d) % 7 for d in every.get("days") or []}
        for _ in range(7 if allowed else 0):  # step back to the latest allowed day
            if slot.isoweekday() % 7 in allowed:
                break
            slot -= timedelta(days=1)
        return slot
    target = int(every.get("day", 1))  # weekly; Python weekday() is Monday=0, ours is Sunday=0
    slot -= timedelta(days=(local.isoweekday() % 7 - target) % 7)
    return slot if slot <= local + SLACK else slot - timedelta(days=7)


TASKS = {  # task: (schedule key, request key, what a run is called)
    "ingest": ("ingest_every", "run_now_requested_at", "check"),
    "apply": ("apply_every", "apply_now_requested_at", "write-in"),
}


def due(state, now, task="ingest"):
    every_key, asked_key, noun = TASKS[task]
    sched = state.get("schedule") or {}
    last = parse(state.get("last_run"))
    asked = parse(sched.get(asked_key))
    if asked and (not last or asked > last):
        return True, f"someone asked for a {noun} at " + asked.isoformat()
    every = sched.get(every_key)
    if not every and task == "apply":
        return True, "no write-in schedule set; approved changes are written at every wake"
    every = every or {"mode": "daily", "at": "03:00", "tz": "UTC"}
    mode = every.get("mode")
    if mode == "paused":
        return False, f"paused; a {noun} runs only when someone asks"
    if not last:
        return True, "first run"
    if mode == "hours":
        hours = max(1, int(every.get("hours") or 1))
        nxt = last + timedelta(hours=hours) - SLACK
        return (now >= nxt, f"every {hours} hours; last run {last.isoformat()}")
    if mode in ("daily", "weekly"):
        slot = last_slot(every, now)
        return (last < slot - SLACK, f"{mode} slot {slot.isoformat()}; last run {last.isoformat()}")
    return True, f"unknown mode {mode!r}, checking anyway"


def selftest():
    t = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
    ist = {"mode": "daily", "at": "03:00", "tz": "Asia/Kolkata"}  # 03:00 IST = 21:30 UTC
    cases = [
        ({"schedule": {"ingest_every": ist}, "last_run": None}, "2026-10-28T10:00", True),
        ({"schedule": {"ingest_every": ist}, "last_run": "2026-10-27T21:31:00Z"}, "2026-10-28T10:00", False),
        ({"schedule": {"ingest_every": ist}, "last_run": "2026-10-27T21:31:00Z"}, "2026-10-28T21:30", True),
        ({"schedule": {"ingest_every": {"mode": "hours", "hours": 6}}, "last_run": "2026-10-28T06:00:00Z"}, "2026-10-28T11:00", False),
        ({"schedule": {"ingest_every": {"mode": "hours", "hours": 6}}, "last_run": "2026-10-28T06:00:00Z"}, "2026-10-28T12:00", True),
        ({"schedule": {"ingest_every": {"mode": "paused"}}, "last_run": "2026-10-01T00:00:00Z"}, "2026-10-28T12:00", False),
        ({"schedule": {"ingest_every": {"mode": "paused"}, "run_now_requested_at": "2026-10-28T11:05:00Z"}, "last_run": "2026-10-01T00:00:00Z"}, "2026-10-28T12:00", True),
        # weekly Monday 09:00 UTC; 2026-10-26 is a Monday
        ({"schedule": {"ingest_every": {"mode": "weekly", "day": 1, "at": "09:00", "tz": "UTC"}}, "last_run": "2026-10-26T09:01:00Z"}, "2026-10-30T09:00", False),
        ({"schedule": {"ingest_every": {"mode": "weekly", "day": 1, "at": "09:00", "tz": "UTC"}}, "last_run": "2026-10-26T09:01:00Z"}, "2026-11-02T09:00", True),
    ]
    for state, now, want in cases:
        got, why = due(state, t(now))
        assert got == want, (state, now, got, why)
    # apply: weekdays at 09:01 IST = 03:31 UTC. 2026-11-20 is a Friday, 2026-11-23 a Monday.
    wk = {"apply_every": {"mode": "daily", "at": "09:01", "tz": "Asia/Kolkata", "days": [1, 2, 3, 4, 5]}}
    fri = "2026-11-20T03:31:20Z"
    apply_cases = [
        ({"schedule": {}, "last_run": fri}, "2026-11-20T04:31", True),  # no schedule: every wake writes
        ({"schedule": wk, "last_run": None}, "2026-11-20T10:00", True),
        ({"schedule": wk, "last_run": "2026-11-19T03:31:20Z"}, "2026-11-20T02:31", False),
        ({"schedule": wk, "last_run": "2026-11-19T03:31:20Z"}, "2026-11-20T03:31", True),
        ({"schedule": wk, "last_run": fri}, "2026-11-20T04:31", False),
        ({"schedule": wk, "last_run": fri}, "2026-11-21T03:31", False),  # Saturday
        ({"schedule": wk, "last_run": fri}, "2026-11-22T03:31", False),  # Sunday
        ({"schedule": wk, "last_run": fri}, "2026-11-23T02:31", False),
        ({"schedule": wk, "last_run": fri}, "2026-11-23T03:31", True),  # Monday
        ({"schedule": dict(wk, apply_now_requested_at="2026-11-21T06:10:00Z"), "last_run": fri}, "2026-11-21T06:31", True),
        ({"schedule": dict(wk, apply_now_requested_at="2026-11-21T06:10:00Z"), "last_run": "2026-11-21T06:31:05Z"}, "2026-11-21T07:31", False),
        # a request to check the sources is not a request to write in, and the other way round
        ({"schedule": dict(wk, run_now_requested_at="2026-11-21T06:10:00Z"), "last_run": fri}, "2026-11-21T06:31", False),
    ]
    for state, now, want in apply_cases:
        got, why = due(state, t(now), "apply")
        assert got == want, (state, now, got, why)
    got, why = due({"schedule": {"ingest_every": {"mode": "paused"}, "apply_now_requested_at": "2026-11-21T06:10:00Z"}, "last_run": fri}, t("2026-11-21T06:31"))
    assert got is False, why
    print("selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        task = sys.argv[sys.argv.index("--task") + 1] if "--task" in sys.argv else "ingest"
        if task not in TASKS:
            sys.exit(f"ERROR: unknown task {task!r}; use ingest or apply")
        ok, why = due(json.load(sys.stdin), datetime.now(timezone.utc), task)
        print(("due: " if ok else "not due: ") + why)
        sys.exit(0 if ok else 1)

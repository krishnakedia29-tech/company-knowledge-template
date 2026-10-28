#!/usr/bin/env python3
"""
Decide whether the ingest task should check the sources now.

    python3 ops/due.py < state.json      # prints "due: <why>" (exit 0) or "not due: <why>" (exit 1)
    python3 ops/due.py --selftest

state.json: {"schedule": <config/settings.schedule>, "last_run": <meta/ingest.last_run or null>}
schedule.ingest_every is one of:
    {"mode": "hours", "hours": 6}
    {"mode": "daily", "at": "03:00", "tz": "Asia/Kolkata"}
    {"mode": "weekly", "day": 1, "at": "09:00", "tz": "Asia/Kolkata"}   (day 0 = Sunday)
    {"mode": "paused"}
schedule.run_now_requested_at later than last_run makes it due whatever the mode.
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
        return slot if slot <= local + SLACK else slot - timedelta(days=1)
    target = int(every.get("day", 1))  # weekly; Python weekday() is Monday=0, ours is Sunday=0
    slot -= timedelta(days=(local.isoweekday() % 7 - target) % 7)
    return slot if slot <= local + SLACK else slot - timedelta(days=7)


def due(state, now):
    sched = state.get("schedule") or {}
    last = parse(state.get("last_run"))
    asked = parse(sched.get("run_now_requested_at"))
    if asked and (not last or asked > last):
        return True, "someone asked for a check at " + asked.isoformat()
    every = sched.get("ingest_every") or {"mode": "daily", "at": "03:00", "tz": "UTC"}
    mode = every.get("mode")
    if mode == "paused":
        return False, "paused; checks run only when someone asks"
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
    print("selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        ok, why = due(json.load(sys.stdin), datetime.now(timezone.utc))
        print(("due: " if ok else "not due: ") + why)
        sys.exit(0 if ok else 1)

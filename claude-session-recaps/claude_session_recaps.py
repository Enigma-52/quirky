#!/usr/bin/env python3
"""
claude_session_recaps.py
List all Claude Code sessions from yesterday (IST) with their latest recap.
"""

import json
import os
import sys
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def find_claude_projects_dir():
    candidates = [
        Path.home() / ".claude" / "projects",
        Path(os.environ.get("CLAUDE_CONFIG_DIR", "")) / "projects",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def project_dir_to_path(dirname: str) -> str:
    return dirname.replace("-", "/", 1).replace("-", "/").lstrip("/")


def yesterday_ist() -> date:
    return datetime.now(IST).date() - timedelta(days=1)


def parse_session_file(filepath: Path):
    cwd = None
    latest_recap = None
    latest_recap_ts = None
    last_activity = None
    message_count = 0

    try:
        with open(filepath, encoding="utf-8") as fh:
            for raw in fh:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    obj = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                ts_str = obj.get("timestamp")
                ts = None
                if ts_str:
                    try:
                        ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                        if last_activity is None or ts > last_activity:
                            last_activity = ts
                    except ValueError:
                        pass

                entry_type = obj.get("type", "")

                if not cwd and obj.get("cwd"):
                    cwd = obj["cwd"]

                if entry_type == "assistant":
                    message_count += 1

                if entry_type == "system" and obj.get("subtype") == "away_summary":
                    content = obj.get("content", "")
                    content = content.replace(" (disable recaps in /config)", "").strip()
                    recap_ts = ts or last_activity
                    if latest_recap_ts is None or (recap_ts and recap_ts >= latest_recap_ts):
                        latest_recap = content
                        latest_recap_ts = recap_ts

    except (OSError, PermissionError):
        return None

    return {
        "cwd": cwd,
        "latest_recap": latest_recap,
        "last_activity": last_activity,
        "message_count": message_count,
    }


def is_yesterday_ist(dt: datetime) -> bool:
    if dt is None:
        return False
    return dt.astimezone(IST).date() == yesterday_ist()


def file_touched_yesterday(filepath: Path) -> bool:
    try:
        mtime = filepath.stat().st_mtime
        mtime_ist = datetime.fromtimestamp(mtime, tz=IST).date()
        yest = yesterday_ist()
        # include files modified yesterday or today (session may have spanned midnight)
        return mtime_ist >= yest
    except OSError:
        return False


def collect_sessions():
    projects_dir = find_claude_projects_dir()
    if not projects_dir:
        print("Could not find ~/.claude/projects — is Claude Code installed?")
        sys.exit(1)

    sessions = []

    for project_dir in sorted(projects_dir.iterdir()):
        if not project_dir.is_dir():
            continue
        for jsonl_file in sorted(project_dir.glob("*.jsonl")):
            if "subagents" in str(jsonl_file):
                continue
            if not file_touched_yesterday(jsonl_file):
                continue

            info = parse_session_file(jsonl_file)
            if not info:
                continue
            if not is_yesterday_ist(info["last_activity"]):
                continue

            sessions.append({
                "project_dir": project_dir.name,
                "session_id": jsonl_file.stem[:8],
                "file": jsonl_file,
                **info,
            })

    sessions.sort(key=lambda s: s["last_activity"] or datetime.min.replace(tzinfo=timezone.utc))
    return sessions


def print_full(sessions):
    yest_str = yesterday_ist().strftime("%B %d, %Y").replace(" 0", " ")
    print(f"Claude Code session recaps for yesterday ({yest_str} IST)\n")
    print("=" * 72)

    if not sessions:
        print("No Claude Code sessions found for yesterday.")
        return

    for i, s in enumerate(sessions, 1):
        cwd = s["cwd"] or project_dir_to_path(s["project_dir"])
        cwd = cwd.replace(str(Path.home()), "~")
        last_seen = (
            s["last_activity"].astimezone(IST).strftime("%b %d, %I:%M %p IST")
            if s["last_activity"]
            else "unknown"
        )
        print(f"\n[{i}] {cwd}")
        print(f"    Session : {s['session_id']}...  |  Last active: {last_seen}  |  Messages: {s['message_count']}")
        if s["latest_recap"]:
            print(f"    Recap   : {s['latest_recap']}")
        else:
            print(f"    Recap   : (no recap recorded)")

    print(f"\n{'=' * 72}")
    print(f"Total sessions yesterday: {len(sessions)}")


def print_recaps_only(sessions):
    yest_str = yesterday_ist().strftime("%B %d, %Y").replace(" 0", " ")

    if not sessions:
        print(f"No Claude Code sessions with recaps found for yesterday ({yest_str} IST).")
        return

    recaps = []
    for s in sessions:
        if not s["latest_recap"]:
            continue
        cwd = s["cwd"] or project_dir_to_path(s["project_dir"])
        cwd = cwd.replace(str(Path.home()), "~")
        time_str = (
            s["last_activity"].astimezone(IST).strftime("%I:%M %p IST")
            if s["last_activity"]
            else None
        )
        recaps.append((cwd, time_str, s["latest_recap"]))

    if not recaps:
        print(f"No recaps recorded for yesterday ({yest_str} IST).")
        return

    print(f"Here's what I worked on yesterday ({yest_str}):\n")

    for cwd, time_str, recap in recaps:
        header = f"[{cwd}]" + (f"  —  {time_str}" if time_str else "")
        print(header)
        # Rewrite recap in past tense by replacing present-tense phrases
        past = (
            recap
            .replace("Working on", "Worked on")
            .replace("working on", "worked on")
            .replace("Building", "Built")
            .replace("building", "built")
            .replace("Adding", "Added")
            .replace("adding", "added")
            .replace("Fixing", "Fixed")
            .replace("fixing", "fixed")
            .replace("Updating", "Updated")
            .replace("updating", "updated")
            .replace("Implementing", "Implemented")
            .replace("implementing", "implemented")
            .replace("Creating", "Created")
            .replace("creating", "created")
            .replace("Writing", "Wrote")
            .replace("writing", "wrote")
            .replace("Testing", "Tested")
            .replace("testing", "tested")
            .replace("Refactoring", "Refactored")
            .replace("refactoring", "refactored")
            .replace("Debugging", "Debugged")
            .replace("debugging", "debugged")
            .replace("Reviewing", "Reviewed")
            .replace("reviewing", "reviewed")
            .replace("Setting up", "Set up")
            .replace("setting up", "set up")
            .replace("Next action is", "Next up:")
            .replace("Ready to", "Was ready to")
        )
        print(past)
        print()


def main():
    recaps_only = "--recaps-only" in sys.argv
    sessions = collect_sessions()
    if recaps_only:
        print_recaps_only(sessions)
    else:
        print_full(sessions)


if __name__ == "__main__":
    main()

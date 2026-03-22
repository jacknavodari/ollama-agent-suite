"""
Clock Tool — current time/date, timers, stopwatch.
Timers run in background threads and print alerts to the terminal.
"""
import datetime
import threading
import time
from tools.base_tool import BaseTool


# ── Active timers registry ───────────────────────────────────────────────────
_timers: dict[str, dict] = {}
_timer_lock = threading.Lock()
_timer_counter = 0


def _timer_thread(timer_id: str, seconds: int, label: str):
    """Background thread that counts down and prints an alert."""
    time.sleep(seconds)
    with _timer_lock:
        if timer_id in _timers:
            _timers[timer_id]["status"] = "done"
    # Print alert directly to terminal (visible even mid-conversation)
    print(f"\n\n  🔔 TIMER ALERT: '{label}' — {seconds}s timer finished!\n")


class ClockTool(BaseTool):
    name = "clock"
    description = (
        "Answers time and clock questions. Use for: current time, current date, "
        "setting a countdown timer, listing active timers, stopwatch. "
        "Timers run in the background and alert when done."
    )
    examples = [
        "what time is it",
        "what time is it now",
        "set a timer for 30 seconds",
        "set a 5 minute timer for pasta",
        "set a timer for 2 hours",
        "show my timers",
        "list active timers",
        "what is the current time and date",
    ]
    args_schema = {
        "command": "One of: now, timer, list_timers",
        "seconds": "Duration in seconds for a timer (integer)",
        "minutes": "Duration in minutes for a timer (alternative to seconds)",
        "hours": "Duration in hours for a timer (alternative to seconds)",
        "label": "Optional label/name for the timer, e.g. 'pasta'",
    }

    def run(self, args: dict) -> str:
        global _timer_counter
        command = args.get("command", "now").lower().strip()

        if command == "now":
            now = datetime.datetime.now()
            return (
                f"Current time: {now.strftime('%H:%M:%S')}  |  "
                f"Date: {now.strftime('%A, %B %d, %Y')}"
            )

        elif command == "timer":
            # Resolve duration
            seconds = 0
            if args.get("seconds"):
                try:
                    seconds += int(args["seconds"])
                except (ValueError, TypeError):
                    pass
            if args.get("minutes"):
                try:
                    seconds += int(float(args["minutes"]) * 60)
                except (ValueError, TypeError):
                    pass
            if args.get("hours"):
                try:
                    seconds += int(float(args["hours"]) * 3600)
                except (ValueError, TypeError):
                    pass

            if seconds <= 0:
                return "Please specify a valid duration (seconds, minutes, or hours)."

            label = args.get("label", f"Timer {_timer_counter + 1}")
            _timer_counter += 1
            timer_id = f"timer_{_timer_counter}"

            # Human-readable duration
            parts = []
            h, rem = divmod(seconds, 3600)
            m, s = divmod(rem, 60)
            if h:
                parts.append(f"{h}h")
            if m:
                parts.append(f"{m}m")
            if s:
                parts.append(f"{s}s")
            duration_str = " ".join(parts)

            with _timer_lock:
                _timers[timer_id] = {
                    "label": label,
                    "seconds": seconds,
                    "status": "running",
                    "started": datetime.datetime.now().strftime("%H:%M:%S"),
                }

            t = threading.Thread(
                target=_timer_thread,
                args=(timer_id, seconds, label),
                daemon=True,
            )
            t.start()

            return (
                f"⏱ Timer '{label}' set for {duration_str}. "
                f"I'll alert you when done!"
            )

        elif command == "list_timers":
            with _timer_lock:
                if not _timers:
                    return "No timers have been set yet."
                lines = ["Active timers:"]
                for tid, info in _timers.items():
                    status = info["status"]
                    emoji = "⏳" if status == "running" else "✅"
                    lines.append(
                        f"  {emoji} '{info['label']}' — {info['seconds']}s "
                        f"(started {info['started']}, {status})"
                    )
                return "\n".join(lines)

        else:
            # Default fallback
            now = datetime.datetime.now()
            return (
                f"Current time: {now.strftime('%H:%M:%S')}  |  "
                f"Date: {now.strftime('%A, %B %d, %Y')}"
            )


if __name__ == "__main__":
    tool = ClockTool()
    print("Clock self-test:")
    print(" ", tool.run({"command": "now"}))
    print(" ", tool.run({"command": "timer", "seconds": 3, "label": "test"}))
    print(" ", tool.run({"command": "list_timers"}))
    print("  Waiting 4 seconds for timer...")
    time.sleep(4)
    print(" ", tool.run({"command": "list_timers"}))

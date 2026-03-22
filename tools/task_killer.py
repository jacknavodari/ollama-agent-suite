"""
Task Killer Tool — closes running applications and processes.
Uses Windows taskkill command to terminate running tasks.
"""
import subprocess
import re
from tools.base_tool import BaseTool


class TaskKillerTool(BaseTool):
    name = "task_killer"
    description = (
        "Closes running applications and processes on Windows. "
        "Can list running tasks or kill them by name. "
        "Useful for closing frozen programs, stopping apps, or managing running processes."
    )
    examples = [
        "close notepad",
        "kill chrome",
        "stop calculator",
        "close all chrome windows",
        "what apps are running?",
        "list running programs",
        "terminate spotify",
    ]
    args_schema = {
        "command": "One of: kill, list",
        "app_name": "Name of the application to close (for kill command)",
    }

    def _get_running_tasks(self) -> list[dict]:
        """Get list of running processes using tasklist command."""
        try:
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                shell=True,
            )
            
            if result.returncode != 0:
                return []
            
            tasks = []
            lines = result.stdout.strip().split("\n")
            
            for line in lines:
                # Parse CSV format: "Image Name","PID","Session Name","Session#","Mem Usage"
                parts = [p.strip().strip('"') for p in line.split(",")]
                if len(parts) >= 2:
                    tasks.append({
                        "name": parts[0],
                        "pid": parts[1],
                        "memory": parts[4] if len(parts) > 4 else "N/A"
                    })
            
            return tasks
        except Exception:
            return []

    def run(self, args: dict) -> str:
        command = args.get("command", "list").lower().strip()
        app_name = args.get("app_name", "").lower().strip()

        if command == "list":
            tasks = self._get_running_tasks()
            
            if not tasks:
                return "Unable to retrieve running tasks."
            
            # Group by image name and count instances
            task_counts = {}
            for task in tasks:
                name = task["name"].lower()
                if name not in task_counts:
                    task_counts[name] = {"count": 0, "memory": task["memory"]}
                task_counts[name]["count"] += 1
            
            # Sort by count (most running first)
            sorted_tasks = sorted(task_counts.items(), key=lambda x: x[1]["count"], reverse=True)
            
            lines = ["Running Applications:", ""]
            
            # Show top 50 most common processes
            for name, info in sorted_tasks[:50]:
                display_name = name.replace(".exe", "").title()
                count = info["count"]
                memory = info["memory"]
                
                if count > 1:
                    lines.append(f"  • {display_name} ({count} instances, {memory})")
                else:
                    lines.append(f"  • {display_name} ({memory})")
            
            if len(sorted_tasks) > 50:
                lines.append(f"  ... and {len(sorted_tasks) - 50} more processes.")
            
            return "\n".join(lines)

        elif command == "kill":
            if not app_name:
                return "Error: No application name provided to close."
            
            # Add .exe if not present for better matching
            process_name = app_name
            if not process_name.endswith(".exe"):
                process_name = f"{process_name}.exe"
            
            try:
                # Try graceful close first with taskkill /IM (image name)
                result = subprocess.run(
                    ["taskkill", "/IM", process_name, "/T"],
                    capture_output=True,
                    text=True,
                    shell=True,
                )
                
                if result.returncode == 0:
                    return f"Successfully closed {app_name.title()}."
                else:
                    # If graceful fails, try force kill
                    result_force = subprocess.run(
                        ["taskkill", "/IM", process_name, "/F", "/T"],
                        capture_output=True,
                        text=True,
                        shell=True,
                    )
                    
                    if result_force.returncode == 0:
                        return f"Force closed {app_name.title()}."
                    else:
                        # Check if it's because no such process exists
                        if "not exist" in result.stderr.lower() or "not running" in result.stderr.lower():
                            return f"{app_name.title()} is not currently running."
                        else:
                            return f"Error closing {app_name.title()}: Access denied or system process."
                            
            except Exception as e:
                return f"Error closing {app_name.title()}: {str(e)}"

        return f"Unknown command '{command}'. Available: list, kill"


if __name__ == "__main__":
    # Self-test
    tool = TaskKillerTool()
    print(tool.run({"command": "list"}))

"""
App Launcher Tool — launches Windows applications.
Scans Start Menu shortcuts to find and run programs.
"""
import os
import pathlib
import subprocess
from tools.base_tool import BaseTool


class AppLauncherTool(BaseTool):
    name = "app_launcher"
    description = (
        "Launches applications and programs on Windows. "
        "Can list installed applications or launch them by name. "
        "Useful for opening things like Notepad, Calc, Chrome, etc."
    )
    examples = [
        "run notepad",
        "open calculator",
        "launch chrome",
        "start spotify",
        "what apps can you run?",
        "list my programs",
    ]
    args_schema = {
        "command": "One of: launch, list",
        "app_name": "Name of the application to launch (for launch command)",
    }

    def _get_start_menu_paths(self) -> list[pathlib.Path]:
        """Return common Windows Start Menu paths."""
        paths = [
            pathlib.Path(os.environ.get("ProgramData", "C:/ProgramData")) / "Microsoft/Windows/Start Menu/Programs",
            pathlib.Path(os.environ.get("AppData", "")) / "Microsoft/Windows/Start Menu/Programs",
        ]
        return [p for p in paths if p.exists()]

    def _scan_apps(self) -> dict[str, pathlib.Path]:
        """Scan Start Menu for .lnk files and return {name: path} mapping."""
        apps = {}
        # Common built-in apps that might not be in Start Menu folders
        apps["notepad"] = "notepad.exe"
        apps["calc"] = "calc.exe"
        apps["calculator"] = "calc.exe"
        apps["cmd"] = "cmd.exe"
        apps["powershell"] = "powershell.exe"
        apps["explorer"] = "explorer.exe"
        apps["taskmgr"] = "taskmgr.exe"
        apps["mspaint"] = "mspaint.exe"
        apps["wordpad"] = "write.exe"

        for menu_path in self._get_start_menu_paths():
            try:
                for root, _, files in os.walk(menu_path):
                    for file in files:
                        if file.lower().endswith(".lnk"):
                            name = pathlib.Path(file).stem.lower()
                            # Avoid overwriting with deeper nested shortcuts unless necessary
                            if name not in apps:
                                apps[name] = pathlib.Path(root) / file
            except Exception:
                pass
        return apps

    def run(self, args: dict) -> str:
        command = args.get("command", "launch").lower().strip()
        app_name = args.get("app_name", "").lower().strip()

        apps = self._scan_apps()

        if command == "list":
            # Filter out the simple exe names for a cleaner list
            friendly_names = sorted([name for name in apps.keys() if len(name) > 2])
            lines = ["Available Applications (found in Start Menu):", ""]
            # Show top 40 apps
            for name in friendly_names[:40]:
                lines.append(f"  • {name.title()}")
            
            if len(friendly_names) > 40:
                lines.append(f"  ... and {len(friendly_names) - 40} more.")
            
            return "\n".join(lines)

        elif command == "launch":
            if not app_name:
                return "Error: No application name provided to launch."

            # Direct match
            target = apps.get(app_name)
            
            # Partial match if no direct match
            if not target:
                matches = [name for name in apps.keys() if app_name in name]
                if matches:
                    app_name = matches[0]
                    target = apps[app_name]

            if not target:
                return f"Error: Could not find an application named '{app_name}'."

            try:
                # Use os.startfile for .lnk or full paths
                if isinstance(target, str) or target.exists():
                    os.startfile(target)
                    return f"Successfully launched {app_name.title()}."
                else:
                    return f"Error: Application path for '{app_name}' is invalid."
            except Exception as e:
                # Fallback to subprocess for simple exe names
                try:
                    subprocess.Popen(app_name if isinstance(target, str) else str(target), shell=True)
                    return f"Launched {app_name.title()} (via fallback)."
                except Exception as e2:
                    return f"Error launching {app_name}: {e2}"

        return f"Unknown command '{command}'. Available: launch, list"


if __name__ == "__main__":
    # Self-test
    tool = AppLauncherTool()
    print(tool.run({"command": "list"}))

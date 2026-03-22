"""
File Explorer Tool — list files, read contents, and search.
Provides a simple way for the agent to interact with the file system.
"""
import os
import pathlib
import datetime
import fnmatch
from tools.base_tool import BaseTool


def _format_size(size: int) -> str:
    """Format file size in human-readable units."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


class FileExplorerTool(BaseTool):
    name = "file_explorer"
    description = (
        "Explores the file system. Use to list files in a directory, "
        "read file contents, search for files by name, or get file info. "
        "Can use relative paths from the project root or absolute paths."
    )
    examples = [
        "list files in the current folder",
        "show files in 'src/'",
        "read the content of README.md",
        "find all .py files",
        "get info for agent.py",
        "what's in the tools directory",
        "search for 'config' in the project",
    ]
    args_schema = {
        "command": "One of: list, read, search, info, pwd",
        "path": "Target directory or file path (if needed)",
        "pattern": "Search pattern (e.g. '*.py') for the search command",
        "recursive": "Boolean (true/false) for recursive search (default: false)",
    }

    def run(self, args: dict) -> str:
        command = args.get("command", "list").lower().strip()
        path_str = args.get("path", ".").strip()
        
        # Convert to absolute path for safety and clarity
        base_path = pathlib.Path.cwd()
        
        # ── SMART PATH RESOLUTION ──────────────────────────────────────────
        if path_str.startswith("~"):
            # Handle home directory shortcut
            target_path = pathlib.Path(os.path.expanduser(path_str)).resolve()
        elif os.path.isabs(path_str):
            # Handle absolute paths
            target_path = pathlib.Path(path_str).resolve()
        else:
            # Handle relative paths
            target_path = (base_path / path_str).resolve()
            
            # If path not found locally, check common Windows locations
            common_folders = {f.lower(): f for f in ["Desktop", "Documents", "Downloads", "Music", "Pictures", "Videos"]}
            path_lower = path_str.lower()
            if not target_path.exists() and path_lower in common_folders:
                folder_name = common_folders[path_lower]
                # Try User Home
                home_version = (pathlib.Path.home() / folder_name).resolve()
                if home_version.exists():
                    target_path = home_version
                else:
                    # Try OneDrive (common on modern Windows)
                    onedrive_version = (pathlib.Path.home() / "OneDrive" / folder_name).resolve()
                    if onedrive_version.exists():
                        target_path = onedrive_version

        if command == "pwd":
            return f"Current directory: {base_path}\nTarget path: {target_path}"

        # ── LIST ──────────────────────────────────────────────────────────
        elif command == "list":
            if not target_path.exists():
                return f"Error: Path '{path_str}' does not exist (resolved to: {target_path})."
            if not target_path.is_dir():
                return f"Error: '{path_str}' is not a directory. Use 'read' or 'info' for files."

            try:
                items = sorted(list(target_path.iterdir()), key=lambda x: (not x.is_dir(), x.name.lower()))
                
                folder_count = sum(1 for i in items if i.is_dir())
                file_count = sum(1 for i in items if i.is_file())
                
                lines = [
                    f"Contents of {target_path}:",
                    f"Summary: {folder_count} folder(s), {file_count} file(s)",
                    ""
                ]
                
                # Show items
                for item in items[:50]:  # Limit to 50 items for context efficiency
                    prefix = "📁 " if item.is_dir() else "📄 "
                    size = f" ({_format_size(item.stat().st_size)})" if item.is_file() else ""
                    lines.append(f"  {prefix}{item.name}{size}")
                
                if len(items) > 50:
                    lines.append(f"  ... and {len(items) - 50} more items.")
                
                if not items:
                    lines.append("  (Directory is empty)")
                
                return "\n".join(lines)
            except PermissionError:
                return f"Error: Permission denied accessing '{path_str}'."
            except Exception as e:
                return f"Error listing directory: {e}"

        # ── READ ──────────────────────────────────────────────────────────
        elif command == "read":
            if not target_path.exists():
                return f"Error: File '{path_str}' does not exist."
            if not target_path.is_file():
                return f"Error: '{path_str}' is a directory, not a file. Use 'list' to see its contents."

            try:
                # Basic safety: don't read huge files
                size = target_path.stat().st_size
                if size > 1024 * 1024:  # 1MB limit for safety
                    return f"Error: File is too large ({_format_size(size)}). Limit is 1MB."

                with open(target_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                
                return f"Content of {target_path}:\n---\n{content}\n---"
            except PermissionError:
                return f"Error: Permission denied reading '{path_str}'."
            except Exception as e:
                return f"Error reading file: {e}"

        # ── SEARCH ────────────────────────────────────────────────────────
        elif command == "search":
            pattern = args.get("pattern", "*").strip()
            recursive = str(args.get("recursive", "false")).lower() == "true"
            
            if not target_path.exists():
                target_path = base_path
            
            found = []
            try:
                if recursive:
                    for root, _, files in os.walk(target_path):
                        for name in files:
                            if fnmatch.fnmatch(name.lower(), pattern.lower()):
                                found.append(pathlib.Path(root) / name)
                else:
                    for item in target_path.iterdir():
                        if item.is_file() and fnmatch.fnmatch(item.name.lower(), pattern.lower()):
                            found.append(item)
                
                if not found:
                    return f"No files matching '{pattern}' found in {target_path}."
                
                lines = [f"Found {len(found)} file(s) matching '{pattern}':", ""]
                # Limit output to 30 matches
                for item in found[:30]:
                    rel_path = item.relative_to(base_path) if item.is_relative_to(base_path) else item
                    lines.append(f"  📄 {rel_path}")
                
                if len(found) > 30:
                    lines.append(f"  ... and {len(found) - 30} more.")
                
                return "\n".join(lines)
            except Exception as e:
                return f"Error searching files: {e}"

        # ── INFO ──────────────────────────────────────────────────────────
        elif command == "info":
            if not target_path.exists():
                return f"Error: Path '{path_str}' does not exist."
            
            try:
                stats = target_path.stat()
                mtime = datetime.datetime.fromtimestamp(stats.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                ctime = datetime.datetime.fromtimestamp(stats.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
                
                lines = [
                    f"Information for: {target_path}",
                    f"  Type: {'Directory' if target_path.is_dir() else 'File'}",
                    f"  Size: {_format_size(stats.st_size)}",
                    f"  Modified: {mtime}",
                    f"  Created: {ctime}",
                ]
                
                if target_path.is_file():
                    lines.append(f"  Extension: {target_path.suffix}")
                
                return "\n".join(lines)
            except Exception as e:
                return f"Error getting info: {e}"

        else:
            return f"Error: Unknown command '{command}'. Available: list, read, search, info, pwd"


if __name__ == "__main__":
    # Self-test
    tool = FileExplorerTool()
    print("File Explorer self-test:")
    print(tool.run({"command": "list", "path": "."}))
    print("-" * 20)
    print(tool.run({"command": "info", "path": "agent.py"}))
    print("-" * 20)
    print(tool.run({"command": "search", "pattern": "*.py"}))

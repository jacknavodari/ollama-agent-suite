"""
Tool Registry — auto-discovers all BaseTool subclasses in the tools/ folder.
Import TOOL_REGISTRY to get a {name: instance} dict of all available tools.
"""
import importlib
import inspect
import pathlib
from tools.base_tool import BaseTool

TOOL_REGISTRY: dict[str, BaseTool] = {}

def _discover_tools():
    """
    Scan this directory for Python files, import them, and register
    any class that inherits from BaseTool.
    """
    tools_dir = pathlib.Path(__file__).parent
    for py_file in sorted(tools_dir.glob("*.py")):
        module_name = py_file.stem
        # Skip these files
        if module_name in ("__init__", "base_tool"):
            continue
        try:
            module = importlib.import_module(f"tools.{module_name}")
            for _, cls in inspect.getmembers(module, inspect.isclass):
                if (
                    issubclass(cls, BaseTool)
                    and cls is not BaseTool
                    and cls.name  # Must have a name set
                ):
                    instance = cls()
                    TOOL_REGISTRY[instance.name] = instance
        except Exception as e:
            print(f"[Tool Registry] Warning: could not load '{module_name}': {e}")

_discover_tools()

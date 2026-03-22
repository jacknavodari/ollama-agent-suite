"""
Base class for all tools in the Ollama Agent Suite.
Every tool must inherit from BaseTool and implement the run() method.
"""
from abc import ABC, abstractmethod


class BaseTool(ABC):
    """
    Abstract base class for all agent tools.

    To create a new tool:
      1. Create a new .py file in the tools/ folder
      2. Define a class that inherits from BaseTool
      3. Set name, description, and examples
      4. Implement the run(args: dict) -> str method
      5. The tool is auto-discovered — no other registration needed!
    """

    # Unique identifier used by the LLM to call this tool
    name: str = ""

    # Human-readable description the LLM uses to decide when to use this tool
    description: str = ""

    # Example prompts that should trigger this tool (helps the LLM learn)
    examples: list = []

    # Expected argument schema — describes what args run() expects
    # Format: {"arg_name": "description of the arg"}
    args_schema: dict = {}

    @abstractmethod
    def run(self, args: dict) -> str:
        """
        Execute the tool with the given arguments.

        Args:
            args: Dictionary of arguments from the LLM

        Returns:
            String result to pass back to the LLM
        """
        raise NotImplementedError

    def get_description_block(self) -> str:
        """Returns a formatted description block for the system prompt."""
        lines = [
            f"TOOL: {self.name}",
            f"  Description: {self.description}",
        ]
        if self.args_schema:
            lines.append("  Arguments:")
            for k, v in self.args_schema.items():
                lines.append(f"    - {k}: {v}")
        if self.examples:
            lines.append("  Example prompts:")
            for ex in self.examples:
                lines.append(f"    • \"{ex}\"")
        return "\n".join(lines)

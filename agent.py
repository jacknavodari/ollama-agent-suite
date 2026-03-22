"""
Ollama Agent — main entry point.
Loads all tools from the tools/ folder and uses Ollama to:
  1. Decide which tool to call (or none)
  2. Execute the tool
  3. Produce a natural-language response

Default model: gemma3:latest (change in config.py)
"""
import json
import os
import sys
import re
import pathlib

# ── Ensure project root is in Python path (portability) ─────────────────────
PROJECT_ROOT = pathlib.Path(__file__).parent.resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# ── Imports ──────────────────────────────────────────────────────────────────
try:
    import ollama
except ImportError:
    print("ERROR: 'ollama' package not installed. Please run setup.bat first.")
    sys.exit(1)

try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    class Fore:
        GREEN = CYAN = YELLOW = RED = MAGENTA = BLUE = WHITE = ""
    class Style:
        BRIGHT = RESET_ALL = DIM = ""

import config
from tools import TOOL_REGISTRY

# ── Colours ──────────────────────────────────────────────────────────────────
def c(text, color="", bright=False):
    if not HAS_COLOR:
        return text
    b = Style.BRIGHT if bright else ""
    return f"{b}{color}{text}{Style.RESET_ALL}"


# ── System prompt builder ─────────────────────────────────────────────────────
def build_system_prompt() -> str:
    tool_blocks = "\n\n".join(
        tool.get_description_block() for tool in TOOL_REGISTRY.values()
    )
    return f"""You are a helpful AI assistant with access to a set of tools.
When the user's request matches a tool, respond ONLY with a JSON object (no other text) in this exact format:
{{
  "tool": "<tool_name>",
  "args": {{ <arguments as key-value pairs> }},
  "reason": "<one-line reason why you chose this tool>"
}}

If no tool is needed, respond ONLY with:
{{
  "tool": "none",
  "args": {{}},
  "reason": "direct answer"
}}

Available tools:

{tool_blocks}

IMPORTANT RULES:
- Your entire response must be a single valid JSON object.
- Do not include any text, explanation, or markdown outside the JSON.
- Always pick the most specific tool that fits the user's request.
- For math/calculations → use "calculator"
- For dates, calendars, what day is it → use "calendar"
- For time, clocks, timers → use "clock"
- For music (play, pause, stop, next, previous, volume, songs) → use "music_player"
- For files, directories, reading files, exploring → use "file_explorer"
- For running or launching apps, programs, or listing software → use "app_launcher"
- For closing apps, stopping programs, killing tasks, or managing running processes → use "task_killer"
- If the request is a general question, greeting, or conversation → use "none"
"""


# ── Tool selection call ───────────────────────────────────────────────────────
def select_tool(user_message: str, history: list) -> dict:
    """Ask the LLM to select a tool and return parsed JSON."""
    messages = [
        {"role": "system", "content": build_system_prompt()},
        *history[-config.MAX_HISTORY:],
        {"role": "user", "content": user_message},
    ]
    try:
        response = ollama.chat(
            model=config.OLLAMA_MODEL,
            messages=messages,
            options={"temperature": 0.1},  # Low temp for reliable JSON
        )
        raw = response["message"]["content"].strip()

        if config.DEBUG:
            print(c(f"\n[DEBUG] Tool selection raw:\n{raw}", Fore.MAGENTA))

        # Extract JSON even if there's extra text
        json_match = re.search(r'\{[\s\S]*\}', raw)
        if json_match:
            return json.loads(json_match.group())
    except json.JSONDecodeError as e:
        if config.DEBUG:
            print(c(f"[DEBUG] JSON parse error: {e}", Fore.RED))
    except Exception as e:
        print(c(f"\n[Error contacting Ollama]: {e}", Fore.RED))
        print(c("Make sure Ollama is running: ollama serve", Fore.YELLOW))

    return {"tool": "none", "args": {}, "reason": "fallback"}


# ── Final answer call ─────────────────────────────────────────────────────────
def get_final_answer(user_message: str, tool_result: str, history: list) -> str:
    """Ask the LLM to produce a natural-language response using the tool result."""
    system = (
        "You are a helpful, friendly AI assistant. "
        "The user asked a question and a tool was used to get a result. "
        "Use the tool result to answer the user naturally and concisely. "
        "Do not repeat the raw data verbatim — interpret it helpfully."
    )
    ctx = (
        f"User asked: {user_message}\n"
        f"Tool result: {tool_result}"
    )
    messages = [
        {"role": "system", "content": system},
        *history[-config.MAX_HISTORY:],
        {"role": "user", "content": ctx},
    ]
    try:
        result = []
        stream = ollama.chat(
            model=config.OLLAMA_MODEL,
            messages=messages,
            stream=True,
        )
        print(c("\nAssistant: ", Fore.GREEN, bright=True), end="", flush=True)
        for chunk in stream:
            part = chunk["message"]["content"]
            print(part, end="", flush=True)
            result.append(part)
        print()  # newline after streamed response
        return "".join(result)
    except Exception as e:
        return f"Error getting response: {e}"


# ── Direct LLM answer (no tool) ───────────────────────────────────────────────
def get_direct_answer(user_message: str, history: list) -> str:
    """Answer directly without tools (for general questions, greetings, etc.)."""
    system = (
        "You are a helpful, friendly AI assistant. "
        "Answer the user's question naturally and concisely."
    )
    messages = [
        {"role": "system", "content": system},
        *history[-config.MAX_HISTORY:],
        {"role": "user", "content": user_message},
    ]
    try:
        result = []
        stream = ollama.chat(
            model=config.OLLAMA_MODEL,
            messages=messages,
            stream=True,
        )
        print(c("\nAssistant: ", Fore.GREEN, bright=True), end="", flush=True)
        for chunk in stream:
            part = chunk["message"]["content"]
            print(part, end="", flush=True)
            result.append(part)
        print()
        return "".join(result)
    except Exception as e:
        return f"Error: {e}"


# ── Banner ────────────────────────────────────────────────────────────────────
def print_banner():
    tools_list = ", ".join(TOOL_REGISTRY.keys()) if TOOL_REGISTRY else "none loaded"
    print(c("=" * 60, Fore.CYAN, bright=True))
    print(c("  🤖  OLLAMA AGENT SUITE", Fore.CYAN, bright=True))
    print(c("=" * 60, Fore.CYAN, bright=True))
    print(c(f"  Model   : {config.OLLAMA_MODEL}", Fore.WHITE))
    print(c(f"  Host    : {config.OLLAMA_HOST}", Fore.WHITE))
    print(c(f"  Tools   : {tools_list}", Fore.WHITE))
    print(c(f"  Debug   : {'ON' if config.DEBUG else 'OFF'}", Fore.WHITE))
    print(c("-" * 60, Fore.CYAN))
    print(c("  Type your message and press Enter.", Fore.WHITE))
    print(c("  Commands: 'quit' or 'exit' to stop | 'debug' to toggle debug", Fore.WHITE))
    print(c("  Tip: 'scan for music' to find music on your PC", Fore.WHITE))
    print(c("=" * 60, Fore.CYAN, bright=True))
    print()


# ── Main chat loop ────────────────────────────────────────────────────────────
def main():
    print_banner()

    # Verify Ollama is reachable
    try:
        models = ollama.list()
        model_names = [m.get("name", m.get("model", "")) for m in models.get("models", [])]
        if config.OLLAMA_MODEL not in model_names and config.OLLAMA_MODEL.split(":")[0] not in [n.split(":")[0] for n in model_names]:
            print(c(f"\n⚠ Warning: Model '{config.OLLAMA_MODEL}' not found in Ollama.", Fore.YELLOW))
            print(c(f"  Available models: {', '.join(model_names) or 'none'}", Fore.YELLOW))
            print(c(f"  Pull it with: ollama pull {config.OLLAMA_MODEL}\n", Fore.YELLOW))
    except Exception as e:
        print(c(f"\n⚠ Could not connect to Ollama at {config.OLLAMA_HOST}", Fore.RED))
        print(c(f"  Error: {e}", Fore.RED))
        print(c("  Make sure Ollama is running: ollama serve\n", Fore.YELLOW))

    history = []

    while True:
        try:
            user_input = input(c("You: ", Fore.BLUE, bright=True)).strip()
        except (EOFError, KeyboardInterrupt):
            print(c("\n\nGoodbye! Stopping music if playing...", Fore.CYAN))
            try:
                if "music_player" in TOOL_REGISTRY:
                    TOOL_REGISTRY["music_player"].run({"command": "stop"})
            except Exception:
                pass
            break

        if not user_input:
            continue

        # ── Built-in commands ─────────────────────────────────────────────
        if user_input.lower() in ("quit", "exit", "bye", "q"):
            print(c("\nGoodbye!", Fore.CYAN))
            try:
                if "music_player" in TOOL_REGISTRY:
                    TOOL_REGISTRY["music_player"].run({"command": "stop"})
            except Exception:
                pass
            break

        if user_input.lower() == "debug":
            config.DEBUG = not config.DEBUG
            print(c(f"Debug mode: {'ON' if config.DEBUG else 'OFF'}", Fore.MAGENTA))
            continue

        if user_input.lower() == "tools":
            print(c("Loaded tools:", Fore.CYAN))
            for name, tool in TOOL_REGISTRY.items():
                print(c(f"  • {name}", Fore.GREEN) + f": {tool.description[:80]}...")
            continue

        # ── Tool selection ────────────────────────────────────────────────
        print(c("  [thinking...]", Fore.WHITE + Style.DIM if HAS_COLOR else ""), end="\r")

        decision = select_tool(user_input, history)
        tool_name = decision.get("tool", "none")
        tool_args = decision.get("args", {})
        reason = decision.get("reason", "")

        if config.DEBUG:
            print(c(f"\n[DEBUG] Tool: {tool_name} | Args: {tool_args} | Reason: {reason}", Fore.MAGENTA))

        # Clear the "thinking" line
        print(" " * 20, end="\r")

        # ── Execute tool ──────────────────────────────────────────────────
        if tool_name != "none" and tool_name in TOOL_REGISTRY:
            tool_result = TOOL_REGISTRY[tool_name].run(tool_args)

            if config.DEBUG:
                print(c(f"\n[DEBUG] Tool result: {tool_result}", Fore.MAGENTA))

            # Get natural language response using the tool result
            assistant_reply = get_final_answer(user_input, tool_result, history)

        else:
            # No tool needed — direct LLM answer
            assistant_reply = get_direct_answer(user_input, history)

        # ── Update history ────────────────────────────────────────────────
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": assistant_reply})

        # Keep history bounded
        if len(history) > config.MAX_HISTORY * 2:
            history = history[-config.MAX_HISTORY * 2:]

        print()  # blank line between turns


if __name__ == "__main__":
    # Set working dir to project root for portability
    os.chdir(PROJECT_ROOT)
    main()

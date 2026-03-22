# ============================================================
# OLLAMA AGENT CONFIG — edit this file to change settings
# ============================================================

# Model to use — change this to any Ollama model you have pulled
OLLAMA_MODEL = "translategemma:latest"

# Ollama server address (default: local)
OLLAMA_HOST = "http://localhost:11434"

# ---------------------------------------------------------------
# Music Player — folders to scan for music files
# When this list is non-empty, ONLY these folders are scanned.
# Leave empty [] to auto-detect all standard Windows music folders.
# ---------------------------------------------------------------
MUSIC_FOLDERS = [
    r"C:\Users\roman\Music",
]

# Supported audio formats
MUSIC_EXTENSIONS = [".mp3", ".wav", ".ogg", ".flac", ".m4a"]

# Volume step for volume up/down commands (0-100)
VOLUME_STEP = 10

# Default volume on startup (0-100)
DEFAULT_VOLUME = 70

# ---------------------------------------------------------------
# Agent behaviour
# ---------------------------------------------------------------
# Max conversation history kept in memory
MAX_HISTORY = 20

# Show debug info (tool selection reasoning)
DEBUG = False

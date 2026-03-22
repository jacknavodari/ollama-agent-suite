"""
Music Player Tool — scans Windows for music, plays via pygame.
Commands: play, pause, stop, next, previous, volume_up/down/set, now_playing, list, scan
"""
import json
import os
import pathlib
import random
import threading
import sys
from tools.base_tool import BaseTool

# Try importing pygame — graceful fallback if not installed
try:
    import pygame
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False

try:
    from mutagen import File as MutagenFile
    MUTAGEN_OK = True
except ImportError:
    MUTAGEN_OK = False

# ── Constants ────────────────────────────────────────────────────────────────
CACHE_FILE = pathlib.Path(__file__).parent / "playlist_cache.json"
SUPPORTED_EXT = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}

# ── Player state (module-level singleton) ────────────────────────────────────
_playlist: list[str] = []         # Full paths
_current_index: int = -1
_volume: float = 0.70             # 0.0 – 1.0
_initialized: bool = False
_shuffle: bool = False
_state: str = "stopped"           # stopped | playing | paused
_auto_advance_thread: threading.Thread = None
# Suppresses auto-next briefly after a manual skip so we don't double-advance
_suppress_auto_next: bool = False

MUSIC_END_EVENT = None  # Set after pygame init


def _init_pygame():
    global _initialized, MUSIC_END_EVENT
    if not _initialized and PYGAME_OK:
        pygame.mixer.init()
        pygame.mixer.music.set_volume(_volume)
        # Register a custom end-of-track event
        MUSIC_END_EVENT = pygame.USEREVENT + 1
        pygame.mixer.music.set_endevent(MUSIC_END_EVENT)
        _initialized = True
        # Start background event watcher
        _start_event_watcher()


def _sync_state():
    """Sync _state with actual pygame state to avoid stale 'playing' when song ended."""
    global _state
    if not PYGAME_OK or not _initialized:
        return
    actually_busy = pygame.mixer.music.get_busy()
    if _state == "playing" and not actually_busy:
        # Song ended naturally — mark as stopped so next play() works correctly
        _state = "stopped"


def _play_index(index: int) -> str:
    """Internal: load and play the track at the given index. Returns the path played."""
    global _current_index, _state, _suppress_auto_next
    if not _playlist or index < 0 or index >= len(_playlist):
        raise RuntimeError("Playlist is empty or index out of range.")
    _current_index = index
    path = _playlist[_current_index]
    # Suppress auto-next for 1.5s so loading a new track doesn't
    # trigger a double-advance from the previous track's end event
    _suppress_auto_next = True
    def _clear_suppress():
        global _suppress_auto_next
        threading.Event().wait(1.5)
        _suppress_auto_next = False
    threading.Thread(target=_clear_suppress, daemon=True).start()
    try:
        pygame.mixer.music.load(path)
        # Clear any stale MUSIC_END events that fired during load
        if MUSIC_END_EVENT:
            pygame.event.clear(MUSIC_END_EVENT)
        pygame.mixer.music.set_volume(_volume)
        pygame.mixer.music.play()
        _state = "playing"
        return path
    except Exception as e:
        _state = "stopped"
        raise RuntimeError(f"Could not load '{pathlib.Path(path).name}': {e}")


def _auto_next():
    """Background thread: watches for song-end event and auto-advances playlist."""
    if not PYGAME_OK:
        return
    pygame.init()  # needed for event queue
    while True:
        try:
            for event in pygame.event.get():
                if MUSIC_END_EVENT and event.type == MUSIC_END_EVENT:
                    global _state, _current_index, _shuffle
                    # Skip if a manual track change just happened
                    if _suppress_auto_next:
                        continue
                    if _state == "playing":  # Only auto-advance if we were playing
                        # Try up to 5 tracks in case some files are unplayable
                        for attempt in range(5):
                            if _shuffle:
                                next_idx = random.randint(0, len(_playlist) - 1)
                            else:
                                next_idx = (_current_index + 1) % len(_playlist)
                            try:
                                _play_index(next_idx)
                                track = _get_track_name(_playlist[_current_index])
                                print(f"\n  ⏭ Auto-next: {track} ({_current_index + 1}/{len(_playlist)})\n")
                                break  # Success
                            except Exception:
                                # This file is unplayable, silently try the next one
                                _current_index = next_idx
                        else:
                            # Couldn't find a playable track after 5 tries
                            _state = "stopped"
                            print("\n  [Music] Could not find a playable track, stopping.\n")
        except Exception:
            pass
        threading.Event().wait(0.5)  # Poll every 500ms


def _start_event_watcher():
    """Start the background event watcher thread (daemon — dies with main process)."""
    global _auto_advance_thread
    if _auto_advance_thread is None or not _auto_advance_thread.is_alive():
        _auto_advance_thread = threading.Thread(target=_auto_next, daemon=True)
        _auto_advance_thread.start()


def _get_default_music_dirs() -> list[pathlib.Path]:
    """Return standard Windows music directories for the current user."""
    home = pathlib.Path.home()
    dirs = [
        home / "Music",
        home / "Downloads",
        home / "Desktop",
        home / "OneDrive" / "Music",
        home / "OneDrive" / "Documents" / "Music",
    ]
    # Also check common drive roots
    for drive in ["C", "D", "E"]:
        dirs.append(pathlib.Path(f"{drive}:/Music"))
    return [d for d in dirs if d.exists()]


def _scan_music() -> list[str]:
    """Scan for music files.
    If config.MUSIC_FOLDERS is set, scan ONLY those folders.
    Otherwise auto-detect standard Windows music folders.
    """
    import config as _cfg
    found = []

    # Use explicit folder list from config if provided
    explicit = getattr(_cfg, "MUSIC_FOLDERS", [])
    if explicit:
        dirs = [pathlib.Path(f) for f in explicit if pathlib.Path(f).exists()]
    else:
        dirs = _get_default_music_dirs()

    extensions = set(getattr(_cfg, "MUSIC_EXTENSIONS", SUPPORTED_EXT))

    for music_dir in dirs:
        try:
            for root, _, files in os.walk(music_dir):
                for file in files:
                    if pathlib.Path(file).suffix.lower() in extensions:
                        found.append(str(pathlib.Path(root) / file))
        except PermissionError:
            pass
    return found



def _load_cache() -> list[str]:
    """Load playlist from cache file if it exists."""
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return [p for p in data if pathlib.Path(p).exists()]
        except Exception:
            pass
    return []


def _save_cache(playlist: list[str]):
    """Save playlist to cache file."""
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(playlist, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def _get_track_name(path: str) -> str:
    """Get a friendly track name from the file path or ID3 tags."""
    if MUTAGEN_OK:
        try:
            audio = MutagenFile(path, easy=True)
            if audio:
                title = audio.get("title", [None])[0]
                artist = audio.get("artist", [None])[0]
                if title:
                    return f"{artist} — {title}" if artist else title
        except Exception:
            pass
    return pathlib.Path(path).stem


def _ensure_playlist():
    """Make sure we have a playlist loaded."""
    global _playlist
    if not _playlist:
        _playlist = _load_cache()
    if not _playlist:
        _playlist = _scan_music()
        if _playlist:
            _save_cache(_playlist)


class MusicPlayerTool(BaseTool):
    name = "music_player"
    description = (
        "Controls music playback on Windows. Use for any music-related request: "
        "play, pause, stop, next song, previous song, volume control (up/down/set), "
        "now playing info, list songs, shuffle, or scanning for music files. "
        "Music is found automatically from standard Windows music folders."
    )
    examples = [
        "play some music",
        "play music",
        "pause the music",
        "stop the music",
        "next song",
        "previous song",
        "last song",
        "volume up",
        "volume down",
        "set volume to 50",
        "what song is playing",
        "show my music",
        "list songs",
        "shuffle music",
        "scan for music",
        "louder",
        "quieter",
        "mute",
    ]
    args_schema = {
        "command": (
            "One of: play, pause, stop, next, previous, volume_up, volume_down, "
            "set_volume, now_playing, list, scan, shuffle"
        ),
        "value": "Volume level 0-100 (for set_volume command)",
        "query": "Optional: song name or artist to search and play",
    }

    def run(self, args: dict) -> str:
        global _playlist, _current_index, _volume, _state, _shuffle

        if not PYGAME_OK:
            return (
                "pygame is not installed. Please run setup.bat to install dependencies. "
                "Then restart the agent."
            )

        _init_pygame()
        command = args.get("command", "play").lower().strip()

        # ── SCAN ──────────────────────────────────────────────────────────
        if command == "scan":
            _playlist = _scan_music()
            if _playlist:
                _save_cache(_playlist)
                return f"Scanned and found {len(_playlist)} music files.\nFolders scanned: {', '.join(str(d) for d in _get_default_music_dirs())}"
            return "No music files found in standard Windows music folders (Music, Downloads, Desktop)."

        # ── Ensure playlist loaded ─────────────────────────────────────────
        _ensure_playlist()
        if not _playlist:
            return (
                "No music found yet! Say 'scan for music' to search your PC, "
                "or add music files to your Music folder."
            )

        # ── Sync state with real pygame state before any command ─────────
        _sync_state()

        # ── PLAY ──────────────────────────────────────────────────────────
        if command == "play":
            query = args.get("query", "").strip()

            if query:
                # Search for specific song or artist
                q_lower = query.lower()
                matches = [
                    (i, p) for i, p in enumerate(_playlist)
                    if q_lower in _get_track_name(p).lower()
                    or q_lower in pathlib.Path(p).stem.lower()
                ]
                if matches:
                    idx = matches[0][0]
                else:
                    return f"No song matching '{query}' found in your playlist ({len(_playlist)} songs total)."
            elif _state == "paused":
                # Actually paused (not just stale state) — resume
                pygame.mixer.music.unpause()
                _state = "playing"
                track = _get_track_name(_playlist[_current_index])
                return f"▶ Resumed: {track}"
            else:
                # Stopped or ended naturally — (re)start from current or beginning
                idx = _current_index if 0 <= _current_index < len(_playlist) else 0

            try:
                path = _play_index(idx)
                track = _get_track_name(path)
                return (
                    f"▶ Now playing: {track}\n"
                    f"  ({_current_index + 1} of {len(_playlist)}) "
                    f"Volume: {int(_volume * 100)}%"
                )
            except RuntimeError as e:
                return str(e)

        # ── PAUSE ─────────────────────────────────────────────────────────
        elif command == "pause":
            # Only pause if actually playing right now
            if _state == "playing" and pygame.mixer.music.get_busy():
                pygame.mixer.music.pause()
                _state = "paused"
                if 0 <= _current_index < len(_playlist):
                    track = _get_track_name(_playlist[_current_index])
                    return f"⏸ Paused: {track}"
                return "⏸ Music paused."
            if _state == "paused":
                return "Music is already paused. Say 'play' to resume."
            return "Music is not currently playing."

        # ── STOP ──────────────────────────────────────────────────────────
        elif command == "stop":
            pygame.mixer.music.stop()
            _state = "stopped"
            return "⏹ Music stopped."

        # ── NEXT ──────────────────────────────────────────────────────────
        elif command == "next":
            if _shuffle:
                _current_index = random.randint(0, len(_playlist) - 1)
            else:
                _current_index = (_current_index + 1) % len(_playlist)
            path = _playlist[_current_index]
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(_volume)
                pygame.mixer.music.play()
                _state = "playing"
                track = _get_track_name(path)
                return f"⏭ Next: {track}  ({_current_index + 1}/{len(_playlist)})"
            except Exception as e:
                return f"Could not play next track: {e}"

        # ── PREVIOUS ──────────────────────────────────────────────────────
        elif command == "previous":
            _current_index = (_current_index - 1) % len(_playlist)
            path = _playlist[_current_index]
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(_volume)
                pygame.mixer.music.play()
                _state = "playing"
                track = _get_track_name(path)
                return f"⏮ Previous: {track}  ({_current_index + 1}/{len(_playlist)})"
            except Exception as e:
                return f"Could not play previous track: {e}"

        # ── VOLUME UP ─────────────────────────────────────────────────────
        elif command == "volume_up":
            _volume = min(1.0, _volume + 0.10)
            pygame.mixer.music.set_volume(_volume)
            return f"🔊 Volume: {int(_volume * 100)}%"

        # ── VOLUME DOWN ───────────────────────────────────────────────────
        elif command == "volume_down":
            _volume = max(0.0, _volume - 0.10)
            pygame.mixer.music.set_volume(_volume)
            return f"🔉 Volume: {int(_volume * 100)}%"

        # ── SET VOLUME ────────────────────────────────────────────────────
        elif command == "set_volume":
            val = args.get("value", 70)
            try:
                val = int(val)
                val = max(0, min(100, val))
            except (ValueError, TypeError):
                return "Please provide a volume value between 0 and 100."
            _volume = val / 100.0
            pygame.mixer.music.set_volume(_volume)
            if val == 0:
                return "🔇 Muted."
            return f"🔊 Volume set to {val}%"

        # ── NOW PLAYING ───────────────────────────────────────────────────
        elif command == "now_playing":
            if _state == "stopped":
                return "No music is currently playing."
            if 0 <= _current_index < len(_playlist):
                path = _playlist[_current_index]
                track = _get_track_name(path)
                status = "▶ Playing" if _state == "playing" else "⏸ Paused"
                return (
                    f"{status}: {track}\n"
                    f"  File: {pathlib.Path(path).name}\n"
                    f"  Track {_current_index + 1} of {len(_playlist)}  |  "
                    f"Volume: {int(_volume * 100)}%"
                )
            return "Nothing is currently playing."

        # ── LIST ──────────────────────────────────────────────────────────
        elif command == "list":
            if not _playlist:
                return "Playlist is empty. Say 'scan for music' to find music."
            lines = [f"🎵 Playlist ({len(_playlist)} songs):"]
            # Show up to 20 songs
            show = _playlist[:20]
            for i, path in enumerate(show):
                marker = "▶" if i == _current_index else " "
                lines.append(f"  {marker} {i + 1:3}. {_get_track_name(path)}")
            if len(_playlist) > 20:
                lines.append(f"  ... and {len(_playlist) - 20} more songs")
            return "\n".join(lines)

        # ── SHUFFLE ───────────────────────────────────────────────────────
        elif command == "shuffle":
            _shuffle = not _shuffle
            status = "ON 🔀" if _shuffle else "OFF"
            return f"Shuffle {status}"

        else:
            return (
                f"Unknown music command '{command}'. "
                "Available: play, pause, stop, next, previous, "
                "volume_up, volume_down, set_volume, now_playing, list, scan, shuffle"
            )

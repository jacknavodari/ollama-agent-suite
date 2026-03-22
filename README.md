# 🤖 Ollama Agent Suite

### Your Intelligent AI Assistant Powered by Google's **Gemma 3 Latest** 🌟

A next-generation, portable AI agent that thinks before it acts — automatically selecting and using the perfect tool based on your natural language requests. Built for everyone, from students to professionals!

---

## ✨ Why You'll Love It

🎯 **Smart Tool Selection** — The AI intelligently chooses the right tool for your task  
🚀 **Lightning Fast** — Optimized for laptops and PCs with 16GB RAM (but works on any system!)  
🎵 **Built-in Music Player** — Control your music with voice-like commands  
🧮 **Math & Time Tools** — Calculator, calendar, clock, and more included  
📱 **App Management** — Launch AND close applications effortlessly  
💻 **Perfect for Laptops** — Lightweight design, minimal resource usage  
🔌 **Easy to Extend** — Add custom tools in minutes  

---

## 🚀 Quick Start (Get Running in 2 Minutes!)

1. **Install Ollama** → [https://ollama.com](https://ollama.com)
2. **Pull the model**: `ollama pull gemma3:latest` ⭐ *We use Google's latest Gemma 3 model!*
3. **Install dependencies**: Double-click `setup.bat`
4. **Start the agent**: Double-click `run_agent.bat`

That's it! You're ready to chat! 🎉

---

## 🛠 Tools Included

| Tool | What it does | Example prompts |
|------|--------------|----------------|
| **Calculator** 🧮** | Math expressions | `what is 15 * 7`, `sqrt of 144`, `2 to the power of 10` |
| **Calendar** 📅** | Date queries | `what day is Christmas`, `how many days until New Year`, `show April calendar` |
| **Clock** ⏰** | Time & timers | `what time is it`, `set a 5 minute timer for pasta` |
| **Music Player** 🎵** | Windows music playback | `play music`, `next song`, `volume up`, `what's playing` |
| **File Explorer** 📁** | Browse files | `list files in Documents`, `what's in Downloads folder` |
| **App Launcher** 🚀** | Open programs | `open notepad`, `launch chrome`, `what apps can I run?` |
| **Task Killer** ❌** | Close apps | `close notepad`, `kill chrome`, `what apps are running?` |

*All tools work seamlessly together — just ask naturally!*

---

---

## 💡 Powered by Google Gemma 3 Latest

This project leverages **Google's Gemma 3:latest** — the latest iteration of Google's cutting-edge open language models. Gemma 3 brings:

- 🧠 **Enhanced Reasoning** — Better at understanding context and complex requests
- ⚡ **Faster Inference** — Optimized for real-time conversations
- 🎯 **Improved Accuracy** — More reliable tool selection and responses
- 🌍 **Open & Accessible** — Free, open-weight model for everyone

*No API keys needed — runs locally on your machine!*

---

## 🖥 System Requirements

**Designed for Every PC!** While optimized for systems with **16GB RAM**, this lightweight suite runs beautifully on:

✅ **Laptops** — Ultra-efficient, won't drain your battery  
✅ **Desktops** — Full power when you need it  
✅ **Low-end PCs** — Minimal footprint, works on modest hardware  
✅ **Development Machines** — Perfect for testing and experimentation  

**Requirements:**
- Windows 10/11
- Python 3.10 or higher
- Ollama installed and running
- At least 4GB RAM (8GB+ recommended, 16GB ideal)

---

## 🎵 Music Player

The music player automatically scans these folders on your PC:
- `C:\Users\YourName\Music`
- `C:\Users\YourName\Downloads`
- `C:\Users\YourName\Desktop`

**First time:** say `scan for music` to build the playlist.

**Supported formats:** `.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a`

**Voice-style commands:**
| Say | Action |
|---|---|
| `play music` | Start playing |
| `pause` | Pause |
| `stop` | Stop |
| `next song` | Next track |
| `previous song` / `last song` | Previous track |
| `volume up` / `louder` | +10% volume |
| `volume down` / `quieter` | -10% volume |
| `set volume to 50` | Set exact volume |
| `what song is playing` | Show current track |
| `list songs` | Show playlist |
| `shuffle` | Toggle shuffle |

---

## ⚙ Configuration (`config.py`)

```python
OLLAMA_MODEL = "gemma3:latest"   # Change your model here
OLLAMA_HOST = "http://localhost:11434"
MUSIC_EXTRA_FOLDERS = []         # Add extra music folders here
DEFAULT_VOLUME = 70              # Startup volume (0-100)
DEBUG = False                    # Set True to see tool decisions
```

---

## 🔌 Adding New Tools

1. Create a new file: `tools/my_tool.py`
2. Inherit from `BaseTool`:

```python
from tools.base_tool import BaseTool

class WeatherTool(BaseTool):
    name = "weather"
    description = "Gets weather information"
    examples = ["what's the weather", "is it raining"]
    args_schema = {"city": "City name"}

    def run(self, args: dict) -> str:
        city = args.get("city", "local")
        return f"Weather for {city}: sunny 22°C"
```

3. That's it! The agent auto-discovers it. No registration needed.

---

## 💬 Agent Commands

| Command | Action |
|---|---|
| `quit` / `exit` | Stop agent (also stops music) |
| `debug` | Toggle debug mode (shows tool decisions) |
| `tools` | List all loaded tools |

---

---

## 🔮 Under Active Development

This project is **actively under development** with exciting features coming soon:

🚧 **Planned Features:**
- Voice input support (talk to your agent!)
- More intelligent tools (weather, news, reminders)
- Cross-platform support (Linux & macOS)
- Plugin marketplace
- Advanced automation workflows
- Custom tool creation wizard

*Stay tuned for updates! Star ⭐ this repo to follow along!*

---

## 🤝 Contributing

Contributions welcome! Whether it's bug reports, feature requests, or code contributions — all help appreciated.

---

## 📝 License

MIT License — Feel free to use, modify, and share!

---

## 💬 Made with ❤️

Built for everyone — from students learning AI to professionals automating their workflow. Perfect companion for your daily tasks!

**Enjoy your intelligent assistant!** 🎊

---

## 📦 Portability

Copy the entire `python suite forai` folder to any Windows PC.  
Run `setup.bat` once, then `run_agent.bat`.  
Requirements: Python 3.10+, Ollama installed and running.

---

## 📋 Dependencies

| Package | Purpose |
|---|---|
| `ollama` | Ollama Python client |
| `pygame` | Music playback |
| `mutagen` | Read MP3/audio tags |
| `colorama` | Colored terminal output |

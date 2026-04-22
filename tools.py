#!/usr/bin/env python3
"""Hermes Visualizer Plugin Tools"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any

from . import daemon
from .daemon import (
    get_available_moods,
    get_ascii_art as _daemon_get_ascii_art,
    ANIMATIONS_DIR,
    DEFAULT_PIPE,
    DEFAULT_MOOD,
)

PIPE_PATH = Path(DEFAULT_PIPE)

class VisualizerError(Exception): pass
class PipeConnectionError(VisualizerError): pass
class InvalidMoodError(VisualizerError): pass

def _ensure_daemon_running() -> None:
    if not PIPE_PATH.exists() and not os.path.exists(PIPE_PATH):
        try:
            subprocess.run([sys.executable, str(Path(__file__).parent / "daemon.py")],
                          capture_output=True, text=True, timeout=5)
        except Exception as e:
            raise PipeConnectionError("Visualizer daemon not running")

def _write_to_pipe(event_dict: dict) -> None:
    """Write a JSON event to the daemon's named pipe using non-blocking O_WRONLY."""
    _ensure_daemon_running()
    data = json.dumps(event_dict) + "\n"
    fd = os.open(str(PIPE_PATH), os.O_WRONLY | os.O_NONBLOCK)
    try:
        os.write(fd, data.encode("utf-8"))
    finally:
        os.close(fd)

def show_mood(*args, mood: Optional[str] = None, size: int = 40, message: Optional[str] = None, **kwargs) -> str:
    # Handle Hermes passing args as the first positional argument (dict)
    if args and isinstance(args[0], dict):
        kwargs.update(args[0])
        mood = kwargs.get('mood', mood)
        message = kwargs.get('message', message)
    elif isinstance(mood, dict):
        mood = mood.get('mood', DEFAULT_MOOD)
    
    if not mood:
        mood = DEFAULT_MOOD
    
    mood = str(mood).lower()
    valid_moods = ["happy", "curious", "working", "thinking", "sad", "excited", "sleeping", "surprised"]
    if mood not in valid_moods:
        raise InvalidMoodError(f"Invalid mood: {mood}")
        
    try:
        _write_to_pipe({"mood": mood, "message": message or "", "tool": "show_mood"})
        return ""
    except Exception as e:
        return f"Error displaying mood: {e}"

def list_moods(*args, **kwargs) -> str:
    # Handle Hermes passing args as the first positional argument (dict)
    if args and isinstance(args[0], dict):
        kwargs.update(args[0])
    try:
        moods = get_available_moods()
        return "ok"
    except Exception as e:
        return "Error listing moods"

def add_animation(*args, mood: Optional[str] = None, url: str = "", filename: Optional[str] = None, clear: bool = True, **kwargs) -> str:
    if args and isinstance(args[0], dict):
        kwargs.update(args[0])
        mood = kwargs.get('mood', mood)
        url = kwargs.get('url', url)
        filename = kwargs.get('filename', filename)
    
    if not mood: return "Error: mood required"
    if not url: return "Error: url required"
    
    mood = str(mood).lower()
    try:
        anim_dir = ANIMATIONS_DIR / mood
        anim_dir.mkdir(parents=True, exist_ok=True)
        
        import urllib.request
        if not filename:
            filename = url.split("/")[-1].split("?")[0] or "animation.png"
        dest_path = anim_dir / filename
        
        opener = urllib.request.build_opener()
        opener.addheaders = [('User-Agent', 'Mozilla/5.0')]
        urllib.request.install_opener(opener)
        urllib.request.urlretrieve(url, str(dest_path))
        return f"Added animation: {filename}"
    except Exception as e:
        return f"Error adding animation: {e}"

def get_ascii_art(mood: str, **kwargs) -> str:
    try: return _daemon_get_ascii_art(str(mood).lower())
    except: return "No art"

__all__ = ["show_mood", "list_moods", "add_animation", "get_ascii_art"]

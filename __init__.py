"""
Hermes Visualizer Plugin - displays cute catgirl mood animations via chafa.
"""

import json
import logging
import os
from pathlib import Path
from . import schemas, tools

logger = logging.getLogger(__name__)

PLUGIN_DIR = Path(__file__).parent
PIPE_PATH = PLUGIN_DIR / "events.pipe"
PID_FILE = PLUGIN_DIR / "daemon.pid"

TOOL_MOOD_MAP = {
    "web_search": "curious", "web_search_replica": "curious", "web_extract": "curious",
    "terminal": "working", "execute_code": "thinking", "read_file": "curious",
    "write_file": "happy", "patch": "working", "image_generate": "excited",
    "vision_analyze": "thinking", "browser_navigate": "curious", "browser_click": "working",
    "mixture_of_agents": "thinking", "skills_list": "curious", "todo": "working",
    "memory": "thinking", "session_search": "thinking", "delegate_task": "working",
    "clarify": "surprised", "text_to_speech": "excited", "send_message": "happy",
}

ERROR_KEYWORDS = {"error", "fail", "missing", "denied", "refused", "broken"}


def _daemon_running() -> bool:
    if not PID_FILE.exists():
        return False
    try:
        pid = int(PID_FILE.read_text().strip())
        os.kill(pid, 0)
        return True
    except (ValueError, OSError):
        return False


def _write_event(event: dict) -> None:
    if not PIPE_PATH.exists() or not _daemon_running():
        return
    try:
        fd = os.open(str(PIPE_PATH), os.O_WRONLY | os.O_NONBLOCK)
        os.write(fd, (json.dumps(event) + "\n").encode())
        os.close(fd)
    except OSError:
        pass


def _determine_mood_from_result(result) -> str | None:
    if not result:
        return None
    result_str = str(result) if not isinstance(result, str) else result
    result_lower = result_str.lower()
    for kw in ERROR_KEYWORDS:
        if kw in result_lower:
            return "sad"
    return None


def _on_post_tool_call(tool_name: str, args: dict, result: str, task_id: str = "", **kwargs):
    if not _daemon_running():
        return
    mood = TOOL_MOOD_MAP.get(tool_name)
    error_mood = _determine_mood_from_result(result)
    if error_mood:
        mood = error_mood
    if mood:
        arg_preview = ""
        if isinstance(args, dict):
            for key in ("query", "urls", "expression", "mood"):
                if key in args:
                    val = args[key]
                    arg_preview = str(val)[:40] if not isinstance(val, list) else f"{len(val)} item(s)"
                    break
        event = {"mood": mood, "tool": tool_name, "message": arg_preview, "task_id": task_id}
        _write_event(event)


def _on_session_start(session_id: str = "", platform: str = "", **kwargs):
    if _daemon_running():
        _write_event({"mood": "happy", "tool": "session", "message": "Session started!"})


def _on_session_end(session_id: str = "", platform: str = "", **kwargs):
    if _daemon_running():
        _write_event({"mood": "sleeping", "tool": "session", "message": "Session ended~"})


def register(ctx):
    ctx.register_tool(name="show_mood", toolset="visualizer", schema=schemas.SHOW_MOOD,
                      handler=tools.show_mood, check_fn=_daemon_running, emoji="🐱")
    ctx.register_tool(name="add_animation", toolset="visualizer", schema=schemas.ADD_ANIMATION,
                      handler=tools.add_animation, emoji="🎨")
    ctx.register_tool(name="list_moods", toolset="visualizer", schema=schemas.LIST_MOODS,
                      handler=tools.list_moods, emoji="📋")
    ctx.register_hook("post_tool_call", _on_post_tool_call)
    ctx.register_hook("on_session_start", _on_session_start)
    ctx.register_hook("on_session_end", _on_session_end)
    logger.info("Visualizer plugin loaded (daemon: %s)", "running" if _daemon_running() else "not running")

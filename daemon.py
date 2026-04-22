#!/usr/bin/env python3
import json, os, subprocess, sys, time, random, argparse, threading, queue
from pathlib import Path
from threading import Event, Thread
import traceback

PLUGIN_DIR = Path(__file__).parent
ANIMATIONS_DIR = PLUGIN_DIR / "animations"
DEFAULT_PIPE = PLUGIN_DIR / "events.pipe"
PID_FILE = PLUGIN_DIR / "daemon.pid"
LOG_FILE = PLUGIN_DIR / "daemon_debug.log"

TOOL_MOOD_MAP = {
    "web_search": "curious", "web_search_replica": "curious", "web_extract": "curious",
    "terminal": "working", "execute_code": "thinking", "read_file": "curious",
    "write_file": "happy", "patch": "working", "image_generate": "excited",
    "vision_analyze": "thinking", "browser_navigate": "curious", "browser_click": "working",
    "mixture_of_agents": "thinking", "skills_list": "curious", "todo": "working",
    "memory": "thinking", "session_search": "thinking", "delegate_task": "working",
    "clarify": "surprised", "text_to_speech": "excited", "send_message": "happy",
}

MOOD_KEYWORDS = {
    "happy": ["success", "completed", "done", "finished", "saved", "created"],
    "curious": ["search", "extract", "browse", "find", "look", "query"],
    "working": ["terminal", "execute", "run", "build", "install", "compile"],
    "thinking": ["reason", "analyze", "plan", "think", "consider", "evaluate"],
    "sad": ["error", "fail", "missing", "denied", "refused", "broken"],
    "excited": ["image_generate", "create", "discover", "amazing", "awesome"],
    "sleeping": ["idle", "wait", "sleep", "pause", "timeout"],
    "surprised": ["unexpected", "surprise", "whoa", "wow"],
}

MOOD_EMOJI = {"happy": "\U0001f60a", "curious": "\U0001f914", "working": "\u2328\ufe0f",
              "thinking": "\U0001f4ad", "sad": "\U0001f622", "excited": "\u2728",
              "sleeping": "\U0001f634", "surprised": "\U0001f632"}
DEFAULT_MOOD = "happy"
VISUALIZER_REVISION = "v2.3-looping-animations"

def log(msg):
    try:
        with open(LOG_FILE, "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    except: pass

def get_available_moods():
    moods = []
    if not ANIMATIONS_DIR.exists():
        return []
    for d in ANIMATIONS_DIR.iterdir():
        if d.is_dir() and list(d.glob("*")):
            moods.append(d.name)
    return sorted(moods)

def get_animation_for_mood(mood):
    mood_dir = ANIMATIONS_DIR / mood
    if not mood_dir.exists():
        return None, False, False
    img_exts = {".gif", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".bmp"}
    chafa_imgs = []
    animated_ansi = []
    static_ansi = []
    for f in mood_dir.iterdir():
        if f.suffix.lower() in img_exts:
            chafa_imgs.append(f)
        elif f.suffix == ".ansi":
            try:
                head = f.read_text()[:200]
                if "FRAMES=" in head:
                    animated_ansi.append(f)
                else:
                    static_ansi.append(f)
            except Exception:
                static_ansi.append(f)
        elif f.suffix == ".txt":
            static_ansi.append(f)
    if chafa_imgs:
        return random.choice(chafa_imgs), True, False
    if animated_ansi:
        return random.choice(animated_ansi), False, True
    if static_ansi:
        return random.choice(static_ansi), False, False
    return None, False, False

def parse_ansi_frames(filepath):
    try:
        raw = filepath.read_text()
    except Exception:
        return None, 300
    delay = 300
    for line in raw.split("\n"):
        if line.startswith("DELAY="):
            try:
                delay = int(line.split("=")[1])
            except (ValueError, IndexError):
                pass
    parts = raw.split("===== FRAME")
    frames = []
    for part in parts[1:]:
        lines = part.strip().split("\n")
        content = "\n".join(lines[1:]).strip()
        if content:
            frames.append(content)
    return (frames if frames else None, delay)

def get_ascii_art(mood):
    arts = {
        "happy": "  /\\_/\\\n ( ^.^ )\n  > ^ <\n /|   |\\\n(_|   |_)",
        "curious": "  /\\_/\\\n ( o.o )?\n  > ? <\n /|   |\\\n(_|   |_)",
        "working": "  /\\_/\\\n ( -.- )7\n  > T <\n /|   |\\\n(_|   |_)",
        "thinking": "  /\\_/\\\n ( o.o )\n  > ~ <\n /| ? |\\\n(_|   |_)",
        "sad": "  /\\_/\\\n ( T_T )\n  > ~ <\n /|   |\\\n(_|   |_)",
        "excited": "  /\\_/\\\n (*w* )\n  > ! <\n /|   |\\\n(_|   |_)",
        "sleeping": "  /\\_/\\\n ( -.- )z\n  > z <\n /|   |\\\n(_|   |_)",
        "surprised": "  /\\_/\\\n ( O.O )!\n  > ! <\n /|   |\\\n(_|   |_)",
    }
    return arts.get(mood, arts[DEFAULT_MOOD])

def determine_mood(event):
    if event.get("mood"):
        return event["mood"]
    tool = event.get("tool", "").lower()
    if tool in TOOL_MOOD_MAP:
        return TOOL_MOOD_MAP[tool]
    text = f"{tool} {event.get('message', '')}".lower()
    for mood, keywords in MOOD_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return mood
    result = event.get("result", "")
    if isinstance(result, str) and "error" in result.lower():
        return "sad"
    return DEFAULT_MOOD

def display_animation(mood, size=40, clear=True):
    anim_path, is_chafa_image, is_animated_ansi = get_animation_for_mood(mood)
    emoji = MOOD_EMOJI.get(mood, "\U0001f431")
    log(f"DISPLAY START: mood={mood}, path={anim_path}, chafa={is_chafa_image}, ansi={is_animated_ansi}")
    try:
        if clear:
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.flush()

        if anim_path and is_animated_ansi:
            frames, delay_ms = parse_ansi_frames(anim_path)
            if frames:
                delay_s = delay_ms / 1000.0
                for frame in frames:
                    sys.stdout.write("\033[2J\033[H")
                    sys.stdout.write(f"\033[1;35m{emoji} Mood: {mood.upper()}\033[0m\n")
                    sys.stdout.write(frame + "\n")
                    sys.stdout.flush()
                    time.sleep(delay_s)
                log(f"DISPLAY DONE: {mood} (ANSI)")
                return

        if anim_path and is_chafa_image:
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.write(f"\033[1;35m{emoji} Mood: {mood.upper()}\033[0m\n")
            sys.stdout.flush()
            try:
                # Stream stdout directly so chafa can animate (piped stdout disables animation)
                subprocess.run(
                    ["chafa", f"--size={size}x{size//2}", "--duration=2", str(anim_path)],
                    stdout=sys.stdout, stderr=sys.stderr, check=False
                )
            except Exception as e:
                log(f"Chafa error: {e}")
                sys.stdout.write(get_ascii_art(mood) + "\n")
                sys.stdout.flush()
            time.sleep(0.5)
            log(f"DISPLAY DONE: {mood} (chafa)")
            return

        if anim_path:
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.write(f"\033[1;35m{emoji} Mood: {mood.upper()}\033[0m\n")
            sys.stdout.write(anim_path.read_text())
            sys.stdout.flush()
            time.sleep(0.3)
            log(f"DISPLAY DONE: {mood} (static)")
            return

        sys.stdout.write("\033[2J\033[H")
        sys.stdout.write(f"\033[1;35m{emoji} Mood: {mood.upper()}\033[0m\n")
        sys.stdout.write(get_ascii_art(mood) + "\n")
        sys.stdout.flush()
        log(f"DISPLAY DONE: {mood} (ASCII)")

    except Exception as e:
        log(f"DISPLAY ERROR: {mood} - {e}")


class VisualizerDaemon:
    def __init__(self, pipe_path=None, size=40):
        self.pipe_path = Path(pipe_path) if pipe_path else DEFAULT_PIPE
        self.size = size
        self.running = Event()
        self.running.set()
        self.current_mood = None
        self._mood_changed = Event()
        self._current_process = None  # Running chafa subprocess
        self._mood_counter = 0  # Incremented on each mood change; loop checks it to know when to exit       # Signal to cancel current animation

    def setup_pipe(self):
        try:
            if self.pipe_path.exists() and not self.pipe_path.is_fifo():
                self.pipe_path.unlink()
            if not self.pipe_path.exists():
                self.pipe_path.parent.mkdir(parents=True, exist_ok=True)
                os.mkfifo(self.pipe_path)
            PID_FILE.write_text(str(os.getpid()))
            print(f"\033[1;36m\U0001f431 Hermes Visualizer Daemon {VISUALIZER_REVISION}\033[0m")
            print(f"   Pipe: {self.pipe_path}")
            print(f"   Size: {self.size}")
            print(f"   PID:  {os.getpid()}")
            moods_str = ", ".join(get_available_moods()) or "ASCII only"
            print(f"   Moods: {moods_str}")
            print("\nWaiting for events... (Ctrl+C to stop)")
            print("=" * 40)
            t = Thread(target=self._display_worker, daemon=True)
            t.start()
        except Exception as e:
            print(f"\033[31mSetup error: {e}\033[0m", file=sys.stderr)
            traceback.print_exc()
            raise

    def cleanup(self):
        self.running.clear()
        self._mood_counter += 1  # Signal display loop to stop
        # Kill any running chafa process
        if self._current_process and self._current_process.poll() is None:
            self._current_process.terminate()
            try:
                self._current_process.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                self._current_process.kill()
            self._current_process = None
        log("Daemon shutting down")
        if PID_FILE.exists():
            PID_FILE.unlink()
        print("\n\U0001f431 Visualizer daemon stopped. Bye bye~!")

    def _display_worker(self):
        """Continuously display current mood animation until a new mood arrives."""
        while self.running.is_set():
            # Wait for a mood to be set
            if not self._mood_changed.wait(timeout=0.5):
                continue
            self._mood_changed.clear()
            mood = self.current_mood
            if not mood:
                continue

            # Display the new mood, looping until counter changes (new mood)
            self._display_looping(mood)

    def _display_looping(self, mood):
        """Display a mood animation in a loop until a new mood arrives.
        Uses _mood_counter to detect when to exit - no race conditions."""
        my_counter = self._mood_counter  # Snapshot the counter at entry
        
        # Safety: kill any orphaned chafa processes from previous moods
        try:
            subprocess.run(["pkill", "-f", "chafa.*animations"], 
                          capture_output=True, timeout=2.0)
        except Exception:
            pass  # Non-critical, best effort
        
        anim_path, is_chafa_image, is_animated_ansi = get_animation_for_mood(mood)
        emoji = MOOD_EMOJI.get(mood, '\U0001f431')
        log(f"LOOP START: mood={mood}, path={anim_path}, chafa={is_chafa_image}, ansi={is_animated_ansi}")

        # Clear screen for the new mood
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.write(f"\033[1;35m{emoji} Mood: {mood.upper()}\033[0m\n")
        sys.stdout.flush()

        try:
            if anim_path and is_chafa_image:
                # Kill any previously running chafa process (robust cleanup)
                if self._current_process is not None:
                    if self._current_process.poll() is None:
                        self._current_process.terminate()
                        try:
                            self._current_process.wait(timeout=1.0)
                        except subprocess.TimeoutExpired:
                            self._current_process.kill()
                    self._current_process = None

                # Start chafa - it plays the animation once then exits,
                # so we restart it to create a looping effect
                self._current_process = subprocess.Popen(
                    ["chafa", f"--size={self.size}x{self.size//2}", str(anim_path)],
                    stdout=sys.stdout, stderr=sys.stderr
                )
                log(f"LOOP chafa started: PID={self._current_process.pid}")

                # Loop: restart chafa each time it exits, until counter changes
                while self.running.is_set() and self._mood_counter == my_counter:
                    if self._current_process.poll() is not None:
                        # Counter changed? Exit immediately
                        if self._mood_counter != my_counter or not self.running.is_set():
                            break
                        # chafa exited - clear and restart for seamless looping
                        sys.stdout.write("\033[2J\033[H")
                        sys.stdout.write(f"\033[1;35m{emoji} Mood: {mood.upper()}\033[0m\n")
                        sys.stdout.flush()
                        self._current_process = subprocess.Popen(
                            ["chafa", f"--size={self.size}x{self.size//2}", str(anim_path)],
                            stdout=sys.stdout, stderr=sys.stderr
                        )
                    time.sleep(0.2)

                # Counter changed or daemon stopping - kill chafa and clean up
                if self._current_process is not None:
                    if self._current_process.poll() is None:
                        self._current_process.terminate()
                        try:
                            self._current_process.wait(timeout=1.0)
                        except subprocess.TimeoutExpired:
                            self._current_process.kill()
                    self._current_process = None
                log(f"LOOP END: {mood} (counter changed or stopped)")

            elif anim_path and is_animated_ansi:
                # Loop ANSI frames until counter changes
                frames, delay_ms = parse_ansi_frames(anim_path)
                if not frames:
                    return
                delay_s = delay_ms / 1000.0
                while self.running.is_set() and self._mood_counter == my_counter:
                    for frame in frames:
                        if self._mood_counter != my_counter or not self.running.is_set():
                            break
                        sys.stdout.write("\033[2J\033[H")
                        sys.stdout.write(f"\033[1;35m{emoji} Mood: {mood.upper()}\033[0m\n")
                        sys.stdout.write(frame + "\n")
                        sys.stdout.flush()
                        time.sleep(delay_s)
                log(f"LOOP END: {mood} (ANSI counter changed)")

            else:
                # Static or fallback - just display once (can't loop)
                if anim_path:
                    sys.stdout.write(anim_path.read_text())
                else:
                    sys.stdout.write(get_ascii_art(mood))
                sys.stdout.write("\n")
                sys.stdout.flush()
                log(f"LOOP END: {mood} (static, no loop)")

        except Exception as e:
            log(f"LOOP ERROR: {mood} - {e}")


    def process_event(self, data):
        try:
            event = json.loads(data)
        except json.JSONDecodeError:
            event = {"mood": data.strip()}
        mood = determine_mood(event)
        log(f"EVENT: received -> mood={mood}")
        self.current_mood = mood
        self._mood_counter += 1   # Signal current animation loop to exit
        self._mood_changed.set()  # Signal worker that new mood is ready

    def run(self):
        self.setup_pipe()
        try:
            self._run_pipe_reader()
        except KeyboardInterrupt:
            pass
        except Exception as e:
            print(f"\033[31mFatal error: {e}\033[0m", file=sys.stderr)
            traceback.print_exc()
        finally:
            self.cleanup()

    def _run_pipe_reader(self):
        """Read events from the named pipe. Opens RDWR so pipe never sees EOF,
        keeping the reader permanently open."""
        while self.running.is_set():
            try:
                pipe_fd = os.open(str(self.pipe_path), os.O_RDWR)
                pipe_file = os.fdopen(pipe_fd, "r")
                log("PIPE: opened RDWR (persistent)")
                buffer = ""
                while self.running.is_set():
                    try:
                        chunk = pipe_file.read(1)
                        if chunk is not None and chunk != "":
                            if chunk == "\n":
                                line = buffer.strip()
                                buffer = ""
                                if line:
                                    self.process_event(line)
                            else:
                                buffer += chunk
                        else:
                            # EOF: should not happen with RDWR held open
                            log("PIPE: EOF (unexpected with RDWR)")
                            time.sleep(1.0)
                            break
                    except (IOError, OSError):
                        time.sleep(0.1)
            except Exception as e:
                log(f"PIPE: outer exception: {e}")
                time.sleep(2.0)


def main():
    parser = argparse.ArgumentParser(description="Hermes Visualizer Daemon")
    parser.add_argument("--pipe", default=str(DEFAULT_PIPE))
    parser.add_argument("--size", type=int, default=40)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--mood", type=str, help="Show a single mood and exit")
    parser.add_argument("--list-moods", action="store_true")
    args = parser.parse_args()

    if args.list_moods:
        print("Available moods:")
        for mood in sorted(get_available_moods()):
            anim, is_image, is_ansi = get_animation_for_mood(mood)
            kind = "chafa" if is_image else ("ansi-anim" if is_ansi else "static")
            print(f"  {mood:12} [{kind}] {anim.name if anim else 'none'}")
        return

    if args.test:
        print("\n" + "=" * 50)
        print(f"  TEST MODE - All moods:")
        print("=" * 50 + "\n")
        for mood in sorted(MOOD_EMOJI.keys()):
            print(f"\n--- {mood.upper()} ---")
            display_animation(mood, size=args.size, clear=True)
            time.sleep(2.0)
        print("\n" + "=" * 50)
        print("  Test complete!")
        print("=" * 50 + "\n")
        return

    if args.mood:
        display_animation(args.mood, size=args.size)
        return

    daemon = VisualizerDaemon(pipe_path=args.pipe, size=args.size)
    daemon.run()


if __name__ == "__main__":
    main()
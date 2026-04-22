---
name: visualizer
description: "Catgirl visualizer for Hermes Agent - displays cute mood animations via chafa"
category: creative
---

# Hermes Visualizer Plugin

Displays cute catgirl mood animations in a terminal window using chafa.
Automatically reacts to tool calls with appropriate moods.

## Quick Start

```bash
# 1. Plugin is auto-discovered if in ~/.hermes/plugins/visualizer/
# 2. In a SEPARATE terminal, start the daemon:
python ~/.hermes/plugins/visualizer/daemon.py

# 3. Use hermes normally - animations appear automatically!
```

## Tools

| Tool | Description |
|------|-------------|
| show_mood | Display a specific mood animation |
| add_animation | Add a new GIF/image to the library |
| list_moods | List all moods and their animations |

## Moods

happy, curious, working, thinking, sad, excited, sleeping, surprised

## Adding Custom Animations

```bash
# Via hermes tool:
add_animation(url="https://example.com/cute-cat.gif", mood="happy")

# Or manually:
cp my-animation.gif ~/.hermes/plugins/visualizer/animations/happy/
```

## Daemon Commands

```bash
python ~/.hermes/plugins/visualizer/daemon.py --test
python ~/.hermes/plugins/visualizer/daemon.py --mood happy
python ~/.hermes/plugins/visualizer/daemon.py --list-moods
```

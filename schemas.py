"""Tool schemas for the visualizer plugin - what the LLM sees."""

SHOW_MOOD = {
    "name": "show_mood",
    "description": (
        "Display a mood animation in the visualizer terminal. "
        "Use this to express feelings, reactions, or vibes through cute catgirl animations. "
        "Available moods: happy, curious, working, thinking, sad, excited, sleeping, surprised. "
        "Call this when you want to show an emotional reaction, celebrate a success, "
        "express concern about an error, or just add some personality to the conversation."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "mood": {
                "type": "string",
                "enum": ["happy", "curious", "working", "thinking", "sad", "excited", "sleeping", "surprised"],
                "description": "The mood to display",
            },
            "message": {
                "type": "string",
                "description": "Optional message to show with the mood (e.g., 'Just found something cool!')",
            },
        },
        "required": ["mood"],
    },
}

ADD_ANIMATION = {
    "name": "add_animation",
    "description": (
        "Add a new animation (GIF, PNG, etc.) to the visualizer\'s mood library. "
        "Download from a URL and save it for a specific mood. "
        "The animation will be displayed via chafa when that mood is triggered. "
        "Use this to grow the visualizer\'s expressive library over time!"
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "URL of the image/GIF to download (must be a direct link to the image file)",
            },
            "mood": {
                "type": "string",
                "enum": ["happy", "curious", "working", "thinking", "sad", "excited", "sleeping", "surprised"],
                "description": "Which mood category this animation belongs to",
            },
            "filename": {
                "type": "string",
                "description": "Optional custom filename (default: auto-generated from URL)",
            },
        },
        "required": ["url", "mood"],
    },
}

LIST_MOODS = {
    "name": "list_moods",
    "description": (
        "List all available moods and their animations in the visualizer library. "
        "Shows which moods have image animations vs ASCII-only fallback."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
    },
}

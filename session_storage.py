"""
Shared session storage for game sessions
Uses JSON files so both Flask and voice server can access the same data
"""

import json
import os
from pathlib import Path

# Session storage directory
SESSIONS_DIR = Path(__file__).parent / "sessions"
SESSIONS_DIR.mkdir(exist_ok=True)

def save_session_data(session_id, data):
    """Save session data to a JSON file"""
    session_file = SESSIONS_DIR / f"{session_id}.json"
    with open(session_file, 'w') as f:
        json.dump(data, f, indent=2)

def load_session_data(session_id):
    """Load session data from a JSON file"""
    session_file = SESSIONS_DIR / f"{session_id}.json"
    if not session_file.exists():
        return None

    with open(session_file, 'r') as f:
        return json.load(f)

def delete_session_data(session_id):
    """Delete a session file"""
    session_file = SESSIONS_DIR / f"{session_id}.json"
    if session_file.exists():
        session_file.unlink()

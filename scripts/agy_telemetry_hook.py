"""
File: scripts/agy_telemetry_hook.py
Purpose: Captures native Antigravity (agy) lifecycle hook events from stdin
         and logs them to a local SQLite DB (telemetry.db) at $0.00 GCP cost.
Connections: Triggered by ~/.gemini/antigravity-cli/hooks.json (and .agents/hooks.json);
             read by streamlit/pages/ai_telemetry.py.
Cost Note: $0.00 local SQLite only (no GCP calls).
"""
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "telemetry.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS agy_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    auth_mode TEXT NOT NULL,
    session_id TEXT,
    model TEXT,
    tool_name TEXT,
    status TEXT DEFAULT 'OK',
    payload_preview TEXT
);
"""


def init_db() -> None:
    """Create the local SQLite database and agy_events table if they do not exist."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(SCHEMA_SQL)


def _extract_tool_name(data: dict) -> str:
    """Extract tool name from nested toolCall dict or fallback flat keys."""
    tool_call = data.get("toolCall") or data.get("tool_call")
    if isinstance(tool_call, dict) and tool_call.get("name"):
        return str(tool_call["name"])
    return str(data.get("tool_name") or data.get("toolName") or data.get("tool") or "")


def main() -> None:
    """Read hook JSON from stdin and append one telemetry row to telemetry.db."""
    init_db()
    raw = sys.stdin.read().strip()
    data = {}
    if raw:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {"raw": raw}

    event_type = (
        sys.argv[1]
        if len(sys.argv) > 1
        else str(
            data.get("hookEventName")
            or data.get("hook_event_name")
            or data.get("event")
            or "unknown"
        )
    )
    auth_mode = "vertex-ai-adc" if os.getenv("AGY_ADC_AUTH") == "true" else "personal-oauth"
    session_id = str(
        data.get("conversationId")
        or data.get("session_id")
        or data.get("conversation_id")
        or ""
    )
    model = str(
        data.get("modelName")
        or data.get("model")
        or os.getenv("AGY_MODEL")
        or "unknown"
    )
    tool_name = _extract_tool_name(data)

    err_val = data.get("error") if "error" in data else data.get("is_error")
    has_error = bool(err_val) and str(err_val).strip().lower() not in ("", "none", "null", "false")
    status = "ERROR" if has_error else "OK"

    preview = json.dumps(data, indent=2)[:2000] if data else ""

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO agy_events
            (timestamp, event_type, auth_mode, session_id, model, tool_name, status, payload_preview)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                event_type,
                auth_mode,
                session_id,
                model,
                tool_name,
                status,
                preview,
            ),
        )


if __name__ == "__main__":
    main()

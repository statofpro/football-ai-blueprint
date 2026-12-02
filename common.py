"""code/common.py: shared settings, the database and the Claude helper.

Standard library only, so nothing to install. Python 3.9 or newer.
"""
import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB_PATH = ROOT / "statof_system.db"

# One place for the model name. Check the current id on docs.claude.com before you run.
MODEL = "claude-sonnet-5-5"
CLAUDE_URL = "https://api.anthropic.com/v1/messages"


def load_config() -> dict:
    with open(ROOT / "config" / "leagues.json", encoding="utf-8") as f:
        return json.load(f)


def db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY, started REAL, step TEXT, ok INTEGER, note TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS bets (
        id INTEGER PRIMARY KEY, placed_at REAL, match_id TEXT, match TEXT, market TEXT,
        side TEXT, line REAL, model_p REAL, odds_taken REAL, stake REAL,
        closing_odds REAL, result TEXT)""")
    return con


def log_run(step: str, ok: bool, note: str = "") -> None:
    with db() as con:
        con.execute("INSERT INTO runs (started, step, ok, note) VALUES (?, ?, ?, ?)",
                    (time.time(), step, int(ok), note[:500]))


class SchemaError(ValueError):
    pass


def validate(obj, spec: dict) -> dict:
    """Check Claude's answer against a small schema: {field: type}. Fails loudly."""
    if not isinstance(obj, dict):
        raise SchemaError(f"expected an object, got {type(obj).__name__}")
    for field, kind in spec.items():
        if field not in obj:
            raise SchemaError(f"missing field: {field}")
        if not isinstance(obj[field], kind):
            raise SchemaError(f"field {field} should be {kind.__name__}")
    return obj


def ask_json(prompt: str, tool_name: str, spec: dict, max_tokens: int = 800) -> dict:
    """Ask Claude and force a structured answer through one tool call, then validate it."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set. Get a key at console.anthropic.com, "
                           "then run: export ANTHROPIC_API_KEY=sk-ant-...")
    types = {str: "string", float: "number", int: "integer", bool: "boolean", list: "array"}
    schema = {"type": "object", "required": list(spec),
              "properties": {k: {"type": types[t]} for k, t in spec.items()}}
    body = {"model": MODEL, "max_tokens": max_tokens,
            "tools": [{"name": tool_name, "description": "Return the answer.", "input_schema": schema}],
            "tool_choice": {"type": "tool", "name": tool_name},
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request(CLAUDE_URL, data=json.dumps(body).encode(), method="POST", headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            answer = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Claude API error {e.code}: {e.read()[:300]!r}") from e
    for block in answer.get("content", []):
        if block.get("type") == "tool_use":
            return validate(block["input"], spec)
    raise SchemaError("Claude did not return the tool call")

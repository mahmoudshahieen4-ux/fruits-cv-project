"""Small JSON helpers shared by the API and the training code.

Some JSON files in backend/saved_models/ were created with PowerShell
redirection (UTF-16 + BOM). Reading them with plain open(..., 'r') fails,
so every reader goes through read_json_any_encoding(). Writers always
produce UTF-8.
"""
import json
from pathlib import Path


def read_json_any_encoding(path):
    """Load a JSON file saved as UTF-8 / UTF-8-BOM / UTF-16."""
    raw = Path(path).read_bytes()
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            return json.loads(raw.decode(encoding))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    raise ValueError(f"Could not decode JSON file: {path}")


def write_json_utf8(path, data):
    """Write JSON as plain UTF-8 (no BOM)."""
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")

"""
store.py — local JSON storage at ~/.workout_data.json

Never silently throws a program away: anything it can't use is moved to
data["program_archive"] so it can be recovered.
"""
import json
from pathlib import Path

DATA_PATH = Path.home() / ".workout_data.json"
CURRENT_TYPE = "rpe_meso_v5"
KNOWN_TYPES = (CURRENT_TYPE, "strength_v1")


def load_data():
    if not DATA_PATH.exists():
        return {"sessions": [], "program": None}
    with open(DATA_PATH) as f:
        data = json.load(f)
    data.setdefault("sessions", [])
    data.setdefault("program", None)
    data.pop("current_meso", None)

    prog = data.get("program")
    # v4 was the 6-day PPL only — upgrade in place so weights carry over.
    if prog and prog.get("type") == "rpe_ppl_meso_v4":
        prog["type"] = CURRENT_TYPE
        prog.setdefault("split", "ppl6")
    # Anything else unrecognised: archive it instead of deleting it.
    if prog and prog.get("type") not in KNOWN_TYPES:
        data.setdefault("program_archive", []).append(prog)
        data["program"] = None
        data.pop("paused_session", None)
    return data


def save_data(data):
    with open(DATA_PATH, "w") as f:
        json.dump(data, f, indent=2)
    return True

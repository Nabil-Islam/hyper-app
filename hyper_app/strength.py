"""
strength.py — strength programs with rule-based weight progression.

  ss3   3-Day Maintenance: A/B alternating, few sets, moderately heavy. Weight
        only goes up at RPE 7 or less and holds at RPE 7.5-8.5, so it stays hard
        enough to keep muscle on a cut without grinding.
  keep3 Keep Size, Grow Arms: 3 full-body days, no strength targets. Big muscles
        get enough sets to hold; arms, delts and forearms get a few more.
  keep5 The same weekly sets as keep3, spread over 5 short days.
  str4  4-Day Strength: more volume, heavier start, weekly jumps.

Barbell lifts ("linear"), decided from the reps and RPE of the last session:
  all reps, under RPE 9        add the jump
  RPE 9 once                   repeat the weight
  RPE 9 twice in a row         10% off, build back
  missed reps                  10% off, build back
Everything else ("reps"): add weight once every set reaches the top of the range.
Most barbell lifts at RPE 9:   lighter week (half the sets, 10% less weight).

Weights only change in apply_session(), when a session is saved. Pausing or
cancelling can't alter them, and a lost program can be rebuilt by replaying
the log.
"""
import copy
from datetime import date

TYPE = "strength_v1"
BAR = 20.0
SAFETY = "Set the safety bars. Stop if you get sharp pain."


def _lin(key, slot, muscle, sets, reps, start, jump, rest, note=""):
    return {"kind": "linear", "key": key, "slot": slot, "muscle": muscle, "sets": sets,
            "reps": reps, "start": start, "jump": jump, "rest": rest, "note": note}


def _acc(key, slot, muscle, sets, lo, hi, rest, step=2.5, **extra):
    return {"kind": "reps", "key": key, "slot": slot, "muscle": muscle, "sets": sets,
            "lo": lo, "hi": hi, "rest": rest, "step": step, "note": "", **extra}


STR4_DAYS = {
    "str_a": {"name": "Day A (Mon)", "exercises": [
        _lin("bb_squat", "Squat", "quads", 3, 5, 100.0, 5.0, "3-4 min", SAFETY),
        _lin("bb_bench", "Bench Press", "chest", 3, 5, 60.0, 2.5, "3 min", SAFETY),
        _acc("pulldown_underhand", "Underhand Pulldown", "back", 3, 8, 12, "90 sec"),
    ]},
    "str_b": {"name": "Day B (Tue)", "exercises": [
        _lin("bb_rdl", "RDL", "hamstrings", 3, 6, 100.0, 5.0, "3 min",
             "No straps. Stop if you get sharp pain."),
        _lin("bb_ohp", "Overhead Press", "shoulders", 3, 5, 40.0, 2.5, "3 min"),
        _acc("db_lateral_1", "Lateral Raise", "side delts", 3, 12, 15, "60 sec", 1.0),
        _acc("calf_1", "Calf Raise", "calves", 2, 10, 15, "60 sec"),
    ]},
    "str_c": {"name": "Day C (Thu)", "exercises": [
        {"kind": "light", "key": "light_squat", "slot": "Light Squat", "muscle": "quads",
         "sets": 2, "reps": 5, "of": "bb_squat", "pct": 0.80, "rest": "2 min", "note": SAFETY},
        _lin("cg_bench", "Close-Grip Bench", "chest/triceps", 3, 6, 50.0, 2.5, "2-3 min", SAFETY),
        _lin("bb_row", "Barbell Row", "back", 3, 6, 60.0, 2.5, "2 min"),
        _acc("tricep_pushdown", "Triceps Pushdown", "triceps", 2, 10, 15, "60 sec"),
        _acc("cable_crunch", "Cable Crunch", "abs", 2, 10, 15, "60 sec"),
    ]},
    "str_d": {"name": "Day D (Sat)", "exercises": [
        _acc("machine_chest_press", "Chest Press", "chest", 2, 8, 12, "60-90 sec"),
        _acc("seated_cable_row", "Cable Row", "back", 2, 8, 12, "60-90 sec"),
        _acc("ez_bar_curl", "Curl", "biceps", 2, 10, 15, "60-90 sec"),
        _acc("seated_leg_curl", "Leg Curl", "hamstrings", 2, 10, 15, "60-90 sec"),
        _acc("calf_1", "Calf Raise", "calves", 2, 10, 15, "60-90 sec"),
        _acc("cable_crunch", "Cable Crunch", "abs", 2, 10, 15, "60-90 sec"),
        _acc("db_wrist_curl", "Forearm Curl", "forearms", 2, 10, 15, "60-90 sec"),
        _acc("db_lateral_1", "Lateral Raise", "side delts", 2, 12, 15, "60-90 sec", 1.0),
    ]},
}

SS3_DAYS = {
    "ss_a": {"name": "Workout A", "exercises": [
        _lin("bb_squat", "Squat", "quads/glutes", 3, 5, 115.0, 2.5, "3 min", SAFETY),
        _lin("bb_bench", "Bench Press", "chest", 3, 5, 82.5, 2.5, "3 min", SAFETY),
        _acc("pulldown_underhand", "Underhand Pulldown", "back", 3, 8, 12, "90 sec"),
        _acc("seated_leg_curl", "Leg Curl", "hamstrings", 2, 10, 15, "60-90 sec"),
        _acc("db_lateral_1", "Lateral Raise", "side delts", 2, 12, 15, "60 sec", 1.0),
    ]},
    "ss_b": {"name": "Workout B", "exercises": [
        _lin("bb_ohp", "Overhead Press", "shoulders", 3, 5, 45.0, 2.5, "2-3 min"),
        _lin("bb_rdl", "RDL", "hamstrings", 2, 6, 60.0, 2.5, "2 min",
             "Just for fun: keep it easy. Stop if you get sharp pain."),
        _acc("seated_cable_row", "Cable Row", "back", 3, 8, 12, "90 sec"),
        _acc("hip_thrust", "Hip Thrust", "glutes", 2, 8, 12, "90 sec", 5.0),
        _acc("ez_bar_curl", "Curl", "biceps", 2, 10, 15, "60 sec"),
    ]},
}

# goal "hold": match last time. goal "grow": try to beat it.
# bar: show warm-up sets. start: first weight, when "by feel" would be a poor guess.
_H, _G = {"goal": "hold"}, {"goal": "grow"}
_PAIR = "Superset with the next exercise to save time."
KEEP3_DAYS = {
    "keep_1": {"name": "Day 1", "exercises": [
        _acc("bb_bench", "Bench Press", "chest", 3, 6, 10, "2-3 min", 2.5,
             bar=True, start=77.5, **{**_H, "note": SAFETY}),
        _acc("seated_cable_row", "Cable Row", "back", 3, 8, 12, "2 min", **_H),
        _acc("db_lateral_1", "Lateral Raise", "side delts", 3, 12, 20, "60 sec", 1.0, **_G),
        _acc("tricep_pushdown", "Triceps Pushdown", "triceps", 3, 10, 15, "60 sec",
             **{**_G, "note": _PAIR}),
        _acc("ez_bar_curl", "EZ Bar Curl", "biceps", 3, 10, 15, "60 sec", **_G),
        _acc("leg_ext", "Leg Extension", "quads", 2, 10, 15, "60-90 sec", **_H),
    ]},
    "keep_2": {"name": "Day 2", "exercises": [
        _acc("bb_squat", "Squat", "quads", 3, 6, 10, "3 min", 2.5,
             bar=True, start=110.0, **{**_H, "note": SAFETY}),
        _acc("db_shoulder", "DB Shoulder Press", "front delts", 3, 8, 12, "2 min", **_G),
        _acc("db_lateral_1", "Lateral Raise", "side delts", 3, 12, 20, "60 sec", 1.0,
             **{**_G, "note": _PAIR}),
        _acc("db_wrist_curl", "Wrist Curl", "forearms", 3, 12, 20, "60 sec", 1.0, **_G),
        _acc("seated_leg_curl", "Leg Curl", "hamstrings", 2, 10, 15, "60-90 sec",
             **{**_H, "note": _PAIR}),
        _acc("calf_1", "Calf Raise", "calves", 3, 10, 15, "60 sec", **_H),
    ]},
    "keep_3": {"name": "Day 3", "exercises": [
        _acc("pulldown_normal_1", "Lat Pulldown", "back", 3, 8, 12, "2 min", **_H),
        _acc("db_incline_1", "Incline DB Press", "chest", 2, 8, 12, "2 min", **_H),
        _acc("oh_tricep_ext", "Overhead Triceps Extension", "triceps", 3, 10, 15, "60 sec",
             **{**_G, "note": _PAIR}),
        _acc("incline_db_curl", "Incline DB Curl", "biceps", 3, 10, 15, "60 sec", 1.0, **_G),
        _acc("db_lateral_1", "Lateral Raise", "side delts", 2, 12, 20, "60 sec", 1.0,
             **{**_G, "note": _PAIR}),
        _acc("reverse_curl", "Reverse Curl", "forearms", 2, 10, 15, "60 sec", **_G),
        _acc("rear_delt_machine", "Rear Delt Fly", "rear delts", 2, 12, 20, "60 sec",
             **{**_H, "note": _PAIR}),
        _acc("seated_leg_curl", "Leg Curl", "hamstrings", 2, 10, 15, "60-90 sec", **_H),
    ]},
}

def _short_day(name, *picks):
    """Build a day from keep3's exercises. pick = (day, slot, superset with next?)"""
    out = []
    for day, slot, pair in picks:
        e = dict(next(x for x in KEEP3_DAYS[day]["exercises"] if x["slot"] == slot))
        e["note"] = _PAIR if pair else (SAFETY if e.get("bar") else "")
        out.append(e)
    return {"name": name, "exercises": out}


KEEP5_DAYS = {
    "short_1": _short_day("Day 1", ("keep_1", "Bench Press", False),
                          ("keep_1", "Lateral Raise", True), ("keep_1", "EZ Bar Curl", False),
                          ("keep_1", "Leg Extension", False)),
    "short_2": _short_day("Day 2", ("keep_1", "Cable Row", False),
                          ("keep_1", "Triceps Pushdown", True), ("keep_2", "Wrist Curl", False),
                          ("keep_2", "Calf Raise", False)),
    "short_3": _short_day("Day 3", ("keep_2", "Squat", False),
                          ("keep_2", "DB Shoulder Press", False),
                          ("keep_2", "Lateral Raise", True), ("keep_2", "Leg Curl", False)),
    "short_4": _short_day("Day 4", ("keep_3", "Lat Pulldown", False),
                          ("keep_3", "Overhead Triceps Extension", True),
                          ("keep_3", "Reverse Curl", False), ("keep_3", "Rear Delt Fly", False)),
    "short_5": _short_day("Day 5", ("keep_3", "Incline DB Press", False),
                          ("keep_3", "Incline DB Curl", True), ("keep_3", "Lateral Raise", False),
                          ("keep_3", "Leg Curl", False)),
}

PLANS = {
    "ss3": {"name": "3-Day Maintenance", "sequence": ["ss_a", "ss_b"], "per_week": 3,
            "days": SS3_DAYS, "every": "time, while it's RPE 7 or less", "add_at": 7,
            "tip": "Low on energy? Do the first two lifts, then type /done. It still counts."},
    "str4": {"name": "4-Day Strength", "sequence": ["str_a", "str_b", "str_c", "str_d"],
             "per_week": 4, "days": STR4_DAYS, "every": "week", "tip": ""},
    "keep3": {"name": "Keep Size, Grow Arms", "sequence": ["keep_1", "keep_2", "keep_3"],
              "per_week": 3, "days": KEEP3_DAYS, "every": "",
              "tip": "Low on energy? Do the first four exercises, then type /done."},
    "keep5": {"name": "Keep Size, 5 Short Days", "sequence": list(KEEP5_DAYS),
              "per_week": 5, "days": KEEP5_DAYS, "every": "",
              "tip": "Low on energy? Do the first two exercises, then type /done."},
}
DAYS = {k: d for p in PLANS.values() for k, d in p["days"].items()}


def plan_of(prog):
    return PLANS[prog["split"]]


def linear(split):
    return [e for d in PLANS[split]["days"].values() for e in d["exercises"]
            if e["kind"] == "linear"]


def _most(split):
    """"Most lifts": 4 of 6, or 3 of 4."""
    return len(linear(split)) // 2 + 1


def is_strength(prog):
    return bool(prog) and prog.get("type") == TYPE


def round_plate(w):
    """Nearest 2.5 kg, halves rounded up."""
    return int(w / 2.5 + 0.5) * 2.5


def _ten_off(w):
    return max(BAR, min(round_plate(w * 0.9), w - 2.5)) if w > BAR else w


# ── Lifecycle ─────────────────────────────────────────────────────────────────

def _fill_state(state, split, prev, starts):
    for d in PLANS[split]["days"].values():
        for e in d["exercises"]:
            if e["kind"] == "light" or e["key"] in state:
                continue
            st = {"name": e["slot"], "last_weight": None, "last_reps": None}
            if e["kind"] == "linear":
                st.update(weight=float(starts.get(e["key"], e["start"])),
                          jump=e["jump"], nines=0, hard=False, cuts=0)
            else:
                old = prev.get(e["key"]) or {}
                # A weight from another keep-size plan beats the default start; one from
                # a strength or RPE program used different reps, so it doesn't.
                same = old.get("last_weight") and "jump" not in old and "w3_weight" not in old
                st["weight"] = (old["weight"] if same
                                else e.get("start") or old.get("last_weight"))
            state[e["key"]] = st


def refresh(prog):
    """Exercises added to a plan by an app update need a slot in older saves."""
    _fill_state(prog["state"], prog["split"], prog.get("carry_state") or {}, {})


def new_program(split, prev_state=None, starts=None):
    """prev_state: weights from the last program. starts: {key: kg} overrides."""
    prev, state = prev_state or {}, {}
    _fill_state(state, split, prev, starts or {})
    return {"type": TYPE, "split": split, "start_date": str(date.today()),
            "session_number": 0, "day_index": 0, "current_week": 1,
            "light_left": 0, "state": state,
            "carry_state": copy.deepcopy(prev)}


def carry_state(prog):
    """Weights to hand to the next program, including ones from before this block."""
    if not is_strength(prog):
        return (prog or {}).get("state")
    out = dict(prog.get("carry_state") or {})
    out.update({k: v for k, v in prog["state"].items() if v.get("last_weight") is not None})
    return out


def next_day(prog):
    seq = plan_of(prog)["sequence"]
    key = seq[prog["day_index"] % len(seq)]
    return key, DAYS[key]


# ── What to do today ──────────────────────────────────────────────────────────

def target(prog, e):
    """→ (weight or None, sets, reps text)"""
    light = prog["light_left"] > 0
    if e["kind"] == "light":
        sq = prog["state"][e["of"]]
        w = (sq["last_weight"] or sq["weight"]) * e["pct"]
    else:
        w = prog["state"][e["key"]]["weight"]
    if w is not None and light:
        w *= 0.9
    if w is not None and (e["kind"] != "reps" or e.get("bar")):
        w = max(BAR, round_plate(w))
    elif w is not None:
        w = round(w, 1)
    sets = (e["sets"] + 1) // 2 if light else e["sets"]
    reps = f"{e['lo']}-{e['hi']}" if e["kind"] == "reps" else str(e["reps"])
    return w, sets, reps


def warmup(weight, first):
    """First lift gets the empty bar too; later barbell lifts just the lighter sets."""
    out = [(BAR, 10)] if first else []
    for pct, reps in ((0.50, 5), (0.70, 3), (0.85, 1)):
        w = max(BAR, round_plate(weight * pct))
        if w < weight and (not out or w > out[-1][0]):
            out.append((w, reps))
    return out


# ── Progression ───────────────────────────────────────────────────────────────

def _apply_linear(e, st, entry, add_at=None):
    sets = entry["sets"]
    top = max(s["weight"] for s in sets)
    after_top = sets[[s["weight"] for s in sets].index(top):]
    missed = (len(sets) < e["sets"] or any(s["reps"] < e["reps"] for s in sets)
              or any(s["weight"] < top for s in after_top))
    rpe = entry.get("rpe") or 0
    if entry.get("small_jumps"):
        st["jump"] = 2.5
    st["hard"] = missed or rpe >= 9
    if missed or (rpe >= 9 and st["nines"] >= 1):
        st["weight"], st["nines"] = _ten_off(top), 0
        st["cuts"] += 1
        why = "missed reps" if missed else "RPE 9 twice in a row"
        return f"{why}: 10% off, next {st['weight']:g} kg"
    if rpe >= 9:
        st["weight"], st["nines"] = top, 1
        return f"RPE 9: repeat {top:g} kg next time"
    st["nines"] = 0
    if add_at and rpe > add_at:
        st["weight"] = top
        return f"RPE {rpe:g}: right where you want it, stay at {top:g} kg"
    st["weight"] = top + st["jump"]
    return f"next {st['weight']:g} kg (+{st['jump']:g})"


def _apply_reps(e, st, entry):
    sets = entry["sets"]
    w = sets[-1]["weight"]
    if len(sets) >= e["sets"] and all(s["reps"] >= e["hi"] for s in sets):
        st["weight"] = w + e["step"]
        return f"every set hit {e['hi']}: go up to about {st['weight']:g} kg"
    st["weight"] = w
    tail = "match it next time" if e.get("goal") == "hold" else "add reps"
    return f"stay at {w:g} kg, {tail}"


def apply_session(prog, session):
    """Apply a finished session to the program. Returns lines to show."""
    light = bool(session.get("light_week"))
    plan, lifts = plan_of(prog), linear(prog["split"])
    by_slot = {e["slot"]: e for e in DAYS[session["day"]]["exercises"]}
    notes = []
    if light and prog["light_left"] <= 0:          # only when replaying a manual one
        prog["light_left"] = plan["per_week"]
    if not light:
        for entry in session["exercises"]:
            e = by_slot.get(entry["slot"])
            if not e or not entry["sets"] or e["kind"] == "light":
                continue
            st = prog["state"][e["key"]]
            result = (_apply_linear(e, st, entry, plan.get("add_at")) if e["kind"] == "linear"
                      else _apply_reps(e, st, entry))
            notes.append(f"{e['slot']}: {result}")
            st["last_weight"] = max(s["weight"] for s in entry["sets"])
            st["last_reps"] = entry["sets"][-1]["reps"]

    prog["session_number"] += 1
    prog["day_index"] = (prog["day_index"] + 1) % len(plan["sequence"])
    prog["current_week"] = prog["session_number"] // plan["per_week"] + 1

    if light:
        prog["light_left"] -= 1
        if prog["light_left"] == 0:
            notes.append("Lighter week done. Back to normal weights.")
    elif sum(prog["state"][e["key"]]["hard"] for e in lifts) >= _most(prog["split"]):
        prog["light_left"] = plan["per_week"]
        for e in lifts:
            prog["state"][e["key"]]["hard"] = False
        notes.append(f"Most barbell lifts are at RPE 9: your next {plan['per_week']} sessions are a lighter week.")
    return notes


def should_periodise(prog):
    """Most lifts needed another cut after already having two."""
    if not linear(prog["split"]):
        return False
    return (sum(prog["state"][e["key"]]["cuts"] >= 3 for e in linear(prog["split"]))
            >= _most(prog["split"]))


# ── Log lookups ───────────────────────────────────────────────────────────────

def last_time(sessions, day_key, slot):
    for s in reversed(sessions):
        if s.get("day") == day_key and not s.get("light_week"):
            for x in s.get("exercises", []):
                if x.get("slot") == slot and x.get("sets"):
                    return x
    return None


def rebuild(sessions):
    """Recreate a lost program by replaying its log. None if the last session isn't ours."""
    split = next((k for k, p in PLANS.items()
                  if sessions and sessions[-1].get("day") in p["days"]), None)
    if not split:
        return None
    plan, block = PLANS[split], []
    for s in reversed(sessions):
        if s.get("day") not in plan["days"]:
            break
        block.append(s)
        if s.get("session_n") == 1:
            break
    block.reverse()
    prog = new_program(split)
    prog["start_date"] = block[0].get("date", prog["start_date"])
    for s in block:
        prog["day_index"] = plan["sequence"].index(s["day"])
        apply_session(prog, s)
    prog["session_number"] = block[-1].get("session_n", len(block))
    prog["current_week"] = prog["session_number"] // plan["per_week"] + 1
    prog["rebuilt_from"] = len(block)
    return prog

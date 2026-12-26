#!/usr/bin/env python3
"""
main.py — Workout Tracker · RPE mesos, plus a rule-based strength program
Data: ~/.workout_data.json

Complete your sets at the week's TARGET RPE. That's it.

Deload rotation:
  First half  : 1/2 final-week sets · 1/2 reps · 100% weight
  Second half : 1/2 final-week sets · 1/2 reps ·  50% weight

At any prompt:  /pause  /done  /cancel
While logging sets: /undo (or /u) goes back a set; a review lets you fix any set.
"""
import sys
from datetime import date

from . import store
from . import workout as wk
from . import __version__
from .update import run_update
from . import extras as ex
from . import strength as sg


class PauseSession(Exception):  pass
class CancelSession(Exception): pass
class FinishEarly(Exception):   pass
class UndoSet(Exception):       pass
COMMANDS = {"/pause": PauseSession, "/cancel": CancelSession, "/done": FinishEarly}
def _check(raw):
    sig = COMMANDS.get(raw.strip().lower())
    if sig: raise sig()

W = 54
def hr(c="─"): print(c * W)
def header(t): hr("═"); print(f"  {t}"); hr("═")
def section(t): print(); hr(); print(f"  {t}"); hr()

RPE_HINT = {5: "easy, ~5 in reserve", 7: "leave ~3", 8: "leave ~2", 9: "leave ~1"}

def _is_undo(raw):
    return raw.strip().lower() in ("/undo", "/u")

def pint(text, lo=None, hi=None, default=None, allow_undo=False):
    sfx = f" [{default}]" if default is not None else ""
    while True:
        raw = input(f"  {text}{sfx}: ").strip()
        if allow_undo and _is_undo(raw): raise UndoSet()
        _check(raw)
        s = raw or (str(default) if default is not None else "")
        try: v = int(s)
        except ValueError:
            print("    ! Whole number please."); continue
        if lo is not None and v < lo: print(f"    ! Min {lo}."); continue
        if hi is not None and v > hi: print(f"    ! Max {hi}."); continue
        return v

def pfloat(text, default=None, allow_undo=False):
    sfx = f" [{default}]" if default is not None else ""
    while True:
        raw = input(f"  {text}{sfx}: ").strip()
        if allow_undo and _is_undo(raw): raise UndoSet()
        _check(raw)
        if raw == "" and default is not None: return default
        try: return float(raw)
        except ValueError:
            print("    ! Number please (e.g. 40 or 42.5).")

def confirm(text):
    raw = input(f"  {text} (y/n): ").strip()
    _check(raw)
    return raw.lower() == "y"

# ── Exercise ──────────────────────────────────────────────────────────────────

def _intro(ex, st, meso, sessions, day_key, snum, tag=""):
    """Print the exercise header, handle rename, ask working weight.
    Returns (weight, planned_sets)."""
    is_deload = meso.get("is_deload", False)
    phase     = wk.deload_phase(meso)
    rpe       = wk.get_current_rpe(meso)
    sets      = wk.planned_sets(ex, meso)

    section(f"{tag}{ex['slot'].upper()}  ·  {ex['muscle']}")
    print(f"  {st['name']}")

    if is_deload:
        tw, tr = wk.deload_targets(st, phase)
        wtxt = f"{tw} kg" if tw is not None else "—"
        rtxt = f"~{tr} reps" if tr is not None else ex["rep_range"]
        pct  = "100%" if phase == 1 else "50%"
        base = "last known" if meso.get("deload_only") else f"W{wk.ACCUM_WEEKS}"
        print(f"  DELOAD phase {phase}  ·  {sets} sets  ·  {rtxt}  ·  {pct} of {base} → {wtxt}")
        print(f"  Keep it easy — RPE ~{rpe}. This is recovery, not training.")
        if meso.get("deload_only"):
            print("  Re-entry: weights are your last known — if it feels above RPE 5, drop it.")
    else:
        print(f"  {sets} sets × {ex['rep_range']}   @  RPE {rpe}  ({RPE_HINT.get(rpe,'')})")
        if ex.get("heavy"):
            print("  ▲ HEAVY ANCHOR — rest 2-3 min. Keep the load up; don't trade it for reps.")

    print(f"  Note : {ex['note']}")

    prev = wk.last_first_set(sessions, day_key, ex["slot"], before_session_n=snum)
    if prev:
        pw, pr, pweek = prev
        wk_txt = f"W{pweek}" if pweek else "last time"
        print(f"  ── {wk_txt} set 1 : {pw} kg × {pr} reps")

    print("  · /pause · /done · /cancel ·")

    nm = input("  Rename? [ENTER to keep]: ").strip()
    _check(nm)
    if nm: st["name"] = nm

    default_w = wk.deload_targets(st, phase)[0] if is_deload else st.get("last_weight")
    weight = pfloat("  Working weight (kg)  [0 = bodyweight]", default_w)
    return weight, sets


def _finish(ex, st, meso, sets_logged):
    if sets_logged:
        first = sets_logged[0]
        st["last_weight"] = sets_logged[-1]["weight"]
        st["last_reps"]   = sets_logged[-1]["reps"]
        wk.snapshot_w3(meso, ex["key"], first["weight"], first["reps"])
    return {
        "slot": ex["slot"], "name": st["name"], "muscle": ex["muscle"],
        "rpe_target": wk.get_current_rpe(meso), "sets": sets_logged,
    }


def _log_sequence(plan, start, reps_default=None):
    """
    plan  : list of (label, idx, set_no, rest_after)
    start : {idx: default weight}
    Type /undo (or /u) at any weight/reps prompt to go back one set.
    Returns {idx: [sets]}.
    """
    logs = {i: [] for i in start}
    cur = dict(start)
    k = 0
    while k < len(plan):
        label, idx, n, rest_after = plan[k]
        try:
            w = pfloat(f"    {label}Set {n} weight", cur[idx], allow_undo=True)
            r = pint(f"    {label}Set {n} reps", lo=0, default=reps_default, allow_undo=True)
        except UndoSet:
            if k == 0:
                print("    (nothing to undo yet)")
                continue
            k -= 1
            pl, pidx, pn, _ = plan[k]
            logs[pidx].pop()
            cur[pidx] = logs[pidx][-1]["weight"] if logs[pidx] else start[pidx]
            print(f"    ↶ back to {pl}Set {pn}")
            continue
        logs[idx].append({"set": n, "weight": w, "reps": r})
        cur[idx] = w
        k += 1
        if rest_after and k < len(plan):
            print("    → rest 60-90s")
    return logs


def _review(logs, labels):
    """
    Show what was logged and let any set be fixed before saving.
    labels: {idx: "" or "A "/"B "}. Enter = save.
    """
    multi = len(logs) > 1
    while True:
        print("\n  Logged:")
        for idx, sets in logs.items():
            tag = labels[idx].strip()
            row = "  ".join(f"{(tag + str(x['set'])) if multi else x['set']}) {x['weight']}×{x['reps']}"
                            for x in sets)
            print(f"    {row if row else '—'}")
        hint = "A2 / B1" if multi else "2"
        raw = input(f"  ENTER = save  ·  or a set to fix (e.g. {hint}): ").strip().upper()
        _check(raw.lower())
        if not raw:
            return logs
        # Parse "A2" / "2"
        if multi and raw[:1] in ("A", "B"):
            idx = 0 if raw[0] == "A" else 1
            num = raw[1:]
        else:
            idx = next(iter(logs))
            num = raw
        if not num.isdigit() or idx not in logs:
            print("    ! Didn't catch that."); continue
        n = int(num)
        match = [x for x in logs[idx] if x["set"] == n]
        if not match:
            print(f"    ! No set {raw}."); continue
        x = match[0]
        x["weight"] = pfloat(f"    {labels[idx]}Set {n} weight", x["weight"])
        x["reps"] = pint(f"    {labels[idx]}Set {n} reps", lo=0, default=x["reps"])


def _run_exercise(ex, st, meso, sessions, day_key, snum):
    weight, sets = _intro(ex, st, meso, sessions, day_key, snum)
    rpe = wk.get_current_rpe(meso)
    print(f"\n  Log {sets} sets @ {weight} kg" +
          ("  (deload — easy):" if meso.get("is_deload") else f", each to RPE {rpe}:"))
    print("  (typo? type /undo to go back a set)")
    plan = [("", 0, i, False) for i in range(1, sets + 1)]
    logs = _review(_log_sequence(plan, {0: weight}), {0: ""})
    return _finish(ex, st, meso, logs[0])


def _run_superset(pair, states, meso, sessions, day_key, snum):
    """Alternate sets: A1 → B1 → rest → A2 → B2 → rest ... Returns two log entries."""
    a, b = pair
    sa, sb = states
    print(); hr("━")
    print(f"  ⇄ SUPERSET:  {a['slot']}  +  {b['slot']}")
    print("    Set of A, straight into B, THEN rest 60-90s. Repeat.")
    hr("━")
    wa, na = _intro(a, sa, meso, sessions, day_key, snum, tag="A · ")
    wb, nb = _intro(b, sb, meso, sessions, day_key, snum, tag="B · ")
    rounds = max(na, nb)
    print(f"\n  {rounds} rounds  ·  A @ {wa} kg  ⇄  B @ {wb} kg")
    print("  (typo? type /undo to go back a set)")
    plan = []
    for i in range(1, rounds + 1):
        round_items = ([("A ", 0, i)] if i <= na else []) + ([("B ", 1, i)] if i <= nb else [])
        for j, (lab, idx, n) in enumerate(round_items):
            plan.append((lab, idx, n, j == len(round_items) - 1))
    logs = _review(_log_sequence(plan, {0: wa, 1: wb}), {0: "A ", 1: "B "})
    return [_finish(a, sa, meso, logs[0]), _finish(b, sb, meso, logs[1])]

# ── Session ───────────────────────────────────────────────────────────────────

def _ask_paused(data):
    """"r" resume, "b" back to menu, None = nothing paused (or it was discarded)."""
    paused = data.get("paused_session")
    if not paused:
        return None
    print(); hr("═")
    done = ", ".join(e["slot"] for e in paused["exercises_done"]) or "none"
    left = ", ".join(r["slot"] for r in paused["exercises_remaining"])
    print(f"  ⏸  Paused from {paused['date']}")
    print(f"     Done      : {done}")
    print(f"     Remaining : {left}")
    hr("═")
    c = input("  Resume (r) · Discard (s) · Back (b): ").strip().lower()
    if c in ("b", "r"):
        return c
    data.pop("paused_session", None); print("  Discarded.")
    return None


def run_session(data):
    meso = data.get("program")
    if not meso:
        print("\n  No program — start one (option 2)."); return data
    if sg.is_strength(meso):
        return run_strength(data)
    if meso.get("deload_done"):
        print("\n  Meso complete! Start a fresh one (option 2)."); return data

    choice = _ask_paused(data)
    if choice == "b": return data
    if choice == "r": return _resume(data, data["paused_session"], meso)

    is_deload = meso.get("is_deload", False)
    rpe = wk.get_current_rpe(meso)
    day_key, day = wk.get_next_session(meso)
    snum = meso["session_number"] + 1

    header(f"Session {snum}  ·  {day['name']}")
    if is_deload:
        ph = wk.deload_phase(meso)
        n  = meso.get("deload_session", 0) + 1
        if ph == 1:
            print(f"  🔄  DELOAD {n}/{len(wk.seq(meso))} — phase 1: half sets · half reps · FULL weight")
        else:
            print(f"  🔄  DELOAD {n}/{len(wk.seq(meso))} — phase 2: half sets · half reps · HALF weight")
    else:
        plan = "  →  ".join(f"RPE{r}" for r in meso["rpe_plan"]) + "  →  Deload"
        print(f"  Week {meso['current_week']} of {meso['total_weeks']}  |  Target RPE {rpe}  |  {plan}")
    print()
    return _run(data, meso, day_key, day["exercises"], snum, done=[], sdate=str(date.today()))


def _resume(data, paused, meso):
    day_key = paused["day_key"]
    snum = paused["session_n"]
    done_slots = {e["slot"] for e in paused["exercises_done"]}
    remaining = [it for it in wk.SESSIONS[day_key]["exercises"]
                 if not all(m["slot"] in done_slots for m in wk.members(it))]
    header(f"Session {snum} (resumed)  ·  {wk.SESSIONS[day_key]['name']}")
    return _run(data, meso, day_key, remaining, snum,
                done=paused["exercises_done"], sdate=paused["date"])


def _run(data, meso, day_key, exercises, snum, done, sdate):
    st_all = meso["state"]
    sessions = data.get("sessions", [])
    log = list(done)
    remaining = list(exercises)

    def _state(ex):
        return st_all.setdefault(ex["key"], {
            "name": ex.get("default", ex["slot"]),
            "last_weight": None, "last_reps": None,
            "w3_weight": None, "w3_reps": None,
        })

    for item in exercises:
        remaining = [e for e in remaining if e is not item]
        try:
            ms = wk.members(item)
            if len(ms) == 2:
                log.extend(_run_superset(ms, [_state(m) for m in ms],
                                         meso, sessions, day_key, snum))
            else:
                log.append(_run_exercise(ms[0], _state(ms[0]), meso, sessions, day_key, snum))
        except PauseSession:
            data["paused_session"] = {
                "date": sdate, "session_n": snum, "day_key": day_key,
                "exercises_done": log,
                "exercises_remaining": [{"slot": wk.item_slot(e)} for e in remaining],
            }
            print("\n  ⏸  Paused. Progress saved."); return data
        except CancelSession:
            data.pop("paused_session", None)
            print("\n  ✗  Cancelled. Nothing saved."); return data
        except FinishEarly:
            if not log:
                print("  Nothing logged — not saved."); return data
            print(f"\n  Finishing early — saving {len(log)} exercise(s)."); break

    data.pop("paused_session", None)
    data["sessions"].append({
        "date": sdate, "session_n": snum, "day": day_key,
        "week": meso["current_week"], "rpe_target": wk.get_current_rpe(meso),
        "is_deload": meso.get("is_deload", False),
        "deload_phase": wk.deload_phase(meso),
        "exercises": log,
    })
    data["program"] = wk.advance_session(meso)
    nm = data["program"]

    print(); hr("═")
    if nm.get("deload_done") and nm.get("deload_only"):
        print(f"  ✓  Re-entry deload done. Start your block with option 2 "
              f"({wk.split_name(nm)} is pre-selected).")
    elif nm.get("deload_done"):
        print("  ✓  Deload complete. Start a fresh meso (option 2).")
    elif nm.get("is_deload") and not meso.get("is_deload"):
        print("  ✓  Accumulation complete! Next rotation: DELOAD (phase 1).")
    else:
        _, nd = wk.get_next_session(nm)
        if nm.get("is_deload"):
            print(f"  ✓  Logged! Next: {nd['name']}  (deload phase {wk.deload_phase(nm)})")
        else:
            print(f"  ✓  Logged! Next: {nd['name']}  (RPE {wk.get_current_rpe(nm)})")
    hr("═")
    return data

# ── Strength program ─────────────────────────────────────────────────────────

def _prpe():
    while True:
        v = pfloat("RPE of your hardest set (1-10)")
        if 1 <= v <= 10: return v
        print("    ! 1 to 10 (9 = one rep left, 10 = nothing left).")


def _strength_exercise(e, prog, sessions, day_key, first):
    weight, sets, reps = sg.target(prog, e)
    light = prog["light_left"] > 0
    barbell = e["kind"] != "reps"
    section(f"{e['slot'].upper()}  ·  {e['muscle']}")
    wtxt = f"{weight:g} kg" if weight is not None else "by feel"
    print(f"  {sets} sets × {reps}   @  {wtxt}   ·   rest {e['rest']}")
    if light:
        print("  Lighter week: half the sets, 10% less weight.")
    elif e["kind"] == "light":
        print("  80% of your Day A squat. Keep it easy and crisp.")
    elif e.get("goal") == "hold":
        print("  = HOLD: match last time and leave 2-3 in reserve. No need to beat it.")
    elif e.get("goal") == "grow":
        print("  ↑ GROW: stop 1-2 short of failure and try to beat last time by a rep.")
    elif not barbell:
        print(f"  Leave ~2 in reserve. Add weight once every set hits {e['hi']}.")
    if barbell or (e.get("bar") and weight):
        lead = "Warm up" if first else "Lighter sets first"
        print(f"  {lead}: " + " → ".join(f"{w:g}×{r}" for w, r in sg.warmup(weight, first)))
    if e["note"]:
        print(f"  {e['note']}")
    prev = sg.last_time(sessions, day_key, e["slot"])
    if prev:
        rtxt = f"  RPE {prev['rpe']:g}" if prev.get("rpe") else ""
        print("  ── last time : " + "  ".join(f"{x['weight']:g}×{x['reps']}" for x in prev["sets"]) + rtxt)
    print("  · /undo · /pause · /done · /cancel ·\n")

    w = pfloat("  Working weight (kg)", weight)
    plan = [("", 0, i, False) for i in range(1, sets + 1)]
    logged = _review(_log_sequence(plan, {0: w}, e["reps"] if barbell else None), {0: ""})[0]
    entry = {"slot": e["slot"], "name": e["slot"], "muscle": e["muscle"], "sets": logged}
    if e["kind"] == "linear" and not light:
        entry["rpe"] = _prpe()
        if prog["state"][e["key"]]["jump"] > 2.5 and not sg.plan_of(prog).get("add_at") and entry["rpe"] >= 8:
            entry["small_jumps"] = confirm("Are the 5kg jumps getting hard? Switch to +2.5kg")
    return entry


def run_strength(data):
    prog = data["program"]
    choice = _ask_paused(data)
    if choice == "b": return data
    day_key, day = sg.next_day(prog)
    snum, sdate, log = prog["session_number"] + 1, str(date.today()), []
    if choice == "r":
        sdate, log = data["paused_session"]["date"], list(data["paused_session"]["exercises_done"])

    light = prog["light_left"] > 0
    header(f"Session {snum}  ·  {day['name']}" + ("  ·  LIGHTER WEEK" if light else ""))
    if sg.plan_of(prog)["tip"]:
        print(f"  {sg.plan_of(prog)['tip']}")
    done = {x["slot"] for x in log}
    todo = [e for e in day["exercises"] if e["slot"] not in done]
    for i, e in enumerate(todo):
        try:
            log.append(_strength_exercise(e, prog, data["sessions"], day_key,
                                          first=e is day["exercises"][0]))
        except PauseSession:
            data["paused_session"] = {
                "date": sdate, "session_n": snum, "day_key": day_key, "exercises_done": log,
                "exercises_remaining": [{"slot": x["slot"]} for x in todo[i:]]}
            print("\n  ⏸  Paused. Progress saved."); return data
        except CancelSession:
            data.pop("paused_session", None)
            print("\n  ✗  Cancelled. Nothing saved."); return data
        except FinishEarly:
            if not log:
                print("  Nothing logged — not saved."); return data
            print(f"\n  Finishing early — saving {len(log)} exercise(s)."); break

    data.pop("paused_session", None)
    session = {"date": sdate, "session_n": snum, "day": day_key, "week": prog["current_week"],
               "rpe_target": None, "is_deload": False, "light_week": light, "exercises": log}
    data["sessions"].append(session)
    notes = sg.apply_session(prog, session)

    print(); hr("═")
    print("  ✓  Session logged.")
    for n in notes:
        print(f"     {n}")
    print(f"\n     Next up: {sg.next_day(prog)[1]['name']}")
    hr("═")
    return data


def start_strength(data, split, prev_state):
    prev, plan = prev_state or {}, sg.PLANS[split]
    lifts = sg.linear(split)
    if not lifts:
        data["program"] = sg.new_program(split, prev)
        data.pop("paused_session", None)
        print(f"\n  ✓  {plan['name']} created. First up: {sg.next_day(data['program'])[1]['name']}.")
        print("  = hold (match last time)   ↑ grow (beat last time)")
        return data
    print("\n  Starting weights:")
    for e in lifts:
        last = (prev.get(e["key"]) or {}).get("last_weight")
        ltxt = f"   (last logged {last:g})" if last else ""
        print(f"    {e['slot']:<20} {e['start']:g} kg   +{e['jump']:g} a {plan['every']}{ltxt}")
    starts = {}
    if confirm("Change any of them?"):
        for e in lifts:
            starts[e["key"]] = pfloat(f"  {e['slot']} (kg)", e["start"])
    data["program"] = sg.new_program(split, prev, starts)
    data.pop("paused_session", None)
    print(f"\n  ✓  {plan['name']} created. First up: {sg.next_day(data['program'])[1]['name']}.")
    return data


def toggle_light_week(data):
    prog = data["program"]
    if prog["light_left"] > 0:
        if confirm("End the lighter week now?"):
            prog["light_left"] = 0
            print("  Back to normal weights.")
    elif confirm(f"Make your next {sg.plan_of(prog)['per_week']} sessions a lighter week "
                 "(half the sets, 10% less weight)?"):
        prog["light_left"] = sg.plan_of(prog)["per_week"]
        print("  ✓  Lighter week on.")
    return data


def _strength_status(prog, paused, sessions):
    day_key, day = sg.next_day(prog)
    print(f"  {sg.plan_of(prog)['name']}  ·  Week {prog['current_week']}")
    if prog["light_left"] > 0:
        print(f"  🔄  LIGHTER WEEK  ·  {prog['light_left']} session(s) left")
    print(f"  Next    : {day['name']}  (session {prog['session_number'] + 1})\n")
    for e in day["exercises"]:
        w, sets, reps = sg.target(prog, e)
        tag = "▲" if e["kind"] == "linear" else {"hold": "=", "grow": "↑"}.get(e.get("goal"), " ")
        print(f"  {tag} {e['slot']:<27} {sets}×{reps:<6} " + (f"{w:g} kg" if w is not None else "by feel"))
    if sg.should_periodise(prog):
        print("\n  Most lifts have stalled again after two deloads: time to go periodised.")
    if paused:
        done = ", ".join(x["slot"] for x in paused["exercises_done"]) or "none"
        print(f"\n  ⏸  Paused ({paused['date']}) — done: {done}")

# ── Split picker ──────────────────────────────────────────────────────────────

def _pick_split(default, strength=False):
    splits = dict(wk.SPLITS)
    if strength:
        splits.update(sg.PLANS)
    keys = list(splits)
    if default not in keys:
        default = wk.DEFAULT_SPLIT
    print("  Program:")
    for i, k in enumerate(keys, 1):
        sp = splits[k]
        mark = "  (default)" if k == default else ""
        print(f"   [{i}] {sp['name']:<20} {sp.get('per_week', len(sp['sequence']))} sessions/week{mark}")
    d = keys.index(default) + 1
    c = pint("Choose", lo=1, hi=len(keys), default=d)
    return keys[c - 1]


def _print_split(split):
    sp = wk.SPLITS[split]
    for dk in sp["sequence"]:
        d = sp["sessions"][dk]
        tot = sum(e["sets"] for e in wk.flat(d["exercises"]))
        print(f"    {d['name']}   ({tot} sets)")
        for item in d["exercises"]:
            ms = wk.members(item)
            for j, e in enumerate(ms):
                tag = "▲" if e.get("heavy") else ("⇄" if len(ms) == 2 and j == 0 else ("└" if len(ms) == 2 else " "))
                print(f"     {tag} {e['slot']:<32} {e['sets']}×{e['rep_range']}")

# ── New meso ──────────────────────────────────────────────────────────────────

def start_new_meso(data):
    header("NEW PROGRAM")
    prog = data.get("program")
    if prog and not prog.get("deload_done"):
        c = input("  This resets your current program. Continue? (y/n): ").strip().lower()
        if c != "y": return data

    # Default to whatever you were on (e.g. the split you just deloaded into)
    split = _pick_split(wk.split_of(prog) if prog else wk.DEFAULT_SPLIT, strength=True)
    prev = sg.carry_state(prog)
    if split in sg.PLANS:
        return start_strength(data, split, prev)

    data["program"] = wk.new_meso(split, prev)
    data.pop("paused_session", None)
    print(f"\n  ✓  {wk.split_name(split)} meso created.  "
          f"Carried weights for {data['program']['carried']} exercises.")
    print("  " + " · ".join(f"W{i+1} RPE{r}" for i, r in enumerate(wk.RPE_PLAN)) + " · Deload")
    print(f"  A 'week' = one full rotation ({len(wk.SPLITS[split]['sequence'])} sessions).\n")
    _print_split(split)
    return data

# ── Mobility + Core (non-lifting days) ───────────────────────────────────────

def run_extra(data):
    key, sess = ex.next_extra(data)
    header(sess["name"])
    print("  Optional day — doesn't change your lifting rotation.")
    print("  Easy and controlled: leave fresher than you arrived.")
    print("  For each item:  ENTER = done  ·  s = skip  ·  or type what you did (e.g. 3x12, 40s)")
    print("  /cancel to quit without saving")
    items = {}
    try:
        for title, block in sess["blocks"]:
            section(title)
            for name, rx, cue in block:
                last = ex.last_note(data, key, name)
                print(f"\n  {name}  —  {rx}")
                print(f"     {cue}")
                if last and last not in ("done", "skipped"):
                    print(f"     last time: {last}")
                raw = input("   > ").strip()
                if raw.lower() in ("/cancel", "/pause", "/done"):
                    if raw.lower() == "/done":
                        raise FinishEarly()
                    raise CancelSession()
                items[name] = "skipped" if raw.lower() == "s" else (raw or "done")
    except CancelSession:
        print("\n  ✗  Cancelled. Nothing saved."); return data
    except FinishEarly:
        if not items:
            print("  Nothing logged — not saved."); return data

    data.setdefault("extras", []).append(
        {"date": str(date.today()), "key": key, "items": items})
    data["extras_next"] = data.get("extras_next", 0) + 1
    done = sum(1 for v in items.values() if v != "skipped")
    nk, nxt = ex.next_extra(data)
    print(); hr("═")
    print(f"  ✓  {done}/{len(items)} done. Next extra day: {nxt['name'].split('—')[0].strip()}")
    hr("═")
    return data

# ── Deload-only ───────────────────────────────────────────────────────────────

def start_deload_only(data):
    header("DELOAD-ONLY WEEK  —  re-entry before a block")
    print("  One rotation of your chosen split, no accumulation:")
    print("   first half:  half sets · half reps · last-known weight")
    print("   second half: half sets · half reps · half weight")
    print("  RPE ~5 throughout. After time off, last-known weights may feel")
    print("  heavier — RPE 5 wins, drop the weight if needed.")
    print("  When it's done, option 2 starts your block on the same split.")
    print()
    prog = data.get("program")
    if prog and not prog.get("deload_done"):
        c = input("  This replaces your current program. Continue? (y/n): ").strip().lower()
        if c != "y": return data
    split = _pick_split(wk.DEFAULT_SPLIT)
    prev = sg.carry_state(prog)
    data["program"] = wk.new_deload_only(split, prev)
    data.pop("paused_session", None)
    print(f"\n  ✓  Re-entry deload ready on {wk.split_name(split)}  "
          f"({len(wk.SPLITS[split]['sequence'])} sessions). "
          f"Carried weights for {data['program']['carried']} exercises.")
    return data

# ── History ───────────────────────────────────────────────────────────────────

def view_history(data):
    sessions = data.get("sessions", [])
    if not sessions:
        print("\n  No sessions yet."); return
    n = min(len(sessions), 8)
    print(f"\n  Last {n} sessions:\n")
    for s in sessions[-n:]:
        if s.get("day") in sg.DAYS:
            tag = "  [LIGHTER]" if s.get("light_week") else ""
            print(f"  {s['date']}  ·  {sg.DAYS[s['day']]['name']}  ·  W{s['week']}{tag}")
            for x in s["exercises"]:
                rtxt = f"   RPE {x['rpe']:g}" if x.get("rpe") else ""
                print(f"    · {x['name']:<22} " + "  ".join(f"{y['weight']:g}×{y['reps']}" for y in x["sets"]) + rtxt)
            print()
            continue
        dn = wk.SESSIONS.get(s.get("day"), {}).get("name", s.get("day","?"))
        if s.get("is_deload"):
            tag = f" [DELOAD p{s.get('deload_phase','?')}]"
        else:
            tag = ""
        print(f"  {s['date']}  ·  {dn}  ·  W{s['week']} RPE{s['rpe_target']}{tag}")
        for ex in s["exercises"]:
            reps = "  ".join(f"{st['weight']}×{st['reps']}" for st in ex["sets"])
            print(f"    · {ex['name']:<26} {reps}")
        print()

# ── Status ────────────────────────────────────────────────────────────────────

def _status(meso, paused, sessions):
    if not meso:
        print("  No program — start one (option 2)."); return
    if sg.is_strength(meso):
        _strength_status(meso, paused, sessions); return
    if meso.get("deload_done"):
        print("  Meso complete — start a new one (option 2)."); return

    if meso.get("is_deload"):
        ph = wk.deload_phase(meso)
        n = meso.get("deload_session", 0) + 1
        wtxt = "FULL weight" if ph == 1 else "HALF weight"
        label = "RE-ENTRY DELOAD" if meso.get("deload_only") else "DELOAD"
        print(f"  🔄  {label} {n}/{len(wk.seq(meso))}  ·  phase {ph}  ·  half sets · half reps · {wtxt}")
    else:
        rpe = wk.get_current_rpe(meso)
        plan = "  →  ".join(f"RPE{r}" for r in meso["rpe_plan"]) + "  →  Deload"
        print(f"  Week {meso['current_week']} of {meso['total_weeks']}  |  Target RPE {rpe}  |  {plan}")

    day_key, nd = wk.get_next_session(meso)
    print(f"  Split   : {wk.split_name(meso)}")
    print(f"  Next    : {nd['name']}  (session {meso['session_number']+1})")
    print()
    for item in nd["exercises"]:
      ms = wk.members(item)
      for j, e in enumerate(ms):
        prev = wk.last_first_set(sessions, day_key, e["slot"])
        if prev:
            pw, pr, pweek = prev
            info = f"last W{pweek}: {pw}×{pr}"
        else:
            info = "—"
        sets = wk.planned_sets(e, meso)
        tag = "▲" if e.get("heavy") else ("⇄" if len(ms) == 2 and j == 0 else ("└" if len(ms) == 2 else " "))
        print(f"  {tag} {e['slot']:<30} {sets}×{e['rep_range']:<7} {info}")
    if paused:
        done = ", ".join(x["slot"] for x in paused["exercises_done"]) or "none"
        print(f"\n  ⏸  Paused ({paused['date']}) — done: {done}")

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print()
    print("╔════════════════════════════════════════════════╗")
    print("║         W O R K O U T   T R A C K E R         ║")
    print("║   Strength · Upper/Lower · Full Body · PPL     ║")
    print("╚════════════════════════════════════════════════╝")
    print(f"  v{__version__}  ·  [U] in the menu updates the app")
    data = store.load_data()
    if sg.is_strength(data.get("program")):
        sg.refresh(data["program"])
    if not data.get("program") and data.get("sessions"):
        strength = sg.rebuild(data["sessions"])
        rebuilt = None if strength else wk.rebuild_from_sessions(data["sessions"])
        if strength:
            data["program"] = strength
            print(f"\n  ↺  Program was missing — rebuilt from your last "
                  f"{strength['rebuilt_from']} logged session(s).")
            _save(data)
        if rebuilt:
            data["program"] = rebuilt
            _, nd = wk.get_next_session(rebuilt)
            where = (f"deload {rebuilt.get('deload_session', 0) + 1}" if rebuilt.get("is_deload")
                     else f"Week {rebuilt['current_week']}")
            print(f"\n  ↺  Program was missing — rebuilt from your last "
                  f"{rebuilt['rebuilt_from']} logged session(s).")
            print(f"     {wk.split_name(rebuilt)} · {where} · next: {nd['name']}")
            _save(data)
    while True:
        print(); hr("═")
        _status(data.get("program"), data.get("paused_session"), data.get("sessions", []))
        hr("═")
        print("  [1]  Start workout")
        print("  [2]  New program")
        print("  [3]  View history")
        if sg.is_strength(data.get("program")):
            on = data["program"]["light_left"] > 0
            print("  [4]  End lighter week" if on else "  [4]  Take a lighter week")
        else:
            print("  [4]  Deload-only week (re-entry)")
        print(f"  [5]  Mobility + Core {'A' if ex.next_extra(data)[0] == 'mob_a' else 'B'} (extra day)")
        print("  [U]  Update app")
        print("  [0]  Exit")
        hr("═")
        c = input("  > ").strip()
        try:
            if c == "1":
                data = run_session(data); _save(data)
            elif c == "2":
                data = start_new_meso(data); _save(data)
            elif c == "3":
                view_history(data)
            elif c == "5":
                data = run_extra(data); _save(data)
            elif c == "4":
                if sg.is_strength(data.get("program")):
                    data = toggle_light_week(data)
                else:
                    data = start_deload_only(data)
                _save(data)
            elif c.lower() == "u":
                run_update()
            elif c == "0":
                print("\n  Good work. 💪\n"); sys.exit(0)
        except (PauseSession, CancelSession, FinishEarly):
            print("\n  Back to the menu. Nothing changed.")


def _save(data):
    try:
        store.save_data(data)
        print(f"  Saved → {store.DATA_PATH}")
    except Exception as e:
        print(f"  ✗ Save failed: {e}")


def cli():
    args = sys.argv[1:]
    if args and args[0] in ("update", "--update", "-u"):
        run_update(restart=False)
        return
    if args and args[0] in ("version", "--version", "-v"):
        print(f"hyper v{__version__}")
        return
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n  Bye. (Anything you hadn't finished this session wasn't saved.)\n")


if __name__ == "__main__":
    cli()

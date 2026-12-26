# Hyper — terminal workout tracker

RPE-driven mesocycles in a plain command-line app. Runs anywhere Python does,
including Termux on Android.

## Install

```bash
pip install https://github.com/Nabil-Islam/hyper-app/archive/refs/heads/main.zip
hyper
```

## Update

From the menu press **U**, or from the shell:

```bash
hyper update
```

Your training data lives in `~/.workout_data.json`, outside the app, so
installing or updating never touches it.

## Program

**4-day Upper/Lower** (default), **5-day Full Body** or **6-day PPL**, picked when you start a meso.

| Week | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Target RPE | 7 | 7 | 8 | 8 | 9 | Deload |

A "week" is one full rotation, so missed days never skip anything. The deload
runs half sets and half reps: full weight for the first half of the rotation,
half weight for the second. A standalone re-entry deload (menu **4**) is there
for coming back after time off.

▲ marks a heavy anchor lift (5–8 reps, 2–3 min rest). ⇄ marks a superset: a set
of A, straight into B, then rest.

## Strength programs

Pick one under menu **2**. The app sets the weights using the rules below.

- **3-Day Maintenance:** workouts A and B alternate, 12-13 sets each. For
  keeping muscle on a cut: weight goes up at RPE 7 or less, holds at 7.5-8.5.
- **Keep Size, Grow Arms:** three full-body days with no strength targets. Big
  muscles (=) get enough to hold; arms, delts and forearms (↑) get more.
- **Keep Size, 5 Short Days:** the same weekly sets in 9-12 set sessions.
- **4-Day Strength:** days A to D, more sets, heavier start, weekly jumps.


| Last session | Next time |
|---|---|
| All reps, under RPE 9 | add the jump (squat and RDL 5kg, others 2.5kg) |
| RPE 9 once | repeat the weight |
| RPE 9 twice in a row, or missed reps | 10% off, build back |
| Accessories: every set at the top of the range | add weight |
| Most barbell lifts at RPE 9 | lighter week: half the sets, 10% less |

Menu **4** starts or ends a lighter week by hand.

## Extra days

Menu **5** runs a Mobility + Core session (~25-30 min), alternating
**A** (hips / lower body) and **B** (shoulders / upper back). They're optional
and never move your lifting rotation. For each item press Enter when done,
`s` to skip, or type what you did (`3x12`, `40s`); next time it shows what you
wrote.

## While training

| Type | Does |
|---|---|
| `/undo` or `/u` | go back one set while logging |
| a set number at the review (`2`, or `A2` / `B1` in a superset) | fix that set before it's saved |
| `/pause` | save progress, resume next time |
| `/done` | finish early, keep what's logged |
| `/cancel` | throw this session away |

Run from a checkout without installing: `python main.py`.

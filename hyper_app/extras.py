"""
extras.py — Mobility + Core days (the non-lifting gym days).

Optional and separate from the meso: doing or skipping them never moves your
lifting rotation. Two sessions alternate, A then B, ~25-30 min each.

  A — hips / lower body mobility + anti-extension & anti-rotation core
  B — shoulders / upper back mobility + hanging & carry core

Keep it easy: mobility is controlled range, core is crisp reps short of
failure. These days should leave you fresher for lifting, not sorer.
"""

EXTRA_SEQUENCE = ["mob_a", "mob_b"]

EXTRA_SESSIONS = {
    "mob_a": {
        "name": "Mobility + Core A  —  hips & lower body",
        "blocks": [
            ("MOBILITY", [
                ("Cat-Cow", "10 slow reps", "Segment by segment through the spine."),
                ("90/90 Hip Switches", "8 per side", "Sit tall, rotate from the hips, not the low back."),
                ("Couch Stretch", "45s per side", "Squeeze the glute of the back leg — hip flexors open up."),
                ("Goblet Squat Hold", "2 × 45s", "Light DB, sit deep, push knees out with elbows."),
                ("Knee-to-Wall Ankle Rocks", "10 per side", "Heel down — better squat depth comes from here."),
                ("Thoracic Open Books", "8 per side", "Side-lying, knees stacked, follow the hand with your eyes."),
            ]),
            ("CORE", [
                ("Dead Bug", "3 × 8 per side", "Low back pressed into the floor the whole time."),
                ("Side Plank", "3 × 30s per side", "Straight line head to heel. Add time before load."),
                ("Ab Wheel (or Plank)", "3 × 6-10", "Brace, don't let the hips sag. Plank 3×30s if no wheel."),
                ("Pallof Press", "2 × 10 per side", "Cable or band. Resist the twist — that's the rep."),
            ]),
        ],
    },
    "mob_b": {
        "name": "Mobility + Core B  —  shoulders & upper back",
        "blocks": [
            ("MOBILITY", [
                ("Band Pull-Aparts", "2 × 15", "Light band, squeeze the shoulder blades."),
                ("Wall Slides", "2 × 10", "Back, elbows and wrists on the wall as you slide up."),
                ("Thoracic Extension", "10 reps", "Over a foam roller or bench edge. Bench press loves this."),
                ("Cross-Body Shoulder Stretch", "45s per side", "Gentle — rear delt and back of the shoulder."),
                ("Dead Hang", "2 × 30-45s", "Shoulder decompression plus grip and forearm work."),
                ("World's Greatest Stretch", "5 per side", "Lunge, elbow to instep, rotate and reach up."),
            ]),
            ("CORE", [
                ("RKC Plank", "3 × 20-30s", "Squeeze everything — harder and shorter than a normal plank."),
                ("Hanging Knee / Leg Raise", "3 × 8-12", "No swinging. Curl the pelvis up, don't just lift the legs."),
                ("Suitcase Carry", "3 × 30m per side", "Heavy DB in one hand, walk tall. Obliques + forearms."),
                ("Bird Dog", "2 × 8 per side", "Slow, hips level, pause at full reach."),
            ]),
        ],
    },
}


def next_extra(data):
    i = data.get("extras_next", 0) % len(EXTRA_SEQUENCE)
    key = EXTRA_SEQUENCE[i]
    return key, EXTRA_SESSIONS[key]


def last_note(data, key, item):
    """What you wrote for this item the last time you did this session."""
    for s in reversed(data.get("extras", [])):
        if s.get("key") == key:
            return s.get("items", {}).get(item)
    return None
